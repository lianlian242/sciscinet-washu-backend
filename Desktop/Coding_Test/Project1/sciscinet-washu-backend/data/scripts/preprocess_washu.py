import pandas as pd
from pathlib import Path
import re

# =========================
# Paths 
# =========================
SCRIPT_DIR = Path(__file__).resolve().parent        # .../data/scripts
DATA_DIR   = SCRIPT_DIR.parent                      # .../data
RAW        = DATA_DIR / "raw"                       # .../data/raw
OUT        = DATA_DIR / "processed"                 # .../data/processed
OUT.mkdir(parents=True, exist_ok=True)

PAPERS   = RAW / "SciSciNet_Papers.tsv"
PAA      = RAW / "SciSciNet_PaperAuthorAffiliations.tsv"
REFS_ZIP = RAW / "SciSciNet_PaperReferences.tsv.zip"

# 你需要下载这一张
AFF = RAW / "SciSciNet_Affiliations.tsv"

# =========================
# Utils
# =========================
def pick_col(cols, keywords):
    for c in cols:
        cl = c.lower()
        for k in keywords:
            if k in cl:
                return c
    return None

WASHU_REGEX = re.compile(
    r"(washington\s+univ|washington\s+university).*?(st\.?\s*louis|st\s*louis)|\bwashu\b",
    re.IGNORECASE
)

# =========================
# Step 1a: Find WashU affiliation IDs
# =========================
def get_washu_affiliation_ids():
    if not AFF.exists():
        raise FileNotFoundError(
            f"Missing {AFF}. You must download the affiliations table (AffiliationID -> name mapping)."
        )

    df = pd.read_csv(AFF, sep="\t")
    aff_id_col = pick_col(df.columns, ["affiliationid", "institutionid", "orgid", "id"])
    name_col   = pick_col(df.columns, ["affiliationname", "institutionname", "name", "orgname"])

    if aff_id_col is None or name_col is None:
        raise RuntimeError(f"Cannot find ID/Name columns in Affiliations. Columns={df.columns.tolist()}")

    m = df[name_col].astype(str).str.contains(WASHU_REGEX, na=False, regex=True)
    ids = set(df.loc[m, aff_id_col].dropna().astype(str))

    print(f"Step 1a: Found {len(ids)} WashU affiliation IDs")
    # 可选：打印前几个看看
    print("  Example IDs:", list(ids)[:10])
    return ids

# =========================
# Step 1b: Using affiliation IDs to get WashU paper IDs (fast!)
# =========================
def get_washu_paper_ids_by_affid(washu_aff_ids, chunksize=1_000_000):
    print("Step 1b: extracting WashU PaperIDs from PaperAuthorAffiliations via AffiliationID...")

    head = pd.read_csv(PAA, sep="\t", nrows=5)
    cols = list(head.columns)

    paper_col = "PaperID" if "PaperID" in cols else pick_col(cols, ["paperid"])
    aff_col   = "AffiliationID" if "AffiliationID" in cols else pick_col(cols, ["affiliationid", "institutionid"])

    if paper_col is None or aff_col is None:
        raise RuntimeError(f"Cannot find PaperID/AffiliationID columns in PAA. Columns={cols}")

    ids = set()
    i = 0

    for chunk in pd.read_csv(PAA, sep="\t", usecols=[paper_col, aff_col], chunksize=chunksize):
        i += 1
        sub = chunk.dropna(subset=[aff_col])
        # 注意：AffiliationID 可能是 float（79576946.0），要转成 int/str
        sub_aff = sub[aff_col].astype("Int64", errors="ignore").astype(str)
        m = sub_aff.isin(washu_aff_ids)
        if m.any():
            ids.update(sub.loc[m, paper_col].astype(str).tolist())

        if i % 20 == 0:
            print(f"  processed {i} chunks, current WashU PaperIDs: {len(ids):,}")

    print(f"  -> Found {len(ids):,} WashU-related papers")
    return ids

# =========================
# Step 2: Filter papers by PaperID + year
# =========================
def filter_papers(washu_paper_ids, out_path, year_min, year_max, chunksize=800_000):
    print(f"Step 2: filtering Papers [{year_min}-{year_max}] -> {out_path.name}")

    head = pd.read_csv(PAPERS, sep="\t", nrows=5)
    cols = list(head.columns)

    paper_col  = "PaperID" if "PaperID" in cols else pick_col(cols, ["paperid"])
    year_col   = pick_col(cols, ["year"])
    title_col  = pick_col(cols, ["title"])
    patent_col = pick_col(cols, ["patent_count", "patentcount"])

    keep = [c for c in [paper_col, year_col, title_col, patent_col] if c]
    out_chunks = []

    for chunk in pd.read_csv(PAPERS, sep="\t", usecols=keep, chunksize=chunksize):
        chunk[paper_col] = chunk[paper_col].astype(str)
        sub = chunk[chunk[paper_col].isin(washu_paper_ids)].copy()

        if year_col:
            sub[year_col] = pd.to_numeric(sub[year_col], errors="coerce")
            sub = sub[(sub[year_col] >= year_min) & (sub[year_col] <= year_max)]

        if len(sub):
            out_chunks.append(sub)

    df = pd.concat(out_chunks, ignore_index=True) if out_chunks else pd.DataFrame(columns=keep)
    df.to_csv(out_path.with_suffix(".csv"), index=False)  # 先 CSV，避免你 pyarrow 没装导致失败
    print(f"  -> Saved {len(df):,} papers to {out_path.with_suffix('.csv').name}")
    return df, paper_col

# =========================
# Main
# =========================
def main():
    print("=== SciSciNet WashU preprocessing started ===")

    # basic checks
    for p in [PAPERS, PAA, REFS_ZIP]:
        if not p.exists():
            raise FileNotFoundError(f"Missing file: {p}")

    # 1) affiliation IDs
    washu_aff_ids = get_washu_affiliation_ids()

    # 2) WashU paper IDs
    washu_paper_ids = get_washu_paper_ids_by_affid(washu_aff_ids)

    # 3) papers subsets (先导出 csv)
    filter_papers(washu_paper_ids, OUT / "papers_washu_10y", 2016, 2025)
    filter_papers(washu_paper_ids, OUT / "papers_washu_5y",  2021, 2025)

    print("=== DONE ===")

if __name__ == "__main__":
    main()
