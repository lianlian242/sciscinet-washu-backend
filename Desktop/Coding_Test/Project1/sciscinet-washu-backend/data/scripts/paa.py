
import pandas as pd
p = "data/raw/SciSciNet_PaperAuthorAffiliations.tsv"
df = pd.read_csv(p, sep="\t", nrows=5)
print("COLUMNS:", df.columns.tolist())
print(df.head())
