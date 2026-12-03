#!/bin/bash
# Find the upstream commit of a Tweak-FLX1s release.
# Usage: find-release.sh <upstream checkout> [tag or commit]
# Prints "<version> <commit>". Without a ref it takes the newest version in
# debian/changelog on the default branch and the commit that released it:
# the upstream tag v<version> if there is one, otherwise the commit that added
# that changelog entry ("chore(release): X.Y.Z"). Unreleased work after that
# commit is never built under the released version.
set -euo pipefail

src=$1
ref=${2:-}
package=tweak-flx1s

top_version() {
	# First line of debian/changelog: "tweak-flx1s (0.1.4) stable; urgency=medium"
	sed -n "1s/^${package} (\([^)]*\)).*/\1/p"
}

cd "$src"
if [ -n "$ref" ]; then
	commit=$(git rev-parse --verify "${ref}^{commit}")
	version=$(git show "$commit:debian/changelog" | top_version)
else
	version=$(top_version < debian/changelog)
	if commit=$(git rev-parse -q --verify "refs/tags/v${version}^{commit}"); then
		:
	else
		commit=$(git log --format=%H -S"${package} (${version})" -- debian/changelog | tail -n 1)
	fi
fi

if ! [[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
	echo "Unexpected version '${version}': the repository publishes native X.Y.Z versions" >&2
	exit 1
fi
if [ -z "$commit" ] || [ "$(git show "$commit:debian/changelog" | top_version)" != "$version" ]; then
	echo "No upstream commit releases ${package} ${version}" >&2
	exit 1
fi
echo "$version $commit"
