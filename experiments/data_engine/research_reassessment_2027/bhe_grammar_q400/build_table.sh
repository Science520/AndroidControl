#!/bin/bash
source "$(dirname "$0")/env.sh"
T=$(mktemp -d "$P/texcheck.XXXXXXXX")
trap 'rm -rf -- "$T"' EXIT
tex="$B/../history_acl_v5/private/tex"
cp -a "$tex/cache" "$T/"
cp "$B/../history_acl_v9/paper/acl.sty" "$O"/{interaction.tex,interaction.pdf} "$T/"
cd "$T"
cat > preview.tex <<'TEX'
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
\input{interaction}
\begin{figure*}[t]
\centering
\includegraphics[width=\linewidth]{interaction.pdf}
\caption{Demonstrated next-action agreement on 400 episodes. Horizontal offsets separate the two arms at the same decoder setting.}
\end{figure*}
\clearpage
\end{document}
TEX
export XDG_CACHE_HOME="$T/cache"
"$tex/tectonic" --only-cached --keep-logs preview.tex
if grep -E 'Overfull .box|Missing character' preview.log; then exit 2; fi
if [[ ! -e "$O/preview.pdf" ]]; then cp -n preview.pdf "$O/preview.pdf"; fi
