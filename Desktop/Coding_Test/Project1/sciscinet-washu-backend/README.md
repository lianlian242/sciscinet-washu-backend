# SciSciNet Coding Test (WashU subset)

This project analyzes and visualizes science-of-science data using the open dataset **SciSciNet**.  
I focus on **Washington University in St. Louis (WashU)** papers and construct two networks together with basic descriptive statistics.

---

## Dataset

- SciSciNet_Papers.tsv  
- SciSciNet_PaperAuthorAffiliations.tsv  
- SciSciNet_PaperReferences.tsv.zip  
- SciSciNet_Affiliations.tsv  

---

## What I built

### 1) Author Collaboration Network (past 5 years, pruned)
- **Nodes**: authors (AuthorID)  
- **Edges**: co-authorship  
- **Edge weight**: number of co-authored WashU papers (5-year window)

A dense raw collaboration graph is first constructed and then pruned for visualization by keeping top-degree authors and stronger collaboration links.

---

### 2) Paper Citation Network (past 5 years subset)
- **Nodes**: papers (PaperID)  
- **Edges**: citation links between WashU papers (5-year window)

This forms a WashU-specific citation subgraph extracted from the global SciSciNet reference table.

---

### 3) Basic analytics
- **10-year timeline**: number of WashU papers per year  
- **Patent_Count histogram** (5-year subset)

---

## Preprocessing pipeline

Run scripts from the project root:

```bash
conda activate bayesopt

# 1) Create WashU paper subsets (10y + 5y)
python data/scripts/preprocess_washu.py

# 2) Build citation network (5y)
python data/scripts/build_citation_edges.py
python data/scripts/build_citation_nodes.py

# 3) Build collaboration network (5y)
python data/scripts/build_collab_edges.py
python data/scripts/prune_collab_graph.py
```

## Output

All generated outputs are saved under `data/processed/`.

- `data/processed/papers_washu_10y.csv`  
  WashU paper metadata for the past 10 years

- `data/processed/papers_washu_5y.csv`  
  WashU paper metadata for the past 5 years

- `data/processed/edges_citation_washu_5y.csv`  
  Citation edges between WashU papers (5-year subset)

- `data/processed/nodes_citation_washu_5y.csv`  
  Node attributes for papers in the citation network

- `data/processed/edges_collab_washu_5y_pruned.csv`  
  Pruned author collaboration edges for visualization

- `data/processed/nodes_authors_washu_5y_pruned.csv`  
  Author nodes with degree information (pruned network)

These files are directly consumed by the visualization dashboard.

---

## Run the dashboard

Start the local dashboard server:

```bash
pip install flask
python app.py
```
## Dashboard contents

The interactive dashboard includes:

- Pruned author collaboration network (force-directed graph)
- Paper citation network (5-year subset)
- Publication timeline (10 years)
- Patent count histogram (5-year subset)

---

## Notes / limitations

- The citation graph is relatively sparse because only a small portion of the global reference table links to WashU paper IDs in the 5-year window.  
  Nevertheless, a valid and meaningful citation subgraph is extracted and visualized.

- The raw author collaboration graph is extremely dense (hundreds of thousands of edges).  
  Pruning is therefore necessary to enable interactive exploration.

---

## Tech stack

- **Python**: pandas  
- **Backend**: Flask  
- **Frontend**: D3.js (force-directed graphs and bar charts)
