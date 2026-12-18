"""
Module B, step 0: which CMIP6 climate models can we use?

Reads the public catalogue of the Pangeo CMIP6 archive on Google Cloud
(free, no account) and checks, for every model, how many ensemble members
have the monthly variables we need in BOTH the historical run and the
future scenario SSP3-7.0.

Variables (CMIP6 short names):
  mrsol    soil moisture per soil layer   (best: lets us build a ~1 m root zone)
  mrso     total soil moisture column     (fallback if mrsol is missing)
  pr       precipitation
  tas      near-surface air temperature
  evspsbl  evaporation (actual evapotranspiration)

Output: data/processed/cmip6_availability.csv + a short ranking on screen.
Nothing large is downloaded here - only the catalogue (~a few MB).
"""
from pathlib import Path
import pandas as pd

CATALOGUE = "https://storage.googleapis.com/cmip6/pangeo-cmip6.csv"
EXPERIMENTS = ["historical", "ssp370"]
NEEDED = {"pr": "Amon", "tas": "Amon", "evspsbl": "Amon"}
SOIL = {"mrsol": "Lmon", "mrso": "Lmon"}

out_dir = Path(__file__).resolve().parents[1] / "data" / "processed"
out_dir.mkdir(parents=True, exist_ok=True)

print("Reading the CMIP6 catalogue (takes a moment)...")
cat = pd.read_csv(CATALOGUE)
wanted_vars = list(NEEDED) + list(SOIL)
cat = cat[cat["experiment_id"].isin(EXPERIMENTS)
          & cat["variable_id"].isin(wanted_vars)
          & cat["table_id"].isin(["Amon", "Lmon"])]
print(f"Catalogue rows after filtering: {len(cat)}")

def members_with(var, table):
    """Set of (model, member) that have this variable in BOTH experiments."""
    sub = cat[(cat["variable_id"] == var) & (cat["table_id"] == table)]
    per_exp = [set(zip(sub.loc[sub.experiment_id == e, "source_id"],
                       sub.loc[sub.experiment_id == e, "member_id"]))
               for e in EXPERIMENTS]
    return per_exp[0] & per_exp[1]

# members that have precipitation, temperature AND evaporation
base = None
for var, table in NEEDED.items():
    s = members_with(var, table)
    base = s if base is None else base & s

rows = []
for soil_var, table in SOIL.items():
    ok = base & members_with(soil_var, table)
    for model in sorted({m for m, _ in ok}):
        n = sum(1 for m, _ in ok if m == model)
        rows.append({"model": model, "soil_variable": soil_var, "members": n})

table = (pd.DataFrame(rows)
         .sort_values(["soil_variable", "members"], ascending=[False, False]))
table.to_csv(out_dir / "cmip6_availability.csv", index=False)

print("\nModels with ALL variables in historical + SSP3-7.0")
for soil_var in ["mrsol", "mrso"]:
    t = table[table.soil_variable == soil_var]
    print(f"\n--- soil variable: {soil_var} ({len(t)} models) ---")
    print(t.head(15).to_string(index=False) if len(t) else "none")

print(f"\nSaved: {out_dir / 'cmip6_availability.csv'}")
print("Next: pick ONE model with many members (large ensemble) + 3-5 others.")
