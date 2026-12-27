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
A volunteer sees the open care plans first. A calibrated logistic model ranks them for outreach review when all intake fields are available. A six-field model covers incomplete records. An independent photo coach measures pixels. The twelve manual tags remain a negative result. All scoring runs locally. Money, appointments and welfare decisions stay separate.

**Run All on CPU, internet off.** Mount the original authorised [Adoption Prediction](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data) and [Pawpularity](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data) folders below /kaggle/input/petfinder-ai-fur-good/ or as separate Kaggle inputs. Use both train.csv files, BreedLabels, StateLabels, ColorLabels and the 9,912 corresponding training JPEGs in the train directory next to the Pawpularity CSV. This run decodes every image. No private uploads or live requests. The notebook includes the training implementation and exports three aggregate or constructed JSON artifacts. A missing or ambiguous input stops execution.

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
Target AdoptionSpeed 4. GroupKFold holds each rescuer out once. Within each split we remove training matches to nonempty normalized validation descriptions. Never score text, names, identifiers, media counts, fees or treatment updates. A separate optional context model adds an intake region selected by the rescuer. Assume the recorded intake facts were available. Revision history is unknown.

**What changed?** Keep the six-field baseline (age, species, sex, size, health, quantity). Add fur length, a broad category (mixed dog or domestic short/medium/long hair cat), a second-breed indicator, species interactions and bends at 2, 6 and 12 months on the log age scale. Five unspecified primary codes fall outside the broad group. In the app, leave any optional detail unknown to retain the six-field score. These are separate all-row evaluations. Field completion and deployment mix are unknown.

**How is the holdout protected?** Each outer training set supplies five further rescuer-disjoint, description-purged folds. Fit a regularised monotone correction on inner out-of-fold quantised logits z, using an offset, z and max(0,z) to shrink high estimates separately. Both slopes must stay positive. Compare float and INT8 with that same correction. For INT8, choose one scale per fit by minimising maximum logit displacement on its own training inputs over 257 scales. The negative control shuffles only outer training labels and reruns calibration. Assess against untouched outer labels.

**R5 context candidate.** When the volunteer can confirm every detail, expand the 31-term model into 103 terms. Add early-month indicators, adult age bands, age and species interactions, nine intake regions, coarse primary and secondary listing categories, group size and seven coat colours. The state and breed codes select groups only. Raw codes never enter the regression. The five unspecified primary codes fall in the residual category for this complete-input comparison. No learned frequencies. Penalised logistic regression uses Newton updates, a fixed slope penalty of four and 14 INT8 blocks. Fit a monotone calibration to five inner predictions as above. The shuffle refits this path from permuted outer training outcomes. With incomplete context use the 31-term path, then six fields if any of the three coat and breed fields are absent. For a missingness sensitivity check assign one path per rescuer uniformly at random. Real completion rates are unknown.

This is development CV. We also inspected colour-only additions, small boosting models, regional effects and alternative interactions before retaining the simpler 103-term design. Intervals on these reused folds are conditional on that choice. We examined 15–31 terms and linear versus bent calibration on these historical splits. The intervals omit refitting and model selection. Recheck prospectively.""")
code("""model,report,probes=train(d,photos,audit)
assert sum(f["n"] for f in report["folds"])==len(d)
assert all(f["overlap"]==0 and len(f["inner"])==5 and
    sum(i["n"] for i in f["inner"])==f["train"] and all(i["overlap"]==0 for i in f["inner"]) for f in report["folds"])
print("Held-out rescuers",sum(f["rescuers"] for f in report["folds"]),"inner splits",sum(len(f["inner"]) for f in report["folds"]))
print("Paired changes vs six fields, percentile intervals",report["paired_vs_six"])
print(pd.DataFrame(report["folds"])[["train","purged","n","rescuers","overlap","auc","brier","logloss","ece"]].to_string(index=False))
print(pd.DataFrame(report["models"]).T[["auc","ap","brier","logloss","ece"]])
print("95% paired Brier difference interval vs prevalence",report["brier_delta_ci"])
print("R4 maximum OOF rounding difference",report["max_oof_quant_error"])
local=report["local"]
print("Context folds")
print(pd.DataFrame(local["folds"])[["n","overlap","auc","brier","logloss","ece"]].to_string(index=False))
print(pd.DataFrame({k:local[k] for k in ["model","uncalibrated","shuffle","mixed"]}).T.round(6))
print("Paired change vs R4",local["paired_vs_R4"])
print("Top fifth with ties. Context then R4",local["top"],local["top_R4"])""")
md("""## 4 · Reliability and consequences
Pooled out-of-fold scores. The prevalence score is constant within each fold (AUC 0.5 there), while between-fold changes in class mix can make pooled AUC fall below 0.5. ECE weights absolute gaps in ten equal probability intervals. The paired interval resamples rescuers 500 times at fixed OOF predictions and omits refit uncertainty. The top fifth includes ties. Seniors are at least 84 months old. Check subgroup error even when average scores agree. Per-fold calibration can be worse than the pooled number. AUC and Brier improve over six fields in paired resampling. The ECE difference spans zero. Higher yield among the first cases to review does not measure the effect of outreach.""")
code("""for key in ["baseline_bins","six_field_bins","bins"]:
    print(key, pd.DataFrame(report[key]).round(4).to_string(index=False))
print("R5 context reliability")
print(pd.DataFrame(local["bins"]).round(5).to_string(index=False))
print("Use human review for seniors and high scores (at least 0.60). Regional differences can reflect differential access.")
print(pd.DataFrame({k:v["local"] for k,v in local["slices"].items()}).T[["n","observed","predicted","brier","ece"]].round(5).to_string())
print("Six-field review yield and senior check",report["six_field_slices"])
print(pd.DataFrame(report["slices"]).T[["n","observed","predicted","brier"]].round(4))""")
md("""## 5 · Can a photograph help?
The R5 coach decodes JPEGs at reduced resolution with Pillow and applies EXIF orientation. On 64 × 64 RGB frames, measure 42 statistics of light, contrast, Laplacian detail, spatial distribution, colour, symmetry and framing. Use ridge regression with penalty 1,800 on clipped training-standardised values and their squares. Apply the exported INT8 approximation inside every fold. Browser uploads use a different image decoder and resizing process, so exact pixel equality is not assumed.

Construct connected components of thumbnail dHashes at Hamming distance at most five. Use GroupKFold(5) to hold out whole components. Compare to the corresponding training mean, rerun with shuffled training outcomes and resample the same components 2,000 times. Each RMSE interval uses fixed OOF predictions. This cannot guarantee separation of photographers, animals or rescues. Image advice is heuristic. The observational score predicts neither donations nor changes in views. The feature design was checked on a partial development sample.

**R4 manual-label comparison.**
There is no rescuer key. Use five seeded shuffled folds on unique photo IDs, then five folds with whole flag combinations held out. The latter tests extrapolation and cannot identify duplicate animals or photographers. Compare a fixed ridge penalty of 10 with the training mean.""")
code("""coach=report["coach"]
print("Images, visual groups, largest group",coach["rows"],coach["groups"],coach["max_group"])
print("Digest of ordered JPEG digests",coach["image_digest"])
print(pd.DataFrame(coach["folds"]).round(6).to_string(index=False))
print(pd.DataFrame({k:coach[k] for k in ["mean","model","shuffle"]}).T.round(6))
print("RMSE differences vs mean, paired 95% intervals for coach and shuffle",coach["delta_rmse_ci95"])
pic=report["photo"]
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
The local Chromium release benchmark counts response bodies with text compression, including initial offline installation. Recompute costs below. Timing measures warmed context risk batch means. Reproduce it separately in code/web/benchmark.py. [GitHub Pages on a public free repository](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) and [Bunny Asia](https://bunny.net/pricing/) at USD 0.03 per decimal GB and a USD 1 monthly minimum. Exclude staff, fees, domain, client energy and protocol overhead.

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
        timeout=3600,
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
