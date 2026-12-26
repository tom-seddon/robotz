#!/bin/sh
# Put a release's disc on the branch `discs`, for links to play it in jsbeeb, which can't read a release's own files. CI runs this.
#
#   tools/discs_branch.sh REPOSITORY NAME DISC
#
# REPOSITORY is a URL or path that git can push to; NAME, the release's; DISC, its .ssd. The branch shares no history with main,
# and has a commit for each release. In it: robotz.ssd, the latest; NAME.ssd, for each release there's been, even if it's since
# been deleted; and a README.md.
set -eu

[ $# = 3 ] || { sed -n '2,7s/^# \{0,1\}//p' "$0" >&2; exit 2; }
repository=$1 name=$2 disc=$3
case $name in robotz-?*) ;; *) echo "discs_branch.sh: not a release's name: $name" >&2; exit 2;; esac
[ -s "$disc" ] || { echo "discs_branch.sh: no $disc" >&2; exit 2; }

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
there=$(git ls-remote --heads "$repository" refs/heads/discs)       # (by itself, so that failing stops this)
if [ -n "$there" ]; then
    git clone -q --depth 1 --single-branch --branch discs "$repository" "$work/discs"
else
    git init -q "$work/discs"
    git -C "$work/discs" symbolic-ref HEAD refs/heads/discs
fi

cp "$disc" "$work/discs/$name.ssd"
cp "$disc" "$work/discs/robotz.ssd"
cat > "$work/discs/README.md" <<'README'
**To download Robotz, go to [the releases page](https://github.com/tom-seddon/robotz/releases).**

These discs are only here for links that play the game in a browser, with jsbeeb. They're put here automatically, so please
don't change anything on this branch.
README

cd "$work/discs"
git add -A
if git rev-parse -q --verify HEAD > /dev/null && git diff --cached --quiet; then
    echo "discs has $name already"
    exit 0
fi
git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' commit -q -m "$name"
git push -q "$repository" HEAD:refs/heads/discs
echo "discs has $name, and $(ls robotz-*.ssd | wc -l | tr -d ' ') in all"
