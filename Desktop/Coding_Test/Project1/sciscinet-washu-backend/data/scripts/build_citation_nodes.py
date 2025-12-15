# data/scripts/build_citation_nodes.py
import pandas as pd
from pathlib import Path

# =========================
# Paths
# =========================
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR   = SCRIPT_DIR.parent
PROC       = DATA_DIR / "processed"

EDGES_IN = PROC / "edges_citation_washu_5y.csv"
PAPERS   = PROC / "papers_washu_5y.csv"
OUT_NODES = PROC / "nodes_citation_washu_5y.csv"

def main():
    print("=== Building citation nodes (WashU, past 5 years) ===")

    if not EDGES_IN.exists():
        raise FileNotFoundError(f"Missing {EDGES_IN}. Run build_citation_edges.py first.")
    if not PAPERS.exists():
        raise FileNotFoundError(f"Missing {PAPERS}. Run preprocess first.")

    edges = pd.read_csv(EDGES_IN)
    if edges.empty:
        raise RuntimeError("edges file is empty (0 edges). Cannot build nodes.")

    # normalize to str
    edges["source"] = edges["source"].astype(str)
    edges["target"] = edges["target"].astype(str)

    nodes = set(edges["source"]) | set(edges["target"])
    print("nodes in edges:", len(nodes))

    papers = pd.read_csv(PAPERS)
    papers["PaperID"] = papers["PaperID"].astype(str)

    # keep only papers that appear in edges
    sub = papers[papers["PaperID"].isin(nodes)].copy()

    # compute degree for sizing
    deg = pd.concat([edges["source"], edges["target"]]).value_counts().rename("degree")
    sub = sub.merge(deg, left_on="PaperID", right_index=True, how="left")
    sub["degree"] = sub["degree"].fillna(0).astype(int)

    sub.to_csv(OUT_NODES, index=False)
    print("Saved:", OUT_NODES)
    print("node rows:", len(sub))
    print(sub.head(5))

if __name__ == "__main__":
    main()
