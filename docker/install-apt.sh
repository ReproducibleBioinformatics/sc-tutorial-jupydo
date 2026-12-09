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
# (Debian 9 and older have no VERSION_CODENAME: it is in VERSION, e.g. "9 (stretch)")
VERSION_CODENAME="${VERSION_CODENAME:-$(echo "${VERSION:-}" | sed -n 's/.*(\(.*\)).*/\1/p')}"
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
if [ "$ID" != debian ]; then
  apt-get update
elif ! apt-get "${APT[@]}" update || ! ls /tmp/jupydo-apt/lists | grep -q _Packages; then
  # a release that had already left the main archive on that date (e.g. Debian 9 for an
  # image built after 2023): archive.debian.org, whose old signing keys have expired
  echo "apt sources: snapshot.debian.org has no $VERSION_CODENAME at $T: archive.debian.org"
  printf '%s\n' "deb [trusted=yes] http://archive.debian.org/debian $VERSION_CODENAME main" > /tmp/jupydo-apt/sources.list
  rm -rf /tmp/jupydo-apt/lists && mkdir -p /tmp/jupydo-apt/lists/partial
  apt-get "${APT[@]}" update
fi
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
# --no-remove: never remove a package of the image. As in JupyDo's builder, a package
# that cannot be installed without removing (or conflicting with) packages of the image
# is skipped and listed in /opt/jupydo/apt-skipped.txt (jupydo-check reports it)
mkdir -p /opt/jupydo && : > /opt/jupydo/apt-skipped.txt
if ! apt-get "${APT[@]}" install -y --no-install-recommends --no-remove "${PKGS[@]}"; then
  OK=()
  for p in "${PKGS[@]}"; do
    if apt-get "${APT[@]}" install -s --no-install-recommends --no-remove "${OK[@]}" "$p" >/dev/null 2>&1; then OK+=("$p")
    else echo "$p" >> /opt/jupydo/apt-skipped.txt; echo "skipped (would remove or conflict with packages of the image): $p"; fi
  done
  apt-get "${APT[@]}" install -y --no-install-recommends --no-remove "${OK[@]}"
fi
installed > /tmp/apt-after.txt
mkdir -p /opt/jupydo
join /tmp/apt-before.txt /tmp/apt-after.txt | awk '$2 != $3 {print $1, $2, "->", $3}' > /opt/jupydo/apt-upgrades-online.txt
echo "packages of the image updated by apt: $(wc -l < /opt/jupydo/apt-upgrades-online.txt)"
sed 's/^/  /' /opt/jupydo/apt-upgrades-online.txt
echo "packages added: $(comm -13 <(cut -d' ' -f1 /tmp/apt-before.txt) <(cut -d' ' -f1 /tmp/apt-after.txt) | wc -l)"
rm -rf /tmp/jupydo-apt /var/cache/apt/archives/*.deb "$AVAILABLE" /tmp/apt-before.txt /tmp/apt-after.txt
