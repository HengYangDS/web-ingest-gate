# Design

## Context

`docs/decisions/` holds the accepted decision records and its `README.md` indexes them. The
committee report (2026-12-26), the contract enforcement (DR-0007) and the consumer pilot are
already recorded in code, evidence and local evidence; the continuation condition had no
repository record.

## Goals / Non-Goals

Goals: one decision record states the conditional status, the review date and the criteria, and
the index and changelog point to it.
Non-goals: no product change, no new workload, no reminder mechanism.

## Decisions

- Put the condition in a decision record because it is a lasting ruling about the repository's
  status and its revisit date; the draft criteria and facts stay in the project's local evidence.
- State that no scheduled task is created; the record itself carries the review date.

## Risks / Trade-offs

- The record is read only when someone looks at the decisions index or searches for the date;
  no mechanism can force the reading without a reminder.
