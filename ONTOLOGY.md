# Biomedical Knowledge Graph Ontology

**Project:** Drug Safety & Interactions Knowledge Graph
**Date:** August 2026
**Status:** Production Ready (validated & corrected)

---

## **Overview**

This ontology models relationships between drugs (chemicals), genes, diseases, and side effects to support drug safety analysis and multi-hop biomedical queries.

---

## **Entity Types (Nodes)**

### **Chemical (Drug)**

**Properties:**
| Property | Type | Example | Required |
|----------|------|---------|----------|
| `pubchem_id_pc` | Integer | 2244 | ✅ Yes (PK) |
| `name` | String | "Ibuprofen" | ✅ Yes |
| `drugbank_id` | String | "DB01050" | ⚠️ Sometimes |
| `description` | String | "..." | ❌ No |
| `mechanism_of_action` | String | "..." | ❌ No |
| `embedding` | List[Float] (384-dim) | Sentence-Transformers text embedding | ❌ No (generated) |
| `structural_embedding` | List[Float] (128-dim) | Node2Vec structural embedding (GDS) | ❌ No (generated) |
| `has_structural_embedding` | Boolean | True if the Chemical has ≥1 TARGETS edge | ❌ No (generated) |

**Data Sources:** DrugBank (primary), PubChem (ID resolution)

**Count:** 11,765 nodes

---

### **Gene**

**Properties:**
| Property | Type | Example | Required |
|----------|------|---------|----------|
| `GeneID` | Integer | 7124 | ✅ Yes (PK) |
| `GeneSymbol` | String | "TNF" | ✅ Yes |

**Data Sources:** CTD (Chemical-Gene and Gene-Disease files)

**Count:** 38,535 nodes

---

### **Disease**

**Properties:**
| Property | Type | Example | Required |
|----------|------|---------|----------|
| `umls_cui` | String | "C0000737" | ✅ Yes (PK) |
| `DiseaseName` | String | "Abdominal Pain" | ⚠️ Sometimes |

**Note:** `umls_cui` combines true UMLS CUIs (mapped via Wikidata from MeSH) and raw `MESH:Dxxxxxx` identifiers as a fallback when no CUI mapping exists.

**Data Sources:** CTD, Wikidata (MeSH→CUI mapping)

**Count:** 2,926 nodes *(derived only from direct-evidence Chemical-Disease associations; see Data Quality Notes)*

---

### **SideEffect**

**Properties:**
| Property | Type | Example | Required |
|----------|------|---------|----------|
| `name` | String | "Anaphylactic shock" | ✅ Yes (PK) |

**Data Sources:** SIDER (Preferred Terms only)

**Count:** 3,411 nodes

---

## **Relationship Types (Edges)**

### **Chemical -[:TARGETS]-> Gene**

**Meaning:** A drug binds to or modulates a gene product (protein).

**Properties:** `InteractionActions` (list, e.g. `["increases^expression"]`), `PubMedIDs` (list)

**Data Source:** CTD Chemical-Gene Interactions

**Count:** 456,831 relationships *(deduplicated from 803,912 raw interaction records — multiple studies per drug-gene pair were aggregated into list properties rather than creating duplicate edges)*

---

### **Chemical -[:TREATS]-> Disease**

**Meaning:** A drug is therapeutically indicated for a disease, supported by **direct evidence** (`DirectEvidence = "therapeutic"`).

**Properties:** `DiseaseName`, `DiseaseID`, `DirectEvidence`

**Data Source:** CTD Chemical-Disease Associations (filtered to direct evidence only)

**Count:** 18,953 relationships

---

### **Chemical -[:CAUSES]-> Disease**

**Meaning:** A drug is associated with causing or exacerbating a disease, supported by **direct evidence** (`DirectEvidence = "marker/mechanism"`).

**Properties:** `DiseaseName`, `DiseaseID`, `DirectEvidence`

**Data Source:** CTD Chemical-Disease Associations (filtered to direct evidence only)

**Count:** 35,194 relationships

---

### **Chemical -[:HAS_SIDE_EFFECT]-> SideEffect**

**Meaning:** A drug produces a documented adverse reaction.

**Properties:** None

**Data Source:** SIDER (Preferred Terms, matched to known drug set via PubChem ID)

**Count:** 71,252 relationships

---

### **Gene -[:ASSOCIATED_WITH]-> Disease**

**Meaning:** A gene has a genetic or molecular association with a disease.

**Properties:** `DiseaseName`, `DiseaseID`, `DirectEvidence` (list)

**Data Source:** CTD Gene-Disease Associations

**Count:** 34,252 relationships

---

## **Vector Indexes (Infrastructure, not Ontology Entities)**

Two native Neo4j vector indexes support fast similarity search over the embedding properties above. These are database infrastructure — not part of the entity/relationship model itself — but documented here since they define how `embedding` and `structural_embedding` are queried in practice.

| Index Name | Indexed Property | Dimensions | Similarity Function |
|---|---|---|---|
| `chemical_text_embedding` | `Chemical.embedding` | 384 | cosine |
| `chemical_structural_embedding` | `Chemical.structural_embedding` | 128 | cosine |

**Created by:** `Embeddings.py`, via `create_vector_indexes()`, run automatically after both embedding types are written (indexes are built against populated data, not empty properties). Uses `CREATE VECTOR INDEX ... IF NOT EXISTS`, safe to rerun.

**Queried via:** `db.index.vector.queryNodes(indexName, k, queryVector)` — an approximate nearest neighbor (ANN) search using Neo4j's HNSW implementation, used by `Similarity.py` to build a fast candidate shortlist before expensive relationship-based scoring. See `DEBUGGING_JOURNAL.md` Issues 9–12 for why this was necessary and how the shortlisting approach evolved (embedding-only → embedding + direct graph overlap, to avoid missing genuinely similar drugs that rank outside the embedding top-K).

**Important caveat:** HNSW-based search is approximate, not exact — it is not mathematically guaranteed to return the true top-K nearest vectors, though it is highly accurate in practice and is the same underlying approach used by most production vector search systems (Pinecone, Weaviate, Elasticsearch, etc.) at this kind of scale. For this project, the approximation is further offset by supplementing embedding-based candidates with directly graph-derived candidates (shared genes/side-effects/diseases), so a drug is very unlikely to be missed entirely even if it falls outside the ANN search's approximate top-K.

---

## **Design Decisions & Rationale**

### **Why filter Chemical-Disease to direct evidence only?**

CTD's raw Chemical-Disease file contains far more **inferred** associations (~2.27M rows) than **direct** ones (~54K rows). Inferred associations are derived transitively (e.g., via shared gene pathways) and are not asserted by the source literature — using them to populate `TREATS`/`CAUSES` edges would overstate confidence and misrepresent the evidence. We restrict these two relationship types to rows where `DirectEvidence` is explicitly `"therapeutic"` or `"marker/mechanism"`.

### **Why does `ASSOCIATED_WITH` only apply to Gene→Disease?**

Early in development, a bug in the export pipeline defaulted **all** Chemical-Disease rows without a recognized `DirectEvidence` value to `ASSOCIATED_WITH`, incorrectly typing 653,873 Chemical→Disease edges under a label intended only for Gene→Disease relationships. This has been fixed — see `DEBUGGING_JOURNAL.md` for the full root-cause analysis. `ASSOCIATED_WITH` is now reserved exclusively for genetic disease associations, consistent with the ontology design.

### **Why aggregate multi-evidence relationships instead of creating parallel edges?**

CTD often reports multiple interaction records for the same (drug, gene) or (gene, disease) pair — e.g., different studies, different interaction directions. Rather than creating duplicate parallel relationships (which `MERGE` would collapse arbitrarily and lose information from), evidence fields (`InteractionActions`, `PubMedIDs`, `DirectEvidence`) are aggregated into pipe-delimited lists on a single relationship per pair.

### **Why combine embedding-based and graph-based candidate discovery for similarity search?**

Text/structural embedding similarity and direct graph overlap (shared genes/side-effects/diseases) measure genuinely different kinds of similarity and are not guaranteed to agree — a drug can have strong graph overlap with the query drug while ranking outside the embedding-based approximate nearest-neighbor top-K, or vice versa. Relying on embeddings alone to build a similarity search candidate pool risks silently excluding legitimate matches, not just ranking them lower. See `DEBUGGING_JOURNAL.md` Issue 11 for the concrete case (Metformin) where this measurably changed the final top-10 results.

---

## **Ontology Statistics (Final, Validated)**

| Metric | Count |
|--------|-------|
| Chemical (Drug) Nodes | 11,765 |
| Gene Nodes | 38,535 |
| Disease Nodes | 2,926 |
| SideEffect Nodes | 3,411 |
| **Total Nodes** | **56,637** |
| TARGETS Relationships | 456,831 |
| TREATS Relationships | 18,953 |
| CAUSES Relationships | 35,194 |
| HAS_SIDE_EFFECT Relationships | 71,252 |
| ASSOCIATED_WITH Relationships | 34,252 |
| **Total Relationships** | **616,482** |
| Vector Indexes | 2 (`chemical_text_embedding`, `chemical_structural_embedding`) |

---

## **Competency Questions & Design Coverage**

| CQ | Entities | Relationships | Answerable? |
|----|-----------|----|-------------|
| **CQ1:** What are all side effects of Drug X? | Chemical, SideEffect | HAS_SIDE_EFFECT | ✅ Yes |
| **CQ2:** What genes does Drug X target? | Chemical, Gene | TARGETS | ✅ Yes |
| **CQ3:** Does Drug X treat Disease Y? | Chemical, Disease | TREATS | ✅ Yes |
| **CQ4:** What genes are associated with Disease X? | Gene, Disease | ASSOCIATED_WITH | ✅ Yes |
| **CQ5:** What drugs have similar targets? | Chemical, Gene | TARGETS (multi-hop) | ✅ Yes |
| **CQ6:** Does Drug X both treat AND cause Disease Y? | Chemical, Disease | TREATS, CAUSES | ✅ Yes |
| **CQ7 (extended):** What drugs are most similar to Drug X overall? | Chemical | Embeddings + TARGETS/HAS_SIDE_EFFECT/TREATS (combined scoring) | ✅ Yes — see `Similarity.py` |

All 6 core CQs validated against the live graph — see `Queries.cypher` for tested results with real drugs (Ibuprofen, Aripiprazole, Acetaminophen, etc.). CQ7 (combined similarity) validated against Metformin — see `DEBUGGING_JOURNAL.md` Issue 11 for verification details.

---

## **Data Quality Notes**

**Coverage:**
- 11,765 drugs successfully cross-referenced between DrugBank and PubChem (of 16,581 DrugBank drugs; the remainder failed PubChem API matching, e.g. Aspirin)
- 38,535 genes from CTD (comprehensive human genome coverage)
- 71,252 drug-side effect pairs from SIDER (Preferred Terms only)
- 54,147 direct-evidence drug-disease relationships (from 2.32M total CTD rows, 97.7% of which were inferred-only and excluded)
- 1,325 of 11,765 chemicals (~11%) have at least one `TARGETS` relationship and therefore a meaningful `structural_embedding`; the remaining ~89% are flagged `has_structural_embedding: false`

**Limitations:**
- SIDER data reflects FDA label side effects as of its last update; regularly refreshed upstream but the local copy is a snapshot
- CTD associations, even "direct evidence" ones, reflect literature curation, not clinical guidelines
- Gene-disease associations are frequently correlative rather than proven causal
- ~29% of DrugBank drugs (4,816) could not be matched to a PubChem ID and are excluded from the graph
- Disease node count (2,926) reflects only diseases connected via direct-evidence Chemical-Disease edges; additional diseases exist via Gene-Disease associations only
- Vector index (ANN/HNSW) search is approximate, not exact — mitigated for similarity search by supplementing with direct graph-overlap candidates (see Vector Indexes section above)

**Quality Assurance:**
- Deduplicated all node sets on primary key before load
- All relationship types verified against the live graph via label-pair breakdown queries post-load
- Multi-evidence relationships aggregated into properties rather than creating misleading parallel edges
- A relationship-mislabeling bug (Chemical→Disease edges typed as `ASSOCIATED_WITH`) was found via anomaly investigation and corrected — see `DEBUGGING_JOURNAL.md`
- Similarity search candidate discovery verified to not silently exclude graph-relevant drugs — see `DEBUGGING_JOURNAL.md` Issue 11

---

## **Version History**

| Version | Date | Notes |
|---------|------|-------|
| 1.0 | Aug 2026 | Initial release |
| 1.1 | Aug 2026 | Fixed ASSOCIATED_WITH mislabeling bug; filtered TREATS/CAUSES to direct evidence only; aggregated multi-evidence TARGETS relationships |
| 1.2 | Aug 2026 | Added vector indexes for embedding similarity search; combined similarity scoring (text + structural + graph Jaccard) documented as CQ7; fixed two performance bugs and one recall gap in similarity search (see Issues 9–12) |

---

## **Future Extensions**

**Phase 3 (Advanced ML):**
- Link prediction (discover new drug-disease associations) — e.g. Adamic-Adar scoring over the graph, or a simple classifier trained on Node2Vec embedding distance
- Community detection (Louvain) to reveal natural drug clusters without predefined categories
- Side effect prediction from mechanism data

**Phase 4 (Local LLM Integration):**
- Ollama + Mistral for natural-language-to-Cypher translation
- GraphRAG pattern: user question → generated Cypher → executed → grounded natural-language answer