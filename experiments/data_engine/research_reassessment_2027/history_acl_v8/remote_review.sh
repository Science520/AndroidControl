#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
dir=$PWD
stage=$1
case $stage in
 A) file=v7_reanalysis.md;;
 B) file=STAGE_B.md;;
 C) file=REPORT8.md;;
 D) file=FINAL8.md;;
 *) exit 1;;
esac
cd "$dir/private/review"
exec >> "$stage.log" 2>&1
trap 'echo "$?" > "$stage.exit"' EXIT
date -u
{ echo 'Review the following public aggregate research report for statistical overclaims. Return a short independent editorial note in Chinese. Only use the text below. No tools, files, networks, code, or system changes. Do not propose new runs. This is a detached read-only quality check.';cat "$dir/$file"; } | timeout 420 codex exec --ephemeral --skip-git-repo-check --sandbox read-only -o "$stage.md" -
