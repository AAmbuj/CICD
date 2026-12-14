#!/usr/bin/env bash
# Copy Clang-Tidy lint outputs (*.out and their *.out.exit_code) from bazel-bin into a
# fresh directory for the quality dashboard. Paths are preserved so reports of
# equally named sources do not overwrite each other.
#
# Usage: scripts/collect-clang-tidy-reports.sh [output_dir]   (default: clang_tidy_results)

set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

OUT_DIR="${1:-clang_tidy_results}"
rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

# -type f skips runfiles and dashboard copies, which are symlinks to these files.
find bazel-bin/ -type f \
  \( -name '*.AspectRulesLintClangTidy.out' -o -name '*.AspectRulesLintClangTidy.out.exit_code' \) \
  -exec cp --parents {} "$OUT_DIR"/ \;

echo "Collected $(find "$OUT_DIR" -name '*.AspectRulesLintClangTidy.out' | wc -l) Clang-Tidy report(s) into $OUT_DIR"
