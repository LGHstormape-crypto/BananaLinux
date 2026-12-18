#!/bin/sh
set -eu
DIR=/data/syncthing
BIN=/usr/bin/syncthing
PIDFILE=$DIR/syncthing.pid
[ -x "$BIN" ] || { echo "缺少 Syncthing 主程序" >&2; exit 1; }
mkdir -p "$DIR/config"
if sh /usr/share/banana/syncthing/status.sh >/dev/null; then exit 0; fi
export STNOUPGRADE=1
nohup "$BIN" serve --home="$DIR/config" --gui-address=0.0.0.0:8384 --no-browser \
    >>"$DIR/syncthing.log" 2>&1 &
pid=$!
if ! printf '%s\n' "$pid" > "$PIDFILE.tmp" || ! mv "$PIDFILE.tmp" "$PIDFILE"; then
    kill "$pid"
    exit 1
fi
sleep 1
sh /usr/share/banana/syncthing/status.sh
