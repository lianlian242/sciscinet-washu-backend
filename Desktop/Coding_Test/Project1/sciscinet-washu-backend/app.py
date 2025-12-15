from pathlib import Path
import pandas as pd
from flask import Flask, jsonify, send_from_directory, request

BASE_DIR = Path(__file__).resolve().parent
PROC = BASE_DIR / "data" / "processed"
STATIC_DIR = BASE_DIR / "static"

# Data files
CIT_NODES = PROC / "nodes_citation_washu_5y.csv"
CIT_EDGES = PROC / "edges_citation_washu_5y.csv"

COL_NODES = PROC / "nodes_authors_washu_5y_pruned.csv"
COL_EDGES = PROC / "edges_collab_washu_5y_pruned.csv"

PAPERS_10Y = PROC / "papers_washu_10y.csv"
PAPERS_5Y = PROC / "papers_washu_5y.csv"

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")
    return pd.read_csv(path)


@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/api/citation")
def api_citation():
    nodes = _read_csv(CIT_NODES)
    edges = _read_csv(CIT_EDGES)

    # D3 expects nodes with "id"
    nodes = nodes.rename(columns={"PaperID": "id"})
    nodes["id"] = nodes["id"].astype(str)

    edges["source"] = edges["source"].astype(str)
    edges["target"] = edges["target"].astype(str)

    return jsonify({
        "nodes": nodes.to_dict(orient="records"),
        "links": edges.to_dict(orient="records"),
    })


@app.route("/api/collab")
def api_collab():
    nodes = _read_csv(COL_NODES)
    edges = _read_csv(COL_EDGES)

    nodes["id"] = nodes["id"].astype(str)
    edges["source"] = edges["source"].astype(str)
    edges["target"] = edges["target"].astype(str)

    return jsonify({
        "nodes": nodes.to_dict(orient="records"),
        "links": edges.to_dict(orient="records"),
    })


@app.route("/api/timeline")
def api_timeline():
    # 10-year timeline: paper counts per year
    df = _read_csv(PAPERS_10Y).copy()
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")
    out = df.dropna(subset=["Year"]).groupby("Year").size().reset_index(name="paper_count")
    out = out.sort_values("Year")
    return jsonify(out.to_dict(orient="records"))


@app.route("/api/patents_hist")
def api_patents_hist():
    # histogram of Patent_Count for 5y subset by default; can switch via ?window=10y
    window = request.args.get("window", "5y").lower()
    df = _read_csv(PAPERS_5Y if window == "5y" else PAPERS_10Y).copy()

    # numeric
    df["Patent_Count"] = pd.to_numeric(df.get("Patent_Count"), errors="coerce").fillna(0).astype(int)
    # cap to avoid long tails blowing up chart
    cap = int(request.args.get("cap", "20"))
    df["Patent_Count_Capped"] = df["Patent_Count"].clip(upper=cap)

    out = df.groupby("Patent_Count_Capped").size().reset_index(name="paper_count")
    out = out.sort_values("Patent_Count_Capped")
    return jsonify(out.to_dict(orient="records"))


if __name__ == "__main__":
    # visit http://127.0.0.1:5000
    app.run(host="127.0.0.1", port=5000, debug=True)