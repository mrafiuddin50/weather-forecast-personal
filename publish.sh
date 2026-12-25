#!/bin/bash
# publish.sh "what changed" [local]    source -> main, built page (out/) -> gh-pages. "local" commits without sending.
set -eu; cd "$(dirname "$0")"; M=${1:-Update}
git add -A; git diff --cached --quiet || git commit -q -m "$M"
# the page may have been updated from another computer since: build on what is there now
if [ "${2:-}" != local ] && git fetch -q origin gh-pages; then git update-ref refs/heads/gh-pages FETCH_HEAD; fi
touch out/.nojekyll; export GIT_INDEX_FILE=$PWD/.git/pages-index; rm -f "$GIT_INDEX_FILE"
(cd out && git --git-dir=../.git --work-tree=. add -A -f .); T=$(git write-tree); unset GIT_INDEX_FILE; P=$(git rev-parse -q --verify refs/heads/gh-pages || true)
if [ -z "$P" ] || [ "$(git rev-parse "$P^{tree}")" != "$T" ]; then git update-ref refs/heads/gh-pages "$(git commit-tree "$T" ${P:+-p $P} -m "$M")"; fi
git log --oneline -1 main; git log --oneline -1 gh-pages
[ "${2:-}" = local ] || git push -u origin main gh-pages
