#!/bin/bash
# Runs the case study, from the first cell to the last, in the image it is started in
# (one of the authors' three images or the rebuilt 2019 environment, with or without
# JupyDo), and stops at the first error. It takes the notebook of that image, found from
# its scanpy version: notebooks/patched_<tag>.ipynb in the authors' images, the authors'
# notebook as published (original_1906.ipynb) in the 2019 environment. It puts it in a copy of the authors' tutorial
# repository at a fixed commit (the notebook reads ../data and ../Macosko_cell_cycle_genes.txt),
# and writes:
#   results/<name>.ipynb   the executed notebook (all outputs)
#   results/<name>.h5ad    the final AnnData the notebook saves (cells, clusters, embeddings)
#   results/<name>.log     the log, with the time it took
# Usage (from the repository folder, after scripts/download_data.sh):
#   scripts/run_notebook.sh [name]        name default: <tag>-<date>
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"
TUTORIAL_COMMIT=12a86e1277bd1a97f1ecc22533fcdbe843a56dc1
v="$(python -c 'import scanpy; print(scanpy.__version__)' 2>/dev/null)"
case "$v" in
  1.4.6) TAG=200402; NB=patched_200402.ipynb ;; 1.6.1) TAG=210114; NB=patched_210114.ipynb ;;
  1.8.2) TAG=211119; NB=patched_211119.ipynb ;; 1.4.3+80.g740c557d) TAG=2019; NB=original_1906.ipynb ;;
  *) echo "ERROR: scanpy $v: not one of this tutorial's images (200402, 210114, 211119, 2019)" >&2; exit 1 ;;
esac
NAME="${1:-$TAG-$(date +%Y%m%d-%H%M)}"
W="$R/work"; T="$W/run-$NAME"
[ -f "$W/data/Haber-et-al_mouse-intestinal-epithelium/GSE92332_Regional_UMIcounts.txt" ] \
  || { echo "ERROR: no data: run scripts/download_data.sh first" >&2; exit 1; }
rm -rf "$T"; git clone -q https://github.com/theislab/single-cell-tutorial.git "$T"
git -C "$T" checkout -q "$TUTORIAL_COMMIT"
# the data, linked (not copied); the notebook writes its result next to it
mkdir -p "$T/data/Haber-et-al_mouse-intestinal-epithelium"
for f in "$W"/data/Haber-et-al_mouse-intestinal-epithelium/*; do
  case "$f" in *.h5ad) ;; *) ln -s "$f" "$T/data/Haber-et-al_mouse-intestinal-epithelium/" ;; esac
done
cp "$R/notebooks/$NB" "$T/latest_notebook/"
mkdir -p "$R/results"; start=$(date +%s)
echo "image $TAG (scanpy $v): running notebooks/$NB -> results/$NAME.ipynb"
cd "$T/latest_notebook"
if jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 \
     --output "$R/results/$NAME.ipynb" "$NB" > "$R/results/$NAME.log" 2>&1; then rc=0; else rc=$?; fi
echo "exit $rc after $(( ($(date +%s) - start) / 60 )) min" | tee -a "$R/results/$NAME.log"
[ "$rc" = 0 ] && mv "$T/data/Haber-et-al_mouse-intestinal-epithelium/Haber_et_al_case_study.h5ad" "$R/results/$NAME.h5ad" \
  && rm -rf "$T" && echo "OK: results/$NAME.ipynb, results/$NAME.h5ad"
exit "$rc"
