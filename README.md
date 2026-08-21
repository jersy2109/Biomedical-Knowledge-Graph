# Biomedical Knowledge Graph: Drug Safety & Interactions

**A knowledge graph for analyzing drug-disease relationships, mechanisms of action, and side effects.**

## 🎯 Overview

This project builds a validated knowledge graph integrating data from 4 authoritative biomedical databases (DrugBank, PubChem, CTD, SIDER) to enable:

- **Drug Safety Analysis:** Identify side effects, drug-disease relationships, and adverse signals
- **Mechanism Discovery:** Understand how drugs target genes and how genes associate with diseases
- **Multi-hop Querying:** Find indirect relationships (e.g., "What drugs target genes associated with Disease X?")

**Tech Stack:** Python • Pandas • Neo4j • Cypher

---

## 📊 Knowledge Graph Statistics

*(Final, validated numbers — see `DEBUGGING_JOURNAL.md` for how these were verified)*

| Metric | Count |
|--------|-------|
| Drugs (Chemicals) | 11,765 |
| Genes | 38,535 |
| Diseases | 2,926 |
| Side Effects | 3,411 |
| **Total Nodes** | **56,637** |
| Drug-Gene (`TARGETS`) | 456,831 |
| Drug-Disease (`TREATS`) | 18,953 |
| Drug-Disease (`CAUSES`) | 35,194 |
| Drug-SideEffect (`HAS_SIDE_EFFECT`) | 71,252 |
| Gene-Disease (`ASSOCIATED_WITH`) | 34,252 |
| **Total Relationships** | **616,482** |

---

## 🏗️ Project Structure

```
.
├── README.md                          # This file
├── ONTOLOGY.md                        # Formal ontology documentation
├── DEBUGGING_JOURNAL.md               # Issues encountered, root causes, fixes
├── KG_ETL.ipynb                 # ETL pipeline (data extraction & cleaning)
├── Neo4j_Loader.py                    # Script to load CSVs to Neo4j
├── Queries.cypher                     # 6 core competency questions + advanced queries
├── requirements.txt                   # Python dependencies
├── Data/
│   ├── drugbank_clean.csv             # Parsed DrugBank (from XML)
│   ├── pubchem_drugs.csv              # Fetched PubChem data
│   ├── CTD_*.tsv                      # CTD source files
│   ├── meddra_all_se.tsv              # SIDER side effects
│   └── mesh_to_cui_mapping.json       # Wikidata MeSH→CUI cache
├── Neo4j_Imports/
│   ├── master_chemicals.csv           # Drug nodes
│   ├── master_genes.csv               # Gene nodes
│   ├── master_diseases.csv            # Disease nodes
│   ├── master_sideeffects.csv         # Side effect nodes
│   ├── edges_chemical_to_gene.csv     # TARGETS
│   ├── edges_chemical_to_disease_ctd.csv  # TREATS / CAUSES
│   ├── edges_chemical_to_side_effect_sider.csv  # HAS_SIDE_EFFECT
│   └── edges_gene_to_disease.csv      # ASSOCIATED_WITH
└── .gitignore
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+** — see `requirements.txt`
- **Neo4j Desktop** or **Neo4j Community Server** (4.4+)

### 1. Extract & Transform Data

```bash
pip install -r requirements.txt
jupyter notebook KG_ETL_Clean.ipynb
# Output: 8 CSV files in Neo4j_Imports/ (4 node files, 4 edge files)
```

### 2. Start Neo4j

Open **Neo4j Desktop** → create/start a local database → note the connection URI (default `bolt://localhost:7687`).

### 3. Load Data

```bash
python Neo4j_Loader.py --uri bolt://localhost:7687 --user neo4j --password password
```

### 4. Query the Graph

Open **Neo4j Browser** (`http://localhost:7474`) and run queries from `Queries.cypher`, e.g.:

```cypher
MATCH (c:Chemical {name: "Aripiprazole"})-[:HAS_SIDE_EFFECT]->(s:SideEffect)
RETURN s.name LIMIT 10
```

---

## 📋 Competency Questions

The ontology is designed to answer 6 core questions, all validated against the live graph with real drug data:

1. **"What are the side effects of Drug X?"**
   ```cypher
   MATCH (c:Chemical {name: "Aripiprazole"})-[:HAS_SIDE_EFFECT]->(s:SideEffect)
   RETURN s.name
   ```

2. **"What genes does Drug X target?"**
   ```cypher
   MATCH (c:Chemical {name: "Estradiol"})-[:TARGETS]->(g:Gene)
   RETURN g.GeneSymbol, g.GeneID
   ```

3. **"Does Drug X treat Disease Y?"**
   ```cypher
   MATCH (c:Chemical {name: "Ibuprofen"})-[:TREATS]->(d:Disease)
   RETURN d.umls_cui, d.DiseaseName
   ```

4. **"What genes are associated with Disease X?"**
   ```cypher
   MATCH (g:Gene)-[:ASSOCIATED_WITH]->(d:Disease {umls_cui: "C0006826"})
   RETURN g.GeneSymbol LIMIT 20
   ```

5. **"What drugs have similar targets?"**
   ```cypher
   MATCH (c1:Chemical {name: "Acetaminophen"})-[:TARGETS]->(g:Gene)<-[:TARGETS]-(c2:Chemical)
   WHERE c1 <> c2
   RETURN c2.name, COUNT(g) as shared_targets
   ORDER BY shared_targets DESC LIMIT 10
   ```

6. **"Does Drug X both treat AND cause Disease Y?"**
   ```cypher
   MATCH (c:Chemical)-[:TREATS]->(d:Disease),
         (c)-[:CAUSES]->(d)
   RETURN c.name, d.umls_cui
   LIMIT 20
   ```

See `Queries.cypher` for the full set (6 core + advanced exploration queries).

---

## 🔍 Ontology Design

### Entities

- **Chemical (Drug):** Pharmaceutical compounds, keyed by PubChem ID
- **Gene:** Human genes, keyed by NCBI Gene ID
- **Disease:** Medical conditions, keyed by UMLS CUI (falls back to MeSH ID where no CUI mapping exists)
- **SideEffect:** Adverse drug reactions (SIDER Preferred Terms)

### Relationships

| Relationship | Meaning | Source | Count |
|---|---|---|---|
| `TARGETS` | Drug binds to / modulates a gene product | CTD | 456,831 |
| `TREATS` | Drug is therapeutically indicated (direct evidence) | CTD | 18,953 |
| `CAUSES` | Drug causes/worsens a disease (direct evidence) | CTD | 35,194 |
| `HAS_SIDE_EFFECT` | Drug produces an adverse reaction | SIDER | 71,252 |
| `ASSOCIATED_WITH` | Gene linked to disease | CTD | 34,252 |

**Note:** `TREATS`/`CAUSES` are restricted to CTD rows with direct literature evidence (`DirectEvidence` = `"therapeutic"` or `"marker/mechanism"`), excluding ~2.27M inferred-only associations that would overstate confidence. See `ONTOLOGY.md` for full rationale and `DEBUGGING_JOURNAL.md` for how this filtering was arrived at.

---

## 📚 Data Sources

| Source | Records Used | Coverage | Link |
|--------|---------|----------|------|
| **DrugBank** | 16,581 drugs parsed, 11,765 matched to PubChem | FDA approved, experimental, investigational | https://www.drugbank.ca/ |
| **PubChem** | 11,872 drugs fetched via API | Chemical properties & identifiers | https://pubchem.ncbi.nlm.nih.gov/ |
| **CTD** | 803,912 chemical-gene rows, 2.32M chemical-disease rows, 34,272 gene-disease rows | Curated associations, evidence-graded | http://ctdbase.org/ |
| **SIDER** | 309,849 raw rows → 71,252 matched drug-side-effect pairs | FDA labels, medical literature | http://sideeffects.embl.de/ |

### Data Quality

✅ **Strengths:**
- Multiple authoritative sources cross-referenced via PubChem ID
- Disease identity normalized (MeSH → UMLS CUI via Wikidata SPARQL, cached locally)
- Chemical-Disease relationships restricted to direct evidence only (not inferred)
- Multi-evidence relationships (same drug-gene or gene-disease pair, multiple studies) aggregated into list properties rather than creating misleading duplicate edges or silently losing data to `MERGE`

⚠️ **Limitations:**
- ~29% of DrugBank drugs (4,816 of 16,581) could not be matched to a PubChem ID and are excluded (e.g., Aspirin failed the PubChem API fetch step)
- SIDER reflects a snapshot of FDA label data, not continuously live
- CTD "direct evidence" reflects literature curation, not clinical practice guidelines
- Gene-disease associations are frequently correlative, not proven causal

See `DEBUGGING_JOURNAL.md` for the full list of data quality issues discovered during development, how each was diagnosed, and how each was resolved — including a significant relationship-mislabeling bug that was caught before the final load.

---

## 🛠️ Pipeline Architecture

```
EXTRACT
├─ DrugBank XML (parsed → 16,581 unique drugs)
├─ PubChem API (11,872 drugs fetched)
├─ CTD TSV (3 files: chemical-gene, chemical-disease, gene-disease)
└─ SIDER TSV (side effects, Preferred Terms only)
        ↓
TRANSFORM (Python + Pandas)
├─ Merge drugs on PubChem ID (11,765 matched)
├─ Normalize disease IDs (MeSH → CUI via Wikidata, cached)
├─ Filter Chemical-Disease to direct evidence only (drop ~2.27M inferred rows)
├─ Aggregate multi-evidence relationships into list properties
└─ Deduplicate all node/edge sets on primary key
        ↓
LOAD (8 CSV files → Neo4j)
├─ 4 node files: Chemical, Gene, Disease, SideEffect
└─ 4 edge files: TARGETS, TREATS/CAUSES, HAS_SIDE_EFFECT, ASSOCIATED_WITH
        ↓
VERIFY
├─ Post-load label-pair breakdown queries confirm correct typing
└─ All 6 competency questions tested against live graph with real drug data
```

---

## 📖 Usage Examples

### Drug Safety Profile
```cypher
MATCH (c:Chemical {name: "Aripiprazole"})-[:HAS_SIDE_EFFECT]->(s:SideEffect)
RETURN s.name ORDER BY s.name
```

### Mechanism of Action
```cypher
MATCH (c:Chemical {name: "Ibuprofen"})-[:TARGETS]->(g:Gene)-[:ASSOCIATED_WITH]->(d:Disease)
RETURN g.GeneSymbol, d.DiseaseName, COUNT(*) as num_pathways
ORDER BY num_pathways DESC
```

### Drug Repurposing Candidates
```cypher
MATCH (g:Gene)-[:ASSOCIATED_WITH]->(d:Disease {umls_cui: "C0006826"})
MATCH (c:Chemical)-[:TARGETS]->(g)
RETURN c.name, g.GeneSymbol, COUNT(*) as target_count
ORDER BY target_count DESC LIMIT 20
```

---

## 🔧 Roadmap

**Phase 2 — Local Embeddings + Semantic Search:**
Sentence-Transformers (free, offline, no API costs) for drug similarity search.

**Phase 3 — Advanced ML:**
Link prediction to discover new drug-disease associations from graph structure.

**Phase 4 — Local LLM Integration:**
Ollama + Mistral for natural-language-to-Cypher query translation (GraphRAG pattern), fully offline — no external API dependency, no cost, reproducible demo.

---

## 📄 License

This project uses publicly available data from:
- **DrugBank:** Academic License (non-commercial)
- **PubChem:** Public Domain (NIH/NCBI)
- **CTD:** Public Domain (NIH)
- **SIDER:** Academic License (EMBL)

See individual source documentation for usage restrictions.

---

## 📚 References

1. Wishart, D. S., et al. (2017). **DrugBank 5.0.** _Nucleic Acids Research_, 46(D1), D1074-D1082.
2. Kim, S., et al. (2019). **PubChem 2019 Update.** _Nucleic Acids Research_, 47(D1), D1102-D1109.
3. Davis, A. P., et al. (2021). **The Comparative Toxicogenomics Database (CTD).** _Nucleic Acids Research_, 49(D1), D1138-D1147.
4. Kuhn, M., et al. (2016). **The SIDER Database of Drugs and Side Effects.** _Nucleic Acids Research_, 44(D1), D1075-D1079.

---

**Last Updated:** August 2026
**Status:** Data validated, all relationship types verified against live graph
