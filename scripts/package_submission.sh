#!/bin/sh
# Build the service-only submission zip from a commit (default HEAD).
# Paths marked export-ignore in .gitattributes are left out; uncommitted
# changes never reach the zip. Usage: scripts/package_submission.sh [rev]
set -eu
cd "$(git rev-parse --show-toplevel)"
rev="${1:-HEAD}"
out="dist/clearfolio-submission.zip"
mkdir -p dist
git archive --format=zip --prefix=clearfolio/ -o "$out" "$rev"
echo "Wrote $out from $(git rev-parse --short "$rev")"
if [ -n "$(git status --porcelain)" ]; then
  echo "Note: the working tree has uncommitted changes; they are not in the zip."
fi
