#!/bin/bash
# Hedgewars for PortMaster (test build by Smok)
# No Qt frontend: menu.py shows a gamepad menu and driver.py speaks the
# engine IPC protocol to inject the chosen match (quick vs AI, hotseat,
# configured). Settings persist in hedgewars/user/menu.cfg.
# Desktop OpenGL is provided by the bundled gl4es (libGL.so.1) on GLES devices.

XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}
if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

# PortMaster environment ($directory, $DEVICE_ARCH, $GPTOKEYB, helpers...).
# Guarded so the script still runs (and logs) outside PortMaster.
if [ -f "$controlfolder/control.txt" ]; then
  source "$controlfolder/control.txt"
  [ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
  type get_controls >/dev/null 2>&1 && get_controls
fi
DEVICE_ARCH=${DEVICE_ARCH:-aarch64}
BINARY="hwengine.${DEVICE_ARCH}"

# --- Locate the game directory defensively -----------------------------------
# Knulli hands launchers a relative $directory ("userdata/roms", no leading
# slash) and PortMaster flattens the "hedgewars" folder into ports/, so the
# binary normally sits directly in ports/hedgewars/. Manual installs may
# nest it one level deeper. Try every plausible location, in order.
SCRIPTDIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
CANDIDATES=""
[ -n "$directory" ] && CANDIDATES="$CANDIDATES /${directory#/}/ports/hedgewars"
[ -n "$SCRIPTDIR" ] && CANDIDATES="$CANDIDATES $SCRIPTDIR/hedgewars $SCRIPTDIR"
CANDIDATES="$CANDIDATES /userdata/roms/ports/hedgewars /roms/ports/hedgewars /storage/roms/ports/hedgewars"

GAMEDIR=""
for d in $CANDIDATES; do
  if [ -f "$d/$BINARY" ]; then GAMEDIR="$d"; break; fi
  if [ -f "$d/hedgewars/$BINARY" ]; then GAMEDIR="$d/hedgewars"; break; fi
done

# --- Open the log before any early exit --------------------------------------
if [ -n "$GAMEDIR" ]; then
  LOGFILE="$GAMEDIR/log.txt"
else
  LOGFILE="/tmp/hedgewars-log.txt"
fi
: > "$LOGFILE" 2>/dev/null || LOGFILE="/tmp/hedgewars-log.txt"
exec > >(tee "$LOGFILE") 2>&1

echo "=== Hedgewars PortMaster launcher (test build) ==="
echo "date: $(date)"
echo "script: $0"
echo "directory var: ${directory:-<unset>}  DEVICE_ARCH: $DEVICE_ARCH  CFW: ${CFW_NAME:-<unset>}"
echo "candidates:$CANDIDATES"
echo "GAMEDIR: ${GAMEDIR:-<not found>}"

if [ -z "$GAMEDIR" ]; then
  echo "ERROR: $BINARY not found in any candidate directory."
  echo "Install the zip through PortMaster (autoinstall) or copy the"
  echo "'hedgewars' folder next to Hedgewars.sh in ports/."
  exit 1
fi

cd "$GAMEDIR" || { echo "ERROR: cannot cd to $GAMEDIR"; exit 1; }
chmod +x "./$BINARY" ./driver.py ./menu.py 2>/dev/null

# Engine user data (settings, logs, screenshots) lives inside the port.
mkdir -p "$GAMEDIR/user/Data" "$GAMEDIR/user/Logs"

export LD_LIBRARY_PATH="$GAMEDIR/libs.${DEVICE_ARCH}:$LD_LIBRARY_PATH"
[ -n "$sdl_controllerconfig" ] && export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"

# Desktop OpenGL via gl4es: the CFW's libgl file decides whether gl4es is
# needed and adds $GAMEDIR/gl4es.${DEVICE_ARCH} to LD_LIBRARY_PATH.
# It must be sourced from $GAMEDIR (we already cd'ed there).
if [ -f "${controlfolder}/libgl_${CFW_NAME}.txt" ]; then
  source "${controlfolder}/libgl_${CFW_NAME}.txt"
elif [ -f "${controlfolder}/libgl_default.txt" ]; then
  source "${controlfolder}/libgl_default.txt"
else
  # No PortMaster libgl helper: use bundled gl4es directly.
  export LD_LIBRARY_PATH="$GAMEDIR/gl4es.${DEVICE_ARCH}:$LD_LIBRARY_PATH"
fi
if [[ ":$LD_LIBRARY_PATH:" == *":$GAMEDIR/gl4es.${DEVICE_ARCH}:"* ]]; then
  export SDL_VIDEO_GL_DRIVER="$GAMEDIR/gl4es.${DEVICE_ARCH}/libGL.so.1"
  export SDL_VIDEO_EGL_DRIVER="$GAMEDIR/gl4es.${DEVICE_ARCH}/libEGL.so.1"
  # Keep the gl4es banner in log.txt for this test: it proves which GLES
  # backend actually engaged.
  export LIBGL_NOBANNER=0
  export LIBGL_VSYNC=1
  # Hedgewars is fixed-function OpenGL; use the GLES 1.1 backend.
  # The bundled libGL.so.1 also fixes a gl4es bug in
  # glMultiDrawArrays(GL_QUADS) found while porting AssaultCube.
  export LIBGL_ES=1
  export LIBGL_BATCH=1
  export LIBGL_NOERROR=1
  export LIBGL_FASTMATH=1
  unset LIBGL_FB LIBGL_NOVAOCACHE LIBGL_USEVBO LIBGL_GL LIBGL_VERSION
  echo "gl4es env: LIBGL_ES=$LIBGL_ES LIBGL_VSYNC=$LIBGL_VSYNC LIBGL_BATCH=$LIBGL_BATCH LIBGL_NOERROR=$LIBGL_NOERROR LIBGL_NOBANNER=$LIBGL_NOBANNER"
fi

echo "SDL_VIDEODRIVER: ${SDL_VIDEODRIVER:-<unset>}"
echo "LD_LIBRARY_PATH: $LD_LIBRARY_PATH"
echo "SDL_VIDEO_GL_DRIVER: ${SDL_VIDEO_GL_DRIVER:-<unset>}"
echo "python3: $(command -v python3 || echo NOT FOUND) $(python3 --version 2>&1)"
echo "free RAM (MB): $(free -m 2>/dev/null | awk '/^Mem:/{print $4" free, "$7" available, "$2" total"}')"
echo "--- ldd $BINARY ---"
ldd "./$BINARY" 2>&1
echo "--- launching ---"

# Ask CPU/GPU for performance governor while playing (best effort; the
# firmware may reset it on exit).
for gov in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor /sys/class/devfreq/*/governor; do
  [ -w "$gov" ] && echo performance > "$gov" 2>/dev/null
done
echo "cpu governor: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null || echo unknown)"

# Gamepad -> keyboard/mouse mapping (engine joystick binds left unbound).
if [ -n "$GPTOKEYB" ]; then
  $GPTOKEYB "$BINARY" -c "$GAMEDIR/hedgewars.gptk" &
elif command -v gptokeyb >/dev/null 2>&1; then
  gptokeyb "$BINARY" -c "$GAMEDIR/hedgewars.gptk" &
else
  echo "WARNING: gptokeyb not found; gamepad will not work."
fi

type pm_platform_helper >/dev/null 2>&1 && pm_platform_helper "$GAMEDIR/$BINARY"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found; driver.py cannot run."
  type pm_finish >/dev/null 2>&1 && pm_finish
  exit 1
fi

HWENGINE="$GAMEDIR/$BINARY" python3 "$GAMEDIR/driver.py" "$@"
EXITCODE=$?
echo "Hedgewars exited with code $EXITCODE"
echo "free RAM after exit (MB): $(free -m 2>/dev/null | awk '/^Mem:/{print $4" free, "$7" available"}')"

type pm_finish >/dev/null 2>&1 && pm_finish
exit $EXITCODE
