# Tweak-FLX1s packages for deb.xvlad.com

Tweak-FLX1s is developed by Alaraajavamma at
https://gitlab.com/Alaraajavamma/tweak-flx1s. Report bugs and send changes there.

This branch holds only the build: every six hours GitHub Actions checks the
upstream `debian/changelog`, and when a new version appears it builds the
`.deb` unchanged from the upstream commit that released it and publishes it
as a GitHub release. The APT repository https://deb.xvlad.com imports these
releases, so phones with that repository get updates through `apt upgrade`.

- `find-release.sh` finds the release commit (the upstream tag `vX.Y.Z` if
  there is one, otherwise the commit that added the changelog entry).
- `build.sh` builds the package in `debian:trixie`.
- To rebuild a specific upstream tag or commit, run the workflow manually
  with the `ref` input.
