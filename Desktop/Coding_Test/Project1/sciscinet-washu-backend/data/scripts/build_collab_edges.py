# data/scripts/build_collab_edges.py
import pandas as pd
from pathlib import Path
from itertools import combinations
from collections import Counter, defaultdict

# =========================
# Paths
# =========================
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR   = SCRIPT_DIR.parent
RAW        = DATA_DIR / "raw"
PROC       = DATA_DIR / "processed"

PAA       = RAW / "SciSciNet_PaperAuthorAffiliations.tsv"
PAPERS_5Y = PROC / "papers_washu_5y.csv"

OUT_EDGES = PROC / "edges_collab_washu_5y.csv"
OUT_NODES = PROC / "nodes_authors_washu_5y.csv"

# 控制规模：一个 paper 最多取多少作者参与配对（避免极端大团队论文拖慢/爆边）
MAX_AUTHORS_PER_PAPER = 50

def main():
    print("=== Building author collaboration network (WashU, past 5 years) ===")

    if not PAPERS_5Y.exists():
        raise FileNotFoundError(f"Missing {PAPERS_5Y}. Run preprocess first.")
    if not PAA.exists():
        raise FileNotFoundError(f"Missing {PAA}.")

    # 1) Load 5y PaperIDs
    paper_ids = set(
        pd.read_csv(PAPERS_5Y, usecols=["PaperID"])["PaperID"]
        .astype("Int64").dropna().astype(int).tolist()
    )
    print("5y paper ids:", len(paper_ids))

    # 2) Stream read PAA and build paper -> authors
    pap2auth = defaultdict(list)

    usecols = ["PaperID", "AuthorID"]
    chunksize = 1_000_000
    for i, chunk in enumerate(pd.read_csv(PAA, sep="\t", usecols=usecols, chunksize=chunksize), start=1):
        # 过滤到 5y papers
        sub = chunk[chunk["PaperID"].isin(paper_ids)]
        if len(sub):
            # 加到 dict
            for pid, aid in zip(sub["PaperID"].tolist(), sub["AuthorID"].tolist()):
                if pd.isna(aid):
                    continue
                pap2auth[int(pid)].append(int(aid))

        if i % 20 == 0:
            print(f"  processed {i} chunks, papers collected: {len(pap2auth):,}")

    print("papers with author lists:", len(pap2auth))

    # 3) Build co-author edges with weights
    edge_w = Counter()
    author_deg = Counter()

    skipped_big = 0
    for pid, authors in pap2auth.items():
        authors = sorted(set(authors))
        if len(authors) < 2:
            continue

        if len(authors) > MAX_AUTHORS_PER_PAPER:
            # 超大团队论文会产生组合爆炸，直接跳过或截断
            authors = authors[:MAX_AUTHORS_PER_PAPER]
            skipped_big += 1

        for a, b in combinations(authors, 2):
            # a<b 已由 combinations 保证
            edge_w[(a, b)] += 1

        # degree 先按“参与合作”计数（不是边数也可，但够用）
        for a in authors:
            author_deg[a] += 1

    print("raw edges:", len(edge_w))
    print("papers truncated due to huge author lists:", skipped_big)

    # 4) Write edges (source,target,weight)
    with open(OUT_EDGES, "w") as f:
        f.write("source,target,weight\n")
        for (a, b), w in edge_w.most_common():
            f.write(f"{a},{b},{w}\n")

    # 5) Write nodes (id,degree)
    with open(OUT_NODES, "w") as f:
        f.write("id,degree\n")
        for a, d in author_deg.most_common():
            f.write(f"{a},{d}\n")

    print("Saved edges to:", OUT_EDGES)
    print("Saved nodes to:", OUT_NODES)
    print("=== DONE ===")

if __name__ == "__main__":
    main()
