// =============================================================================
// Biomedical Knowledge Graph - Cypher Queries
// =============================================================================
//
// This file contains the 6 core competency questions answered by the KG,
// plus additional example queries for exploration.
//
// Run these in Neo4j Browser (http://localhost:7474)
// =============================================================================

// =============================================================================
// COMPETENCY QUESTIONS (Core Queries)
// =============================================================================

// CQ1: What are the side effects of Drug X?
// ============================================================================
// Query all adverse reactions associated with a specific drug
MATCH (c:Chemical {name: "Aspirin"})-[:HAS_SIDE_EFFECT]->(s:SideEffect)
RETURN s.name as side_effect
ORDER BY side_effect
LIMIT 20;

// Example: Find side effects of multiple drugs
MATCH (c:Chemical)-[:HAS_SIDE_EFFECT]->(s:SideEffect)
WHERE c.name IN ["Aspirin", "Metformin", "Ibuprofen"]
RETURN c.name as drug, s.name as side_effect
ORDER BY drug, side_effect;


// CQ2: What genes does Drug X target?
// ============================================================================
// Query all genes targeted by a specific drug (mechanism of action)
MATCH (c:Chemical {name: "Aspirin"})-[:TARGETS]->(g:Gene)
RETURN g.GeneSymbol as gene_symbol, g.GeneID as gene_id
ORDER BY gene_symbol;

// Example: Find drugs that target the same genes
MATCH (c1:Chemical {name: "Aspirin"})-[:TARGETS]->(g:Gene)<-[:TARGETS]-(c2:Chemical)
WHERE c1 <> c2
RETURN c2.name as similar_drug, g.GeneSymbol as shared_target, g.GeneID
ORDER BY similar_drug
LIMIT 20;


// CQ3: Does Drug X treat Disease Y?
// ============================================================================
// Query therapeutic indications of a drug
MATCH (c:Chemical {name: "Aspirin"})-[:TREATS]->(d:Disease)
RETURN d.umls_cui as disease_id, d.DiseaseName as disease_name
ORDER BY disease_name
LIMIT 20;

// Example: Find all drugs that treat a specific disease
MATCH (c:Chemical)-[:TREATS]->(d:Disease)
WHERE d.umls_cui = "C0020538"  // Replace with specific disease CUI
RETURN c.name as drug, c.pubchem_id_pc as pubchem_id
ORDER BY drug
LIMIT 50;


// CQ4: What genes are associated with Disease X?
// ============================================================================
// Query genetic basis of a disease
MATCH (g:Gene)-[:ASSOCIATED_WITH]->(d:Disease)
WHERE d.umls_cui = "C0006826"  // Replace with specific disease CUI
RETURN g.GeneSymbol as gene, g.GeneID as gene_id
ORDER BY gene
LIMIT 50;

// Example: Find genes most associated with multiple diseases
MATCH (g:Gene)-[:ASSOCIATED_WITH]->(d:Disease)
RETURN g.GeneSymbol, COUNT(d) as num_diseases
ORDER BY num_diseases DESC
LIMIT 20;


// CQ5: What drugs have similar targets?
// ============================================================================
// Find drugs with overlapping mechanisms of action
MATCH (c1:Chemical {name: "Aspirin"})-[:TARGETS]->(g:Gene)<-[:TARGETS]-(c2:Chemical)
WHERE c1 <> c2
RETURN c2.name as drug, COUNT(g) as shared_targets, 
       COLLECT(g.GeneSymbol) as shared_genes
ORDER BY shared_targets DESC
LIMIT 20;

// Example: Find drugs similar to Aspirin (broader search)
MATCH (c1:Chemical {name: "Aspirin"})-[:TARGETS]->(g:Gene)<-[:TARGETS]-(c2:Chemical)
WHERE c1 <> c2
WITH c2, COUNT(g) as shared_targets
WHERE shared_targets > 2
RETURN c2.name, shared_targets
ORDER BY shared_targets DESC;


// CQ6: Does Drug X both treat AND cause Disease Y?
// ============================================================================
// Identify paradoxical drug-disease relationships (therapeutic vs harmful)
MATCH (c:Chemical)-[:TREATS]->(d:Disease),
      (c)-[:CAUSES]->(d)
RETURN c.name as drug, d.umls_cui as disease_id
LIMIT 30;

// Example: Detailed view with mechanisms
MATCH (c:Chemical)-[:TREATS]->(d:Disease),
      (c)-[:CAUSES]->(d),
      (c)-[:TARGETS]->(g:Gene)-[:ASSOCIATED_WITH]->(d)
RETURN c.name as drug, d.DiseaseName as disease, 
       COLLECT(DISTINCT g.GeneSymbol) as mechanism_genes
LIMIT 20;


// =============================================================================
// ADVANCED QUERIES & EXPLORATION
// =============================================================================

// Find multi-hop pathways: Drug -> Gene -> Disease
// ============================================================================
// "What genes link Drug X to its therapeutic indication?"
MATCH (c:Chemical {name: "Metformin"})-[:TARGETS]->(g:Gene)-[:ASSOCIATED_WITH]->(d:Disease)
WHERE c.indication CONTAINS d.DiseaseName OR TRUE  // Skip indication check for now
RETURN g.GeneSymbol as gene, d.DiseaseName as disease
LIMIT 20;


// Drug-Disease pathway analysis (deeper mechanism)
// ============================================================================
// "Through which genes does Aspirin affect Pain?"
MATCH p = (c:Chemical {name: "Aspirin"})-[:TARGETS]->(g:Gene)-[:ASSOCIATED_WITH]->(d:Disease)
WHERE d.umls_cui = "C0030193"  // Pain
RETURN g.GeneSymbol as gene, nodes(p) as pathway;


// Find off-target effects (side effect genes)
// ============================================================================
// "Which genes might explain the side effects of Drug X?"
MATCH (c:Chemical {name: "Metformin"})-[:TARGETS]->(g:Gene)
WITH c, g
MATCH (g)-[:ASSOCIATED_WITH]->(d:Disease)
WHERE NOT EXISTS {
    MATCH (c)-[:TREATS]->(d)
}
RETURN c.name as drug, g.GeneSymbol as off_target_gene, 
       d.DiseaseName as potential_side_effect_disease
LIMIT 20;


// Drug-drug interaction via shared pathways
// ============================================================================
// "What are potential drug-drug interactions based on shared targets?"
MATCH (d1:Chemical {name: "Aspirin"})-[:TARGETS]->(g:Gene)<-[:TARGETS]-(d2:Chemical)
WHERE d1 <> d2
WITH d1, d2, COUNT(g) as shared_targets
WHERE shared_targets > 1
RETURN d1.name, d2.name, shared_targets, 
       "Possible interaction risk" as interaction_type
ORDER BY shared_targets DESC
LIMIT 20;


// Network analysis: Hub genes (most targeted)
// ============================================================================
// "Which genes are targeted by the most drugs?"
MATCH (c:Chemical)-[:TARGETS]->(g:Gene)
RETURN g.GeneSymbol, COUNT(c) as num_drugs
ORDER BY num_drugs DESC
LIMIT 20;


// Network analysis: Hub diseases (most associated genes)
// ============================================================================
// "Which diseases have the most genetic associations?"
MATCH (g:Gene)-[:ASSOCIATED_WITH]->(d:Disease)
RETURN d.umls_cui, COUNT(g) as num_genes
ORDER BY num_genes DESC
LIMIT 20;


// Polypharmacology: Drugs with many targets
// ============================================================================
// "Which drugs target the most genes?"
MATCH (c:Chemical)-[:TARGETS]->(g:Gene)
RETURN c.name, COUNT(g) as num_targets, c.pubchem_id_pc
ORDER BY num_targets DESC
LIMIT 20;


// Disease-disease similarity via genes
// ============================================================================
// "Which diseases share genetic associations?"
MATCH (d1:Disease)-[:ASSOCIATED_WITH]-(g:Gene)-[:ASSOCIATED_WITH]-(d2:Disease)
WHERE d1.umls_cui < d2.umls_cui  // Avoid duplicates
RETURN d1.umls_cui as disease1, d2.umls_cui as disease2, 
       COUNT(g) as shared_genes
ORDER BY shared_genes DESC
LIMIT 20;


// Side effect clustering by gene
// ============================================================================
// "Which genes explain the most side effects?"
MATCH (c:Chemical)-[:TARGETS]->(g:Gene)
WITH c, g
MATCH (c)-[:HAS_SIDE_EFFECT]->(s:SideEffect)
RETURN g.GeneSymbol, COUNT(DISTINCT c) as drugs, COUNT(DISTINCT s) as side_effects
ORDER BY side_effects DESC
LIMIT 20;


// Drug repurposing candidates
// ============================================================================
// "What genes cause Disease X that might be targetable by approved drugs?"
MATCH (g:Gene)-[:ASSOCIATED_WITH]->(d:Disease {umls_cui: "C0006826"})
MATCH (c:Chemical)-[:TREATS]->(other_disease:Disease)
WHERE NOT EXISTS {
    MATCH (c)-[:TREATS]->(d)
}
WITH g, d, c, COUNT(DISTINCT c) as num_repurpose_candidates
WHERE (c)-[:TARGETS]->(g)
RETURN g.GeneSymbol as gene_target, d.umls_cui as target_disease, 
       COUNT(DISTINCT c) as candidate_drugs
ORDER BY candidate_drugs DESC
LIMIT 20;


// Adverse event signal detection
// ============================================================================
// "Which drugs cause side effects through off-target binding?"
MATCH (c:Chemical)-[:TARGETS]->(g:Gene),
      (c)-[:HAS_SIDE_EFFECT]->(s:SideEffect),
      (g)-[:ASSOCIATED_WITH]->(d:Disease)
RETURN c.name as drug, g.GeneSymbol as off_target_gene, 
       s.name as side_effect, d.umls_cui as genetic_link
LIMIT 30;


// =============================================================================
// UTILITY QUERIES
// =============================================================================

// Count total nodes and relationships
// ============================================================================
MATCH (n) RETURN labels(n)[0] as node_type, COUNT(*) as count
UNION ALL
MATCH ()-[r]->() RETURN type(r) as relationship_type, COUNT(*) as count
ORDER BY count DESC;


// Explore a specific drug in detail
// ============================================================================
MATCH (c:Chemical {name: "Aspirin"})
OPTIONAL MATCH (c)-[:TARGETS]->(g:Gene)
OPTIONAL MATCH (c)-[:TREATS]->(d:Disease)
OPTIONAL MATCH (c)-[:CAUSES]->(d2:Disease)
OPTIONAL MATCH (c)-[:HAS_SIDE_EFFECT]->(s:SideEffect)
RETURN {
    drug: c.name,
    pubchem_id: c.pubchem_id_pc,
    drugbank_id: c.drugbank_id,
    num_targets: COUNT(DISTINCT g),
    num_treats: COUNT(DISTINCT d),
    num_causes: COUNT(DISTINCT d2),
    num_side_effects: COUNT(DISTINCT s)
};


// Find drugs by partial name
// ============================================================================
MATCH (c:Chemical)
WHERE c.name CONTAINS "Ibuprofen"
RETURN c.name, c.pubchem_id_pc, c.drugbank_id
LIMIT 10;


// Export relationship data for visualization
// ============================================================================
MATCH (c:Chemical)-[:TARGETS]->(g:Gene)
RETURN c.name as source, g.GeneSymbol as target, "TARGETS" as relationship
LIMIT 1000;
