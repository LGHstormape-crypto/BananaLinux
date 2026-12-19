# BananaOS standalone environment for Minecraft RG DS Plus.
# Sourced by 1.7.10.start. Does not read PortMaster.
# SPDX-License-Identifier: MIT

rgds_standalone_here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
GAMEDIR="$rgds_standalone_here"
RUNTIME_DIR="$GAMEDIR/runtime"

ESUDO=""
PM_CAN_MOUNT="Y"
directory="roms"

if [ -f /etc/os-release ]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    CFW_NAME="${NAME:-Unknown}"
else
    CFW_NAME="Unknown"
fi

DEVICE_ARCH=$(uname -m)
DEVICE_NAME=""
if [ -x /usr/libexec/banana/board ]; then
    banana_board=$(/usr/libexec/banana/board 2>/dev/null || true)
    if [ "$banana_board" = "rgds-plus" ]; then
        DEVICE_NAME="Anbernic RG DS Plus"
    fi
fi
if [ -z "$DEVICE_NAME" ] && [ -r /proc/device-tree/model ]; then
    dt_model=$(tr -d '\0\r\n' < /proc/device-tree/model)
    case "$dt_model" in
        *"RG DS Plus"*|*"RGDS Plus"*|*"rg ds plus"*)
            DEVICE_NAME="Anbernic RG DS Plus"
            ;;
        *)
            DEVICE_NAME="$dt_model"
            ;;
    esac
fi

DEVICE_RAM=1
DEVICE_RAM_MB=1024
if [ -r /proc/meminfo ]; then
    MEM_TOTAL_KB=$(awk '/^MemTotal:/ {print $2}' /proc/meminfo)
    if [ -n "$MEM_TOTAL_KB" ] && [ "$MEM_TOTAL_KB" -gt 0 ]; then
        DEVICE_RAM=$(( (MEM_TOTAL_KB + (MEM_TOTAL_KB / 8) + 65536) / 1048576 ))
        DEVICE_RAM_MB=$(( (MEM_TOTAL_KB + 1023) / 1024 ))
    fi
fi

# RG DS Plus panels are 1024x768. Westonpack reads these from PortMaster;
# without them the virtual screen size is empty and Minecraft cannot open a window.
export DISPLAY_WIDTH=1024
export DISPLAY_HEIGHT=768
export WESTON_HEADLESS_WIDTH=1024
export WESTON_HEADLESS_HEIGHT=768
export WP_32BIT=0
export CFW_NAME DEVICE_NAME DEVICE_ARCH DEVICE_RAM

# RG DS Plus has one stick. Keep the right-stick axes out of the SDL map.
sdl_controllerconfig="190000004b4800000111000000010000,retrogame_joypad,a:b1,b:b0,back:b8,dpdown:b14,dpleft:b15,dpright:b16,dpup:b13,leftshoulder:b4,leftstick:b11,lefttrigger:b6,leftx:a0,lefty:a1,rightshoulder:b5,rightstick:b12,righttrigger:b7,start:b9,x:b2,y:b3,platform:Linux,"
export sdl_controllerconfig

rgds_fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

if [ "$CFW_NAME" != "BananaOS" ]; then
    rgds_fail "This standalone package runs on BananaOS only. Detected: $CFW_NAME"
fi
if [ "$DEVICE_NAME" != "Anbernic RG DS Plus" ]; then
    rgds_fail "This standalone package runs on Anbernic RG DS Plus only. Detected: ${DEVICE_NAME:-unknown}"
fi
if [ "$DEVICE_ARCH" != "aarch64" ]; then
    rgds_fail "This standalone package needs aarch64. Detected: $DEVICE_ARCH"
fi

for need in \
    "$RUNTIME_DIR/weston_pkg_0.2.squashfs" \
    "$RUNTIME_DIR/zulu8.86.0.25-ca-jdk8.0.452-linux.squashfs" \
    "$RUNTIME_DIR/gptokeyb2" \
    "$RUNTIME_DIR/libinterpose.aarch64.so"
do
    [ -f "$need" ] || rgds_fail "Missing runtime file: $need"
done

chmod +x "$RUNTIME_DIR/gptokeyb2" 2>/dev/null || true

rgds_mount_runtime() {
    local image=$1
    local dest=$2
    mkdir -p "$dest"
    umount "$dest" 2>/dev/null || true
    if mount -t squashfs -o loop,ro "$image" "$dest" 2>/dev/null; then
        return 0
    fi
    if mount -o loop,ro "$image" "$dest"; then
        return 0
    fi
    rgds_fail "Could not mount $image on $dest"
}

rgds_start_gptokeyb() {
    local gptk=$1
    LD_PRELOAD="$RUNTIME_DIR/libinterpose.aarch64.so" \
        "$RUNTIME_DIR/gptokeyb2" -1 "java" -c "$gptk" &
}

# westonwrap.sh always sources PortMaster's control.txt. Give it a private stub
# when PortMaster is not installed, and remove that stub afterwards.
rgds_stub_dir=""
rgds_prepare_weston_stub() {
    local home_pm="${HOME:-/data/home}/.local/share/PortMaster"
    if [ -f /roms/ports/PortMaster/control.txt ] || [ -f /data/roms/ports/PortMaster/control.txt ]; then
        return 0
    fi
    if [ -e "$home_pm" ]; then
        return 0
    fi
    mkdir -p "$home_pm"
    cat > "$home_pm/control.txt" <<'EOF'
# Temporary stub for Westonpack. Not a PortMaster install.
export CFW_NAME="BananaOS"
export DEVICE_NAME="Anbernic RG DS Plus"
export DEVICE_ARCH="aarch64"
export DISPLAY_WIDTH=1024
export DISPLAY_HEIGHT=768
export WP_32BIT=0
export ESUDO=""
get_controls() {
    sdl_controllerconfig="190000004b4800000111000000010000,retrogame_joypad,a:b1,b:b0,back:b8,dpdown:b14,dpleft:b15,dpright:b16,dpup:b13,leftshoulder:b4,leftstick:b11,lefttrigger:b6,leftx:a0,lefty:a1,rightshoulder:b5,rightstick:b12,righttrigger:b7,start:b9,x:b2,y:b3,platform:Linux,"
}
EOF
    rgds_stub_dir="$home_pm"
    printf '%s\n' "stub" > "$home_pm/.rgds-standalone-stub"
}

rgds_cleanup_weston_stub() {
    if [ -n "$rgds_stub_dir" ] && [ -f "$rgds_stub_dir/.rgds-standalone-stub" ]; then
        rm -rf "$rgds_stub_dir"
        rgds_stub_dir=""
    fi
}

rgds_prepare_weston_stub
