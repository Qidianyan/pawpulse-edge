"""Build and run the public CPU notebook and compare all app exports."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat as nb
from nbclient import NotebookClient
from traitlets.config import Config

root = Path(__file__).resolve().parents[2]
web = root / "code/web"
materials = root / "materials"
bench = json.loads((materials / "benchmark.json").read_text())
assert bench["dist"] == {
    str(p.relative_to(web / "dist")): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (web / "dist").rglob("*")
    if p.is_file()
}
source = (root / "code/ml/pipeline.py").read_text()
cells = []


def md(s):
    cells.append(nb.v4.new_markdown_cell(s.strip()))


def code(s):
    cells.append(nb.v4.new_code_cell(s.strip()))


md("""# PawPulse Edge · Where should a rescue team spend its next hour?
A volunteer sees the open care plans first. A calibrated logistic model ranks them for outreach review when all intake fields are available. A six-field model covers incomplete records. An independent photo model tests composition tags. All scoring runs locally. Money, appointments and welfare decisions stay separate.

**Run All on CPU, internet off.** Mount the original authorised [Adoption Prediction](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data) and [Pawpularity](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data) folders below /kaggle/input/petfinder-ai-fur-good/ or as separate Kaggle inputs. We use only both train.csv files and BreedLabels, StateLabels and ColorLabels. No private uploads or live requests. The notebook includes the training implementation and exports three aggregate or constructed JSON artifacts. A missing or ambiguous input stops execution.

## 1 · Define the pipeline
Set seeds and thread limits. Keep ID fields only for integrity and splitting. Neither dataset is joined to the other.""")
code(source)
md("""## 2 · Check provenance and key coverage
The mapping check uses the supplied lookup tables. Zero means unspecified. No names, IDs or individual stories are printed.""")
code("""import platform, sklearn
print(platform.python_version(),np.__version__,pd.__version__,sklearn.__version__)
d,photos,audit=load()
print(audit["hashes"])
print(pd.DataFrame(audit["maps"]).T)
print("Profiles, rescuers, 100-day positives",len(d),d.RescuerID.nunique(),d.AdoptionSpeed.eq(4).sum())
print("Photos, unique IDs",len(photos),photos.Id.nunique())""")
md("""## 3 · Would the score help with previously unseen rescuers?
Target AdoptionSpeed 4. GroupKFold holds each rescuer out once. Within each split we remove training matches to nonempty normalized validation descriptions. Never score text, names, identifiers, exposure, region, fees or treatments. Assume the recorded intake facts were available. Revision history is unknown.

**What changed?** Keep the six-field baseline (age, species, sex, size, health, quantity). Add fur length, a broad category (mixed dog or domestic short/medium/long hair cat), a second-breed indicator, species interactions and bends at 2, 6 and 12 months on the log age scale. Five unspecified primary codes fall outside the broad group. In the app, leave any optional detail unknown to retain the six-field score. These are separate all-row evaluations. Field completion and deployment mix are unknown.

**How is the holdout protected?** Each outer training set supplies five further rescuer-disjoint, description-purged folds. Fit a regularised monotone correction on inner out-of-fold quantised logits z, using an offset, z and max(0,z) to shrink high estimates separately. Both slopes must stay positive. Compare float and INT8 with that same correction. For INT8, choose one scale per fit by minimising maximum logit displacement on its own training inputs over 257 scales. The negative control shuffles only outer training labels and reruns calibration. Assess against untouched outer labels.

This is development CV. We examined 15–31 terms and linear versus bent calibration on these historical splits. The intervals omit refitting and model selection. Recheck prospectively.""")
code("""model,report,probes=train(d,photos,audit)
assert sum(f["n"] for f in report["folds"])==len(d)
assert all(f["overlap"]==0 and len(f["inner"])==5 and
    sum(i["n"] for i in f["inner"])==f["train"] and all(i["overlap"]==0 for i in f["inner"]) for f in report["folds"])
print("Held-out rescuers",sum(f["rescuers"] for f in report["folds"]),"inner splits",sum(len(f["inner"]) for f in report["folds"]))
print("Paired changes vs six fields, percentile intervals",report["paired_vs_six"])
print(pd.DataFrame(report["folds"])[["train","purged","n","rescuers","overlap","auc","brier","logloss","ece"]].to_string(index=False))
print(pd.DataFrame(report["models"]).T[["auc","ap","brier","logloss","ece"]])
print("95% paired Brier difference interval vs prevalence",report["brier_delta_ci"])
print("Largest absolute OOF rounding difference",report["max_oof_quant_error"])""")
md("""## 4 · Reliability and consequences
Pooled out-of-fold scores. The prevalence score is constant within each fold (AUC 0.5 there), while between-fold changes in class mix can make pooled AUC fall below 0.5. ECE weights absolute gaps in ten equal probability intervals. The paired interval resamples rescuers 500 times at fixed OOF predictions and omits refit uncertainty. The top fifth includes ties. Seniors are at least 84 months old. Check subgroup error even when average scores agree. Per-fold calibration can be worse than the pooled number. AUC and Brier improve over six fields in paired resampling. The ECE difference spans zero. Higher yield among the first cases to review does not measure the effect of outreach.""")
code("""for key in ["baseline_bins","six_field_bins","bins"]:
    print(key, pd.DataFrame(report[key]).round(4).to_string(index=False))
print("Six-field review yield and senior check",report["six_field_slices"])
print(pd.DataFrame(report["slices"]).T[["n","observed","predicted","brier"]].round(4))""")
md("""## 5 · Can 12 binary flags predict normalized popularity?
There is no rescuer key. Use five seeded shuffled folds on unique photo IDs, then five folds with whole flag combinations held out. The latter tests extrapolation and cannot identify duplicate animals or photographers. Compare a fixed ridge penalty of 10 with the training mean.""")
code("""pic=report["photo"]
print(pic["rows"],"photos",pic["patterns"],"combinations")
for mode in ["primary","pattern_stress"]:
    print(mode)
    print(pd.DataFrame({k:pic[mode][k] for k in ["baseline","float","int8"]}).T)
    print(pd.DataFrame(pic[mode]["folds"])[["n","rmse","mae","r2"]])""")
md("""## 6 · Single-trait comparisons
Switch Eyes or Near on, Blur or Occlusion off, other flags held fixed. Full-sample ridge slopes and 400 row-bootstrap percentile intervals describe associations in normalized points. The app uses the rounded slopes. Rare combinations, collinearity and unobserved context can reverse a sign. No causation or incremental views can be inferred. With no RMSE gain the photo lab is exploratory only.""")
code("""for flag,e in pic["effects"].items():
    print(flag, "flag present",e["on"],"change %.3f [%.3f, %.3f] edge %.3f"%(e["delta"],*e["ci"],e["edge"]))""")
md("""## 7 · Real text summaries, synthetic transactions and traffic
Tokenize Latin letters and digits. This undercounts some languages. A standalone integer can be unrelated to care. Synthetic visitors use real length and number indicators but invented gaps and response probabilities. Reuse the same random draw per visitor across caps. No donations, identity or bot ground truth are available.

Simulate 12% bot prevalence, different Hamming distances and retry counts. Flag distances at most four or at least five prior attempts. The real browser uses local image hashes and recent history. This independent stress test cannot establish live fraud detection or conversion.""")
code("""s=report["sandbox"]
print("Observed text",s["observed_text"])
print("Synthetic price sensitivity / ask cap (RM)")
print(pd.DataFrame(s["synthetic_scenarios"]).T.round(5))
print("Synthetic guard",s["synthetic_guard"])""")
md("""## 8 · Export after evaluation
One signed byte per integer slope in memory, floating scales and arithmetic. The file uses ordinary JSON. Constructed boundary probes test both scorers without copying training records. Fingerprints may differ across numerical environments.""")
code("""out=Path("pawpulse")
print("Weights bytes",export(out,model,report,probes))
for name in ["weights","metrics","parity"]:
    print(name,hashlib.sha256((out/(name+".json")).read_bytes()).hexdigest())""")
md("""## 9 · Monthly budget for 1,000 users
The local Chromium release benchmark supplies three gzip cold body measurements and timings. Recompute costs below. Timing is a batch mean for one risk plus one photo calculation. Reproduce it separately in code/web/benchmark.py. [Cloudflare static delivery](https://developers.cloudflare.com/pages/functions/pricing/) and [Bunny Asia](https://bunny.net/pricing/) at USD 0.03 per decimal GB and a USD 1 monthly minimum. Exclude staff, fees, domain, client energy and protocol overhead.

The pass is a proposed USD 2.99 sandbox reservation. The pilot should compare settled net gifts per eligible visitor after refunds, with consent and independent reconciliation. Until then zero receipts is a real possibility.""")
code(f"""body_bytes={bench["cold_body_bytes"]}
assert len(set(body_bytes))==1
print("Local release cold bytes",body_bytes,"batch mean microseconds p50/p95",{bench["scoring"]["p50_us"]:.6f},{bench["scoring"]["p95_us"]:.6f})
for loads in (1,6,12):
    gb=body_bytes[0]*loads*1000/1e9
    print("Loads, GB, pooled USD, dedicated USD, Pages USD, hosted scoring USD",loads,gb,gb*.03,max(1,gb*.03),0,0)
for n in (0,5,20):
    print("Hypothetical passes, gross USD, shelter USD, operations after pooled delivery at six loads",n,round(n*2.99,2),round(n*2.54,2),round(n*.45-body_bytes[0]*6000/1e9*.03,2))""")
for i, c in enumerate(cells):
    c.id = f"pawpulse-{i:02d}"
book = nb.v4.new_notebook(
    cells=cells,
    metadata={
        "kernelspec": {
            "name": "python3",
            "display_name": "Python 3",
            "language": "python",
        }
    },
)
with TemporaryDirectory(dir="/tmp") as tmp:
    mount = Path(tmp) / "kaggle/input/petfinder-ai-fur-good"
    mount.parent.mkdir(parents=True)
    mount.symlink_to(root / "data/official_kaggle", target_is_directory=True)
    book.metadata["language_info"] = {"name": "python"}
    # Keep local kernel messages in a short private Unix socket directory.
    config = Config()
    config.KernelManager.transport = "ipc"
    config.KernelManager.ip = str(Path(tmp) / "k")
    NotebookClient(
        book,
        config=config,
        kernel_name="python3",
        timeout=600,
        record_timing=False,
        coalesce_streams=True,
        resources={"metadata": {"path": tmp}},
    ).execute()
    for name in ["metrics.json", "weights.json", "parity.json"]:
        assert (Path(tmp) / "pawpulse" / name).read_bytes() == (
            web / "src" / name
        ).read_bytes(), name
nb.validate(book)
assert not any(
    o.output_type == "error" or o.get("name") == "stderr"
    for c in book.cells
    for o in c.get("outputs", [])
)
target = materials / "pawpulse_edge_ml_pipeline.ipynb"
nb.write(book, target)
print(
    len(cells),
    "cells,",
    sum(c.cell_type == "code" for c in cells),
    "executed. Three exports byte-identical.",
)
