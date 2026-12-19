#!/bin/bash
# Standalone BananaOS launcher. Does not use PortMaster.

HERE=$(cd "$(dirname "$0")" && pwd)
GAMEDIR="$HERE/minecraftjava"
cd "$GAMEDIR" || exit 1

if [[ -s server.txt ]]; then
    export SERVER="--server $(< server.txt)"
fi

source "$GAMEDIR/1.7.10.start" --rgds-forge
