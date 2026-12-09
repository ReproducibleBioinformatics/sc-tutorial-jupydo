#!/bin/bash
# Writes requirements-2019.lock: requirements-2019.in resolved against PyPI as it was on
# 2019-06-25 (pypi-timemachine serves only the files uploaded before that date), installed
# in Python 3.6.8 on Debian 9 with its igraph 0.7.1 (python-igraph and louvain need it),
# then frozen. Run once; the Dockerfile installs from the lock file only.
# Needs: Docker, Python 3 (for pypi-timemachine).
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv /tmp/tm && /tmp/tm/bin/pip install -q pypi-timemachine
/tmp/tm/bin/pypi-timemachine 2019-06-25 --port 5019 --quiet & TM=$!; trap 'kill $TM' EXIT; sleep 3
docker run --rm --network host -v "$PWD":/w -w /w python:3.6.8-stretch@sha256:c1b1294103262879af89ee2da9bbfbc1ded3bf6dae7dca499aaf16637916cb62 sh -c '
  rm -f /etc/apt/sources.list.d/*
  echo "deb [trusted=yes] http://archive.debian.org/debian stretch main" > /etc/apt/sources.list
  apt-get -qq -o Acquire::Check-Valid-Until=false update && apt-get -qq install -y cmake libigraph0-dev pkg-config
  pip install -q -i http://localhost:5019/ -r requirements-2019.in && pip freeze > /w/freeze.txt'
{ echo "# Exact Python packages of the 2019 environment, resolved by make-lock-2019.sh from"
  echo "# requirements-2019.in against PyPI as it was on 2019-06-25 (pypi-timemachine)."
  sed 's#^scanpy==.*#scanpy @ git+https://github.com/scverse/scanpy.git@740c557dec4ad902357cef7173e8133a0aedf9d3#' freeze.txt; } > requirements-2019.lock
rm freeze.txt; echo "requirements-2019.lock: $(grep -c == requirements-2019.lock) packages"
