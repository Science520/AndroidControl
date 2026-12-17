#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if command -v latexmk >/dev/null; then
  latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
elif command -v tectonic >/dev/null; then
  tectonic --keep-logs --keep-intermediates main.tex
elif test -x ../private/tex/tectonic; then
  export XDG_CACHE_HOME="$(cd ../private/tex && pwd)/cache"
  ../private/tex/tectonic --only-cached --keep-logs --keep-intermediates main.tex
else
  pdflatex -interaction=nonstopmode -halt-on-error main
  bibtex main
  pdflatex -interaction=nonstopmode -halt-on-error main
  pdflatex -interaction=nonstopmode -halt-on-error main
fi
