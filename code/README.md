# PawPulse Edge

A local-first rescue workspace. Add a listing and a budget. The browser ranks open plans, builds a card, records pledges, reviews return codes and reconciles a minimal MYR statement. Other tools cover photo challenges, printable adoption posters and local care dates. No accounts, hosted inference, embedded payment credentials or preloaded fundraising cases.

## Round 5 candidate

The local ZIP and executed notebook describe the new build. The existing hosted entry and the earlier narrated walkthrough show the prior release until the team updates them. Keep that distinction in any comparison.

**Offline use.** Serve the contents of dist at an HTTPS directory URL ending with a slash. Open it once online. Wait for Offline ready, then use the browser install or home screen option where supported. Return to that same URL. The service worker caches only the public app shell under its own scope. Existing tabs keep their previous version until closed. Clearing site storage removes profiles and offline files. Saved data and campaign links are unencrypted. Avoid shared devices. Opening index.html directly from disk cannot install the worker.

**Field guide.** Use the header to switch between English and Bahasa Melayu. Enter three optional traits for the prior model. For the new model, additionally select the intake region, a primary category, the second category if applicable and up to three confirmed colours. Unknown fields keep the simpler estimate. Do not guess or infer breed from an upload. The region comes from a selector, never from free text or device location. Historical access differences can bias rankings. Compare within one service area. Never determine eligibility or funding amounts from risk.

**Sharing.** Open a fundraising card. At the bottom, optionally name the verified shelter and select WhatsApp, Instagram Story or Print. Each button creates a PNG locally. The user chooses where to send it. Check the balance and permission before sharing. The card shows unmet amounts and goals, counts local pledges and explains how to verify the shelter’s own channel. No payment address is embedded. Poster suggestions cap each amount at the largest remaining single item. Old copies do not refresh.

## Run the application

From the delivery root with Node 24 and npm, run the following commands. Use HTTPS or loopback for browser APIs. The existing static ZIP also works from an HTTP server with its index at the root.

```sh
cd code/web
npm ci
npm run build
npm run preview -- --host 127.0.0.1
```

## Reproduce the release

Use a disposable checkout. Training replaces three JSON exports and the evidence scripts regenerate their respective files. Work from the delivery root. The tested stack was Python 3.13.16 and Node 24.21.0 on arm64 macOS. Keep the environment outside the source tree. Python pins are for local reproduction. The standalone notebook uses the packages in its running kernel.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 RAYON_NUM_THREADS=1
export UV_THREADPOOL_SIZE=1 GOMAXPROCS=1 CUDA_VISIBLE_DEVICES=""
python3 -m venv ../pawpulse-env
. ../pawpulse-env/bin/activate
python -m pip install -r code/ml/requirements.txt
python -m playwright install chromium webkit
python code/ml/train.py
python code/ml/stress.py
(cd code/web && npm ci && npm test && npm run build)
(cd code/web && python corpus_check.py && python offline.py && python journey.py && python webkit_check.py && python interaction.py && python benchmark.py)
python code/ml/notebook.py
python code/ml/verify.py
python -m pytest -q code/ml
```

The browser scripts run sequentially against an ephemeral loopback server. Each closes its own browser and server. No preview server is needed. The original silent video generator overwrites the narrated file. Use a disposable copy. It uses FFmpeg with libass and x264 via `(cd code/web && python walkthrough.py)`. It captures the real application, including practice inputs, and edits the timing. Rendering, timings, test UUIDs and calendar dates can vary. Recheck subtitle claims if the data, compressed sizes or prices change.

## Data and modelling

For the training, pytest and notebook steps above, obtain authorised access to the [Adoption Prediction](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data) and [Pawpularity](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data) starter files. Extract the following private inputs relative to the delivery root. Keep them out of Git, public datasets and ZIPs. The browser and the independent release verifier run without these inputs.

```text
data/official_kaggle/
  petfinder-adoption-prediction/
    train/train.csv
    BreedLabels.csv
    StateLabels.csv
    ColorLabels.csv
  petfinder-pawpularity-score/
    train.csv
    train/*.jpg  (all 9,912 training images)
```

The CLI accepts --root or PAWPULSE_ROOT for an external input directory. The self-contained notebook can discover the same folder layout below /kaggle/input/petfinder-ai-fur-good/ or /kaggle/input/. It does no downloading. The builder compares all three exports byte for byte in one Python environment. No unlabelled test input is used for modelling. Review metrics.json for provenance and [Validation](../materials/Validation.md) for the split and limitations.

Try **Explore Kopi’s example plan** on the empty studio for a fictional read-only case. To score a real listing use **Add pet**. Uploaded photo statistics are measured in the browser. The separate twelve manual flags reset when the preview closes. Popularity scores do not affect fundraising or ordering.

## Reconcile a campaign

1. Enter a consented photo, public area, intake facts and itemised needs. The six-field estimate uses age, species, sex, size, health and number of animals. Enter all three optional coat and breed details to use the calibrated extension. Unknown or incomplete details fall back to the six-field estimate. This keeps old records usable. Keep personal details and diagnoses out of public text.
2. Copy the card. A recipient can also open the downloaded campaign file. The thumbnail, name, area, public story, gaps and campaign ID are readable and editable. The URL fragment is not a private channel.
3. A recipient can pledge and send the return code back manually. The organiser checks the sender, amount and category. Undo on a recipient device cannot revoke a code elsewhere. Old links remain snapshots.
4. For real gifts the shelter must supply its own verified payment channel, independently match references and prepare a minimal statement. The exported register contains reference, currency, amount and status. Never import bank statements or donor identities. Use the exact header `reference,currency,amount,status`, one unique reference per line, MYR and an exact integer amount, optionally ending in .00. Only settled and refunded rows are accepted. Leave pending rows out. The 100 KB limit applies to each file.
5. A refund must follow a settlement. Imported status is operator-supplied. Matching a file does not prove authenticity. The independent SPCA link is for general support only. There is no automatic partner integration or sponsor payout.

Use one editing tab. Stale writes to the same storage key are rejected. Separate keys and devices have no transactional coordination. Local data and challenge history are lost when browser storage is cleared. Existing non-example profiles use the prior profile store. Old illustrative profiles are filtered, and challenge and reservation records start separately. Old sample links are unsupported.

## Rights

Original software is under the MIT license in LICENSE. Original prose is offered under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep web/public/NOTICE.txt with redistributed builds. Photography is used under the [Unsplash License](https://unsplash.com/license). Historical input tables are credited to PetFinder.my and their respective Kaggle competitions. This package grants no additional rights in historical data. Review competition and third-party rights before public release.

## Packaging

From the delivery root, run `python code/package_release.py` after all validation. It builds and reads back the two ZIPs, then refreshes materials/SHA256SUMS. The public source ZIP intentionally omits internal round notes and the release runbook. To check an existing archive against its inputs, pass the ZIP path as an argument. Run `shasum -a 256 -c materials/SHA256SUMS` from the same root.


## Release tools

For a prebuilt release place the contents of the companion static ZIP under code/web/dist with index.html directly inside it. The release helper can then run without the private CSVs or a new build. Use Python 3.11+ from the root. A local rebuild must match the verified benchmark manifest. Re-run all evidence steps if inputs or bundles change.

`python code/release.py` verifies the local release and stages the two public file sets in separate temporary directories. It never sends anything in this mode. `python code/release.py --check-tools` also checks CLI options. With no local command available, this option and publish mode may download Kaggle CLI 2.2.6 through uvx or Wrangler 4.177.0 through npx. Prefer preinstalled, authenticated CLIs. Set PAWPULSE_OWNER and PAWPULSE_PAGES privately to the destination slugs, and PAWPULSE_BRANCH to the production branch (default main). Create the Pages Direct Upload project first. Verify access to both competitions, rights and the destination Notebook slug pawpulse-edge.

Only after authorisation, `python code/release.py --publish both` requests a public [Kaggle Quick Save](https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md) with --no-run, internet off, GPU and TPU disabled, then uploads the static files to [Pages](https://developers.cloudflare.com/pages/get-started/direct-upload/). Kaggle CLI 2.2.6 clears code-cell outputs during Quick Save. The local executed notebook retains all results. The script does not execute the notebook remotely, submit a Writeup, update GitHub or send video. Confirm the version, attachments, permissions and HTTPS site separately. The operations are sequential. If interrupted check both dashboards before using --publish pages or --publish kaggle for a missing step. Never retry both blindly.
