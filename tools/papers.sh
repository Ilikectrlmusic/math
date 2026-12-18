#!/usr/bin/env bash
# Build in a new directory. No source files, logs or distributed PDFs are replaced.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
root=$PWD
usage() {
    echo 'Usage: bash tools/papers.sh [all|orders|inertial|universal|relay|networks|dwell|motion [base|network|latency|roundtrip|causal|topology|pressure|chain|all]]' >&2
    exit 2
}
(( $# <= 2 )) || usage
[[ $# -lt 2 || $1 == motion ]] || usage
command -v tectonic >/dev/null || { echo 'Tectonic is required (tested with 0.15.0).' >&2; exit 1; }
mkdir -p replay
dest=$(mktemp -d "$root/replay/papers-XXXXXXXX")
echo "Build directory: $dest"
flags=(--keep-logs -r 3)
if [[ ${CACHED_ONLY:-0} == 1 ]]; then flags+=(-C); fi
run_tex() {
    local d=$1 doc=$2
    echo "Typesetting $d/$doc"
    (
      cd "$dest/work/$d"
      if ! tectonic "${flags[@]}" "$doc.tex" >"$doc.build.txt" 2>&1; then
          tail -n 20 "$doc.build.txt" >&2
          exit 1
      fi
      test -s "$doc.pdf"
      if grep -E '^Missing character:|LaTeX Warning: (Reference|Citation)|[Tt]here were undefined|multiply defined' "$doc.log"; then
          echo "See $PWD/$doc.log" >&2
          exit 1
      fi
      grep -E '^Overfull|^Output written' "$doc.log" || true
      if [[ $doc != background_literature ]]; then cp -- "$doc.pdf" "$dest/pdf/$d/"; fi
    )
}
project() {
    local d=$1 input=$2 extra doc
    shift 2
    mkdir -p "$dest/pdf/$d" "$dest/work/$d"
    if [[ $d == orders ]]; then
        cp orders/{profiles.tex,construction.pdf,types.tex} "$dest/work/orders/"
    else
        mkdir "$dest/work/$d/paper"
        cp -R "$input/paper/." "$dest/work/$d/paper/"
        for extra in theory figures; do
            if [[ -d $input/$extra ]]; then cp -R "$input/$extra" "$dest/work/$d/"; fi
        done
        mkdir "$dest/pdf/$d/paper"
        d="$d/paper"
    fi
    for doc; do run_tex "$d" "$doc"; done
}
build() {
    local stage
    case "$1" in
      all)
        for stage in relay networks dwell motion orders universal inertial; do build "$stage" all; done ;;
      orders) project orders orders profiles ;;
      relay) project relay relay path brief audit ;;
      networks|dwell) project "$1" "$1" "$1" ;;
      inertial) project inertial inertial ieee brief zh results proof background_literature search ;;
      universal) project universal universal ieee brief zh results proof search ;;
      motion)
        case "${2:-base}" in
          base) project motion motion motion ;;
          all)
            for stage in base network latency roundtrip causal topology pressure chain; do
                build motion "$stage"
            done ;;
          network|latency|roundtrip|causal|topology|pressure|chain)
            project "motion/$2" "motion/$2" "$2" ;;
          *) usage ;;
        esac ;;
      *) usage ;;
    esac
}
build "${1:-all}" "${2:-base}"
echo "Rebuilt PDFs: $dest/pdf"
