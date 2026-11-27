"""
Case study 3: Hospital readmissions scorecard (CMS Hospital Readmissions Reduction Program, FY 2025).

Data: CMS Provider Data Catalog, "FY 2025 Hospital Readmissions Reduction Program - Hospital"
(public domain, U.S. government work). Performance period 07/01/2020-06/30/2023.

Usage: python analysis.py <FY_2025_Hospital_Readmissions_Reduction_Program_Hospital.csv> <output_dir>
"""
import sys, os, json
import numpy as np
import pandas as pd

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = pd.read_csv(src, dtype={"Facility ID": str})
d.columns = ["name", "id", "state", "measure", "disch", "footnote", "err", "pred", "exp", "readm", "start", "end"]
for c in ["disch", "err", "pred", "exp"]:
    d[c] = pd.to_numeric(d[c], errors="coerce")
COND = {"HF": "Heart failure", "PN": "Pneumonia", "COPD": "COPD", "AMI": "Heart attack (AMI)",
        "HIP-KNEE": "Hip or knee replacement", "CABG": "Bypass surgery (CABG)"}
ORDER = ["HF", "PN", "COPD", "AMI", "HIP-KNEE", "CABG"]
d["cond"] = d.measure.str.replace("READM-30-", "", regex=False).str.replace("-HRRP", "", regex=False)
v = d[d.err.notna()].copy()
# estimated excess readmissions: discharges x (predicted - expected rate); CMS suppresses discharges
# when readmissions are under 11, so those rows have no estimate
v["excess"] = v.disch * (v.pred - v.exp) / 100

n_hosp = int(d.id.nunique())
n_hosp_scored = int(v.id.nunique())

# ---- by condition ----
bc = []
for c in ORDER:
    s = v[v.cond == c]
    pos = s.excess[s.excess > 0].sum()
    bc.append(dict(cond=COND[c], code=c, hospitals=int(len(s)), pct_above=round(100 * (s.err > 1).mean(), 1),
                   median_err=round(float(s.err.median()), 3), excess_pos=round(float(pos))))
tot_pos = sum(r["excess_pos"] for r in bc)
for r in bc:
    r["share_of_excess_pct"] = round(100 * r["excess_pos"] / tot_pos, 1)
hf_pn_share = round(sum(r["share_of_excess_pct"] for r in bc if r["code"] in ("HF", "PN")), 1)

# ---- systemic vs condition-specific ----
w = v.pivot_table(index="id", columns="cond", values="err")
corr = w.corr()
pairs = [corr.loc[a, b] for i, a in enumerate(ORDER) for b in ORDER[i + 1:]]
all6 = w.dropna()
above = (all6 > 1)
k_obs = above.sum(axis=1).value_counts().reindex(range(7), fill_value=0)
# chance: each condition independent with its own share above 1 among these hospitals (Poisson-binomial)
p = above.mean().values
dist = np.array([1.0])
for pi in p:
    dist = np.convolve(dist, [1 - pi, pi])
k_exp = dist * len(all6)
systemic = [dict(k=int(k), observed=int(k_obs[k]), chance=round(float(k_exp[k]), 1)) for k in range(7)]

# ---- volume and precision (heart failure) ----
hf = v[(v.cond == "HF") & v.disch.notna()].copy()
hf["q"] = pd.qcut(hf.disch, 5, labels=False)
vol = []
for q, s in hf.groupby("q"):
    vol.append(dict(quintile=int(q) + 1, min_disch=int(s.disch.min()), max_disch=int(s.disch.max()),
                    sd_err=round(float(s.err.std()), 3), pct_far=round(100 * float((abs(s.err - 1) > .1).mean()), 1)))
hf_scatter = [[int(r.disch), round(float(r.err), 4)] for r in hf.itertuples()]
hf_suppressed = int(((v.cond == "HF") & v.disch.isna()).sum())

# ---- hospital lookup payload ----
hosp = d.groupby("id").agg(name=("name", "first"), state=("state", "first")).reset_index().sort_values(["name", "state"])
look = {}
for r in v.itertuples():
    look.setdefault(r.id, {})[r.cond] = [round(float(r.err), 4),
                                         None if np.isnan(r.disch) else int(r.disch),
                                         None if np.isnan(r.excess) else round(float(r.excess), 1)]
lookup = dict(hospitals=[[h.id, h.name.title(), h.state] for h in hosp.itertuples() if h.id in look],
              values=look,
              national={c: sorted(round(float(x), 4) for x in v.loc[v.cond == c, "err"]) for c in ORDER},
              labels=COND, order=ORDER)

summary = dict(
    n_hospitals=n_hosp, n_scored=n_hosp_scored, period_start=str(d.start.iloc[0]), period_end=str(d.end.iloc[0]),
    total_excess=round(tot_pos), hf_pn_share_pct=hf_pn_share,
    corr_min=round(float(min(pairs)), 2), corr_max=round(float(max(pairs)), 2), corr_median=round(float(np.median(pairs)), 2),
    n_all6=int(len(all6)), all6_obs=int(k_obs[6]), all6_chance=round(float(k_exp[6]), 1),
    all6_ratio=round(float(k_obs[6] / k_exp[6]), 1),
    zero_obs=int(k_obs[0]), zero_chance=round(float(k_exp[0]), 1),
    hf_small_sd=vol[0]["sd_err"], hf_large_sd=vol[-1]["sd_err"],
    hf_small_far=vol[0]["pct_far"], hf_large_far=vol[-1]["pct_far"],
    hf_small_max=vol[0]["max_disch"], hf_large_min=vol[-1]["min_disch"], hf_suppressed=hf_suppressed,
)
print(json.dumps(summary, indent=1)); print(pd.DataFrame(bc)); print(pd.DataFrame(systemic)); print(pd.DataFrame(vol))

code = open(__file__).read()
meta = [{"label": "analysis.py", "value": code, "type": "code", "lang": "python"},
        {"label": "Input", "value": os.path.basename(src) + " (CMS Provider Data Catalog)"}]
for k, rows in dict(summary=[summary], by_condition=bc, systemic=systemic, volume=vol).items():
    json.dump({"rows": rows, "meta": meta}, open(f"{out}/{k}.json", "w"))
json.dump(hf_scatter, open(f"{out}/hf_scatter.json", "w"))
json.dump(lookup, open(f"{out}/lookup.json", "w"), separators=(",", ":"))
print("lookup bytes", os.path.getsize(f"{out}/lookup.json"))
