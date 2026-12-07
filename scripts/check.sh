#!/usr/bin/env bash
# Compiles every solution. LeetCode code has no imports and uses helper
# classes (TreeNode, ListNode), so each file is compiled on its own with the
# common imports added and the helper classes from scripts/stubs.
set -euo pipefail
shopt -s nullglob

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
PRELUDE='import java.util.*; import java.util.function.*; import java.util.stream.*;'

count=0
failed=0
while IFS= read -r -d '' src; do
    dir="$WORK/$count"
    mkdir -p "$dir"
    name="$(grep -oE '^public (final )?class [A-Za-z0-9_]+' "$src" | awk '{print $NF}' || true)"
    { echo "$PRELUDE"; cat "$src"; } > "$dir/${name:-Solution}.java"
    cp "$ROOT"/scripts/stubs/*.java "$dir/"
    if ! javac -nowarn -d "$dir/out" "$dir"/*.java 2> "$dir/errors.txt"; then
        echo "FAIL ${src#"$ROOT"/}"
        cat "$dir/errors.txt"
        failed=$((failed + 1))
    fi
    count=$((count + 1))
done < <(find "$ROOT" -name '*.java' -not -path "$ROOT/scripts/*" -not -path "$ROOT/template/*" -print0)

echo "$count solution(s) checked, $failed failed."
[ "$failed" -eq 0 ]
