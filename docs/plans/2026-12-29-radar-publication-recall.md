# Restore report publication and US remote recall

## Context

Both report tasks reject names from discovery admission diagnostics. Mixed-location remote jobs can be excluded despite US eligibility. The November deployment included a Form D correction outside the previous branch tip.

## Plan

- [x] Reconcile the live source and replay both failures with offline inputs.
- [x] Preserve source text at the publication boundary, reject unsupported claims, and isolate an unsafe optional diagnostic in degraded mode.
- [ ] Test explicit and uncertain US remote locations through screening and scoring alongside hard exclusions.
- [ ] Verify the suite, policy, fresh SAM build, rollback and complete, partial and degraded outputs.

## Execution Log

- Work from 7867801 in an isolated checkout. Deployment is a separate gated action. Preserve existing delivery markers, sources, permissions and infrastructure.

- November source restored in 6178ae4. A fresh build constrained to the six deployed dependency versions matched every one of the 652 live ZIP entries. Unconstrained builds would silently upgrade four dependencies.
- Replayed both failures at the production offsets. Commerz Real AG, Real Chemistry and Real REMAX Group were absent from the prior exemption set. Admit employer names only into their own typed JSON and preview fields. Guard generated policy and event language independently and mark a withheld diagnostic in degraded mode.

## Follow-ups

- Production verification belongs to the December 29 Career Factory release record. Check digest delivery and alert coverage there.
