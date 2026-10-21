"""
similarity.py

Step 4: Combined drug similarity — text embedding + graph-structural signals.

Performance note: earlier versions pulled full profiles for ALL ~11,764 other
chemicals before scoring, which took ~27 minutes end to end. This version uses
Neo4j's native vector index to get a fast shortlist of candidates by embedding
similarity first (milliseconds), then only pulls full relationship data
(genes/side-effects/diseases, for Jaccard) for that shortlist. Final scores are
still computed with the same combined_similarity logic as before, so results
stay consistent with what was already validated — this only changes how
candidates are narrowed down before scoring, not how scoring itself works.

Requires vector indexes to already exist (created by embeddings.py):
  chemical_text_embedding, chemical_structural_embedding
"""

import time
import numpy as np
from neo4j import GraphDatabase
from tqdm import tqdm

NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "password"


def cosine_similarity(vec1, vec2):
    v1, v2 = np.array(vec1), np.array(vec2)
    return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))


def jaccard_similarity(set1, set2):
    if not set1 and not set2:
        return 0.0
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0.0


def get_drug_profile(driver, drug_name, verbose=True):
    """
    Pull everything needed for the target drug: embeddings + relationship sets.
    Uses staged WITH clauses to avoid a cross-product explosion across the
    three relationship types (see get_candidate_profiles for full explanation).
    """
    start = time.time()
    with driver.session() as session:
        result = session.run("""
            MATCH (c:Chemical {name: $name})
            OPTIONAL MATCH (c)-[:TARGETS]->(g:Gene)
            WITH c, COLLECT(DISTINCT g.GeneID) as genes
            OPTIONAL MATCH (c)-[:HAS_SIDE_EFFECT]->(s:SideEffect)
            WITH c, genes, COLLECT(DISTINCT s.name) as side_effects
            OPTIONAL MATCH (c)-[:TREATS]->(d:Disease)
            RETURN c.pubchem_id_pc as id,
                   c.embedding as text_embedding,
                   c.structural_embedding as structural_embedding,
                   c.has_structural_embedding as has_structural,
                   genes,
                   side_effects,
                   COLLECT(DISTINCT d.umls_cui) as diseases
        """, name=drug_name).single()
    elapsed = time.time() - start
    if verbose:
        print(f"[1/4] Target profile fetched ({elapsed:.2f}s)")
    return dict(result) if result else None


def get_shortlist_ids(driver, target, top_k=300, verbose=True):
    """
    Build a candidate shortlist from THREE sources, unioned together:

    1. Text embedding vector index — fast, approximate nearest neighbors (HNSW).
    2. Structural embedding vector index — same, if target has one.
    3. Direct graph overlap — any chemical sharing at least one gene, side
       effect, or treated disease with the target, via a cheap ID-only query.

    Sources 1-2 alone can miss a drug that has strong Jaccard overlap (shared
    genes/side-effects/diseases) but happens to rank outside the embedding
    top-K — since embedding similarity and graph overlap measure different
    things. Source 3 closes that recall gap by guaranteeing every drug with
    genuine graph overlap is at least considered, regardless of embedding rank.
    """
    start = time.time()
    candidate_ids = set()

    with driver.session() as session:
        # Source 1: text embedding ANN search
        result = session.run("""
            MATCH (target:Chemical {pubchem_id_pc: $id})
            CALL db.index.vector.queryNodes('chemical_text_embedding', $k, target.embedding)
            YIELD node
            RETURN node.pubchem_id_pc as id
        """, id=target['id'], k=top_k)
        text_ids = {r['id'] for r in result}
        candidate_ids.update(text_ids)

        # Source 2: structural embedding ANN search (only if target has one)
        structural_ids = set()
        if target['has_structural']:
            result = session.run("""
                MATCH (target:Chemical {pubchem_id_pc: $id})
                CALL db.index.vector.queryNodes('chemical_structural_embedding', $k, target.structural_embedding)
                YIELD node
                WHERE node.has_structural_embedding = true
                RETURN node.pubchem_id_pc as id
            """, id=target['id'], k=top_k)
            structural_ids = {r['id'] for r in result}
            candidate_ids.update(structural_ids)

        # Source 3: direct graph overlap (guarantees Jaccard-relevant drugs
        # aren't missed). Run as three SEPARATE queries rather than one
        # combined query — for a well-connected "hub" drug (e.g. Metformin),
        # a single OPTIONAL MATCH expanding target->gene<-other_drug can
        # already produce tens of thousands of rows; combining three such
        # expansions in one query (even with WITH-staging) can still exhaust
        # Neo4j's transaction memory. Running them independently, each
        # returning only distinct IDs, keeps each query's memory footprint
        # small and bounded.
        overlap_ids = set()

        result = session.run("""
            MATCH (target:Chemical {pubchem_id_pc: $id})-[:TARGETS]->(g:Gene)<-[:TARGETS]-(other:Chemical)
            RETURN DISTINCT other.pubchem_id_pc as id
        """, id=target['id'])
        overlap_ids.update(r['id'] for r in result)

        result = session.run("""
            MATCH (target:Chemical {pubchem_id_pc: $id})-[:HAS_SIDE_EFFECT]->(s:SideEffect)<-[:HAS_SIDE_EFFECT]-(other:Chemical)
            RETURN DISTINCT other.pubchem_id_pc as id
        """, id=target['id'])
        overlap_ids.update(r['id'] for r in result)

        result = session.run("""
            MATCH (target:Chemical {pubchem_id_pc: $id})-[:TREATS]->(d:Disease)<-[:TREATS]-(other:Chemical)
            RETURN DISTINCT other.pubchem_id_pc as id
        """, id=target['id'])
        overlap_ids.update(r['id'] for r in result)

        candidate_ids.update(overlap_ids)

    candidate_ids.discard(target['id'])
    elapsed = time.time() - start

    if verbose:
        print(f"[2/4] Shortlist built ({elapsed:.2f}s) — "
              f"text: {len(text_ids)}, structural: {len(structural_ids)}, "
              f"graph overlap: {len(overlap_ids)}, "
              f"total unique: {len(candidate_ids)}")

    return candidate_ids


def get_candidate_profiles(driver, candidate_ids, verbose=True):
    """
    Pull full profiles (embeddings + relationship sets) for a specific shortlist only.

    Uses staged WITH clauses to aggregate each relationship type (genes,
    side effects, diseases) independently before moving to the next one.
    Without this, combining three OPTIONAL MATCH expansions in one pass
    creates a cross-product of (genes x side_effects x diseases) per
    chemical BEFORE aggregation collapses it back down — for a
    well-connected drug this can balloon into tens of millions of
    intermediate rows even for a small candidate set. Staging with WITH
    collapses each expansion back to one row per chemical before starting
    the next traversal, avoiding that blow-up entirely.
    """
    start = time.time()
    with driver.session() as session:
        result = session.run("""
            MATCH (c:Chemical)
            WHERE c.pubchem_id_pc IN $ids
            OPTIONAL MATCH (c)-[:TARGETS]->(g:Gene)
            WITH c, COLLECT(DISTINCT g.GeneID) as genes
            OPTIONAL MATCH (c)-[:HAS_SIDE_EFFECT]->(s:SideEffect)
            WITH c, genes, COLLECT(DISTINCT s.name) as side_effects
            OPTIONAL MATCH (c)-[:TREATS]->(d:Disease)
            RETURN c.pubchem_id_pc as id,
                   c.name as name,
                   c.embedding as text_embedding,
                   c.structural_embedding as structural_embedding,
                   c.has_structural_embedding as has_structural,
                   genes,
                   side_effects,
                   COLLECT(DISTINCT d.umls_cui) as diseases
        """, ids=list(candidate_ids))
        candidates = [dict(r) for r in result]
    elapsed = time.time() - start
    if verbose:
        print(f"[3/4] Fetched {len(candidates)} candidate profiles ({elapsed:.2f}s)")
    return candidates


def combined_similarity(target, candidate, weights=None):
    """
    Combine text embedding cosine similarity, Jaccard overlap on
    genes/side-effects/diseases, and Node2Vec structural cosine similarity.
    Structural term is reweighted to 0 if either drug lacks a meaningful
    structural embedding (no TARGETS edges).
    """
    if weights is None:
        weights = {'text': 0.25, 'genes': 0.25, 'side_effects': 0.25,
                   'diseases': 0.15, 'structural': 0.10}

    scores = {}
    scores['text'] = cosine_similarity(target['text_embedding'], candidate['text_embedding'])
    scores['genes'] = jaccard_similarity(set(target['genes']), set(candidate['genes']))
    scores['side_effects'] = jaccard_similarity(set(target['side_effects']), set(candidate['side_effects']))
    scores['diseases'] = jaccard_similarity(set(target['diseases']), set(candidate['diseases']))

    both_have_structural = target['has_structural'] and candidate['has_structural']
    if both_have_structural:
        scores['structural'] = cosine_similarity(target['structural_embedding'], candidate['structural_embedding'])
        active_weights = weights
    else:
        scores['structural'] = 0.0
        remaining = {k: v for k, v in weights.items() if k != 'structural'}
        total_remaining = sum(remaining.values())
        active_weights = {k: v / total_remaining for k, v in remaining.items()}
        active_weights['structural'] = 0.0

    final_score = sum(scores[k] * active_weights[k] for k in scores)
    return final_score, scores


def find_similar_drugs(driver, drug_name, top_n=10, shortlist_k=300, weights=None, verbose=True):
    total_start = time.time()

    target = get_drug_profile(driver, drug_name, verbose=verbose)
    if target is None:
        raise ValueError(f"Drug '{drug_name}' not found")

    candidate_ids = get_shortlist_ids(driver, target, top_k=shortlist_k, verbose=verbose)
    candidates = get_candidate_profiles(driver, candidate_ids, verbose=verbose)

    score_start = time.time()
    results = []
    iterator = tqdm(candidates, desc="Scoring", disable=not verbose)
    for candidate in iterator:
        score, breakdown = combined_similarity(target, candidate, weights)
        results.append({
            'name': candidate['name'],
            'score': score,
            'breakdown': breakdown
        })
    scoring_elapsed = time.time() - score_start

    results.sort(key=lambda x: x['score'], reverse=True)
    total_elapsed = time.time() - total_start

    if verbose:
        print(f"[4/4] Scored {len(candidates)} candidates ({scoring_elapsed:.2f}s) "
              f"— total: {total_elapsed:.2f}s")

    return results[:top_n]


def print_results(drug_name, results):
    print(f"\nTop {len(results)} drugs similar to {drug_name}\n")
    header = f"{'Rank':<5}{'Drug':<24}{'Score':<8}{'Text':<7}{'Genes':<7}{'SideFx':<8}{'Disease':<8}{'Struct':<7}"
    print(header)
    print("-" * len(header))
    for i, r in enumerate(results, 1):
        b = r['breakdown']
        print(f"{i:<5}{r['name']:<24}{r['score']:.3f}   "
              f"{b['text']:.2f}   {b['genes']:.2f}   {b['side_effects']:.2f}    "
              f"{b['diseases']:.2f}    {b['structural']:.2f}")


if __name__ == '__main__':
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
        notifications_min_severity="OFF"  # suppress deprecation notices printed by the driver
    )

    drug_name = "Metformin"
    results = find_similar_drugs(driver, drug_name, top_n=10)
    print_results(drug_name, results)

    driver.close()