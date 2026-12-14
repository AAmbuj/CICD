# GitHub Actions Workflows

This folder contains the CI/CD pipeline for the project. Each quality check
lives in **its own reusable workflow** (`on: workflow_call`). Two orchestrators
run the same checks: one on every push/PR and one every night. A third
workflow deploys the documentation.

```text
.github/workflows/
├── bazel-ci.yml          Orchestrator: push / pull_request / manual
├── nightly-quality.yml   Orchestrator: daily 03:00 UTC + dashboard
├── deploy-docs.yml       GitHub Pages deployment after successful main CI
│
├── codeql.yml            1. CodeQL
├── clang-tidy.yml        2. Clang-Tidy
├── code-coverage.yml     3. Code Coverage
├── safety-sentinel.yml   4. Safety Sentinel
├── full-build.yml        5. Full Project Build
├── formatting.yml        6. Formatting (Clang-Format & Buildifier)
└── test-suite.yml        7. Test Suite
```

---

## 1. How the pieces fit together

```text
                  ┌──────────────────────── bazel-ci.yml ────────────────────────┐
push / PR /       │                                                              │
manual  ────────► │  codeql   clang-tidy   formatting   safety-sentinel          │
                  │                                                              │
                  │  full-build ──┬──► test-suite                                │
                  │               └──► coverage                                  │
                  └──────────────────────────────┬───────────────────────────────┘
                                                 │ success on main (push)
                                                 ▼
                                          deploy-docs.yml ──► GitHub Pages

                  ┌───────────────────── nightly-quality.yml ────────────────────┐
cron 03:00 UTC /  │  same 7 checks, same dependencies                            │
manual  ────────► │                     │                                        │
                  │                     ▼  (always runs, even if checks fail)    │
                  │               dashboard ──► nightly-quality-dashboard        │
                  └──────────────────────────────────────────────────────────────┘
```

- **Reusable checks** hold the actual logic. Each check is defined only once.
- **Orchestrators** decide *when* checks run and in what order. They contain
  no build logic.
- **Dependencies:** `test-suite` and `coverage` start only after
  `full-build` succeeds. A broken build therefore fails early, and tests do not
  run on a tree that does not compile. The other five jobs have no dependencies
  and start in parallel.

---

## 2. Orchestrators

### `bazel-ci.yml` — Bazel CI

| Item        | Value |
|-------------|-------|
| Triggers    | `push` to `main`, `pull_request` to `main`, `workflow_dispatch` |
| Concurrency | `<workflow>-<ref>`; an older run is cancelled for pull requests only |
| Permissions | `contents: read`. CodeQL also gets `security-events: write`. |
| Purpose     | Gate merges. Every check must pass. |

### `nightly-quality.yml` — Nightly Quality Checks

| Item        | Value |
|-------------|-------|
| Triggers    | `schedule: '0 3 * * *'` (daily 03:00 UTC), `workflow_dispatch` |
| Concurrency | `nightly-quality-<ref>`; does not cancel a run in progress |
| Purpose     | Track quality trends and produce the consolidated Safety Sentinel dashboard |

The extra **`dashboard`** job:

1. Runs with `if: always() && !cancelled()`, so it still reports when checks
   fail or are skipped.
2. Restores `quality_history.json` from the Actions cache. This holds the trend
   history.
3. Downloads all `check-*` artifacts into `nightly-inputs/`.
4. Writes `run-statuses.json` from `needs.<job>.result`. Each value is
   `success`, `failure`, `cancelled`, or `skipped`.
5. Runs `bazel run //quality/dashboard:generate_dashboard`, which reads:
   - CodeQL SARIF: `check-codeql/`
   - Clang-Tidy reports: `check-clang-tidy/`
   - LCOV coverage: `check-coverage/coverage_results/coverage.dat`
   - Sanitized Trivy findings: `check-safety-sentinel/safety-security-report.json`
   - Job statuses and history
6. Saves the updated history to the cache. It uploads the
   **`nightly-quality-dashboard`** artifact (`dashboard.html` and
   `quality_history.json`, kept for 30 days) and writes a summary to the run
   page.

Missing inputs are shown as **unavailable**, not as clean.

### `deploy-docs.yml` — Deploy Documentation

- Trigger: `workflow_run` of **Bazel CI** on `main`.
- Runs only if that CI run **succeeded**, was **not** a pull request, and came
  from this repository rather than a fork.
- It downloads the `github-pages` artifact that `full-build.yml` produced in
  that CI run and deploys it to GitHub Pages.

---

## 3. Reusable check workflows

All checks run on `ubuntu-24.04` and use `actions/checkout@v4`. Bazel jobs use
`bazel-contrib/setup-bazel` with Bazelisk and repository caches. Most also use
a per-job disk cache.

| # | File | Job name | What it does | Bazel disk cache | Timeout |
|---|------|----------|--------------|------------------|---------|
| 1 | `codeql.yml` | CodeQL security analysis | Builds all `cc_*` targets under CodeQL tracing (`--config=codeql`, `security-extended` queries) and uploads SARIF to Code Scanning | none (forced rebuild so CodeQL sees every compile) | 45 min |
| 2 | `clang-tidy.yml` | C++ lint and static analysis | `bazel test //:clang_tidy`; collects reports with `scripts/collect-clang-tidy-reports.sh` | `ci-clang-tidy` | 30 min |
| 3 | `code-coverage.yml` | Generate test coverage | `bazel coverage` on all `cc/py/sh` tests; `lcov --summary` and `genhtml` HTML report | `ci-coverage` | 30 min |
| 4 | `safety-sentinel.yml` | Security, dependency and safety checks | `bazel mod graph --lockfile_mode=error`; Trivy fs scan (vuln, secret, misconfig; HIGH/CRITICAL fail); `bazel test //:safety_sentinel` (requirements, architecture, safety traceability); sanitizes Trivy JSON | `ci-safety-sentinel` | 45 min |
| 5 | `full-build.yml` | Build workspace and documentation from scratch | `bazel build //... //components/calculator:CalculatorElement_doc` with disk and remote cache disabled; on `main` pushes it also stages the Pages artifact | none (from scratch) | 45 min |
| 6 | `formatting.yml` | Clang-Format and Buildifier | `clang-format-19 --dry-run --Werror` on C/C++ files; `buildifier -mode=check` (v10.3.0) on Bazel files | none (no Bazel) | 10 min |
| 7 | `test-suite.yml` | Unit and integration tests | `bazel test` on all `cc/py/sh` tests; `bazel run //:calculator` smoke test | `ci-test-suite` | 30 min |

The functional test set is found dynamically:

```text
kind("(cc|py|sh)_test rule", //...)
  except tests(//:clang_tidy)
  except tests(//:safety_sentinel)
```

New tests are picked up automatically. Clang-Tidy and Safety Sentinel run only
in their dedicated jobs.

### Common step pattern

Every check ends with the same two steps. Both use `if: !cancelled()`, so they
also run after a failure:

1. **Record check status:** writes `check-result/status.json` with
   `{"status": "<job.status>"}`.
2. **Upload artifact `check-<name>`:** uploads the status file and the
   check's reports and test logs. Artifacts are kept for 14 days.

| Artifact | Contents |
|----------|----------|
| `check-codeql` | `codeql_results/*.sarif` |
| `check-clang-tidy` | `clang_tidy_results/`, test logs |
| `check-coverage` | `coverage_results/coverage.dat`, `summary.txt`, `coverage_html/`, test logs |
| `check-safety-sentinel` | `safety-security-report.json` (secrets removed), test logs/XML |
| `check-full-build` | status only |
| `check-formatting` | status only |
| `check-test-suite` | test logs/XML |

Because every check uploads at least `status.json`, the nightly dashboard can
always download a full set of artifacts.

---

## 4. Fail-fast behaviour

- Bazel runs with `--nokeep_going` and `--notest_keep_going`, so the first
  failure stops the job.
- `test-suite` and `coverage` are skipped when `full-build` fails.
- Pull request runs cancel superseded runs on the same branch. Nightly and
  `main` runs are never cancelled.
- Every job has a `timeout-minutes` limit, so a job cannot hang indefinitely.

---

## 5. Running the checks locally

| Check | Command |
|-------|---------|
| Full build | `bazel build //... //components/calculator:CalculatorElement_doc` |
| Tests | `bazel test $(bazel query 'kind("(cc\|py\|sh)_test rule", //...) except tests(//:clang_tidy) except tests(//:safety_sentinel)')` |
| Coverage | same query with `bazel coverage`, then `genhtml "$(bazel info output_path)/_coverage/_coverage_report.dat" -o coverage_html` |
| Clang-Tidy | `bazel test //:clang_tidy` |
| Safety Sentinel | `bazel mod graph --lockfile_mode=error && bazel test //:safety_sentinel` (plus `trivy fs --scanners vuln,secret,misconfig --severity HIGH,CRITICAL .`) |
| Formatting | `git ls-files -z '*.cpp' '*.h' '*.hpp' \| xargs -0 clang-format-19 --dry-run --Werror` and `git ls-files -z '*.bzl' '*.bazel' \| xargs -0 buildifier -mode=check` |
| Dashboard | `bazel run //quality/dashboard:generate_dashboard -- --help` |

To fix formatting, run `clang-format-19 -i` and `buildifier` (without
`-mode=check`) on the same files.

---

## 6. Extending the pipeline

**Add a new check**

1. Create `.github/workflows/<check>.yml` with `on: workflow_call:` and
   `permissions: contents: read`.
2. End it with the shared **Record check status** step and an upload step for
   artifact `check-<check>`.
3. Add a job that `uses: ./.github/workflows/<check>.yml` to **both**
   `bazel-ci.yml` and `nightly-quality.yml`. Add `needs: full-build` if the
   check needs a working build.
4. In `nightly-quality.yml`, add the job to the dashboard's `needs` list and to
   the statuses map in **Record check results**. If the dashboard should parse
   the check's report, extend `quality/dashboard/generate_dashboard.py`.

**Add new code or tests:** No workflow change is needed. Bazel query finds
new `cc/py/sh` tests and `//...` targets. The formatting job scans all files
tracked by git.

---

## 7. Required repository settings

- **Code Scanning** must be enabled for CodeQL SARIF uploads (`security-events: write`).
- **Pages:** set *Settings → Pages → Source* to **GitHub Actions**. The
  `github-pages` environment must allow deployments from `main`.
- **Actions** must be allowed to run the reusable workflows in this repository
  (the default setting).
