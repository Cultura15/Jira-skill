---
name: verify
description: Verify the current change for a Jira ticket (@@PROJECT_KEY@@-n) - the project's compile, lint and test commands and the ticket's acceptance criteria; fixes problems and reports results.
argument-hint: "[@@PROJECT_KEY@@-n]"
---

# /verify

Ticket: **$ARGUMENTS** (default: the ticket being built in this session; none = just the uncommitted change).

Run the checks that apply. Fix what fails, re-run, and repeat until clean or blocked. Keep a short list of every check and its result: `/build` puts it in the Done comment.

## 1. Project checks
@@CHECKS@@

Success = every command exits with 0 and there are no *new* warnings in our own code. A check that can't run is "not run" with the reason, never a pass. Report passed/failed counts from the real output. Don't claim coverage a test doesn't give.

## 2. Add-ons
Read every other `.md` file in this skill's folder and do its checks when the change touches that part of the stack.

## 3. Integration points
Check that everything that has to agree with the change still does: registrations, config, routes, generated files, and every implementation of a changed interface.

## 4. Acceptance criteria
Go through the ticket's **Acceptance criteria** and tick what is proven, with evidence. Anything that needs a real device, a live service or a visual judgement stays **unverified**: turn it into numbered **Please test** steps for the owner.

## 5. Hand off
Report: checks run and results, criteria proven, test steps for the owner. Inside `/build`, continue with `/review`.
