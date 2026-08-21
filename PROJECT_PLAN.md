# Biomedical Knowledge Graph + LLM Integration - Project Plan

**Project Duration:** 10-14 days (MVP)  
**Target:** AstraZeneca interview preparation  
**Status:** Planning → Execution → Refinement

---

## **Project Overview**

Build an end-to-end knowledge graph system integrating biomedical data (drugs, diseases, genes, side effects) with an LLM-powered chatbot interface. The project demonstrates ontology design, data engineering, KG querying, and modern AI integration.

### **Phases**

- **Phase 1 (MVP, 2 weeks):** Core KG + LLM chatbot
- **Phase 2 (Optional, +3-4 days):** Vector DB + ML models
- **Phase 3 (Future, +2-3 days):** Advanced ML features
- **Phase 4 (Advanced, +2-3 days):** Deep learning models

---

## **PHASE 1: MVP (Knowledge Graph + LLM) - 10-14 Days**

### **Week 1: Foundation & Planning**

#### **Day 1-2: Step 1 - Business Understanding & Competency Questions**

**Objective:** Define business problems the KG must solve

**Tasks:**
- [ ] Read biomedical background materials (genetics, drug interactions, diseases)
  - [ ] "Introduction to Genetics for Beginners" (20 min)
  - [ ] "Pathological Genetics" intro (30 min)
  - [ ] "Gene-Associated Disease Discovery" (20 min)
  - [ ] Browse PubChem, DisGeNET, DrugBank, SIDER websites (1 hour)
- [ ] Choose domain focus: Drug Safety & Interactions
- [ ] Write 8-10 Competency Questions (CQs) specific to drug safety
  - [ ] Include simple queries (1-2 hops)
  - [ ] Include complex queries (3+ hops)
  - [ ] Make them realistic for pharmaceutical decision-making
- [ ] For each CQ, identify:
  - [ ] What entities are needed? (Drug, Gene, Disease, SideEffect, etc.)
  - [ ] What relationships are needed? (INTERACTS_WITH, HAS_SIDE_EFFECT, TREATS, etc.)
- [ ] Document CQs in markdown format with entity/relationship requirements

**Deliverable:** `COMPETENCY_QUESTIONS.md` with 8-10 well-defined CQs

**Time:** 5-6 hours

---

#### **Day 2-3: Step 2 - Ontology Design**

**Objective:** Design the data model (entities, relationships, properties)

**Phase 2a: Core Ontology Sketch**
- [ ] Define node types (entities) based on your CQs
  - [ ] Drug (with properties: name, aliases, description, mechanism_of_action, indication, embedding)
  - [ ] Disease (with properties: name, aliases, description, icd10_code, embedding)
  - [ ] Gene (with properties: name, aliases, description, function, embedding)
  - [ ] SideEffect (with properties: name, severity)
  - [ ] Others as needed (Protein, ClinicalTrial, Patient, etc.)
- [ ] Define relationship types based on your CQs
  - [ ] Drug -[:TREATS]-> Disease
  - [ ] Drug -[:TARGETS]-> Gene
  - [ ] Disease -[:CAUSED_BY]-> Gene
  - [ ] Drug -[:HAS_SIDE_EFFECT]-> SideEffect
  - [ ] Drug -[:INTERACTS_WITH]-> Drug (bidirectional)
  - [ ] Others as needed
- [ ] Define constraints/rules
  - [ ] A Drug cannot directly CAUSE a Disease
  - [ ] Drug-Drug interactions must be bidirectional
  - [ ] Every Disease must have at least one genetic cause
  - [ ] Others relevant to your domain
- [ ] Create ontology diagram (ASCII art or draw.io)

**Phase 2b: Validate Against CQs**
- [ ] For each CQ, verify your ontology can answer it
  - [ ] Can you write a query pattern that answers this CQ?
  - [ ] If no, add missing entities/relationships
  - [ ] If yes, note which entities/relationships are used
- [ ] Create validation table: CQ → Entities Used → Relationships Used → Answerable?

**Phase 2c: Iterate & Refine**
- [ ] Review ontology for redundancies
- [ ] Check for missing entities (based on data sources)
- [ ] Verify relationship directions (one-way vs bidirectional)
- [ ] Test one sample query per relationship type
- [ ] Finalize design (don't over-engineer)

**Deliverable:** `ONTOLOGY.md` with:
- Entity definitions (node types + properties)
- Relationship definitions (edge types + constraints)
- Validation table (CQ vs ontology coverage)
- Diagram or ASCII representation

**Time:** 5-6 hours

---

#### **Day 3-4: Step 3 - Data Source Evaluation & Environment Setup**

**Objective:** Understand data sources and set up development environment

**Phase 3a: Data Source Mapping**
- [ ] For each data source (PubChem, DisGeNET, DrugBank, SIDER, CTD), document:
  - [ ] What entities does it provide?
  - [ ] What format (JSON, CSV, TSV, XML)?
  - [ ] How many records (~size)?
  - [ ] Which properties are available?
  - [ ] What cleaning/normalization is needed?
  - [ ] Download URL and size
- [ ] Create data source mapping table:
  - [ ] Ontology Entity ↔ Source Database
  - [ ] Properties available in source
  - [ ] Quality issues (duplicates, missing data, inconsistencies)
- [ ] Decide which sources to use for MVP
  - [ ] Recommendation: PubChem + DisGeNET + DrugBank + SIDER + CTD
  - [ ] Start with smaller subset if constrained by time

**Phase 3b: Set Up Development Environment**
- [ ] Create project directory structure
  - [ ] `data/raw/` (for downloaded files)
  - [ ] `data/processed/` (for cleaned data)
  - [ ] `src/extract/` (extraction scripts)
  - [ ] `src/clean/` (cleaning scripts)
  - [ ] `src/load/` (Neo4j loading scripts)
  - [ ] `src/kg/` (KG operations)
  - [ ] `src/llm/` (LLM integration)
  - [ ] `notebooks/` (Jupyter notebooks)
  - [ ] `tests/` (unit tests)
- [ ] Create Python virtual environment
- [ ] Create `requirements.txt` with dependencies
- [ ] Start Neo4j Docker container locally
  - [ ] Run: `docker run -d -p 7687:7687 -p 7474:7474 neo4j:latest`
  - [ ] Verify connection: Access http://localhost:7474
  - [ ] Test connection with Python driver
- [ ] Create `.env` file for configuration (API keys, passwords)
- [ ] Initialize Git repository (if not already)

**Deliverable:**
- [ ] `DATA_SOURCES.md` with mapping table and download links
- [ ] Project directory structure set up
- [ ] `requirements.txt` created and dependencies installed
- [ ] Neo4j running and confirmed accessible
- [ ] Connection test script working
- [ ] `.env` file configured
- [ ] Git initialized

**Time:** 3-4 hours

---

### **Week 2: Data Pipeline & KG Build**

#### **Day 4-6: Step 4 - Data Extraction & Loading**

**Objective:** Extract data from sources, clean it, and load into Neo4j

**Phase 4a: Data Extraction**
- [ ] For PubChem:
  - [ ] Download or API call drug data (~500-1000 compounds)
  - [ ] Extract: name, aliases, description, mechanism_of_action, indication, cas_number, SMILES
  - [ ] Save to `data/raw/pubchem_drugs.csv`
  - [ ] Count: X drugs extracted
- [ ] For DisGeNET:
  - [ ] Download gene-disease associations
  - [ ] Extract: gene_name, disease_name, icd10_code, evidence_score
  - [ ] Save to `data/raw/disgenet_associations.csv`
  - [ ] Count: X gene-disease pairs extracted
- [ ] For DrugBank:
  - [ ] Download drug interactions + targets
  - [ ] Extract: drug_name, target_gene, interaction_partner, interaction_type, severity
  - [ ] Save to `data/raw/drugbank_interactions.csv` and `data/raw/drugbank_targets.csv`
  - [ ] Count: X interactions, Y targets extracted
- [ ] For SIDER:
  - [ ] Download drug-side effect associations
  - [ ] Extract: drug_name, side_effect_name, frequency
  - [ ] Save to `data/raw/sider_side_effects.csv`
  - [ ] Count: X side effect pairs extracted
- [ ] For CTD (optional):
  - [ ] Download chemical-gene, chemical-disease associations
  - [ ] Extract relevant data
  - [ ] Save to `data/raw/ctd_*.csv`

**Deliverable:**
- [ ] Raw CSV files in `data/raw/`
- [ ] Extraction scripts in `src/extract/`
- [ ] Count report showing records extracted per source

**Phase 4b: Data Cleaning & Normalization**
- [ ] For each data source, create cleaning script that:
  - [ ] Removes duplicates
  - [ ] Handles missing values (decide: drop, fill, or flag)
  - [ ] Normalizes names (lowercase, trim whitespace, etc.)
  - [ ] Validates data types and formats
  - [ ] Removes outliers or invalid records
  - [ ] Creates unified property names
- [ ] Drug data cleaning:
  - [ ] Remove duplicate drugs (keep highest quality version)
  - [ ] Normalize drug names (e.g., "aspirin" vs "Aspirin")
  - [ ] Validate SMILES format
  - [ ] Store aliases in array format
  - [ ] Save to `data/processed/drugs_clean.csv`
- [ ] Disease data cleaning:
  - [ ] Remove duplicate diseases
  - [ ] Validate ICD-10 codes
  - [ ] Normalize disease names
  - [ ] Save to `data/processed/diseases_clean.csv`
- [ ] Gene data cleaning:
  - [ ] Remove duplicate genes
  - [ ] Handle gene aliases
  - [ ] Validate gene names
  - [ ] Save to `data/processed/genes_clean.csv`
- [ ] Relationships cleaning:
  - [ ] Remove duplicate relationships
  - [ ] Validate relationship types match ontology
  - [ ] Ensure bidirectional relationships are symmetric
  - [ ] Save to `data/processed/relationships_clean.csv`
- [ ] Create data quality report:
  - [ ] Records before/after cleaning
  - [ ] % duplicates removed
  - [ ] % missing data handled
  - [ ] Any data quality issues flagged

**Deliverable:**
- [ ] Cleaned CSV files in `data/processed/`
- [ ] Cleaning scripts in `src/clean/`
- [ ] Data quality report

**Phase 4c: Load into Neo4j**
- [ ] Create Neo4j indexes:
  - [ ] Index on Drug.name
  - [ ] Index on Disease.name
  - [ ] Index on Gene.name
  - [ ] Prepare for vector indexes (Field exists but not indexed yet)
- [ ] Create Cypher loading scripts:
  - [ ] Load Drug nodes (with all properties including aliases, description, embedding field)
  - [ ] Load Disease nodes (with all properties including embedding field)
  - [ ] Load Gene nodes (with all properties including embedding field)
  - [ ] Load SideEffect nodes
  - [ ] Load all relationships (TREATS, TARGETS, CAUSED_BY, HAS_SIDE_EFFECT, INTERACTS_WITH)
- [ ] Execute loading:
  - [ ] Load entities in order (avoid foreign key issues)
  - [ ] Validate load success (count nodes, count relationships)
  - [ ] Check for errors or missing data
  - [ ] Verify indexing is working
- [ ] Data validation:
  - [ ] Query: Count all nodes by type (Drug, Disease, Gene, SideEffect)
  - [ ] Query: Count all relationships by type
  - [ ] Check for orphaned nodes (entities with no relationships)
  - [ ] Check for bidirectional relationships (INTERACTS_WITH)
  - [ ] Sample queries to verify data integrity

**Deliverable:**
- [ ] Loading scripts in `src/load/`
- [ ] Neo4j database populated
- [ ] Summary report: "Loaded 1,000 drugs, 40,000 diseases, 29,000 genes, 5,000 side effects, 2M relationships"
- [ ] Data validation checks passed

**Time:** 6-8 hours

---

#### **Day 6-7: Step 5 - KG Querying & Validation**

**Objective:** Verify KG is correct by answering all competency questions

**Phase 5a: Write Cypher Queries**
- [ ] For each of your 8-10 competency questions, write a Cypher query
- [ ] For each query:
  - [ ] Test it against Neo4j
  - [ ] Verify it returns results
  - [ ] Verify results make sense (spot-check)
  - [ ] Note query execution time
  - [ ] Document the query and what it answers
- [ ] Example queries to include:
  - [ ] Simple: "What diseases does Drug X treat?"
  - [ ] Simple: "What side effects does Drug Y have?"
  - [ ] Medium: "Which drugs interact with Drug Z?"
  - [ ] Complex: "For a patient with gene mutation M, which drugs target it?"
  - [ ] Complex: "Which drugs have dangerous interactions?"
  - [ ] Complex: Multi-hop traversals (3+ hops)
- [ ] Create query documentation (in comments or separate file)

**Phase 5b: Data Quality Checks**
- [ ] Run validation queries:
  - [ ] Find nodes with no relationships (isolated entities)
  - [ ] Find one-way relationships that should be bidirectional (INTERACTS_WITH)
  - [ ] Find potential duplicate entities (same name, different IDs)
  - [ ] Find missing required properties
  - [ ] Check relationship validity (no Drug -[:CAUSES]-> Disease, for example)
- [ ] For each issue found:
  - [ ] Document the problem
  - [ ] Decide: fix in data, accept as limitation, or ignore
  - [ ] If fixing, update cleaning scripts and reload data

**Phase 5c: Query Performance**
- [ ] For each complex query:
  - [ ] Run it and note execution time
  - [ ] If slow (>1 second), consider adding indexes
  - [ ] Document performance observations
- [ ] Optional optimization:
  - [ ] Add indexes if queries are slow
  - [ ] Test query performance after indexes

**Deliverable:**
- [ ] `QUERIES.md` with all CQ queries and results
- [ ] Data quality report (issues found and resolved)
- [ ] Performance notes

**Time:** 4-5 hours

---

#### **Day 7-8: Step 6 - LLM Integration (GraphRAG)**

**Objective:** Connect LLM to KG so it can query intelligently

**Phase 6a: Setup LLM Framework**
- [ ] Install LangChain and OpenAI libraries
- [ ] Create OpenAI API key (or use existing)
- [ ] Add API key to `.env` file
- [ ] Create basic LangChain agent structure:
  - [ ] Initialize OpenAI LLM connection
  - [ ] Create Neo4j connection tool
  - [ ] Create memory/conversation history
  - [ ] Initialize agent

**Phase 6b: Build Query Generation Layer**
- [ ] Create module: `src/llm/query_generator.py`
- [ ] Implement: Natural Language → Cypher Translation
  - [ ] Given user question: "Which drugs interact with aspirin?"
  - [ ] LLM generates: Cypher query that answers it
  - [ ] Key: LLM must understand your ontology (what entities/relationships exist)
- [ ] Create prompt template that:
  - [ ] Describes your ontology (entity types, relationship types)
  - [ ] Shows 3-5 example CQs with their Cypher queries
  - [ ] Instructs LLM to generate only valid Cypher
  - [ ] Includes safety instructions (don't modify data, only read)
- [ ] Test query generator:
  - [ ] Input: 5 test questions
  - [ ] Output: Cypher queries that can run against Neo4j
  - [ ] Verify queries execute and return results

**Phase 6c: Build Response Generation Layer**
- [ ] Create module: `src/llm/response_generator.py`
- [ ] Implement: Neo4j Results → Natural Language Response
  - [ ] Given: Raw Cypher query results (lists, tables)
  - [ ] Task: LLM converts to human-friendly explanation
  - [ ] Example: Query returns [Warfarin, Ibuprofen, Acetaminophen]
  - [ ] LLM responds: "Aspirin interacts dangerously with Warfarin and Ibuprofen..."
- [ ] Create prompt template that:
  - [ ] Instructs LLM to be helpful and clear
  - [ ] Tells LLM to only use provided facts (no hallucination)
  - [ ] Instructs LLM to explain the "why" (mechanism, evidence)
  - [ ] Includes safety guardrails (medical disclaimer if needed)
- [ ] Test response generator:
  - [ ] Input: 5 Neo4j query results
  - [ ] Output: Natural language explanations
  - [ ] Verify accuracy and clarity

**Phase 6d: End-to-End Integration**
- [ ] Create module: `src/llm/llm_agent.py`
- [ ] Implement: Full pipeline
  - [ ] User input (natural language question)
  - [ ] → Query generation (NL → Cypher)
  - [ ] → Neo4j execution (run Cypher, get results)
  - [ ] → Response generation (results → natural language)
  - [ ] → Output (human-friendly answer)
- [ ] Add safety features:
  - [ ] Validate Cypher before execution (no harmful queries)
  - [ ] Timeout on long-running queries
  - [ ] Error handling (LLM failures, Neo4j failures)
  - [ ] Confidence scoring (does LLM think it has good answer?)
- [ ] Test end-to-end:
  - [ ] Input: 10 real user questions
  - [ ] Verify: Complete pipeline works
  - [ ] Check: Quality of responses
  - [ ] Note: Any failures or edge cases

**Deliverable:**
- [ ] LLM integration modules (`llm_agent.py`, `query_generator.py`, `response_generator.py`)
- [ ] Working LLM + Neo4j pipeline
- [ ] Test results with 10 questions
- [ ] Known limitations/edge cases documented

**Time:** 6-8 hours

---

#### **Day 8-9: Step 7 - Testing & Safety Validation**

**Objective:** Ensure system works reliably and safely

**Phase 7a: Functional Testing**
- [ ] Test different question types:
  - [ ] Simple queries (1-2 hops): 5 tests
  - [ ] Complex queries (3+ hops): 5 tests
  - [ ] Aggregation queries (count, group): 3 tests
  - [ ] Edge cases (no results, ambiguous): 3 tests
- [ ] For each test:
  - [ ] Document question
  - [ ] Document expected answer
  - [ ] Run test
  - [ ] Record actual answer
  - [ ] Pass/Fail
- [ ] Target: 90%+ tests passing

**Phase 7b: LLM Safety Validation**
- [ ] Test hallucination prevention:
  - [ ] Ask LLM about fake drugs/diseases not in KG
  - [ ] Verify LLM says "not found" rather than making up info
  - [ ] Ask about relationships that don't exist
  - [ ] Verify LLM doesn't invent them
- [ ] Test query validation:
  - [ ] Verify malformed Cypher is rejected
  - [ ] Verify queries that modify data are blocked
  - [ ] Verify timeouts work on long queries
- [ ] Test error handling:
  - [ ] Simulate Neo4j connection failure
  - [ ] Simulate LLM API failure
  - [ ] Verify graceful degradation

**Phase 7c: Data Accuracy Spot-Checks**
- [ ] Manually verify 20-30 facts in KG:
  - [ ] Sample drugs and check their properties are correct
  - [ ] Sample diseases and check their ICD codes
  - [ ] Sample relationships and verify they make sense
  - [ ] Check for suspicious data (extreme values, typos)
- [ ] Document any issues found
- [ ] Decide: Fix or accept as limitation

**Deliverable:**
- [ ] Test results file with pass/fail for 20+ test cases
- [ ] Safety validation report
- [ ] Known limitations documented

**Time:** 3-4 hours

---

#### **Day 9-10: Step 8 - Streamlit UI & Deployment**

**Objective:** Build user interface and containerize for deployment

**Phase 8a: Streamlit Application**
- [ ] Create `src/streamlit_app.py`
- [ ] Implement UI features:
  - [ ] Title and description
  - [ ] Chat message interface (input box, chat history)
  - [ ] Display user messages in chat format
  - [ ] Display bot responses in chat format
  - [ ] Show "thinking..." while processing
  - [ ] Display Neo4j facts used (expandable section)
  - [ ] Optional: Display query confidence score
- [ ] Add interactivity:
  - [ ] User types question and hits Enter/Send
  - [ ] System processes and displays response
  - [ ] Chat history persists during session
  - [ ] Optional: Clear history button
- [ ] Style and polish:
  - [ ] Use clear typography
  - [ ] Add appropriate colors/formatting
  - [ ] Make it visually appealing but not over-designed
  - [ ] Mobile-friendly (Streamlit handles this)
- [ ] Test locally:
  - [ ] Run: `streamlit run src/streamlit_app.py`
  - [ ] Ask 10 questions through UI
  - [ ] Verify all functionality works
  - [ ] Check for bugs or issues

**Phase 8b: Containerization (Docker)**
- [ ] Create `Dockerfile`:
  - [ ] Base image: Python 3.11
  - [ ] Copy project files
  - [ ] Install dependencies from requirements.txt
  - [ ] Expose ports (8501 for Streamlit, 7687 for Neo4j)
  - [ ] Set entry point: Streamlit app
- [ ] Create `docker-compose.yml` (optional):
  - [ ] Neo4j service
  - [ ] Python/Streamlit service
  - [ ] Network configuration
- [ ] Build Docker image:
  - [ ] Run: `docker build -t biomedical-kg-llm .`
  - [ ] Verify build succeeds
- [ ] Test Docker image:
  - [ ] Run: `docker run -p 8501:8501 biomedical-kg-llm`
  - [ ] Access UI at http://localhost:8501
  - [ ] Test functionality
  - [ ] Verify Neo4j connection works

**Phase 8c: Documentation & Deployment**
- [ ] Create/update documentation:
  - [ ] `README.md`: Overview, setup, usage
  - [ ] `ARCHITECTURE.md`: Design decisions, trade-offs
  - [ ] `SETUP.md`: Detailed setup instructions
  - [ ] `QUERIES.md`: Example queries and results
  - [ ] `.env.example`: Template for environment variables
- [ ] README should include:
  - [ ] Project description and motivation
  - [ ] Features (KG, LLM integration, etc.)
  - [ ] How to run locally (Docker command)
  - [ ] Example questions
  - [ ] Technology stack
  - [ ] Future enhancements
- [ ] Optional: Deploy to cloud
  - [ ] Streamlit Cloud (free, requires GitHub)
  - [ ] AWS/GCP/Azure (if want production setup)
  - [ ] For interview: local demo is sufficient

**Deliverable:**
- [ ] Working Streamlit UI
- [ ] Dockerfile for containerization
- [ ] Comprehensive documentation (README, ARCHITECTURE, SETUP)
- [ ] Tested and verified working

**Time:** 4-5 hours

---

### **Week 2 (Final Days): Step 9 - Polish & Portfolio Preparation**

#### **Day 10-11: Code Quality & Documentation**

**Objective:** Make project portfolio-ready

**Phase 9a: Code Organization & Comments**
- [ ] Review all code files:
  - [ ] Ensure consistent naming conventions
  - [ ] Add docstrings to all functions
  - [ ] Add inline comments for complex logic
  - [ ] Remove unused imports and dead code
- [ ] Organize project structure:
  - [ ] Verify directory structure is clean
  - [ ] Ensure file naming is logical
  - [ ] Create empty `__init__.py` files in packages
- [ ] Code quality:
  - [ ] Run formatter (black, autopep8) for consistent style
  - [ ] Check for obvious bugs (linting)
  - [ ] Verify imports work correctly

**Phase 9b: Comprehensive Documentation**
- [ ] README.md:
  - [ ] Clear project summary
  - [ ] Motivation and business context
  - [ ] Architecture overview (high-level)
  - [ ] Technology stack
  - [ ] Setup instructions (Docker)
  - [ ] How to use (example questions)
  - [ ] Project structure explanation
  - [ ] Future enhancements
  - [ ] Screenshots or demo video (optional)
- [ ] ONTOLOGY.md:
  - [ ] Entity types with properties
  - [ ] Relationship types with descriptions
  - [ ] Business logic/constraints
  - [ ] Diagram or visualization
- [ ] ARCHITECTURE.md:
  - [ ] System design overview
  - [ ] Data flow diagram (text-based)
  - [ ] Technology choices and rationale
  - [ ] Design decisions and trade-offs
  - [ ] Limitations and future improvements
- [ ] COMPETENCY_QUESTIONS.md:
  - [ ] All 8-10 CQs with explanations
  - [ ] How each CQ maps to ontology
  - [ ] Example queries for each CQ

**Phase 9c: Create Demo Assets**
- [ ] Sample queries and results:
  - [ ] Document 5-10 good example questions
  - [ ] Show queries and results
  - [ ] Explain insights
- [ ] Screenshot guide:
  - [ ] Screenshot of Streamlit UI
  - [ ] Example chat interaction
  - [ ] Neo4j browser showing graph structure
- [ ] Optional: Create demo video
  - [ ] 2-3 minute walkthrough
  - [ ] Ask example questions
  - [ ] Explain results
  - [ ] Tools: loom.com (free screen recording)

**Deliverable:**
- [ ] Clean, well-documented codebase
- [ ] Comprehensive README, ARCHITECTURE, ONTOLOGY, CQ documents
- [ ] Screenshots/demo video
- [ ] All files ready for GitHub

**Time:** 3-4 hours

---

#### **Day 11-12: Git & Portfolio Setup**

**Objective:** Prepare for sharing and showcasing

**Phase 10a: Git Repository**
- [ ] Create `.gitignore` file:
  - [ ] Ignore `data/raw/` (large files)
  - [ ] Ignore `.env` (secrets)
  - [ ] Ignore `__pycache__/`, `.pytest_cache/`
  - [ ] Ignore `.DS_Store`, IDE files
- [ ] Make initial commit with full project
- [ ] Write clear commit messages
- [ ] Push to GitHub (if not already)
- [ ] Verify GitHub repo looks professional

**Phase 10b: Portfolio & Resume Update**
- [ ] Update resume:
  - [ ] Add project under "PROJECTS" section
  - [ ] Include brief description
  - [ ] List key technologies
  - [ ] Link to GitHub repo
  - [ ] Example format:
    ```
    Biomedical Knowledge Graph + LLM Chatbot | Aug 2026
    • Designed ontology integrating 5 biomedical data sources
    • Built ETL pipeline (Python + Pandas) for 70K+ nodes
    • Implemented GraphRAG using Neo4j + LangChain + OpenAI GPT-4
    • Deployed Streamlit UI with Docker containerization
    • GitHub: [link]
    ```
- [ ] Update LinkedIn (if applicable)
  - [ ] Add project to experience
  - [ ] Write post about learning (optional)
- [ ] Create portfolio page/document:
  - [ ] Screenshot gallery
  - [ ] System overview
  - [ ] Technical details
  - [ ] Link to GitHub

**Deliverable:**
- [ ] Clean GitHub repository
- [ ] Updated resume
- [ ] Portfolio-ready project

**Time:** 1-2 hours

---

#### **Day 12-13: Interview Preparation**

**Objective:** Prepare to discuss project in interviews

**Phase 11a: Prepare Interview Narrative**
- [ ] Craft 2-3 minute story about project:
  - [ ] Problem: "I wanted to build a KG that grounds LLMs to prevent hallucination"
  - [ ] Approach: "Started with CQs, designed ontology, built ETL pipeline, integrated LLM"
  - [ ] Result: "Full end-to-end system answering complex drug safety queries"
  - [ ] Learning: "Deepened understanding of ontologies, Neo4j, LLMs, data engineering"
- [ ] Prepare for follow-up questions:
  - [ ] "Walk us through your ontology design process"
  - [ ] "How did you decide between Neo4j and other graph DBs?"
  - [ ] "What challenges did you face?"
  - [ ] "What would you do differently?"
  - [ ] "How does this relate to our work at [company]?"

**Phase 11b: Demo Preparation**
- [ ] Practice live demo:
  - [ ] Have local instance running
  - [ ] Have 10 good questions ready
  - [ ] Practice asking questions and showing results
  - [ ] Know what to do if demo fails (have screenshots as backup)
  - [ ] Time the demo (should be 3-5 minutes)
- [ ] Prepare slides/walkthrough (optional):
  - [ ] System architecture diagram
  - [ ] Data flow explanation
  - [ ] Example queries and results
  - [ ] Technology stack overview

**Phase 11c: Anticipate Interviewers' Questions**
- [ ] Likely questions:
  - [ ] "Tell us about your ontology design"
  - [ ] "Why Neo4j and Cypher instead of RDF/SPARQL?"
  - [ ] "How did you handle data quality?"
  - [ ] "Walk us through a complex query"
  - [ ] "How does the LLM integration work?"
  - [ ] "What's a limitation you discovered?"
  - [ ] "How would you scale this?"
- [ ] Prepare honest, thoughtful answers for each

**Deliverable:**
- [ ] Polished interview narrative
- [ ] Practice demo ready
- [ ] Answers to anticipated questions
- [ ] Backup materials (screenshots, slides)

**Time:** 2-3 hours

---

#### **Day 13-14: Final Polish & Buffer**

**Objective:** Final refinements and contingency time

**Phase 12a: Final Testing**
- [ ] Full end-to-end test:
  - [ ] Start from scratch (pull repo, setup)
  - [ ] Verify setup instructions work
  - [ ] Run Docker container
  - [ ] Test 5 queries in UI
  - [ ] Verify everything works
- [ ] Fix any remaining issues
- [ ] Verify documentation is complete and accurate

**Phase 12b: Final Optimizations**
- [ ] Performance tuning (optional):
  - [ ] Check Neo4j query performance
  - [ ] Verify LLM response time is acceptable
  - [ ] Optimize slow queries if needed
- [ ] UI refinements:
  - [ ] Check for visual issues
  - [ ] Test on different screen sizes
  - [ ] Ensure error messages are clear
- [ ] Documentation review:
  - [ ] Read through README as a new user
  - [ ] Verify all links work
  - [ ] Check for typos/errors

**Phase 12c: Buffer & Contingency**
- [ ] Use remaining time for:
  - [ ] Fixing bugs found in testing
  - [ ] Improving documentation based on feedback
  - [ ] Adding polish/refinements
  - [ ] Practice interviews
  - [ ] Rest and preparation

**Deliverable:**
- [ ] Fully tested, polished project
- [ ] Production-ready code
- [ ] Complete documentation
- [ ] Ready for interviews

**Time:** 2-3 hours + buffer

---

## **PHASE 2: OPTIONAL ENHANCEMENTS (If Time Allows) - +3-4 Days**

*Only pursue if MVP is complete and interview is still pending*

### **Day 14-15: Graph Embeddings & Vector Database Setup**

**Objective:** Add semantic search capability

**Tasks:**
- [ ] Generate embeddings for all entities:
  - [ ] Use OpenAI embedding API
  - [ ] Create embeddings for Drug, Disease, Gene descriptions
  - [ ] Store embeddings in Neo4j (in embedding field)
- [ ] Set up vector database (choose one):
  - [ ] Neo4j Vector Index (native, easiest)
  - [ ] Or Pinecone (managed, scalable)
  - [ ] Or Weaviate (open source, flexible)
- [ ] Implement semantic search:
  - [ ] Find drugs similar to a given drug
  - [ ] Example: "Show me drugs similar to Aspirin"
  - [ ] Use embeddings + cosine similarity
- [ ] Integrate into Streamlit:
  - [ ] Add similarity search option
  - [ ] Display results with similarity scores
- [ ] Test:
  - [ ] Verify embeddings are stored
  - [ ] Test similarity searches
  - [ ] Verify results make sense

**Deliverable:** Semantic search feature working in Streamlit UI

---

### **Day 15-16: Community Detection & Graph Analysis**

**Objective:** Discover natural groupings in drugs

**Tasks:**
- [ ] Implement community detection:
  - [ ] Use Louvain algorithm or similar
  - [ ] Detect clusters of related drugs
  - [ ] Example: NSAIDs, Statins, Anticoagulants, etc.
- [ ] Analyze results:
  - [ ] Document communities found
  - [ ] Verify they make sense
  - [ ] Example: "Community 1 contains Aspirin, Ibuprofen, Naproxen (all NSAIDs)"
- [ ] Integrate into KG/UI:
  - [ ] Store community membership in KG
  - [ ] Add query: "Show me drugs in the same community as X"
  - [ ] Display communities in UI (optional visualization)
- [ ] Test and document findings

**Deliverable:** Community detection working, communities documented

---

### **Day 16-17: Link Prediction**

**Objective:** Predict missing drug-disease relationships

**Tasks:**
- [ ] Build link prediction model:
  - [ ] Use graph embeddings as features
  - [ ] Train simple classifier (XGBoost, logistic regression)
  - [ ] Predict: Should Drug X treat Disease Y?
- [ ] Generate predictions:
  - [ ] Score all drug-disease pairs
  - [ ] Identify top predicted relationships not yet in graph
  - [ ] Flag for validation (potential new drugs for diseases)
- [ ] Integrate:
  - [ ] Add query: "Predict new drugs for Disease X"
  - [ ] Show predicted relationships with confidence scores
- [ ] Test and document predictions

**Deliverable:** Link prediction feature working, predictions documented

---

## **PHASE 3 & 4: ADVANCED FEATURES (Future)**

*Consider after interview or if significant extra time*

- **Phase 3:** Side effect prediction, Recommendation engine
- **Phase 4:** Graph Neural Networks, Advanced classification

---

## **Deliverables Summary**

### **By End of MVP (Day 13-14):**
- [ ] Fully functional Knowledge Graph (Neo4j)
- [ ] 70K+ nodes (drugs, diseases, genes, side effects)
- [ ] LLM-powered query interface (LangChain + OpenAI)
- [ ] Streamlit web UI
- [ ] Docker containerization
- [ ] Comprehensive documentation
- [ ] GitHub repository
- [ ] Updated resume/portfolio
- [ ] Interview-ready demo

### **If Phase 2 Added:**
- [ ] Graph embeddings (OpenAI vectors)
- [ ] Vector database integration
- [ ] Semantic search capability
- [ ] Community detection
- [ ] Link prediction (optional)

---

## **Repository Structure (Final)**

```
biomedical-kg-llm/
├── README.md
├── ARCHITECTURE.md
├── ONTOLOGY.md
├── COMPETENCY_QUESTIONS.md
├── SETUP.md
├── requirements.txt
├── .env.example
├── .gitignore
├── Dockerfile
│
├── data/
│   ├── raw/ (not in GitHub, but in .gitignore)
│   └── processed/
│
├── src/
│   ├── extract/
│   ├── clean/
│   ├── load/
│   ├── kg/
│   ├── llm/
│   ├── vector_db/ (empty stubs for Phase 2)
│   └── streamlit_app.py
│
├── notebooks/
│   ├── 01_eda.ipynb
│   ├── 02_kg_design.ipynb
│   └── 03_kg_validation.ipynb
│
└── tests/
    ├── test_extraction.py
    ├── test_cleaning.py
    ├── test_neo4j.py
    └── test_llm.py
```

---

## **Key Checkpoints**

- [ ] **End of Day 3:** Ontology designed and validated
- [ ] **End of Day 6:** All data extracted and loaded to Neo4j
- [ ] **End of Day 7:** All competency questions answerable
- [ ] **End of Day 9:** LLM integration working end-to-end
- [ ] **End of Day 10:** Streamlit UI polished and deployed
- [ ] **End of Day 13:** Full project ready for interviews
- [ ] **Day 14+:** Optional enhancements if time allows

---

## **Success Criteria**

**MVP is complete when:**
- ✅ All 8-10 competency questions have working Cypher queries
- ✅ LLM can translate natural language to Cypher queries
- ✅ System responds with accurate, grounded information
- ✅ No hallucinations (LLM doesn't invent facts)
- ✅ Streamlit UI is functional and usable
- ✅ Docker container runs successfully
- ✅ Documentation is comprehensive
- ✅ GitHub repo is clean and professional
- ✅ You can confidently explain the system

**Interview-ready when:**
- ✅ You can demo the system live (5 min)
- ✅ You can explain ontology design rationale
- ✅ You can discuss trade-offs and decisions
- ✅ You have answers to anticipated questions
- ✅ You have portfolio-ready materials
- ✅ You're confident talking about the project

---

## **Timeline Summary**

| Phase | Duration | Objective |
|-------|----------|-----------|
| **Foundation** | Days 1-4 | CQs, Ontology, Environment |
| **Data Pipeline** | Days 4-6 | Extract, Clean, Load to Neo4j |
| **Validation** | Day 7 | Test queries, Data quality |
| **LLM Integration** | Days 7-8 | Connect LLM to KG |
| **Testing** | Day 8-9 | Safety, Functionality checks |
| **UI & Deployment** | Days 9-10 | Streamlit, Docker |
| **Polish & Docs** | Days 10-13 | Code quality, Documentation |
| **Interview Prep** | Days 12-14 | Narrative, Demo, Q&A |
| **Buffer/Enhancements** | Days 14+ | Extra time if available |

**Total MVP: 13-14 days at 6-8 hrs/day**

---

## **Notes**

- Each day's work builds on previous days
- Don't skip steps—they're sequential for a reason
- If behind schedule, cut Phase 2, not Phase 1 (MVP is what matters)
- Document as you go (don't leave it all for the end)
- Test frequently (don't wait until the end)
- Ask for feedback if stuck (don't waste time on dead ends)
- **Focus on quality over quantity**—a polished MVP beats a rushed mega-project
