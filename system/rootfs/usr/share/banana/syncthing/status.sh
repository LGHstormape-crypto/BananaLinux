#!/bin/sh
pid=$(cat /data/syncthing/syncthing.pid 2>/dev/null) || exit 1
case "$pid" in ''|*[!0-9]*) exit 1 ;; esac
[ "$pid" -gt 1 ] && [ "$(readlink "/proc/$pid/exe")" = /usr/bin/syncthing ] || exit 1
tr '\000' '\n' < "/proc/$pid/cmdline" | grep -Fxq -e '--home=/data/syncthing/config' || exit 1
echo "$pid"
