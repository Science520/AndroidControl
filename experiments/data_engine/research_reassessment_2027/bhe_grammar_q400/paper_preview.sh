#!/bin/bash
source "$(dirname "$0")/env.sh"
T=$(mktemp -d "$P/paper.XXXXXXXX")
trap 'rm -rf -- "$T"' EXIT
tex="$B/../history_acl_v5/private/tex"
cp -a "$tex/cache" "$T/"
cp "$B/../history_acl_v9/paper/acl.sty" "$O"/{interaction.tex,interaction.pdf,acl_draft.tex} "$T/"
cd "$T"
cat > results.tex <<'TEX'
\documentclass[11pt]{article}
\usepackage{acl}
\usepackage{times,latexsym}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{graphicx,booktabs,amsmath,amssymb,microtype,inconsolata}
\DeclareMathSizes{10.95}{10.95}{8}{7}
\DeclareMathSizes{10}{10}{7}{7}
\DeclareMathSizes{8}{8}{7}{7}
\DeclareMathSizes{9}{8}{7}{7}
\DeclareMathSizes{7}{8}{7}{7}
\begin{document}
\onecolumn
\begin{center}
{\Large\bfseries Does history editing still help under an open grammar?}\\[4pt]
{\small AndroidControl Q400 \quad / \quad 64,000 paired predictions \quad / \quad 30 December 2026}
\end{center}
\noindent\includegraphics[width=\linewidth]{interaction.pdf}
\begingroup\makeatletter\def\@captype{table}\makeatother
\begin{center}
\input{body}
\end{center}
\endgroup
\input{acl_draft}
\end{document}
TEX
sed '1d;$d' interaction.tex > body.tex
export XDG_CACHE_HOME="$T/cache"
"$tex/tectonic" --only-cached --keep-logs results.tex
if grep -E 'Overfull .box|Missing character' results.log; then exit 2; fi
"$CY" -B -c 'import fitz; d=fitz.open("results.pdf"); assert len(d)==1 and "Limitations" in d[0].get_text()'
if [[ ! -e "$O/results.pdf" ]]; then cp -n results.pdf "$O/results.pdf"; fi
