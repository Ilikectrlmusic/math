#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ../deliverables
typeset_doc(){
    local name=$1 engine=$2 target=$3 bib=$4
    "$engine" -halt-on-error -interaction=nonstopmode "$name.tex" >"$name.run"
    if [[ "$bib" == 1 ]]; then
        bibtex "$name" >"$name.bibrun"
        "$engine" -halt-on-error -interaction=nonstopmode "$name.tex" >"$name.run"
    fi
    "$engine" -halt-on-error -interaction=nonstopmode "$name.tex" >"$name.run"
    if grep -E '^!|^Missing character|^Overfull|^LaTeX Warning.*undefined|^Package.*Warning.*undefined' "$name.log";then exit 1;fi
    grep 'Output written' "$name.log"
    if [[ "$target" != internal ]];then cp "$name.pdf" "../deliverables/$target.pdf";fi
}
typeset_doc ieee pdflatex '00_IEEE_Manuscript' 1
typeset_doc brief xelatex '01_研究成果简报' 0
typeset_doc zh xelatex '02_研究论文初稿' 1
typeset_doc results xelatex '03_实验结果与图表' 0
typeset_doc proof xelatex '04_理论推导与证明' 0
typeset_doc background_literature xelatex internal 1
typeset_doc search xelatex '05_文献调研与创新性分析' 1
