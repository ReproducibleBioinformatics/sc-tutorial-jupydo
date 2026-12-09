#!/bin/bash
# Installs JupyDo's system packages (the JupyDo builder's lists/apt-base.txt: compilers,
# libraries, sudo, gosu, ...) from the distribution's OWN repositories. It replaces step 1
# of the builder's Dockerfile, which installs them offline from a bundle that exists only
# for the supported distributions. Same list, same rules:
#   a|b    the first alternative this release has
#   ?pkg   optional: skipped if this release does not have it
#   lists/distro-exceptions.txt: a package replaced by another one on a release
# Debian: the packages are taken from snapshot.debian.org AS THEY WERE WHEN THE IMAGE
# WAS BUILT (the date of its package database), not from today's repositories: apt
# installs the versions of that day, so it hardly needs to update packages of the image,
# and the same packages come every time this is built. The image's own apt sources
# (/etc/apt) are not used and not changed: a temporary list is given to apt.
# Packages of the image that apt has to update all the same are listed in
# /opt/jupydo/apt-upgrades-online.txt (and printed).
# Usage: install-apt.sh <folder with apt-base.txt and distro-exceptions.txt>
set -euo pipefail
L="$1"
. /etc/os-release
D="${ID}-${VERSION_ID}"
export DEBIAN_FRONTEND=noninteractive
APT=()
if [ "$ID" = debian ]; then
  T="$(date -u -d "@$(stat -c %Y /var/lib/dpkg/status)" +%Y%m%dT%H%M%SZ)"
  S="http://snapshot.debian.org/archive"
  if [ "${VERSION_ID%%.*}" -le 10 ]; then SEC="$VERSION_CODENAME/updates"; else SEC="$VERSION_CODENAME-security"; fi
  mkdir -p /tmp/jupydo-apt/lists/partial
  printf '%s\n' "deb $S/debian/$T $VERSION_CODENAME main" "deb $S/debian/$T $VERSION_CODENAME-updates main" \
                "deb $S/debian-security/$T $SEC main" > /tmp/jupydo-apt/sources.list
  echo "apt sources: snapshot.debian.org at $T (when the image was built)"
  APT=(-o Dir::Etc::sourcelist=/tmp/jupydo-apt/sources.list -o Dir::Etc::sourceparts=- \
       -o Dir::State::Lists=/tmp/jupydo-apt/lists -o Acquire::Check-Valid-Until=false \
       -o Acquire::Retries=5)
fi
apt-get "${APT[@]}" update
AVAILABLE="$(mktemp)"
apt-cache "${APT[@]}" dumpavail | sed -n 's/^Package: //p' | sort -u > "$AVAILABLE"
available() { grep -qxF "$1" "$AVAILABLE"; }
exception_for() { awk -v d="$D" -v p="$1" '$1 !~ /^#/ && $1 == d && $2 == p {print $3; exit}' "$L/distro-exceptions.txt"; }
PKGS=()
while IFS= read -r line; do
  line="${line%%#*}"; line="$(echo "$line" | xargs)"
  [ -n "$line" ] || continue
  optional=""
  if [ "${line:0:1}" = "?" ]; then optional=1; line="${line:1}"; fi
  chosen=""
  IFS='|' read -r -a alternatives <<< "$line"
  for name in "${alternatives[@]}"; do
    r="$(exception_for "$name")"; [ -n "$r" ] && name="$r"
    [ "$name" = "-" ] && { chosen="-"; break; }
    if available "$name"; then chosen="$name"; break; fi
  done
  if [ -z "$chosen" ]; then
    [ -n "$optional" ] && { echo "optional package not in $D: $line (skipped)"; continue; }
    echo "ERROR: package not available in $D: $line" >&2; exit 1
  fi
  [ "$chosen" = "-" ] || PKGS+=("$chosen")
done < "$L/apt-base.txt"
installed() { dpkg-query -W -f '${db:Status-Abbrev} ${Package}:${Architecture} ${Version}\n' | awk '$1 == "ii" {print $2, $3}' | sort; }
installed > /tmp/apt-before.txt
# --no-remove: stop rather than remove a package of the image
apt-get "${APT[@]}" install -y --no-install-recommends --no-remove "${PKGS[@]}"
installed > /tmp/apt-after.txt
mkdir -p /opt/jupydo
join /tmp/apt-before.txt /tmp/apt-after.txt | awk '$2 != $3 {print $1, $2, "->", $3}' > /opt/jupydo/apt-upgrades-online.txt
echo "packages of the image updated by apt: $(wc -l < /opt/jupydo/apt-upgrades-online.txt)"
sed 's/^/  /' /opt/jupydo/apt-upgrades-online.txt
echo "packages added: $(comm -13 <(cut -d' ' -f1 /tmp/apt-before.txt) <(cut -d' ' -f1 /tmp/apt-after.txt) | wc -l)"
rm -rf /tmp/jupydo-apt /var/cache/apt/archives/*.deb "$AVAILABLE" /tmp/apt-before.txt /tmp/apt-after.txt
