#!/usr/bin/env python3

import argparse
import os
import pathlib
import time
import shutil
import subprocess
import sys

from python.runfiles import runfiles


DEFAULT_EXCLUDED_TARGETS = (
    "-//components/calculator:calculator_service_unit_test",
)


def run(command: list[str], cwd: pathlib.Path) -> None:
    completed = subprocess.run(command, cwd=cwd)
    if completed.returncode != 0:
        raise SystemExit(completed.returncode)


def query_stdout(command: list[str], cwd: pathlib.Path) -> str:
    completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if completed.returncode != 0:
        if completed.stderr:
            print(completed.stderr, file=sys.stderr, end="")
        raise SystemExit(completed.returncode)
    return completed.stdout


def find_codeql_binary(rlocation_path: str) -> str | None:
    if rlocation_path:
        r = runfiles.Create()
        resolved = r.Rlocation(rlocation_path) if r else None
        if resolved and os.path.isfile(resolved):
            # The launcher locates the rest of the bundle relative to its real path.
            return os.path.realpath(resolved)
        return None
    return shutil.which("codeql")


def build_target_expression(target: str, include_tests: bool, cwd: pathlib.Path) -> str:
    if include_tests:
        return target

    target_patterns = target.split()
    positive_patterns = [pattern for pattern in target_patterns if not pattern.startswith("-")]
    negative_patterns = [pattern[1:] for pattern in target_patterns if pattern.startswith("-")]

    if not positive_patterns:
        print("At least one positive Bazel target pattern is required.", file=sys.stderr)
        raise SystemExit(1)

    base_query = f"set({' '.join(positive_patterns)})"
    filtered_query = base_query
    if negative_patterns:
        filtered_query = f"({filtered_query}) except set({' '.join(negative_patterns)})"

    for pattern in DEFAULT_EXCLUDED_TARGETS:
        excluded_target = pattern[1:] if pattern.startswith("-") else pattern
        if excluded_target not in negative_patterns:
            filtered_query = f"({filtered_query}) except set({excluded_target})"

    cpp_query = f'kind("cc_(binary|library) rule", {filtered_query})'
    resolved_targets = [
        line.strip()
        for line in query_stdout(["bazel", "query", cpp_query], cwd).splitlines()
        if line.strip()
    ]

    if not resolved_targets:
        print("No non-test C++ build targets matched the requested CodeQL scope.", file=sys.stderr)
        raise SystemExit(1)

    return " ".join(resolved_targets)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run CodeQL against Bazel targets and emit SARIF and CSV outputs.",
    )
    parser.add_argument("--target", default="//...", help="Bazel target pattern to analyze")
    parser.add_argument(
        "--include-tests",
        action="store_true",
        help="Include test targets in the CodeQL database build.",
    )
    parser.add_argument(
        "--db",
        default="codeql_db",
        help="Directory for the generated CodeQL database",
    )
    parser.add_argument(
        "--output-dir",
        default="codeql_results",
        help="Directory for analysis results",
    )
    parser.add_argument(
        "--codeql-rlocation",
        default="",
        help="Runfiles path of the bundled CodeQL launcher (set by the Bazel target); "
        "without it, `codeql` is looked up on PATH.",
    )
    args = parser.parse_args()

    repo_root = pathlib.Path(
        os.environ.get("BUILD_WORKSPACE_DIRECTORY") or pathlib.Path(__file__).resolve().parents[2]
    )
    codeql = find_codeql_binary(args.codeql_rlocation)
    if codeql is None:
        source = args.codeql_rlocation or "PATH"
        print(f"codeql binary not found (looked up: {source})", file=sys.stderr)
        return 1

    db_dir = repo_root / args.db
    out_dir = repo_root / args.output_dir
    sarif_output = out_dir / "codeql-results.sarif"
    csv_output = out_dir / "codeql-results.csv"
    if db_dir.exists():
        shutil.rmtree(db_dir)
    # Remove only stale results; other files (e.g. quality history) may share the directory.
    for stale in (sarif_output, csv_output):
        stale.unlink(missing_ok=True)
    db_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    force_rebuild_define = f"CODEQL_FORCE_REBUILD={int(time.time())}"
    target_expression = build_target_expression(args.target, args.include_tests, repo_root)
    build_command = (
        f"bazel --batch build --config=codeql --copt=-D{force_rebuild_define} "
        f"--cxxopt=-D{force_rebuild_define} {target_expression}"
    )
    run(
        [
            codeql,
            "database",
            "create",
            str(db_dir),
            "--language=cpp",
            f"--command={build_command}",
            "--overwrite",
        ],
        repo_root,
    )

    # Pinned: newer packs may need a newer CLI than the bundled one (2.63.0 fails on CLI 2.23.6).
    query_pack = "codeql/misra-cpp-coding-standards@2.62.0"

    # Download the MISRA pack if it is not already present in the CodeQL bundle.
    run([codeql, "pack", "download", query_pack], repo_root)

    run(
        [
            codeql,
            "database",
            "analyze",
            str(db_dir),
            query_pack,
            "--format=sarif-latest",
            f"--output={sarif_output}",
        ],
        repo_root,
    )
    run(
        [
            codeql,
            "database",
            "analyze",
            str(db_dir),
            query_pack,
            "--format=csv",
            f"--output={csv_output}",
        ],
        repo_root,
    )

    print(f"SARIF: {sarif_output}")
    print(f"CSV:   {csv_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())