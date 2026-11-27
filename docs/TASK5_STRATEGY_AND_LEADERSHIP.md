# Task 5 – Strategy & Leadership

## Scenario 1: Velocity is dropping because of flaky automation (team of 4)

Goal: **restore trust in the suite fast, then stop flakiness coming back.**

1. **Contain (days 1–3).** Quarantine flaky tests with a marker into a separate non-blocking CI job, so the main pipeline is green and meaningful again. Don't delete them. Rank tests by failure rate and re-run time from CI history (JUnit/Allure); a small share of tests usually causes most of the noise.
2. **Find root causes (week 1–2).** Classify each test, because each cause has a different fix:
   - *Timing:* auto-waiting assertions instead of sleeps.
   - *Brittle locators:* `data-testid`, role locators, Page Objects.
   - *Shared data:* each test creates and cleans its own data (API setup).
   - *Order dependency:* random order and parallel runs to expose it.
   - *Unstable third parties:* mocks and contract tests.
   - *Real intermittent product bug:* log it as a defect.
3. **Organise the team.** One rotating "build cop" per sprint triages failures within 24 h. The other three take the top flaky tests as pointed sprint items, so the work counts in capacity. Pair on the hardest ones.
4. **Prevent recurrence.**
   - A new test must pass 20+ consecutive CI runs before it joins the blocking suite.
   - Review checklist: no `sleep`, no shared state, stable locators.
   - Retries only as a reporting aid; a pass-on-retry is still logged as flaky.
   - Push browser checks down to API/unit level where possible.
5. **Measure.** Pipeline pass rate above 95% within 2 sprints, quarantine trending to zero (max 2 sprints per test: fix or delete), velocity back to baseline.

## Scenario 2: Two critical bugs reported by the client after release

Order of priority: **fix for the client, understand why, change the process.** Blameless throughout.

1. **Immediate (hours).**
   - Triage with Dev, Product and Support: hotfix, rollback or feature-flag off.
   - Reproduce each bug and write a failing automated test first; it proves the fix and stays as a regression guard.
   - Run targeted regression plus a critical-path smoke test, verify in production, and keep the client updated.
2. **Root-cause analysis (within the week).** "5 Whys" per bug, deciding where it should have been caught: requirements gap, test-design gap (edge case, data, device), coverage/execution gap (skipped or flaky test), environment gap (staging ≠ production), or process gap (rushed regression, no impact analysis). Record actions with owners and due dates.
3. **Close the gaps (next 1–2 sprints).**
   - Automate the missing scenarios and run a risk-based review of similar areas, since bugs cluster.
   - Join refinement and three-amigos sessions so acceptance criteria include negative and edge cases.
   - Align staging with production (config, flags, production-like data).
   - Add release gates: automated smoke tests, regression sign-off, no open P1 failures.
   - Add production monitoring, post-deploy synthetic checks, canary or flag rollouts and a fast rollback.
4. **Follow up.** Track defect escape rate and severity per release, review RCA actions in the next two retros, and share lessons team-wide.
