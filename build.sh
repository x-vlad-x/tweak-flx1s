#!/bin/bash
# Build the Tweak-FLX1s .deb from an upstream commit inside a Debian container.
# Usage: build.sh <upstream checkout> <version> <commit> <output dir>
# The output dir receives tweak-flx1s_<version>_all.deb and SHA256SUMS,
# plus notes.md (the changelog entry) for the GitHub release.
set -euo pipefail

src=$(realpath "$1")
version=$2
commit=$3
out=$(realpath -m "$4")
package=tweak-flx1s
deb="${package}_${version}_all.deb"

export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q --no-install-recommends ca-certificates git dpkg-dev

git -C "$src" -c advice.detachedHead=false checkout --quiet "$commit"
git -C "$src" clean -fdxq
apt-get build-dep -y -q "$src"
# The upstream tests import Gtk 4 and Adw, which debian/control does not list in Build-Depends.
apt-get install -y -q --no-install-recommends gir1.2-gtk-4.0 gir1.2-adw-1

(cd "$src" && dpkg-buildpackage -b -us -uc)

fields=$(dpkg-deb --field "$src/../$deb" Package Version Architecture)
expected=$(printf 'Package: %s\nVersion: %s\nArchitecture: all' "$package" "$version")
if [ "$fields" != "$expected" ]; then
	printf 'Unexpected package fields:\n%s\n' "$fields" >&2
	exit 1
fi

mkdir -p "$out"
mv "$src/../$deb" "$out/"
(cd "$out" && sha256sum "$deb" > SHA256SUMS)
{
	echo "Tweak-FLX1s ${version} by Alaraajavamma, built unchanged from upstream commit"
	echo "[${commit:0:7}](https://gitlab.com/Alaraajavamma/tweak-flx1s/-/commit/${commit})."
	echo
	echo "Source code: https://gitlab.com/Alaraajavamma/tweak-flx1s"
	echo
	echo '```'
	(cd "$src" && dpkg-parsechangelog -S Changes)
	echo '```'
} > "$out/notes.md"
ls -l "$out"
