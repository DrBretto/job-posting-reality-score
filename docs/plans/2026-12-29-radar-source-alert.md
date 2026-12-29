# Feed the existing source warning alarm

## Context

The report displays coverage holds, but A6 has had no samples for them. Its existing condition is a daily sum of JPRS/SourceSuspect greater than zero. Collection and assembly already have separate checks.

## Plan

1. Done. Verified A6's deployed metric contract and the price of one standard series.
2. Done. Count distinct, current, confirmed sources with a coverage hold on first report publication. Send a single aggregate through the existing Lambda log. Keep diagnostics out of report and delivery control flow.
3. Done. Exercise replay, stale data, partial collection, empty days and log failures. Compare a captured report offline and check the exact package delta.
4. Review the narrow deployment and its rollback. Verify the actual function and alarm without invoking production.

## Execution Log

- Started from the deployed heartbeat revision e321001 after verifying its publication repair ancestry.
- The existing standard Lambda log can carry a single metric using one empty dimension set. No API call, extra permissions or changes to the alarm are required.
- The isolated suite passed all 769 tests. Offline delivery and its replay gave one metric line and one stub send. Two observed holds produced a count of two. Removing the holds produced zero.
- The regional first-tier charge for a full custom metric month is $0.30. The operating model stays below $5 without credits. Retain the original package and change only the report function.

## Follow-ups

- Check the first scheduled metric point and the next natural positive event without injecting samples.
