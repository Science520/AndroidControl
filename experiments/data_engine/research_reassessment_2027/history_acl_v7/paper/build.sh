#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if test -x ../../history_acl_v5/private/tex/tectonic; then
 export XDG_CACHE_HOME="$(cd ../../history_acl_v5/private/tex && pwd)/cache"
 ../../history_acl_v5/private/tex/tectonic --only-cached --keep-logs --keep-intermediates main.tex
elif command -v latexmk >/dev/null; then
 latexmk -pdf -halt-on-error -interaction=nonstopmode main.tex
else
 pdflatex -halt-on-error main
 bibtex main
 pdflatex -halt-on-error main
 pdflatex -halt-on-error main
fi
