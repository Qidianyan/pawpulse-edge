# PawPulse Edge | Share a care bill, follow the money

A rescuer has RM 39 left to cover and time for two calls. Which case could use outreach, how little can someone contribute, and which promises have actually cleared? PawPulse Edge keeps those questions separate. It runs in a browser on a static host. A volunteer can bring a new photo, set care costs, review a historical estimate and share a card without opening an account.

## Try it with a fresh case

Choose **Start with a photo**. Enter public details with permission, select coat length, primary breed group and whether a second breed is listed if recorded, then add RM 39 for medical care and save. The studio puts open plans first and sorts them by estimated long-stay risk. Inspect the signed contributions and exercise judgment. The estimate never sets the budget or determines access to care. Kopi is a fictional practice case isolated from the pledge ledger. Café in the video is another practice input using licensed editorial photography.

Choose **Create fundraising card**. A RM 5 pledge reduces the open balance to RM 34. Undo restores the amount. Send the snapshot by link or file. A supporter can send back a code for a specific expense. The organiser checks the sender and accepts it once. The card offers RM 5, 15, 35 or the gap, caps each choice at the remainder and removes duplicates. Someone who cannot cover the bill can still close a small item.

Pledges record intent. For actual gifts, a shelter would supply its own verified payment channel and match references against its provider. Export the register and import only matched MYR rows. A currency mismatch fails, duplicate imports leave totals unchanged and refunds reopen needs. A statement comes from the operator and cannot authenticate itself. No card is charged, sponsor invoiced or payment confirmed by this demo. A separate SPCA Selangor link supports its general fund. We claim no affiliation or campaign credit.

## What drives the queue

We used all 14,993 labelled profiles in [Adoption Prediction](https://www.kaggle.com/competitions/petfinder-adoption-prediction/data). There were 4,197 listings without adoption within 100 days (AdoptionSpeed 4). We split by 5,595 rescuer IDs using five-fold GroupKFold. Every record was held out once. No rescuer crossed a split. We also removed training copies of nonempty normalized validation descriptions.

A volunteer with time to review a fifth of the queue would find **54.05%** long stays among the highest scores, versus 43.25% with six fields and 27.99% in the full sample. This retrospective comparison includes ties. It cannot tell us how many adoptions a call would change.

The six-field model uses age, species, sex, expected adult size, health and quantity. The extended model adds coat length, a broad breed category and presence of a second breed. Bends at 2, 6 and 12 months let age effects change as pets mature. Interactions let dogs and cats differ. We excluded names, IDs, descriptions, media counts, fees, location, colour and treatment. No revision timestamps establish that all fields were frozen at intake.

| Pooled out-of-fold estimates | ROC AUC | Brier ↓ | Log loss ↓ | ECE ↓ |
|---|---:|---:|---:|---:|
| Training prevalence | .46233 | .20200 | .59395 | .00359 |
| Age and species | .63791 | .19510 | .57588 | .03222 |
| Six-field INT8 | .66515 | .18844 | .55917 | .01217 |
| Extended INT8 before calibration | .71779 | .17713 | .53229 | .01075 |
| Extended INT8 in the browser | **.71787** | **.17692** | **.53182** | **.00649** |

Prevalence ties within each fold. Different class mixes explain its pooled AUC below .5. Calibration error averages absolute gaps in ten equal-width probability bins. A constant can score well there while providing no ranking.

Inside each training fold we repeated grouped splitting and text removal five ways. The resulting held-out logits trained a monotone correction with a separate slope above 50% risk. Each fit chose its own quantisation scale using training inputs. Permuting only training labels gave AUC .49596. We explored model variants on these folds. The results describe development data.

Across 500 paired rescuer resamples the 95% intervals for changes from six fields were +.04278 to +.06151 for AUC and −.01405 to −.00921 for Brier. The ECE interval crossed zero. These intervals fix predictions and exclude refitting and selection uncertainty. The worst fold had ECE .05625. Among 243 seniors, average risk and outcomes were both near 35%, yet ECE reached .0708. High scores and seniors prompt manual review. Breed labels may reflect historical preferences. Never withhold help on that basis.

If any optional fact is unknown, the app uses six fields. A sensitivity check assigning optional details to roughly half the rescuers gave AUC .68830 and ECE .01438. Check coverage and calibration by shelter before relying on a mixed queue.

## What a better photograph can and cannot promise

We separately evaluated 9,912 [Pawpularity](https://www.kaggle.com/competitions/petfinder-pawpularity-score/data) photos. Volunteers mark twelve composition traits manually. A ridge model shows one change at a time in normalized popularity points. No rescuer key exists here. Five seeded folds by unique photo row gave RMSE 20.5946 against 20.5942 for the training mean. Holding out entire flag combinations also failed to improve RMSE.

Removing blur corresponded to +3.63 points in the fitted model. Near framing gave +0.46 and clearing occlusion +0.06, both with intervals spanning zero. Visible eyes gave −2.39, a warning about correlated features. We recommend clear, honest pictures and never reward hiding eyes. These associations cannot quantify extra views. Photo scores never change the queue or donations.

## Funding and abuse evidence

Historical descriptions had a median of 44 Latin-alphanumeric tokens. The product compares a draft with that distribution and suggests specific next steps. The notebook uses real text statistics with explicitly simulated needs and visitor responses. The best of three ask caps by synthetic proceeds changed from RM 35 to RM 15 as assumed price sensitivity increased. We keep the choice with supporters.

The daily challenge invites matching pledges. Local image hashes catch repeats. Rapid retries are blocked. A synthetic traffic stress test caught 74.09% of simulated bots and flagged 0.046% of simulated legitimate events. Those values depend on invented traffic distributions. Clearing storage or changing devices defeats local history. A sponsor pilot would need cross-device review, a capped budget and independently verified payments. Votes alone release nothing.

## Cost per 1,000 monthly users

The extended model, fallback, composition model and text quartiles fit in 1,485 bytes of compact JSON. Slopes use signed 8-bit integers, with floating arithmetic and calibration. Offline Chromium matched Python within 10⁻¹² across all 14,993 profiles for both paths. On a local arm64 Mac the median and p95 of batch means were 0.107 and 0.121 microseconds per risk and photo pair. Switching profiles took 26.7 ms at p95 in a mobile viewport.

Three cold loads each transferred 290,455 encoded body bytes. Six such loads per user imply 1.743 GB. Hosted inference costs USD 0. [Cloudflare Pages static requests](https://developers.cloudflare.com/pages/functions/pricing/) are free. At [Bunny Asia rates](https://bunny.net/pricing/), projected pooled delivery costs USD 0.0523 or USD 1 with a dedicated monthly minimum. This excludes protocol overhead, domains, labour and payment fees. We have no production bill.

Owners can try a poster and calendar and reserve a proposed USD 2.99 pass locally. At five purchases per thousand, proposed gross proceeds are USD 14.95, with USD 12.70 for the shelter and USD 2.25 for operations before expenses. Zero purchases yield zero funds. These are scenarios. No revenue was observed.

A consenting pilot would randomise eligible visitors between a fixed ask and capped choices, track independently settled gifts net of refunds per visitor, and monitor complaints, duplicate references and coverage for older pets. No live PetFinder requests or listing copies are needed.
