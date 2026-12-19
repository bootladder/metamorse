# metamorse demos — state

Run from here: `cd PROJ/.makedemovideo`. Boards: storyboards/<board>.py. Outputs: out/<board>.mp4.

| board | what | narration | take | output |
|---|---|---|---|---|
| tour | author's outline, YouTube 1080p landscape, ~35 s with TTS | TTS stub (9 lines) | 02 | out/tour.mp4 |

## Phase
tour: shot (take 02, all marks placed); render has a placeholder for the `browser` author clip; narration is TTS.

## Next
1. Author clip: `python3 -m demo.clip tour browser` (15 s of :0) — key t n, firefox opens github.com/bootladder/metamorse
2. Author voice: `python3 -m demo.record tour` in a terminal (line-by-line prompter)
3. `python3 -m demo.render tour` → review contact sheet; duration vs ~1 min

## Pipeline
1. `python3 -m demo.narrate BOARD` — TTS for missing / changed TTS clips; never touches voice
2. `python3 -m demo.record BOARD` — voice prompter → audio/BOARD/raw, cleaned
3. `python3 -m demo.shoot BOARD` — unattended take of captured scenes → takes/BOARD/NN
4. `python3 -m demo.clip BOARD SCENE [SECS]` — author-performed scene on the live desktop → clips/BOARD/SCENE.mp4
5. `python3 -m demo.render BOARD [NN]` — refuses stale takes; out/BOARD.mp4 + review/BOARD/NN/sheet.jpg
6. `python3 -m demo.coverage` · `python3 -m demo.probe BOARD T…` (review grid)

## Anchors (demo/anchors.py)
osd · osd.{where,status,footer} · osd.row.<letter> (from the OSD's widgets via stage/osd_probe.py) · term · browser · xeyes

## Evidence slots
| board | slot | status |
|---|---|---|
| tour | narration ×9 | stub (TTS) |
| tour | clip `browser` | requested |

## Notes
- Scenes order adapted from the outline: E before T (a tap with a menu open dismisses it), browser last.
- Stage only: OSD lifted when shown (see hooks.md). Snap alacritty ignores HOME for XDG dirs — keep XDG pinned.
- linux.py never grabs the evdev device; physical Meta reaches X directly (README's "Meta-up withheld" may not hold).
