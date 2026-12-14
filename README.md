# CICD

Small C++ calculator demonstrating Bazel, GitHub Actions, and quality checks.

## Prerequisites

- Linux x86-64 (the CodeQL bundle and Clang-Tidy binary are fetched for this platform).
- Host `g++` and `gcov` (C++17 toolchain and coverage data for the dashboard).
- `lcov` (only for `genhtml` HTML coverage reports).
- Network access on the first build to fetch Bazel modules, Clang-Tidy, and CodeQL.

## Build and verify

```bash
bazel build //...
bazel test //:project_checks   # unit tests, traceability verdicts, Clang-Tidy
bazel test //:safety_sentinel  # requirements, architecture, traceability, skill sync
bazel run //:calculator
bazel coverage //:calculator_test
```

`//:project_checks` fails on Clang-Tidy findings (`WarningsAsErrors: '*'` in
`.clang-tidy`). Run only the linter with `bazel test //:clang_tidy`.

After intentionally changing traced tests, refresh the committed coverage lock
and review the diff:

```bash
bazel run //components/calculator:CalculatorComponent.update
```

## Quality reports

```bash
bazel run //quality:CodeQL                # MISRA C++ analysis → codeql_results/
./scripts/run-quality.sh [--no-serve]     # Clang-Tidy + CodeQL + coverage → dashboard
```

Build or preview the SEooC documentation (requirements, architecture,
traceability, and the coverage/Clang-Tidy dashboard under Checklists):

```bash
bazel build //components/calculator:CalculatorElement_doc
bazel run //components/calculator:CalculatorElement.serve
```

## Layout

```text
applications/calculator/       CLI entry point
bazel/toolchains/              Workspace toolchain registration
components/calculator/
  include/calculator/          Public C++ API
  src/                         Implementation
  tests/unit/                  Unit tests with requirement tracing
  doc/                         Requirements, design, verification, safety status
quality/                       Clang-Tidy, CodeQL, coverage, dashboard
.github/workflows/             CI and Pages publication
```

## Conventions

- Paths, C++ filenames, and Bazel utility targets: `lower_snake_case`.
- C++ namespaces, parameters, and locals: `lower_snake_case`.
- C++ types and functions: `PascalCase`; private members end in `_`.
- Headers: `.h`; implementations: `.cc`; unit tests: `*_unit_test.cc`.
- Requirement IDs: stable prefixes such as `ASR_001` and `COMP_001`.

The calculator SCORE element is `QM` at `development` maturity. This learning
example is not a safety case or a certification claim. See
`components/calculator/doc/safety_analysis/README.md`.

## CI pipeline

[Bazel CI](.github/workflows/bazel-ci.yml) invokes seven reusable workflows for
pull requests, main-branch pushes, and manual runs. Each check has a dedicated
workflow file under `.github/workflows/` and is also reused by the daily
[nightly orchestrator](.github/workflows/nightly-quality.yml). See the
[workflow guide](.github/workflows/README.md) for a full walkthrough:

| Job | Scope | Depends on |
| --- | --- | --- |
| CodeQL | C++ security-extended queries and Code Scanning SARIF | None |
| Clang-Tidy | C++ lint and static analysis | None |
| Code Coverage | All functional tests, LCOV, HTML, and job summary | Full Project Build |
| Safety Sentinel | Trivy security checks and SCORE compliance verdicts | None |
| Full Project Build | Entire workspace and documentation, fresh compilation | None |
| Formatting (Clang-Format & Buildifier) | All tracked C/C++ and Bazel sources | None |
| Test Suite | All functional tests and application smoke test | Full Project Build |

The five independent jobs start in parallel; tests and coverage run in parallel
after a successful build. Each runner has its own Bazel output tree. Bazelisk and
repository downloads are cached; lint, safety, test, and coverage jobs have
separate action caches. The full build and CodeQL deliberately bypass compiled
action caches, ensuring fresh compilation and CodeQL extraction respectively.
Failed checks remain failures; diagnostics are uploaded even when a check fails.
Superseded pull-request runs are cancelled, and Bazel stops on the first failure.

Functional tests are discovered with a Bazel query, excluding the Clang-Tidy and
Safety Sentinel suites, so new unit and integration test targets are included
automatically.
Safety Sentinel checks dependency lock consistency, scans supported dependency
manifests (currently Python), secrets, and security misconfigurations, and fails
on HIGH/CRITICAL Trivy findings. Trivy does not scan Bazel module versions for
CVEs; Bazel lock validation is not a vulnerability assessment. SCORE verdicts
cover requirements, architecture, test traceability, and skill synchronization,
with the repository's existing development-maturity enforcement. They do not
constitute certification. Documentation generation can also execute transitive
SCORE evidence actions, including lint and coverage, as required by its rules.

Tools are pinned to clang-format 19 (Google style), Buildifier 10.3.0, and
Trivy 0.77.0.
The nightly workflow downloads the seven check artifacts and generates a
consolidated dashboard with SARIF security findings, Clang-Tidy diagnostics,
sanitized Safety Sentinel findings, coverage, and each check's result. It
continues to publish the dashboard when a check fails, showing failed, skipped,
and unavailable results rather than treating missing reports as clean. Trend
history is retained using GitHub Actions cache. CodeQL alerts are published to
Code Scanning; blocking merges on alert severity requires repository rules.

[Documentation deployment](.github/workflows/deploy-docs.yml) is separate from
the seven CI checks. It only publishes the Pages artifact from a successful,
non-PR main-branch CI run. GitHub Pages must use the **GitHub Actions** source;
Code Scanning must be enabled (private repositories require the applicable
GitHub security entitlement).
