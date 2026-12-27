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
