# Debugging Journal: Data Engineering Issues & Resolutions

**Purpose:** This document records the real data engineering problems encountered while building this knowledge graph, how they were diagnosed, and how they were fixed. Kept intentionally as a companion to `ONTOLOGY.md` — good data engineering is as much about catching and explaining anomalies as it is about writing the initial pipeline.

---

## Issue 1: CTD TSV Files — Header Row Misread as Comment

**Symptom:** `pd.read_csv()` on CTD files with `comment='#'` and `skiprows=29` produced wrong or garbled column names.

**Root Cause:** CTD TSV files prefix their header row itself with `#` (e.g., `#Fields:` on one line, then the actual tab-separated column names on the next line, also `#`-prefixed). Using `comment='#'` caused pandas to skip the header line along with the metadata comments above it, so the next data row was misread as the header.

**Fix:** Read the header line manually (fixed line index), strip the leading `#`, split on tabs to get column names, then read the rest of the file with `skiprows` pointing past the header and pass the extracted names explicitly via `names=`.

```python
with open(path) as f:
    for i, line in enumerate(f):
        if i == 27:
            header = line.strip().lstrip('#').split('\t')
            break

df = pd.read_csv(path, sep='\t', skiprows=28, header=None, names=header)
```

**Lesson:** Don't assume `comment=` and header detection compose the way you'd expect — verify the raw file structure with a plain text read before trusting `read_csv`'s auto-detection.

---

## Issue 2: DrugBank XML Parser Producing Multiple Rows Per Drug

**Symptom:** Parsing 16,581 DrugBank drugs from XML produced 72,838 rows — the same `drugbank_id` appeared multiple times, most rows mostly `NaN` except one row per drug with full data.

**Root Cause:** The initial XML parsing logic appended a new row to the results list on each partial match instead of collecting all child-element data into a single dictionary per `<drug>` element before appending once.

**Fix:** Rewrote the parser to build one complete `dict` per `<drug>` element (looping over all child tags — interactions, targets, external identifiers — before appending), guaranteeing exactly one row per `drugbank_id`. Verified afterward: `16,581 unique drugs, 0 duplicates`.

**Lesson:** When "shape looks approximately right but row count is suspiciously large," check for accidental per-element row generation before assuming the source data itself is dirty.

---

## Issue 3: SIDER Extraction Returning 0 Relationships

**Symptom:** The initial SIDER-to-edge extraction step produced `sider_edges` with 0 rows, despite the raw file having 309,849 rows and drugs being correctly loaded.

**Root Cause:** SIDER's file has two different compound ID columns — a **Flat ID** (structure without stereochemistry) and a **Stereo/drug-specific ID**. The extraction code was reading from the wrong column relative to what had been merged into the master drug list, so no PubChem IDs matched and the join returned nothing.

**Fix:** Explicitly named all 6 SIDER columns based on manual inspection of a raw sample (`Flat_ID`, `Stereo_ID`, `Label_Concept_ID`, `Concept_Type`, `Concept_ID`, `Side_Effect`), filtered to `Concept_Type == 'PT'` (Preferred Terms only, to avoid hierarchy duplication), extracted the numeric PubChem ID with a regex on `Flat_ID` (`^CID1` prefix), and joined against the validated drug ID set.

**Result:** 71,252 side-effect relationships extracted successfully.

**Lesson:** When a join returns 0 rows but both sides "look populated," check the actual overlap of key values directly (`set intersection`) before assuming the join logic itself is broken — often it's a silent type or column mismatch, not a logic error.

---

## Issue 4: Merge Silently Failing Due to Stale Variable Reference

**Symptom:** A drug/PubChem merge step that had worked before (in a teammate's — actually the same author's — earlier version) suddenly produced 0 matches after refactoring.

**Root Cause:** The refactored code referenced a variable name (`drugbank['pubchem_id']`) that no longer existed after a prior cleaning step had renamed that column to `pubchem_id_pc`. Because the merge was wrapped in exploratory notebook cells run out of strict order, the error didn't surface as a `KeyError` — a differently-scoped variable from an earlier cell was picked up instead, producing a silently wrong (empty) result rather than a crash.

**Fix:** Added an explicit diagnostic cell that printed `.shape`, `.columns`, and null counts for both source DataFrames before every merge, to catch column-name drift immediately instead of discovering it downstream.

**Lesson:** In notebooks especially, out-of-order execution can mask bugs that would be immediate `KeyError`s in a linear script. Print shape/columns before every merge as a habit, not just when something looks wrong.

---

## Issue 5: TARGETS Relationships — 711,652 Rows → 456,831 Loaded

**Symptom:** After loading to Neo4j, the `TARGETS` relationship count (456,831) was noticeably lower than the exported CSV row count (711,652 originally, later 803,912 raw before aggregation).

**Investigation:**
1. Confirmed no duplicate `Chemical` or `Gene` nodes existed (`MATCH (c:Chemical) WITH c.pubchem_id_pc as id, COUNT(c) as n WHERE n > 1` → 0 rows)
2. Confirmed the CSV itself, when checked for unique `(pubchem_id_pc, GeneID)` pairs, matched the loaded relationship count exactly

**Root Cause:** Not a bug — expected behavior. CTD's Chemical-Gene interaction file frequently reports multiple interaction records for the same (drug, gene) pair, sourced from different studies (e.g., one paper reporting "increases expression," another reporting a different mechanism for the same pair). The loader used `MERGE` on the relationship pattern `(from)-[r:TARGETS]->(to)`, which collapses all rows for the same pair into a single relationship, with `SET r += $props` applying only the last-processed row's properties — silently losing the other rows' evidence.

**Fix:** Modified the export step to `groupby(['pubchem_id_pc', 'GeneID'])` and aggregate `InteractionActions` and `PubMedIDs` into pipe-delimited list properties *before* export, so no evidence is lost — it's consolidated onto one relationship instead of being overwritten by MERGE.

**Lesson:** A relationship count lower than the source row count isn't automatically a bug — but it always deserves investigation to distinguish "expected deduplication of legitimate duplicate reports" from "silent data loss." Confirming via `set` cardinality (raw rows vs. unique key-pairs) settles it definitively.

---

## Issue 6: ASSOCIATED_WITH Showing 688,125 Relationships Instead of ~34,000 (Major Bug)

**Symptom:** After a full clean reload, `MATCH ()-[:ASSOCIATED_WITH]->() RETURN COUNT(*)` returned 688,125 — roughly 20x the 34,272 rows in the source CSV (`edges_gene_to_disease.csv`).

**Investigation (in order):**
1. Checked for duplicate `(Gene, Disease)` pairs with multiple parallel edges → none found
2. Checked for duplicate `Gene` nodes (same `GeneID` appearing more than once) → none found
3. Checked for duplicate `Disease` nodes (same `umls_cui` appearing more than once) → none found
4. Since neither side of the relationship had duplicate nodes, and no pair had duplicate edges, the only remaining explanation was that relationships with this label existed **between other node label pairs entirely**
5. Ran a label-pair breakdown:
   ```cypher
   MATCH (a)-[r:ASSOCIATED_WITH]->(b)
   RETURN labels(a), labels(b), COUNT(r)
   ```
   This revealed **653,873 relationships were `Chemical → Disease`**, not `Gene → Disease` at all — mixed in alongside the correct 34,252 `Gene → Disease` relationships.

**Root Cause:** In the Chemical-Disease export step, relationship type was assigned via:
```python
lambda x: 'TREATS' if x == 'therapeutic' else ('CAUSES' if x == 'marker/mechanism' else 'ASSOCIATED_WITH')
```
CTD's `DirectEvidence` column is `NaN` for the vast majority of rows (inferred-only associations, not asserted by direct literature evidence). Every one of those ~653,873 rows fell into the `else` branch and was incorrectly typed as `ASSOCIATED_WITH` — a label that, per the ontology, should be reserved exclusively for Gene→Disease genetic associations. The number 653,873 exactly matched `708,020 (total TREATS/CAUSES rows loaded) − (18,953 TREATS + 35,194 CAUSES)`, confirming the mechanism precisely.

**Fix:** Filtered to only rows with real direct evidence *before* assigning `rel_type`, dropping ~2.27M inferred-only rows entirely rather than mislabeling them:
```python
ctd_cd_direct = ctd_cd_clean[ctd_cd_clean['DirectEvidence'].isin(['therapeutic', 'marker/mechanism'])].copy()
ctd_cd_direct['rel_type'] = ctd_cd_direct['DirectEvidence'].apply(
    lambda x: 'TREATS' if x == 'therapeutic' else 'CAUSES'
)
```

**Verification after fix:** Re-ran the label-pair breakdown query — confirmed `ASSOCIATED_WITH` now shows only `Gene → Disease, 34,252`.

**Lesson:** This was the most serious bug in the project and the hardest to find, because every individual signal checked along the way (node counts, duplicate pairs, edge counts matching CSV row counts) came back clean — the bug wasn't in *how much* data loaded, it was in *what label* got applied to otherwise-correct data. The fix only surfaced by cross-referencing the suspicious relationship count against a *different* relationship type's row-count shortfall and noticing the numbers matched exactly, then confirming with a `labels(a), labels(b)` breakdown. **A relationship type appearing in unexpectedly high volume is a stronger signal to check "am I mislabeling something else as this type" than "am I creating true duplicates of this type."**

---

## Issue 7: Duplicate Code Block Silently Recomputing the Same Output File

**Symptom:** Not a data bug, but a maintainability risk — the export cell contained two separate blocks both writing to `edges_gene_to_disease.csv`, one using a proper `groupby().agg()` aggregation and a second (leftover from an earlier draft) using plain `.drop_duplicates()`. The second block executed after the first and silently overwrote it.

**Root Cause:** Iterative notebook development — an earlier, simpler version of the gene-disease export logic was never deleted after being replaced by the aggregated version.

**Impact:** In this case, both versions happened to produce nearly identical row counts (34,269 vs. 34,272), so no incorrect data reached Neo4j. But this was luck, not correctness — a future edit to either block could silently diverge without any error being raised.

**Fix:** Removed the dead block entirely, keeping only the aggregated version as the single source of truth for that file.

**Lesson:** When the same output file is written more than once in a script, only the last write matters — but that's easy to miss on a quick read. Worth a deliberate pass before finalizing any ETL notebook: grep for every `.to_csv(...)` call and confirm each output filename appears exactly once.

---

## Summary: What This Debugging Process Demonstrates

| Skill | Where Demonstrated |
|---|---|
| Reading raw source files before trusting parser defaults | Issue 1 |
| Recognizing "shape looks plausible but is structurally wrong" | Issue 2 |
| Diagnosing silent join failures via key-overlap checks | Issue 3, 4 |
| Distinguishing expected deduplication from real data loss | Issue 5 |
| Root-causing an anomaly through elimination (nodes → edges → labels) | Issue 6 |
| Recognizing when two numbers matching exactly is a clue, not a coincidence | Issue 6 |
| Codebase hygiene — catching dead/duplicate logic before it causes real bugs | Issue 7 |

Every one of these issues was caught **before** the interview demo by treating unexpected numbers as signals worth chasing down rather than results to accept at face value — the same standard applied to a production data pipeline.
