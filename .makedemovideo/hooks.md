# Hook table

| hook | resolution | status |
|---|---|---|
| app | metamorse checkout (PROJ), `python3 -m metamorse.cli run` via stage/metamorse_stage.py; provenance hashes metamorse/*.py + share/*.toml | verified |
| Meta key input | stage/metamorse_stage.py registers input `script` through `metamorse.inputs.register`: edges from FIFO RUN/meta.fifo ("1"/"0"), stamped on arrival; sink = xdotool (Super_L replay, chords). Demod/Session/OSD/dispatch unmodified | verified |
| Morse timing | stage/metamorse.toml `unit = 0.12`; demo/app.py reads it and metamorse's own `code_for` | verified |
| display | `Xvfb :99 -screen 0 1920x1080x24 -dpi 144 -nolisten tcp -noreset` (HiDPI: tk/alacritty/firefox scale 1.5×, OSD legible at 1080p) | verified |
| window manager | `xfwm4 --compositor=off --sm-client-disable` on a private `dbus-daemon --session` | verified |
| isolation | HOME=RUN/home with XDG_* pinned (stage.sh and stage/bashrc: snap alacritty re-points unset XDG dirs at the passwd home); alacritty wrapper on PATH with stage/alacritty.toml | verified (author's ~/.config untouched) |
| OSD geometry | stage/osd_probe.py: metamorse's OSD + poll of View widgets → RUN/osd.json (window, where, status, footer, rows by letter) | verified |
| OSD stacking | stage-only: probe lifts the popup when it comes on screen (xfwm4 without compositor lets later-raised windows cover it; fine on author's desktop) | verified |
| window lookup | `xdotool search --onlyvisible --name ^metamorse$` (OSD), `--class` Alacritty / firefox; largest match | verified |
| paint detection | `import -window ID -format %#\|%k info:` (hash, colours ≥ 3) | verified |
| typing | `xdotool type` / `key` on :99 | verified |
| editor | `metamorse edit` → $EDITOR=vim (stage/bashrc) | verified |
| video capture | `nice -n 19 ffmpeg -f x11grab -draw_mouse 0` → lossless libx264rgb; start parsed from log | verified |
| author clips | demo/clip.py: script + countdown, `ffmpeg -f x11grab -i :0` at live size (2560x1440) → clips/BOARD/SCENE.mp4, scaled to 1080p in render | ready |
| TTS (stub) | `espeak-ng -v mb-us1 -s 158` | verified |
| voice capture | `ffmpeg -f pulse -i default`; prompter demo/record.py; cleanup demo/voice.py | from hotkeybinder, not yet re-run here |
| keycasts | ASS: popping caps; Morse = Meta cap lit per mark + dot/dash trail + gold letter, right of the OSD | verified |
| encode | libx264 crf 18 slow, yuv420p, AAC 160k, +faststart | verified |
