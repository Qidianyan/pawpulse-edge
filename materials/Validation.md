# PawPulse Edge | Official starter validation

Local CPU release on 26 December 2026. [Reproduction](../code/README.md) · [Evaluation plan](../code/ml/PREREG.md) · [Executed notebook](pawpulse_edge_ml_pipeline.ipynb) · [Machine-readable results](../code/web/src/metrics.json). The historical mini experiment is superseded.

## Source and separation

The five SHA-256 input fingerprints are in metrics.json and printed by the notebook. The [Adoption Prediction](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data) reader requires 14,993 rows, unique PetID, nonmissing RescuerID and valid intake codes. The [Pawpularity](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data) reader requires 9,912 distinct photo IDs, 12 binary flags and a score between 1 and 100. No matching of photos to rescue records, no use of test outcomes, no live requests. Public exports contain aggregate statistics, coefficients and constructed probes. Keep original CSVs private.

BreedLabels mapped 14,988 primary breeds (175 distinct), with five unspecified. StateLabels mapped 14,993 rows to 14 represented states. ColorLabels mapped all primary colours. Unknown nonzero codes fail the lookup. The six fields are age, species, sex, size, quantity and health. The extension uses fur length, a mixed dog or domestic cat indicator (codes 307, 264, 265, 266) and a second breed indicator. The five unspecified codes fall outside that indicator. No named breed effects, group statistics, treatment, location, media, money, text or colour enter the risk score. Revision times are unknown.

## Long stay

AdoptionSpeed 4 covers 4,197 profiles. The largest of 5,595 rescuers has 459 rows. GroupKFold holds each rescuer out once. Purge matching training descriptions after case folding and removal of punctuation, spaces and underscores. Ignore blank matches. Repeat on each training subset for five inner partitions. All 25 inner checks and five outer checks have zero rescuer intersection and no shared normalised nonempty description after removal. Animal identity across accounts, paraphrases and temporal separation remain unverified.

| Fold | Train | Purged | Held out | Held rescuers | Shared | AUC | Brier | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 11703 | 291 | 2999 | 1117 | 0 | 0.73554 | 0.16316 | 0.03458 |
| 2 | 11742 | 252 | 2999 | 1119 | 0 | 0.70910 | 0.19768 | 0.05625 |
| 3 | 11920 | 74 | 2999 | 1120 | 0 | 0.72410 | 0.17036 | 0.02566 |
| 4 | 11897 | 98 | 2998 | 1119 | 0 | 0.71712 | 0.17141 | 0.01973 |
| 5 | 11712 | 283 | 2998 | 1120 | 0 | 0.71365 | 0.18200 | 0.01562 |

| Pooled predictions | ROC AUC | AP | Brier | Log loss | ECE |
|---|---:|---:|---:|---:|---:|
| prevalence | 0.46233 | 0.26383 | 0.20200 | 0.59395 | 0.00359 |
| age_species | 0.63791 | 0.36714 | 0.19510 | 0.57588 | 0.03222 |
| six_field | 0.66515 | 0.40690 | 0.18844 | 0.55917 | 0.01217 |
| uncalibrated | 0.71779 | 0.48796 | 0.17713 | 0.53229 | 0.01075 |
| float | 0.71797 | 0.48720 | 0.17690 | 0.53177 | 0.00649 |
| int8 | 0.71787 | 0.48710 | 0.17692 | 0.53182 | 0.00649 |
| permutation | 0.49596 | 0.28649 | 0.20187 | 0.59366 | 0.00358 |

The 31-term L2 logit includes interactions and positive parts of log(1+age) above 2, 6 and 12 months. Each fit chooses the scale minimising maximum training logit error among 257 scales from maximum absolute slope divided by 127 to 1.15 times that value. The compact centres use six decimal places with bias compensation. The six-field comparator retains its original scale rule.

The calibration correction adds a + b·z + c·max(0,z) to quantised logit z. It uses inner held-out logits and logistic loss with diagonal quadratic penalty (10, 50, 25). Reject decreasing segments. The float row uses the same correction to isolate slope rounding. Largest absolute OOF probability difference is 0.00808. The control repeats the fit and calibration on shuffled training outcomes only. Deployment refits after evaluation on the entire historical table. The evaluated objects are fold-specific replicas.

This is development CV. We explored feature blocks of 15, 19, 23, 26, 28 and 31 terms, linear calibration and a bent calibration after observing upper-tail overprediction. A simple maximum-based scale on 31 terms gave a worst probability shift of .02467. The revised scale rule restored the original .01 error budget. These comparisons informed the choice. No claim of prospective validation.

Prevalence has within-fold AUC .5. Different class mixes affect pooled AUC. Ten equal-width bins produce a pooled ECE of .00649, below every fold's ECE. Resample whole rescuers with replacement 500 times, weighting repeated rows including ties and recomputing each metric. At fixed predictions the paired 95% percentile intervals against six fields are [.04278, .06151] for AUC, [−.01405, −.00921] for Brier and [−.01268, .00316] for ECE. The last interval spans zero. None includes refitting or selection.

The top fifth including ties contains 2,999 rows with 54.05% long stays. The six-field comparison is 43.25% among 3,001. For 243 seniors, observed 34.98% and predicted 34.96% mask ECE of .07080. At scores of at least .60, 504 records averaged .6442 predicted and .6190 observed. Treat these as review signals. Historical preferences can disadvantage animals. The score must never set funding or treatment eligibility.

[Additional sensitivity checks](sensitivity.json) rerun the frozen fitting procedure after randomly renaming whole rescuer keys. This changes tie ordering and 9,565 fold assignments. Extended AUC/Brier/ECE remain .71820/.17699/.00886. Routing the five unspecified primary breeds through the fallback on the original folds gives .71803/.17689/.00665. Assigning optional details by a synthetic fair coin per rescuer gives 7,221 complete records and .68830/.18391/.01438. This exercise shares historical data. Actual completion and calibration in a mixed queue are unknown.

## Photo lab

Use ridge regression with alpha 10 and seed 2718. The photo table lacks a rescuer key. Primary folds shuffle unique ID rows. A separate GroupKFold holds out entire combinations of flags, 272 in total. Neither ensures animal or photographer independence.

| Five-fold evaluation | RMSE | MAE | R² |
|---|---:|---:|---:|
| Training mean | 20.59417 | 15.42959 | −.00031 |
| Ridge float | 20.59488 | 15.42537 | −.00038 |
| Rounded slopes | 20.59462 | 15.42630 | −.00036 |
| Pattern holdout mean | 20.59294 | 15.43196 | −.00019 |
| Pattern holdout rounded | 20.60994 | 15.34105 | −.00185 |

| Single edit | Fitted points | 95% row bootstrap | Browser points |
|---|---:|---:|---:|
| Show eyes | −2.39 | −3.93 to −0.88 | −2.40 |
| Move closer | +0.46 | −0.88 to +1.59 | +0.46 |
| Clear blur | +3.63 | +1.50 to +5.59 | +3.63 |
| Remove occlusion | +0.06 | −1.22 to +1.41 | +0.06 |

These are adjusted associations in normalized points from a full-data fit. The 400 bootstrap refits assume independent rows. Intervals are exploratory, without multiple-comparison adjustment. Manual checkboxes mean present or absent. No detection of eyes from pixels. Actual pixel checks measure brightness, contrast, clarity and framing separately. The photo model fails to beat the mean on RMSE and is excluded from prioritisation. An experiment with consented matched images would be needed to establish effects on exposure.

## Donation and traffic sandbox

There were 13 blank descriptions. Latin-alphanumeric token quartiles were 21, 44 and 81. A standalone number appeared in 41.98%. This tokenizer undercounts other scripts. No actual pledge or bot labels exist. The simulator assigns gaps uniformly from RM 4, 10, 20, 39, 75 and 120, uses common random draws, and computes log odds as −2.2 + .25 for a number + .30 for 26–100 tokens minus the assumed sensitivity times the ask above RM 5. Each simulated visit gets one capped ask. This isolates price sensitivity and does not reproduce user choice.

| Sensitivity per RM | Cap | Simulated commitment | Simulated RM per visit |
|---|---:|---:|---:|
| .025 | 5 | 12.72% | .614 |
| .025 | 15 | 10.89% | 1.302 |
| .025 | 35 | 8.70% | 1.707 |
| .100 | 5 | 12.84% | .619 |
| .100 | 15 | 7.03% | .736 |
| .100 | 35 | 4.46% | .445 |

The synthetic guard draws binomial distances and Poisson retry counts with different parameters for bots and other events. Of 14,993 invented events, 1,341 of 1,810 bots triggered the guard and 6 of 13,183 others did. The browser computes a 64-bit difference hash and checks distance ≤4 or five prior attempts within a minute. These checks are local. A real sponsor must independently verify engagement, cap spend and handle appeals. No payment, real conversion estimate or authenticated webhook is claimed.

## Runtime and verification

The [release benchmark](benchmark.json) binds all static files and the 1,485-byte JSON. Slopes (31 + 11 + 12) are signed 8-bit values. Centres, biases, scales, calibration and arithmetic remain floating point. The browser and independent verifier check 28 boundary vectors. [Offline Chromium parity](corpus-check.json) compares each of 14,993 historical profiles on both risk paths, with maximum absolute error below 6 × 10⁻¹⁶. This tests final-weight implementation only. Numeric inputs stay in memory.

Darwin arm64 Chromium 158 ran 20 warmups then 100 batches of 14,000 pairs rotating over 24 extended and four basic probes. Median, p95 and p99 batch means were .107, .121 and .164 microseconds per pair. Image read through decode measured 27.25 and 52.10 ms at p50 and p95. These are local observations. No physical phone benchmark.

[Mobile interactions](interaction.json) measured click to second animation frame in a 390 × 844 touch viewport. After five warmups, 30 switches yielded 23.75/26.7 ms p50/p95. Opening a fundraising card gave 25.0/27.2 ms. [Chromium journeys](browser-checks.json) cover 13 states at eight widths between 320 and 1440 px. All 26 axe checks at 360 and 1440 px were clean. [WebKit](webkit.json) repeated touch upload, return, reload, undo and duplicate refusal. Automated coverage cannot certify screen-reader usability or device performance.

The [gallery](gallery/01-studio.png) and [video](PawPulse-walkthrough.mp4) use fictional fresh inputs. Tests exercise invalid uploads, local pledge caps, two-context return codes, mismatches, duplicate imports, refunds, storage exhaustion, stale edits, poster and calendar downloads. Links are editable snapshots. Imported statements are operator assertions. No remote sync, settlement verification or sponsor payout exists.

Three clean contexts each received 290,455 encoded response-body bytes. At one, six and twelve monthly loads per thousand users the projected traffic is .290455, 1.742730 and 3.485460 decimal GB. [Bunny](https://bunny.net/pricing/) at USD .03/GB implies pooled costs .00871, .05228 and .10456, or USD 1 at the monthly minimum. [Pages static requests](https://developers.cloudflare.com/pages/functions/pricing/) and hosted scoring cost zero in this architecture. Excludes domain, staff, client energy, processing fees and network overhead. Revenue and prices are scenarios subject to change.

The notebook was run locally against a temporary replica of the expected mount layout. Nine code cells executed without cell errors and three exports matched byte for byte. Kernel versions and input hashes are in the outputs. Platform execution, public links, real payment reconciliation, shelter adoption and incremental funding remain unverified.
