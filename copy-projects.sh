#!/bin/bash
# copy-projects.sh: put all three Mac SE projects in ~/code on the thinkcentre, next to each other as they are here.
# That computer is backed up. Run it again any time to bring them up to date.
#
# They go by way of GitHub, so only what's been committed and pushed gets there. It says if anything hasn't been.
# It never throws anything away over there, and never restarts the services: that takes `docker compose up -d --build`.
#
#     ./copy-projects.sh             # or ./copy-projects.sh another-computer
HOST=${1:-thinkcentre.local}
PROJECTS="mac-se-monitor mac-se-analog mac-se-keyboard"
HERE=$(cd "$(dirname "$0")/.." && pwd)

for p in $PROJECTS; do
    [ -d "$HERE/$p" ] || continue
    [ -z "$(git -C "$HERE/$p" status --porcelain)" ] || { echo "$p: not committed, so not copied:"; git -C "$HERE/$p" status --short; }
    n=$(git -C "$HERE/$p" rev-list --count '@{upstream}..HEAD') && [ "$n" = 0 ] || echo "$p: ${n:-some} commits not pushed, so not copied"
done

ssh "$HOST" bash -s -- $PROJECTS <<'THERE'
mkdir -p ~/code && cd ~/code || exit 1
bad=0
for p; do
    if [ -d "$p" ]; then git -C "$p" pull -q --ff-only; else git clone -q "https://github.com/andyhomecode/$p"; fi || { echo "$p: DIDN'T WORK"; bad=1; continue; }
    echo "$p: $(git -C "$p" log -1 --format='%h, %ad' --date=format:'%b %-d, %Y')"
done
exit $bad
THERE
