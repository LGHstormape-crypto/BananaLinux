#!/bin/sh
set -e
pid=$(sh /usr/share/banana/syncthing/status.sh) || exit 0
kill "$pid"
i=0
while [ -e "/proc/$pid/exe" ]; do
    i=$((i+1))
    [ "$i" -lt 50 ] || exit 1
    sleep 0.1
done
rm -f /data/syncthing/syncthing.pid
