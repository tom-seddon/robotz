#!/bin/sh
# Run the ST original headless in Hatari, on TOS 1.04.
#
# Usage: tools/hatari.sh SECONDS [Hatari options...]
#
# SECONDS is the most wall time allowed. HATARI and TOS name others. Hatari's home is a fresh directory, so nobody's
# own ~/.config/hatari changes a run, and the game's disc is a fresh copy.
set -e
cd "$(dirname "$0")/.."
HATARI=${HATARI:-build/hatari/src/hatari}
TOS=${TOS:-orig/tos104uk-english-06-04-1989.img}
[ -x "$HATARI" ] || { echo "tools/hatari.sh: no Hatari at $HATARI: make hatari builds it" >&2; exit 1; }
case $HATARI in /*) ;; *) HATARI=$PWD/$HATARI ;; esac
[ $# -ge 1 ] || { echo "usage: tools/hatari.sh SECONDS [Hatari options...]" >&2; exit 2; }

mkdir -p build/st
home=$(mktemp -d "$PWD/build/st/run.XXXXXX")
trap 'rm -rf "$home"' EXIT
mkdir "$home/disc"
cp orig/robotz/ROBOTZ.TOS "$home/disc/"

seconds=$1; shift
HOME=$home SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy perl -e 'alarm shift; exec @ARGV or die "$ARGV[0]: $!\n"' \
    "$seconds" "$HATARI" \
    --confirm-quit no --alert-level fatal --sound off --fast-forward on --statusbar off \
    --machine st --memsize 1024 --tos "$TOS" "$@" "$home/disc/ROBOTZ.TOS" < /dev/null
