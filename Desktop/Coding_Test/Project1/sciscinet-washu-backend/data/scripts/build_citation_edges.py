# data/scripts/build_citation_edges.py
import pandas as pd
from pathlib import Path

# =========================
# Paths
# =========================
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR   = SCRIPT_DIR.parent
RAW        = DATA_DIR / "raw"
PROC       = DATA_DIR / "processed"

REFS_ZIP  = RAW / "SciSciNet_PaperReferences.tsv.zip"
PAPERS_5Y = PROC / "papers_washu_5y.csv"
OUT_EDGES = PROC / "edges_citation_washu_5y.csv"

# =========================
# Main
# =========================
def main():
    print("=== Building citation edges (WashU, past 5 years) ===")

    # 1) Load 5y paper ids
    ids = set(pd.read_csv(PAPERS_5Y, usecols=["PaperID"])["PaperID"].astype(str))
    print("5y paper ids:", len(ids))

    # 2) Inspect refs columns
    head = pd.read_csv(REFS_ZIP, sep="\t", nrows=5, compression="zip")
    cols = head.columns.tolist()
    print("refs columns:", cols)

    citing = "CitingPaperID" if "CitingPaperID" in cols else cols[0]
    cited  = "CitedPaperID"  if "CitedPaperID"  in cols else cols[1]
    print("using columns:", citing, cited)

    # 3) Stream filter
    out_rows = 0
    with open(OUT_EDGES, "w") as f:
        f.write("source,target\n")
        for i, chunk in enumerate(pd.read_csv(
            REFS_ZIP, sep="\t", compression="zip",
            usecols=[citing, cited], chunksize=1_000_000
        ), start=1):
            chunk[citing] = chunk[citing].astype(str)
            chunk[cited]  = chunk[cited].astype(str)
            m = chunk[citing].isin(ids) & chunk[cited].isin(ids)
            sub = chunk.loc[m, [citing, cited]]
            if len(sub):
                sub.to_csv(f, header=False, index=False)
                out_rows += len(sub)
            if i % 20 == 0:
                print(f"processed {i} chunks, edges written: {out_rows:,}")

    print("DONE. edges:", out_rows)
    print("Saved to:", OUT_EDGES)

if __name__ == "__main__":
    main()
