#!/usr/bin/env bash
# stage.sh up|down RUN — isolated metamorse desktop on $DISPLAY ($SIZE, $DPI dpi).
# Private HOME, DBus session, logs, pids and the scripted-Meta FIFO all live in RUN.
set -euo pipefail
: "${DISPLAY:?}" "${SIZE:?}" "${DPI:?}"
HERE=$(cd "$(dirname "$0")" && pwd)
PROJ=$(cd "$HERE/../.." && pwd)
RUN=$(realpath "$2")
PROCS=(daemon wm bus xvfb) # stop order

spawn() { # spawn NAME CMD...
  "${@:2}" >"$RUN/$1.log" 2>&1 &
  echo $! >"$RUN/$1.pid"
}

wait_x() {
  for _ in $(seq 50); do xdpyinfo >/dev/null 2>&1 && return; sleep 0.1; done
  return 1
}

home() { # what install.sh leaves: launcher, shipped keymap; plus staged settings, shell and browser profile
  export HOME=$RUN/home
  # pinned, not left unset: snap launchers (alacritty here) fill unset XDG dirs from the passwd home
  export XDG_CONFIG_HOME=$HOME/.config XDG_DATA_HOME=$HOME/.local/share XDG_CACHE_HOME=$HOME/.cache XDG_STATE_HOME=$HOME/.local/state
  local cfg=$HOME/.config/metamorse ff=$HOME/.mozilla/firefox
  mkdir -p "$cfg" "$HOME/.local/bin" "$ff/demo"
  cp "$PROJ/share/keymap.toml" "$cfg/keymap.toml"
  cp "$HERE/metamorse.toml" "$cfg/metamorse.toml"
  cp "$HERE/bashrc" "$HOME/.bashrc"
  printf '#!/bin/sh\ncd %q || exit 1\nexec python3 -m metamorse.cli "$@"\n' "$PROJ" >"$HOME/.local/bin/metamorse"
  chmod +x "$HOME/.local/bin/metamorse"
  printf '#!/bin/sh\nexec %q --config-file %q "$@"\n' "$(command -v alacritty)" "$HERE/alacritty.toml" >"$HOME/.local/bin/alacritty"
  chmod +x "$HOME/.local/bin/alacritty"
  export PATH=$HOME/.local/bin:$PATH
  printf '[Profile0]\nName=demo\nIsRelative=1\nPath=demo\nDefault=1\n\n[General]\nStartWithLastProfile=1\n' >"$ff/profiles.ini"
  cp "$HERE/user.js" "$ff/demo/user.js"
  cd "$HOME"
}

up() {
  ! xdpyinfo >/dev/null 2>&1 || { echo "$DISPLAY already in use" >&2; exit 1; }
  home
  mkfifo "$RUN/meta.fifo"
  spawn xvfb Xvfb "$DISPLAY" -screen 0 "${SIZE}x24" -dpi "$DPI" -nolisten tcp -noreset
  wait_x
  xrdb -merge "$HERE/Xresources"
  xsetroot -solid '#23262e'
  spawn bus dbus-daemon --session --nofork --print-address=3 3>"$RUN/bus.addr"
  for _ in $(seq 50); do [[ -s $RUN/bus.addr ]] && break; sleep 0.1; done
  export DBUS_SESSION_BUS_ADDRESS=$(head -1 "$RUN/bus.addr") MOZ_NO_REMOTE=1 MOZ_LEGACY_PROFILES=1 MMD_META=$RUN/meta.fifo MMD_OSD=$RUN/osd.json
  spawn wm xfwm4 --compositor=off --sm-client-disable
  sleep 1.5
  xdotool mousemove "$(( ${SIZE%x*} / 2 ))" "$(( ${SIZE#*x} / 2 ))"
  spawn daemon python3 "$HERE/metamorse_stage.py"
  sleep 1.5
}

down() {
  for p in "${PROCS[@]}"; do
    [[ -f $RUN/$p.pid ]] && kill "$(cat "$RUN/$p.pid")" 2>/dev/null || true
  done
}

mkdir -p "$RUN"
"$1"
