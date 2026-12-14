"""Run gcc-instrumented tests inside a Bazel action and write an LCOV report."""

import argparse
import gzip
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

_COMPILED_SUFFIXES = (".c", ".cc", ".cpp", ".cxx")


def _execroot_relative(path: pathlib.Path) -> str | None:
    parts = path.parts
    if "bazel-out" not in parts:
        return None
    return str(pathlib.Path(*parts[parts.index("bazel-out"):]))


def _run_test(test: str, gcda_dir: pathlib.Path, test_tmpdir: pathlib.Path) -> None:
    test_tmpdir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GCOV_PREFIX=str(gcda_dir), GCOV_PREFIX_STRIP="0")
    env.setdefault("TEST_TMPDIR", str(test_tmpdir))
    result = subprocess.run([test], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        raise SystemExit(f"test failed: {test}")


def _gcov_json(gcov: str, gcno_files: list[str], gcda_dir: pathlib.Path, work: pathlib.Path) -> list[dict]:
    gcda_by_rel = {}
    for gcda in gcda_dir.rglob("*.gcda"):
        rel = _execroot_relative(gcda)
        if rel:
            gcda_by_rel[rel] = gcda

    reports = []
    for gcno in gcno_files:
        stage = work / pathlib.Path(gcno).parent
        stage.mkdir(parents=True, exist_ok=True)
        shutil.copy(gcno, stage)
        # Without a .gcda the object never ran; gcov then reports all its lines as unexecuted.
        gcda = gcda_by_rel.get(gcno[: -len(".gcno")] + ".gcda")
        if gcda is not None:
            shutil.copy(gcda, stage)
        subprocess.run(
            [gcov, "--json-format", "--branch-probabilities", "--object-directory", str(stage),
             str(stage / pathlib.Path(gcno).name)],
            cwd=work, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # Reports are named after the object basename; consume them before the next run.
        for report in work.glob("*.gcov.json.gz"):
            with gzip.open(report, "rt", encoding="utf-8") as fh:
                reports.append(json.load(fh))
            report.unlink()
    return reports


def _merge(reports: list[dict], sources: set[str]) -> dict:
    files: dict[str, dict] = {}
    for report in reports:
        for entry in report.get("files", []):
            name = entry["file"]
            if name not in sources:
                continue
            data = files.setdefault(name, {"lines": {}, "functions": {}, "branches": {}})
            for line in entry.get("lines", []):
                number = line["line_number"]
                data["lines"][number] = data["lines"].get(number, 0) + line["count"]
                for index, branch in enumerate(line.get("branches", [])):
                    key = (number, index)
                    data["branches"][key] = data["branches"].get(key, 0) + branch["count"]
            for function in entry.get("functions", []):
                key = (function["start_line"], function["name"])
                data["functions"][key] = data["functions"].get(key, 0) + function["execution_count"]
    return files


def _write_lcov(files: dict, output: pathlib.Path) -> None:
    lines = []
    for name in sorted(files):
        data = files[name]
        lines += ["TN:", f"SF:{name}"]
        for (start, function), _ in sorted(data["functions"].items()):
            lines.append(f"FN:{start},{function}")
        for (_, function), count in sorted(data["functions"].items()):
            lines.append(f"FNDA:{count},{function}")
        lines += [f"FNF:{len(data['functions'])}",
                  f"FNH:{sum(1 for c in data['functions'].values() if c)}"]
        for (number, index), count in sorted(data["branches"].items()):
            lines.append(f"BRDA:{number},0,{index},{count}")
        lines += [f"BRF:{len(data['branches'])}",
                  f"BRH:{sum(1 for c in data['branches'].values() if c)}"]
        for number, count in sorted(data["lines"].items()):
            lines.append(f"DA:{number},{count}")
        lines += [f"LF:{len(data['lines'])}",
                  f"LH:{sum(1 for c in data['lines'].values() if c)}",
                  "end_of_record"]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gcov", default="gcov")
    parser.add_argument("--output", required=True)
    parser.add_argument("--test", action="append", default=[])
    parser.add_argument("--gcno", action="append", default=[])
    parser.add_argument("--source", action="append", default=[])
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        gcda_dir = pathlib.Path(tmp, "gcda")
        work = pathlib.Path(tmp, "work")
        work.mkdir()
        for index, test in enumerate(args.test):
            _run_test(os.path.abspath(test), gcda_dir, pathlib.Path(tmp, "test_tmp", str(index)))
        reports = _gcov_json(args.gcov, args.gcno, gcda_dir, work)
    files = _merge(reports, set(args.source))
    missing = sorted(s for s in args.source
                     if s.endswith(_COMPILED_SUFFIXES) and s not in files)
    if missing:
        raise SystemExit("no coverage data for instrumented sources: " + ", ".join(missing))
    _write_lcov(files, pathlib.Path(args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
