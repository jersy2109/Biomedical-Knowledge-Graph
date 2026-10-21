"""
embeddings.py

Step 2: Text embeddings for Chemical nodes (Sentence-Transformers, local, free).
Step 3: Structural embeddings for Chemical/Gene nodes (Node2Vec via Neo4j GDS).
Step 3b: Vector indexes on both embedding properties, for fast native similarity
         search (used by similarity.py instead of pulling all profiles into Python).

Requires:
  - pip install sentence-transformers neo4j tqdm
  - Neo4j Graph Data Science (GDS) plugin installed on the target database
    (Neo4j Desktop: Plugins tab on your database > Graph Data Science > Install)
"""

from sentence_transformers import SentenceTransformer
from neo4j import GraphDatabase
from tqdm import tqdm

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "password"

RANDOM_SEED = 42  # fixed seed for reproducible Node2Vec runs


# ---------------------------------------------------------------------------
# Step 2: Text embeddings (Sentence-Transformers)
# ---------------------------------------------------------------------------

def get_all_drugs(driver, limit=None):
    """Pull Chemical nodes with text fields to embed. Set limit for testing."""
    query = """
        MATCH (c:Chemical)
        RETURN c.pubchem_id_pc as id, c.name as name,
               c.description as description,
               c.mechanism_of_action as mechanism
    """
    if limit:
        query += f"\nLIMIT {limit}"

    with driver.session() as session:
        result = session.run(query)
        return [dict(record) for record in result]


def build_embedding_text(drug):
    """Combine name + description + mechanism into one text blob, truncated."""
    parts = [drug['name'] or '']
    if drug['description']:
        parts.append(drug['description'][:300])
    if drug['mechanism']:
        parts.append(drug['mechanism'][:300])
    return '. '.join(parts)


def build_text_embeddings(driver, model, drugs, batch_size=200):
    print(f"Embedding {len(drugs)} drugs (text)...")

    texts = [build_embedding_text(d) for d in drugs]
    ids = [d['id'] for d in drugs]

    embeddings = model.encode(texts, batch_size=32, show_progress_bar=True)

    with driver.session() as session:
        for i in tqdm(range(0, len(ids), batch_size), desc="Writing text embeddings"):
            batch_ids = ids[i:i + batch_size]
            batch_embs = embeddings[i:i + batch_size].tolist()
            rows = [{'id': id_, 'embedding': emb} for id_, emb in zip(batch_ids, batch_embs)]

            session.run("""
                UNWIND $rows AS row
                MATCH (c:Chemical {pubchem_id_pc: row.id})
                SET c.embedding = row.embedding
            """, rows=rows)

    print("✓ Text embeddings done")


# ---------------------------------------------------------------------------
# Step 3: Structural embeddings (Node2Vec via Neo4j GDS)
# ---------------------------------------------------------------------------

def build_structural_embeddings(driver, embedding_dim=128, walk_length=30,
                                 walks_per_node=10, random_seed=RANDOM_SEED):
    graph_name = 'drugGeneGraph'

    with driver.session() as session:
        existing = session.run(
            "CALL gds.graph.exists($name) YIELD exists RETURN exists",
            name=graph_name
        ).single()['exists']
        if existing:
            session.run("CALL gds.graph.drop($name)", name=graph_name)

        result = session.run("""
            CALL gds.graph.project(
              $name,
              ['Chemical', 'Gene'],
              'TARGETS'
            )
            YIELD graphName, nodeCount, relationshipCount
            RETURN graphName, nodeCount, relationshipCount
        """, name=graph_name).single()
        print(f"Projected graph: {result['nodeCount']} nodes, "
              f"{result['relationshipCount']} relationships")

        result = session.run("""
            CALL gds.node2vec.write($name, {
              embeddingDimension: $dim,
              walkLength: $walk_length,
              walksPerNode: $walks_per_node,
              randomSeed: $seed,
              writeProperty: 'structural_embedding'
            })
            YIELD nodePropertiesWritten, computeMillis
            RETURN nodePropertiesWritten, computeMillis
        """, name=graph_name, dim=embedding_dim, walk_length=walk_length,
             walks_per_node=walks_per_node, seed=random_seed).single()
        print(f"✓ Wrote {result['nodePropertiesWritten']} structural embeddings "
              f"in {result['computeMillis']}ms (seed={random_seed})")

        session.run("CALL gds.graph.drop($name)", name=graph_name)
        print("✓ Dropped GDS projection")


def flag_chemicals_without_targets(driver):
    """
    Chemicals with no TARGETS relationship get a meaningless structural_embedding
    (no walks could reach them). Flag them so similarity code can exclude them.
    """
    with driver.session() as session:
        result = session.run("""
            MATCH (c:Chemical)
            WHERE NOT (c)-[:TARGETS]->()
            SET c.has_structural_embedding = false
            RETURN COUNT(c) as flagged
        """).single()
        session.run("""
            MATCH (c:Chemical)
            WHERE (c)-[:TARGETS]->()
            SET c.has_structural_embedding = true
        """)
        print(f"✓ Flagged {result['flagged']} chemicals with no TARGETS edges "
              f"(structural_embedding is meaningless for these)")


# ---------------------------------------------------------------------------
# Step 3b: Vector indexes (must run AFTER embeddings are written)
# ---------------------------------------------------------------------------

def create_vector_indexes(driver):
    """
    Create vector indexes for fast native similarity search on embeddings.
    Safe to call repeatedly (IF NOT EXISTS). Must run after embeddings are
    written, not before, so the index builds against populated data.
    """
    with driver.session() as session:
        session.run("""
            CREATE VECTOR INDEX chemical_text_embedding IF NOT EXISTS
            FOR (c:Chemical) ON (c.embedding)
            OPTIONS {indexConfig: {
              `vector.dimensions`: 384,
              `vector.similarity_function`: 'cosine'
            }}
        """)
        session.run("""
            CREATE VECTOR INDEX chemical_structural_embedding IF NOT EXISTS
            FOR (c:Chemical) ON (c.structural_embedding)
            OPTIONS {indexConfig: {
              `vector.dimensions`: 128,
              `vector.similarity_function`: 'cosine'
            }}
        """)
    print("✓ Vector indexes ready (created if not already present)")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    print("Loading text embedding model...")
    model = SentenceTransformer('all-MiniLM-L6-v2')

    drugs = get_all_drugs(driver)  # full run — pass limit=N for testing
    build_text_embeddings(driver, model, drugs)

    build_structural_embeddings(driver)
    flag_chemicals_without_targets(driver)

    # Indexes created last, after both embedding properties are fully populated
    create_vector_indexes(driver)

    driver.close()