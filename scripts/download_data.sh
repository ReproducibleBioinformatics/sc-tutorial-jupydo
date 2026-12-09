#!/bin/bash
# Downloads the case study's data (GEO GSE92332, Haber et al. 2018) over HTTPS (the
# FTP links of the tutorial's README hang on many networks today) into the folder the
# notebook reads it from, and verifies it against scripts/data.sha256.
# Usage (from the repository folder): scripts/download_data.sh [work folder, default work]
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"
W="$(mkdir -p "${1:-$R/work}" && cd "${1:-$R/work}" && pwd)"
D="$W/data/Haber-et-al_mouse-intestinal-epithelium"
G=https://ftp.ncbi.nlm.nih.gov/geo/series/GSE92nnn/GSE92332/suppl
mkdir -p "$D/GSE92332_RAW" && cd "$D"
if sha256sum --quiet -c "$R/scripts/data.sha256" >/dev/null 2>&1; then echo "data already there: $D"; exit 0; fi
echo "downloading GSE92332_RAW.tar (339 MB) and GSE92332_Regional_UMIcounts.txt.gz (22 MB) from GEO"
curl -fL -# --retry 5 -o GSE92332_RAW.tar "$G/GSE92332_RAW.tar"
tar -C GSE92332_RAW -xf GSE92332_RAW.tar --wildcards '*_Regional_*' && rm GSE92332_RAW.tar
gunzip -f GSE92332_RAW/*_Regional_*.gz
curl -fL -# --retry 5 -o GSE92332_Regional_UMIcounts.txt.gz "$G/GSE92332_Regional_UMIcounts.txt.gz"
gunzip -f GSE92332_Regional_UMIcounts.txt.gz
sha256sum --quiet -c "$R/scripts/data.sha256" && echo "OK: data in $D"
