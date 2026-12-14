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
