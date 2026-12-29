# Restore daily collection and assembly alarms

## Context

A2 and A3 used unpublished custom metrics. Across 59 days of hourly samples the collector had activity every morning. The assembly success signal distinguished the 13 failed mornings in December from both the previous successful period and a controlled recovery.

## Plan

1. Use one observed standard signal per alarm. Require a complete absence over 27 hourly periods so normal daily variation and daylight changes do not trigger false positives.
2. Test sparse data, failures, grace periods, successful fallback and recovery. Run package checks against the existing December 29 build.
3. Keep every live code reference. Inspect the processed change set and update only the two existing alarms. Verify actual configuration, activity, routing and unchanged artifacts.

## Execution Log

- Isolated branch from 171b36b. Recorded real activity and old alarm inputs. The deployment record is held separately in the authorized Career Factory run.
- No new metric, schedule, permission or subscriber. Existing A7 continues to cover immediate workflow failure.

## Follow-ups

- Check the next unattended schedule. These heartbeats cannot prove complete coverage or receipt of email.
