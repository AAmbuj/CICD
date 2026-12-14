#!/usr/bin/env python3

import os
import pathlib
import shutil
import subprocess
import sys


def find_fetched_clang_tidy() -> str | None:
    roots = []
    runfiles_dir = os.environ.get("RUNFILES_DIR")
    if runfiles_dir:
        roots.append(pathlib.Path(runfiles_dir))
    roots.append(pathlib.Path(sys.argv[0] + ".runfiles"))

    for root in roots:
        # The repository directory name depends on the Bazel version (e.g. `+_repo_rules+...`).
        for candidate in sorted(root.glob("*clang_tidy_linux_amd64/file/downloaded")):
            return str(candidate)
    return None


def gcc_system_includes() -> list[str]:
    # An absolute path lets g++ locate cc1plus when PATH has relative entries (Bazel sandbox).
    gxx = shutil.which("g++") or "g++"
    command = [os.path.realpath(gxx) if os.path.isabs(gxx) else gxx, "-E", "-x", "c++", "-", "-v"]
    completed = subprocess.run(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        print(completed.stdout, file=sys.stderr)
        completed.check_returncode()

    lines = completed.stdout.splitlines()
    includes = []
    collecting = False
    for line in lines:
        if line.strip() == "#include <...> search starts here:":
            collecting = True
            continue
        if collecting and line.strip() == "End of search list.":
            break
        if collecting:
            include_dir = line.strip()
            if include_dir:
                includes.append(include_dir)
    return includes


def main() -> int:
    clang_tidy = find_fetched_clang_tidy()
    if clang_tidy is None:
        print("fetched clang-tidy binary not found in Bazel runfiles", file=sys.stderr)
        return 1

    # Bazel redefines __DATE__/__TIME__ for reproducible builds; not a source finding.
    extra_args = ["--extra-arg=-Wno-builtin-macro-redefined"]
    for include_dir in gcc_system_includes():
        extra_args.extend([
            "--extra-arg-before=-isystem",
            f"--extra-arg-before={include_dir}",
        ])

    command = [clang_tidy, *extra_args, *sys.argv[1:]]
    completed = subprocess.run(command)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
