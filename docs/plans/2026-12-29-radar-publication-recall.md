# Restore report publication and US remote recall

## Context

Both report tasks reject names from discovery admission diagnostics. Mixed-location remote jobs can be excluded despite US eligibility. The November deployment included a Form D correction outside the previous branch tip.

## Plan

- [x] Reconcile the live source and replay both failures with offline inputs.
- [x] Preserve source text at the publication boundary, reject unsupported claims, and isolate an unsafe optional diagnostic in degraded mode.
- [x] Test explicit and uncertain US remote locations through screening and scoring alongside hard exclusions.
- [x] Verify focused tests, policy, SAM lint, rollback and complete, partial and degraded outputs.
- [x] Run the release checks against the live baseline. See the independent release record for results and status.

## Execution Log

- Work from 7867801 in an isolated checkout. Deployment is a separate gated action. Preserve existing delivery markers, sources, permissions and infrastructure.

- November source restored in 6178ae4. A fresh build constrained to the six deployed dependency versions matched every one of the 652 live ZIP entries. Unconstrained builds would silently upgrade four dependencies.
- Replayed both failures at the production offsets. Commerz Real AG, Real Chemistry and Real REMAX Group were absent from the prior exemption set. Admit employer names only into their own typed JSON and preview fields. Guard generated policy and event language independently and mark a withheld diagnostic in degraded mode.

- Reconciled the November 17 Boston work-travel exclusion. The updated source hashes also cover Amazon candidate facts and search priorities. No rule mapping or calibration changed. Location checks now share primary and secondary country evidence with scoring. Explicit US options, broad regions, exclusions and required attendance have distinct outcomes.
- On December 29 inputs all 5,454 were evaluated in full, with 340 retained. Three below-threshold roles warranted separate regional checks, including the original HN example. The partial and fresh fallback both accounted for every unevaluated ID. The latter withheld an injected unsafe diagnostic, and a local same-day retry sent no second digest.
- The final package comparison and production checkpoint are recorded separately in the parent release evidence because a plan edit also changes this repository's SAM package.

## Follow-ups

- Production verification belongs to the December 29 Career Factory release record. Check digest delivery and alert coverage there.
