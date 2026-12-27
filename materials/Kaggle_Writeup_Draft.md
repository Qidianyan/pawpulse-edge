# PawPulse Edge | One care bill, many small pledges

[Try the live demo](https://qidianyan.github.io/pawpulse-edge/) · [Explore the MIT source](https://github.com/Qidianyan/pawpulse-edge) · [Run the Kaggle Notebook](https://www.kaggle.com/code/hamiliyi/pawpulse-edge)

A volunteer has time for two calls. A cat named Café needs RM 39 for medical care. A supporter can spare RM 5. How does the volunteer decide whom to call, give that supporter a useful role, share a clear fundraising poster in English or Bahasa Melayu and remember which promises actually cleared?

PawPulse Edge gives a small Malaysian rescue team an offline-capable outreach queue, an on-device photo coach, one-click social posters and an itemised pledge register in a browser. The rescuer sets each expense. Historical models help a volunteer triage cases and improve listing photos. Only the shelter can verify that money arrived.

## Try Café’s case (English or Bahasa Melayu, online or offline)

Open the app and switch between **English** and **Bahasa Melayu** at any time. Choose **Start with a photo** (or **Mula dengan foto**) and select a picture you have permission to share. Enter Café, Penang, 30 months and RM 39 for medical care, with short fur, domestic cat and no second breed; optionally expand regional and coat-colour context. Save and inspect **How it’s scored**.

The studio lists uncovered needs first, then orders cases by estimated risk of remaining unadopted after 100 days. Every feature contribution is shown in plain language. The score never sets the amount requested or eligibility for care.

Open **Create fundraising card**. Pledge RM 5 and watch the open balance drop from RM 39 to RM 34; Undo restores RM 39. Supporters choose RM 5, 15 or 35, cover the remaining gap or enter a smaller amount while the app blocks overcommitment. Export a ready-to-share PNG poster directly from Canvas for **WhatsApp (1080 × 1350)**, **Instagram Story (1080 × 1920)** or **Print A4 (2160 × 3056)** without uploading anything to a server.

The build ships a web manifest and service worker (`sw.js`) with zero installability errors. After a single load under `/pawpulse-edge/`, we disconnected the browser and reloaded twice at 390 × 844 and 1440 × 900 in Bahasa Melayu: all nine cached assets served offline with zero origin requests, zero WCAG axe violations across 38 automated checks (26 English + 12 offline Bahasa Melayu states) and passing touch verification in WebKit 27.2. Café is a fictional practice entry using licensed editorial photography.

## How a promise becomes a verified gift

The volunteer shares a campaign snapshot by link or file. In another browser, a supporter picks an expense and returns a short code. The organiser checks sender, amount and category before accepting it once. Links remain readable and editable, and old snapshots do not synchronise, so one organiser stays accountable per case and only consented public details are shared.

For real funds, the shelter supplies its own verified payment channel, matches references against its provider and imports a minimal MYR statement without donor names. Currency mismatches fail, duplicate imports leave totals unchanged and refunds reopen needs. Because a file can be edited locally, the shelter must independently verify settlement. The demo moves no money, and the separate SPCA Selangor link supports its general fund with no affiliation or attribution to Café.

## What a volunteer gains from the risk model

In a retrospective review of the highest-scoring fifth of cases, the R5 **Context model** flagged **54.88%** long stays (`1,646 / 2,999`), compared with **54.05%** for the 31-term Extended model, **43.25%** using six fields and **27.99%** overall. Across 100 files reviewed, that surfaces roughly 12 more long-stay cases than six fields. It cannot prove how many adoptions a call would change.

We evaluated all 14,993 labelled [Adoption Prediction profiles](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data) targeting AdoptionSpeed 4 (`4,197` positives). Five-fold GroupKFold held each of 5,595 rescuer IDs out once, and training copies of nonempty normalised validation descriptions were purged inside every outer and inner split (`0` overlap across all 5 outer and 25 inner folds).

The six-field fallback uses age, species, sex, expected adult size, health and quantity. The Extended model adds fur length, broad domestic/mixed group and second-breed presence. The R5 Context model adds fine-grained age thresholds, trait interactions, nine Malaysian intake regions, coarse primary/secondary breed groups, small-litter counts and seven coat-colour indicators using block-quantised signed INT8 slopes (103 terms) plus nested monotone calibration. Names, IDs, descriptions, fees, treatments and media counts never enter scoring. Missing optional fields automatically fall back to the Extended or six-field path.

| Pooled out-of-fold predictions (`n = 14,993`) | ROC AUC | AP | Brier ↓ | Log loss ↓ | ECE ↓ |
|---|---:|---:|---:|---:|---:|
| Training prevalence | .46233 | .26383 | .20200 | .59395 | .00359 |
| Age and species | .63791 | .36715 | .19510 | .57588 | .03222 |
| Six-field INT8 | .66515 | .40690 | .18844 | .55917 | .01217 |
| Extended INT8 (R4, 31 terms) | .71787 | .48710 | .17692 | .53182 | .00649 |
| Context INT8 before calibration | .72771 | .50604 | .17451 | .52599 | .00912 |
| **Context INT8 after calibration (R5)** | **.72759** | **.50510** | **.17444** | **.52572** | **.00655** |
| Shuffled-label sanity check (Context) | .50420 | .28917 | .20160 | .59297 | .00415 |

Across 500 paired rescuer resamples, Context improved over Extended (R4) by **+.00972 AUC** (95% CI `+.00322` to `+.01589`), **−.00248 Brier** (`−.00386` to `−.00103`) and **−.00610 log loss** (`−.00964` to `−.00226`), while the ECE interval spanned zero (`−.00689` to `+.00783`). Intervals hold predictions fixed and omit refitting uncertainty. Simulating mixed completion across all three tiers gave AUC `.70555` and ECE `.00984`. Worst fold ECE was `.05191`; among 243 seniors, observed (`34.98%`) and predicted (`34.64%`) rates aligned closely while subgroup ECE reached `.07128`. The studio flags seniors and high scores for human review and never withholds care based on breed, colour or region.

## On-device photo coaching and vote guard

Earlier, a 12-flag ridge model on 9,912 [Pawpularity photos](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data) gave five-fold RMSE `20.5946` versus `20.5942` for the mean. In R5, we extracted 42 transparent pixel features from a `64 × 64` RGB frame—luminance, contrast, Laplacian sharpness, centre-edge framing ratio, warmth, saturation, aspect ratio and symmetry—with zero metadata and zero server upload, and trained an 84-term quadratic INT8 ridge coach.

To prevent near-duplicate leakage, we grouped all 9,912 JPEGs into **9,865 visual dHash connected components** (Hamming distance ≤ 5) and ran five-fold GroupKFold (`0` overlap):

- **RGB Photo Coach**: RMSE **20.52893**, MAE `15.3886`, R² `+0.00601` versus training mean RMSE **20.59222** (MAE `15.4267`, R² `−0.00012`). Across 2,000 paired group resamples, the 95% RMSE change interval was **`−0.10740` to `−0.01679`** (strictly below zero), whereas shuffled labels degraded to RMSE `20.64321` (`+0.02061` to `+0.08235`).
- **End-to-end offline browser upload check**: Uploading all 9,912 real JPEGs through Chromium’s `<input type="file">` Canvas path achieved RMSE **20.54439** (vs mean `20.59222`) with maximum Python-to-browser score deviation `7.11 × 10⁻¹⁵`.

The photo coach stays strictly separate from outreach prioritisation so poor lighting never penalises an animal. In our pledge simulation, raising assumed price sensitivity shifted the best ask cap from RM 35 to RM 15, while local image-hash and retry checks caught `74.09%` of synthetic bots at `0.046%` false positives.

## Budget Deployment and funding per 1,000 monthly users

The live app runs on [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) from a public repository and executes every risk model, photo coach and poster export directly on the visitor’s device. At 1,000 monthly users we budget **USD 0 incremental hosting and USD 0 hosted inference** on GitHub Free (excluding staff, payment fees and device energy; commercial production would require commercial-eligible static hosting).

All five models—Context (103 terms), Extended (31), Six-field (11), Manual Photo Flags (12) and RGB Photo Coach (84)—plus text quartiles fit inside **4,546 bytes** of JSON. Offline Chromium matched Python within `5.55 × 10⁻¹⁶` across all 14,993 profiles on all three risk paths, with median batch scoring latency `2.5 µs` per context inference.

Three cold loads each transferred **335,875 encoded body bytes** (`308,349` page bytes plus PWA manifest/icons). Six loads per user imply `2.015 GB` monthly—about **USD 0.0605** in pooled [Bunny Asia](https://bunny.net/pricing/) traffic (or USD 1 minimum), with repeat offline visits transferring zero bytes via `sw.js`.

An owner can export care reminders (`.ics`) and printable foster introductions for free; the proposed one-time USD 2.99 Care Pass records interest locally with no live checkout. In a hypothetical pilot routing 85% to shelters (`USD 2.54` shelter / `USD 0.45` operations per pass), five passes per thousand gross `USD 14.95` (`USD 12.70` shelter, `USD 2.19` operations after pooled delivery before payment fees); zero purchases yield zero funds. Next, with a consenting Malaysian shelter, we would randomise visitors between a fixed ask and capped micro-pledges, measuring verified post-refund gifts, volunteer minutes and senior-pet coverage.
