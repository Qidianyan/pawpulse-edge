# Official starter evaluation plan

Freeze before fitting. Keep all 14,993 labelled rows. Use GroupKFold(5) by rescuer and remove training copies of nonempty normalised validation text. Never select hyperparameters or features by fold results. Compare train prevalence, log age + species and L2 logistic intake features including mixed sex and group size. Primary Brier, then ROC AUC, log loss, equal-width calibration, subgroups, paired cluster bootstrap, negative control. Aggregate breed and state coverage only. No text, media, location, breed, fees or treatment in risk scoring.

For 9,912 distinct photo IDs use seeded 5-fold row CV, mean vs ridge (alpha 10) and signed 8-bit slopes. Stress with identical 12-flag vectors held out as groups. Report RMSE, MAE, R², adjusted changes in score points with row bootstrap intervals. No causal or raw view claim. Never join the two datasets. Synthetic checkout and traffic experiments use no real payments. No raw rows, descriptions, IDs or label tables in exports.

## R2 amendment · before fitting the extension
The preceding six-field model is frozen as the paired reference and fallback.
Keep the same folds and purges. Add intake morphology only (fur length,
coarse primary breed class, second breed present), age bends and species
interactions to capture non-linear demand. No individual breed names or
learned group statistics. Test a regularised additive logit, with calibration
estimated only from further rescuer-disjoint predictions inside training if
needed. Compare Brier, AUC and equal-width ECE with paired rescuer bootstrap
intervals at fixed predictions. Show per-fold metrics, tail behaviour, a
shuffled control and separate performance without the optional fields.
Aim for combined JSON under 2 KiB. All development uses historical data
already inspected by the project. Report exploratory changes separately.
No remote submission or deployment in local validation.

## R5 development plan

Retain R4 as the paired control and missing-colour fallback. Explore colour,
age bands, morphology and species interactions, compact nonlinear fits, and
separately measure geographic sensitivity if necessary. No listing exposure,
media counts, treatment updates, free text, identity or outcome proxies.
Use the same folds, purge and inner calibration. Compare pooled AUC, Brier,
log loss, calibration, top fifth with ties and fixed-prediction intervals
resampling rescuers. Shuffle training labels. Report any selection on these
folds as development, never as independent confirmation.

For images use actual training JPEG pixels only. Group visually similar
thumbnails before five-fold validation, without target information. Measure
RMSE against each training mean with paired group bootstrap and a training
shuffle. Use image-only composition proxies for optional suggestions. No
joining the two tasks, inferring donation effects or image-based triage.

### R5 development record after exploratory inspection

Compared spline logits, colour and morphology interactions, a region ablation and shallow histogram boosting. Chose a 103-term block-quantised logit with an opt-in region, common coat and breed categories and no frequencies or target encodings. Region is an explicit change from R2. Use the geographic slices to monitor access bias. The paired bootstrap holds the outer predictions fixed. Its intervals omit the effects of inspecting candidate results and refitting.

The visual design uses 42 continuous or binary statistics and squared standardised terms, ridge penalty 1,800 and clipped z-scores. The preliminary model was checked on a subset while downloading. For the full evaluation, define groups by connected components of 64-bit difference hashes at Hamming distance up to five. The photos lack rescuer keys. The grouping controls one type of visual duplication. It cannot certify distinct animals or photographers.
