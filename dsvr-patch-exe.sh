#!/bin/bash
# DSVR (Dead Space VR) - prepares "Dead Space.exe" for the VR mod on Linux.
#
# On Windows the mod's installer does this by itself. Under Proton that step can't
# run, so this script does the same thing:
#   1. Steam version only: removes Steam's copy protection wrapper from Dead Space.exe,
#      using the Steamless tool the mod's installer put in "Dead Space/dsvr/patcher/steamless"
#   2. lets the game use 4 GB of memory instead of 2 GB (Steam and GOG versions)
# Your original file is kept as "Dead Space.exe.dsvr_orig".
#
# Usage:  bash dsvr-patch-exe.sh                       (finds the Steam version automatically)
#         bash dsvr-patch-exe.sh "/path/to/Dead Space"  (GOG version, or any other game folder)
#         bash dsvr-patch-exe.sh --undo [path]           (put the original file back)
set -euo pipefail

say()  { printf '\n%s\n' "$*"; }
fail() { printf '\nERROR: %s\n' "$*" >&2; exit 1; }

UNDO=0
if [ "${1:-}" = "--undo" ]; then UNDO=1; shift; fi

# --- find the game folder -----------------------------------------------------------
find_game() {
    local steam lib
    for steam in "$HOME/.local/share/Steam" "$HOME/.steam/steam" "$HOME/.steam/root" \
                 "$HOME/.var/app/com.valvesoftware.Steam/.local/share/Steam"; do
        [ -f "$steam/steamapps/libraryfolders.vdf" ] || continue
        while IFS= read -r lib; do
            if [ -f "$lib/steamapps/common/Dead Space/Dead Space.exe" ]; then
                echo "$lib/steamapps/common/Dead Space"; return 0
            fi
        done < <(sed -n 's/^[[:space:]]*"path"[[:space:]]*"\(.*\)"[[:space:]]*$/\1/p' "$steam/steamapps/libraryfolders.vdf")
    done
    return 1
}

if [ -n "${1:-}" ]; then
    GAME="$1"
else
    GAME="$(find_game)" || fail "Could not find Dead Space in your Steam libraries.
If you have the GOG version, or the game is somewhere else, run the script again
with the game folder (the one that contains \"Dead Space.exe\"), for example:
  bash dsvr-patch-exe.sh \"/path/to/Dead Space\""
fi
EXE="$GAME/Dead Space.exe"
BAK="$EXE.dsvr_orig"
[ -f "$EXE" ] || fail "\"$EXE\" does not exist."
echo "Game folder: $GAME"

if [ "$UNDO" = 1 ]; then
    [ -f "$BAK" ] || fail "No backup found (\"$BAK\") - nothing to undo."
    cp -f "$BAK" "$EXE"
    say "Done: the original Dead Space.exe is back."
    exit 0
fi

# --- small helpers to read the exe header -------------------------------------------
u16() { od -An -tu2 -j "$2" -N2 "$1" | tr -d ' '; }
u32() { od -An -tu4 -j "$2" -N4 "$1" | tr -d ' '; }
pe_off()    { u32 "$1" 60; }
pe_flags()  { u16 "$1" $(( $(pe_off "$1") + 22 )); }
has_section() { head -c 4096 "$1" | grep -aqF -- "$2"; }   # section names live in the header
is_laa()    { [ $(( $(pe_flags "$1") & 0x20 )) -ne 0 ]; }
set_laa() {
    local off flags
    off=$(( $(pe_off "$1") + 22 )); flags=$(( $(pe_flags "$1") | 0x20 ))
    printf "$(printf '\\x%02x\\x%02x' $(( flags & 0xff )) $(( flags >> 8 )))" |
        dd of="$1" bs=1 seek="$off" conv=notrunc status=none
}

if has_section "$EXE" ".ooa"; then
    fail "This looks like the EA app version of Dead Space. The VR mod needs the Steam or GOG version."
fi
if is_laa "$EXE" && ! has_section "$EXE" ".bind"; then
    say "Dead Space.exe is already prepared for the VR mod - nothing to do."
    exit 0
fi

# --- requirements ----------------------------------------------------------------------
[ -d "$GAME/dsvr" ] || fail "The VR mod doesn't seem to be installed in this folder yet
(\"$GAME/dsvr\" is missing). Install the mod first, then run this script again."

STEAMLESS_DIR="$GAME/dsvr/patcher/steamless"
if has_section "$EXE" ".bind"; then   # Steam copy protection present: needs Steamless + Mono
    [ -f "$STEAMLESS_DIR/Steamless.CLI.exe" ] || fail "\"$STEAMLESS_DIR/Steamless.CLI.exe\" is missing.
Reinstall the VR mod, then run this script again."

    command -v mono >/dev/null || fail "This script needs Mono to run the Steamless tool. Install it and run the script again:
  Arch / Manjaro / SteamOS:  sudo pacman -S mono
  Fedora:                    sudo dnf install mono-core
  Debian / Ubuntu / Mint:    sudo apt install mono-complete
  openSUSE:                  sudo zypper install mono-complete"
fi

# --- patch -----------------------------------------------------------------------------
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
cp "$EXE" "$WORK/Dead Space.exe"

if has_section "$EXE" ".bind"; then
    echo "Removing Steam's copy protection wrapper (Steamless)..."
    ( cd "$STEAMLESS_DIR" && MONO_PATH="$STEAMLESS_DIR/Plugins" mono Steamless.CLI.exe --quiet "$WORK/Dead Space.exe" ) >"$WORK/steamless.log" 2>&1 || true
    if [ ! -f "$WORK/Dead Space.exe.unpacked.exe" ]; then
        cat "$WORK/steamless.log" >&2
        fail "Steamless could not process Dead Space.exe (see the messages above)."
    fi
    mv -f "$WORK/Dead Space.exe.unpacked.exe" "$WORK/Dead Space.exe"
fi

echo "Allowing the game to use 4 GB of memory..."
set_laa "$WORK/Dead Space.exe"
is_laa "$WORK/Dead Space.exe" && ! has_section "$WORK/Dead Space.exe" ".bind" ||
    fail "Check after patching failed - Dead Space.exe was NOT changed."

[ -f "$BAK" ] || { cp -p "$EXE" "$BAK"; echo "Original saved as: $BAK"; }
cp -f "$WORK/Dead Space.exe" "$EXE"
chmod +x "$EXE"

say "Done! Dead Space.exe is ready for the VR mod.
If the game gets updated or its files are restored (for example with Steam's
\"Verify integrity of game files\"), run this script again. To undo:  bash dsvr-patch-exe.sh --undo"
