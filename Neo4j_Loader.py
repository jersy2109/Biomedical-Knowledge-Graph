#!/usr/bin/env python3
"""
Neo4j Knowledge Graph Loader

Loads the 6 CSV files from Neo4j_Imports/ into a Neo4j database.

Usage:
    python Neo4j_Loader.py --uri bolt://localhost:7687 --user neo4j --password password

Requirements:
    pip install neo4j pandas tqdm
"""

import argparse
import pandas as pd
from pathlib import Path
from neo4j import GraphDatabase
from tqdm import tqdm
import time

class Neo4jLoader:
    def __init__(self, uri, user, password):
        """Initialize Neo4j connection"""
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.uri = uri
        print(f"✓ Connected to Neo4j at {uri}")
    
    def close(self):
        """Close connection"""
        self.driver.close()
        print("✓ Connection closed")
    
    def load_nodes(self, csv_file, label, id_col, name_col=None):
        print(f"\nLoading {label} nodes...")
        df = pd.read_csv(csv_file)

        with self.driver.session() as session:
            for idx, row in tqdm(df.iterrows(), total=len(df), desc=label):
                properties = {}
                for col in df.columns:
                    val = row[col]
                    if pd.notna(val):
                        try:
                            if '.' in str(val):
                                properties[col] = float(val)
                            else:
                                properties[col] = int(val)
                        except (ValueError, TypeError):
                            properties[col] = str(val)

                id_val = properties.pop(id_col, None)
                query = f"""
                MERGE (n:{label} {{{id_col}: $id_val}})
                SET n += $props
                """
                session.run(query, id_val=id_val, props=properties)

        print(f"✓ Loaded {len(df)} {label} nodes")
    
    def create_indexes(self):
        print("\nCreating indexes...")
        with self.driver.session() as session:
            legacy_indexes = [
                ("Chemical", "pubchem_id_pc"),
                ("Gene", "GeneID"),
                ("Disease", "umls_cui"),
                ("SideEffect", "name"),
            ]
            existing = session.run("""
                SHOW INDEXES YIELD name, labelsOrTypes, properties, type, owningConstraint
                WHERE type <> 'LOOKUP' AND owningConstraint IS NULL
                RETURN name, labelsOrTypes, properties
            """).data()
            for idx in existing:
                label = idx['labelsOrTypes'][0] if idx['labelsOrTypes'] else None
                prop = idx['properties'][0] if idx['properties'] else None
                if (label, prop) in legacy_indexes:
                    session.run(f"DROP INDEX {idx['name']}")

            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (c:Chemical) REQUIRE c.pubchem_id_pc IS UNIQUE")
            session.run("CREATE INDEX IF NOT EXISTS FOR (c:Chemical) ON (c.drugbank_id)")
            session.run("CREATE INDEX IF NOT EXISTS FOR (c:Chemical) ON (c.name)")

            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (g:Gene) REQUIRE g.GeneID IS UNIQUE")
            session.run("CREATE INDEX IF NOT EXISTS FOR (g:Gene) ON (g.GeneSymbol)")

            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (d:Disease) REQUIRE d.umls_cui IS UNIQUE")

            session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (s:SideEffect) REQUIRE s.name IS UNIQUE")

        print("✓ Constraints and indexes created")
        
    def load_relationships(self, csv_file, rel_type, from_label, from_key,
                        to_label, to_key, from_id_col, to_id_col,
                        prop_cols=None, list_prop_cols=None, rel_type_col=None):
        """
        rel_type_col: if set, use this CSV column's value as the relationship type
                    instead of the fixed rel_type argument (e.g. TREATS vs CAUSES)
        list_prop_cols: columns that should be split on '|' into Neo4j arrays
        """
        print(f"\nLoading {rel_type} relationships...")
        df = pd.read_csv(csv_file)
        df = df.dropna(subset=[from_id_col, to_id_col])
        prop_cols = prop_cols or []
        list_prop_cols = list_prop_cols or []

        with self.driver.session() as session:
            for idx, row in tqdm(df.iterrows(), total=len(df), desc=rel_type):
                from_val = row[from_id_col]
                to_val = row[to_id_col]
                try:
                    from_val = int(from_val)
                except (ValueError, TypeError):
                    from_val = str(from_val)
                try:
                    to_val = int(to_val)
                except (ValueError, TypeError):
                    to_val = str(to_val)

                props = {}
                for c in prop_cols:
                    if pd.notna(row[c]):
                        if c in list_prop_cols:
                            props[c] = str(row[c]).split('|')
                        else:
                            props[c] = row[c]

                this_type = row[rel_type_col] if rel_type_col else rel_type

                query = f"""
                MATCH (from:{from_label} {{{from_key}: $from_val}})
                MATCH (to:{to_label} {{{to_key}: $to_val}})
                MERGE (from)-[r:{this_type}]->(to)
                SET r += $props
                """
                try:
                    session.run(query, from_val=from_val, to_val=to_val, props=props)
                except Exception:
                    pass

        print(f"✓ Loaded {len(df)} {rel_type} relationships")
    
    def run_verification_query(self):
        """Run a simple query to verify data loaded correctly"""
        print("\nVerifying data load...")
        with self.driver.session() as session:
            # Count nodes
            chemicals = session.run("MATCH (c:Chemical) RETURN COUNT(*) as count").single()['count']
            genes = session.run("MATCH (g:Gene) RETURN COUNT(*) as count").single()['count']
            
            # Count relationships
            targets = session.run("MATCH ()-[:TARGETS]->() RETURN COUNT(*) as count").single()['count']
            
            print(f"  Chemicals: {chemicals:,}")
            print(f"  Genes: {genes:,}")
            print(f"  TARGETS relationships: {targets:,}")
            
            if chemicals > 0 and genes > 0:
                print("✓ Data loaded successfully!")
                return True
            else:
                print("✗ Data load verification failed")
                return False

def main():
    parser = argparse.ArgumentParser(description='Load Knowledge Graph to Neo4j')
    parser.add_argument('--uri', default='bolt://localhost:7687', help='Neo4j connection URI')
    parser.add_argument('--user', default='neo4j', help='Neo4j username')
    parser.add_argument('--password', default='password', help='Neo4j password')
    parser.add_argument('--import-dir', default='Neo4j_Imports', help='Directory with CSV files')
    
    args = parser.parse_args()
    
    # Verify import directory exists
    import_path = Path(args.import_dir)
    if not import_path.exists():
        print(f"✗ Import directory not found: {args.import_dir}")
        return
    
    # Initialize loader
    loader = Neo4jLoader(args.uri, args.user, args.password)
    
    try:
        # Create indexes first
        loader.create_indexes()
        
        # Load nodes
        # Chemical Nodes
        loader.load_nodes(
            import_path / 'master_chemicals.csv',
            'Chemical',
            'pubchem_id_pc',
            'name'
        )

        # Gene Nodes
        loader.load_nodes(
            import_path / 'master_genes.csv',
            'Gene',
            'GeneID',
            'GeneSymbol'
        )

        # Disease Nodes
        loader.load_nodes(
            import_path / 'master_diseases.csv',
            'Disease',
            'umls_cui',
            'DiseaseName'
        )

        # Side Effect Nodes
        loader.load_nodes(
            import_path / 'master_sideeffects.csv',
            'SideEffect',
            'name'
        )
                
        # Load relationships
        # TARGETS relationship
        loader.load_relationships(
            import_path / 'edges_chemical_to_gene.csv',
            'TARGETS',
            'Chemical', 'pubchem_id_pc',
            'Gene', 'GeneID',
            'pubchem_id_pc', 'GeneID',
            prop_cols=['InteractionActions', 'PubMedIDs'],
            list_prop_cols=['InteractionActions', 'PubMedIDs']
        )
        # TREATS relationship
        loader.load_relationships(
            import_path / 'edges_chemical_to_disease_ctd.csv',
            'TREATS',  # fallback default, overridden per-row below
            'Chemical', 'pubchem_id_pc',
            'Disease', 'umls_cui',
            'pubchem_id_pc', 'umls_cui',
            prop_cols=['DiseaseName', 'DiseaseID', 'DirectEvidence'],
            rel_type_col='rel_type'
        )

        # HAS_SIDE_EFFECT relationship
        loader.load_relationships(
            import_path / 'edges_chemical_to_side_effect_sider.csv',
            'HAS_SIDE_EFFECT',
            'Chemical', 'pubchem_id_pc',
            'SideEffect', 'name',
            'pubchem_id_pc', 'side_effect_name'
        )

        # ASSOCIATED_WITH relationship
        loader.load_relationships(
            import_path / 'edges_gene_to_disease.csv',
            'ASSOCIATED_WITH',
            'Gene', 'GeneID',
            'Disease', 'umls_cui',
            'GeneID', 'umls_cui',
            prop_cols=['DirectEvidence', 'DiseaseName', 'DiseaseID'],
            list_prop_cols=['DirectEvidence']
        )
        
        # Verify
        loader.run_verification_query()
        
        print("\n✓✓✓ NEO4J LOAD COMPLETE ✓✓✓")
        
    finally:
        loader.close()

if __name__ == '__main__':
    main()
