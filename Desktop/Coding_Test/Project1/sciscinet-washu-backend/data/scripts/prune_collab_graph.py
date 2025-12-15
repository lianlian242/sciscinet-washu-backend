# data/scripts/prune_collab_graph.py
import pandas as pd
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR   = SCRIPT_DIR.parent
PROC       = DATA_DIR / "processed"

EDGES_IN = PROC / "edges_collab_washu_5y.csv"
NODES_IN = PROC / "nodes_authors_washu_5y.csv"

# 输出（裁剪后）
EDGES_OUT = PROC / "edges_collab_washu_5y_pruned.csv"
NODES_OUT = PROC / "nodes_authors_washu_5y_pruned.csv"

# ====== 你可以调这些参数 ======
TOP_N_AUTHORS = 500      # 取 degree 最高的前 N 个作者当节点
MAX_EDGES     = 8000     # 最多保留多少条边（按 weight 降序）
MIN_WEIGHT    = 2        # 只保留合作次数 >= 2 的边（能显著稀疏图）
# ============================

def main():
    print("=== Pruning collaboration graph for visualization ===")

    if not EDGES_IN.exists():
        raise FileNotFoundError(f"Missing {EDGES_IN}")
    if not NODES_IN.exists():
        raise FileNotFoundError(f"Missing {NODES_IN}")

    nodes = pd.read_csv(NODES_IN)
    # nodes: id,degree
    nodes["id"] = nodes["id"].astype(str)
    nodes = nodes.sort_values("degree", ascending=False).head(TOP_N_AUTHORS).copy()
    keep = set(nodes["id"])
    print("keep authors:", len(keep))

    edges = pd.read_csv(EDGES_IN)
    edges["source"] = edges["source"].astype(str)
    edges["target"] = edges["target"].astype(str)

    # 先筛节点，再筛权重
    edges = edges[edges["source"].isin(keep) & edges["target"].isin(keep)]
    if MIN_WEIGHT is not None:
        edges = edges[edges["weight"] >= MIN_WEIGHT]

    edges = edges.sort_values("weight", ascending=False).head(MAX_EDGES).copy()
    print("pruned edges:", len(edges))

    # 有些节点可能被筛掉所有边，重新做一次 nodes（只保留出现在 edges 的）
    used = set(edges["source"]) | set(edges["target"])
    nodes = nodes[nodes["id"].isin(used)].copy()
    print("pruned nodes:", len(nodes))

    nodes.to_csv(NODES_OUT, index=False)
    edges.to_csv(EDGES_OUT, index=False)

    print("Saved:", NODES_OUT)
    print("Saved:", EDGES_OUT)

if __name__ == "__main__":
    main()
