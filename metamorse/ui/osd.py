"""The popup. Runs as its own process so tkinter's mainloop never blocks the
event loop; talks over stdin so the daemon can update or dismiss it.

Protocol, one JSON object per line:
    {"rows": [[letter, code, spans, is_branch], ...], "path": "m", "keyed": ".-"}
        spans: [[text, hit], ...] -- the label, split on the row's letter
    {"hide": true}     withdraw, stay resident
    {"close": true}    exit
"""
from __future__ import annotations

import json
import sys
from itertools import chain

MONO = "monospace"
BG, FG = "#16161c", "#e8e8ea"
DIM, ACCENT, LIVE, FADE = "#6a6a78", "#8fd0ff", "#ffd479", "#3a3a46"
WARN = "#ff8f8f"


def _match(code: str, keyed: str) -> str:
    """How a row relates to what has been keyed so far."""
    if not keyed:
        return "idle"
    if code == keyed:
        return "exact"
    return "live" if code.startswith(keyed) else "dead"


def _row_colors(state: str, is_branch: bool) -> tuple[str, str]:
    """(code colour, label colour) for a row in the given match state."""
    if state == "dead":
        return FADE, FADE
    if state in ("live", "exact"):
        return LIVE, FG
    return ACCENT, (DIM if is_branch else FG)


def _status(keyed: str, stray: str) -> tuple[str, str]:
    """(text, colour) for the header's right side."""
    if stray:
        return f"'{stray}' not here", WARN
    return (keyed, LIVE) if keyed else ("key a letter", DIM)


FOOTER = "hold = dash · tap = dot · single tap (e) dismisses"
POOL = 24               # rows built up front; more than any sane menu holds


def _paint(widget, prefix: str, spans, fg: str, hit_fg: str) -> None:
    """Fill a one-line Text with `prefix` + spans, hits tagged."""
    widget.config(state="normal", fg=fg,
                  width=len(prefix) + sum(len(text) for text, _ in spans))
    widget.tag_configure("hit", foreground=hit_fg)
    widget.delete("1.0", "end")
    widget.insert("end", prefix, (), *chain.from_iterable(
        (text, "hit" if hit else ()) for text, hit in spans))
    widget.config(state="disabled")


class View:
    """A fixed pool of widgets, built once. Redrawing sets text and colour on
    existing labels -- destroying and reconstructing ~40 widgets per keystroke
    was the dominant cost in showing a menu."""

    def __init__(self, frame, tk):
        self.tk = tk
        self.where = tk.Label(frame, font=(MONO, 13, "bold"), bg=BG, fg=ACCENT,
                              anchor="w")
        self.where.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self.status = tk.Label(frame, font=(MONO, 13, "bold"), bg=BG, fg=DIM,
                               anchor="e")
        self.status.grid(row=0, column=2, sticky="e", pady=(0, 8))

        self.rows = [self._row(frame, n) for n in range(1, POOL + 1)]

        self.footer = tk.Label(frame, text=FOOTER, font=(MONO, 10), bg=BG,
                               fg=DIM, anchor="w")
        self.footer.grid(row=POOL + 1, column=0, columnspan=3, sticky="w",
                         pady=(9, 0))

    def _row(self, frame, n):
        marker = self.tk.Label(frame, font=(MONO, 12), bg=BG, fg=LIVE)
        code = self.tk.Label(frame, font=(MONO, 12, "bold"), bg=BG, anchor="w")
        label = self.tk.Text(frame, font=(MONO, 12), bg=BG, height=1, bd=0,
                             highlightthickness=0, padx=0, pady=0, wrap="none",
                             insertwidth=0, exportselection=False, cursor="",
                             takefocus=0)
        label.tag_configure("hit", font=(MONO, 12, "bold"))
        marker.grid(row=n, column=0, sticky="w")
        code.grid(row=n, column=1, sticky="w", padx=(2, 10))
        label.grid(row=n, column=2, sticky="w")
        return marker, code, label

    def draw(self, rows, path, keyed, stray) -> None:
        self.where.config(text=f"metamorse · {' '.join(path.split()) or 'root'}")
        text, colour = _status(keyed, stray)
        self.status.config(text=text, fg=colour)

        for (marker, code_w, label_w), row in zip(self.rows, rows):
            letter, code, spans, is_branch = row
            state = _match(code, keyed)
            code_fg, label_fg = _row_colors(state, is_branch)
            marker.config(text="▸" if state == "exact" else " ")
            code_w.config(text=f"{code:<6}{letter}", fg=code_fg)
            _paint(label_w, f"{'›' if is_branch else ' '} ", spans, label_fg, code_fg)
            for widget in (marker, code_w, label_w):
                widget.grid()

        for marker, code_w, label_w in self.rows[len(rows):]:
            for widget in (marker, code_w, label_w):
                widget.grid_remove()


def _reader(queue):
    """stdin on its own thread; a blocking read must never stall the UI.

    readline() rather than `for line in sys.stdin`: iteration reads ahead into
    a buffer and can withhold a complete line until more arrives, which on a
    one-message-per-keystroke pipe means the message sits there unread.
    """
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        queue.put(line)
    queue.put(None)


def _monitors() -> list[tuple[int, int, int, int]]:
    """Connected monitors as (x, y, w, h), from xrandr. Empty if it is not
    there or says nothing useful, which is the signal to fall back."""
    import re
    import subprocess
    try:
        out = subprocess.run(["xrandr", "--query"], capture_output=True,
                             text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [(int(m[3]), int(m[4]), int(m[1]), int(m[2]))
            for m in re.findall(r"\bconnected\b[^\n]*?(\s|\b)"
                                r"(\d+)x(\d+)\+(\d+)\+(\d+)", out)]


def _monitor(root, monitors) -> tuple[int, int, int, int]:
    """The monitor under the pointer, as (x, y, w, h).

    tk's winfo_screenwidth/height report the whole virtual desktop, so on a
    multi-head layout centring by them puts the window in the bounding box's
    middle -- which is off every physical panel when the heads differ in size
    or are stacked. Falling back to that box is still right for one monitor.

    `monitors` is read once at startup: xrandr costs half a second, which is
    far too slow to pay per keystroke, and the layout does not change between
    them. The pointer is still read every time, so the popup follows you.
    """
    if not monitors:
        return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()
    px, py = root.winfo_pointerx(), root.winfo_pointery()
    for x, y, w, h in monitors:
        if x <= px < x + w and y <= py < y + h:
            return x, y, w, h
    return monitors[0]


def _pinner():
    """Re-raise the window above others on show; only Aqua needs it."""
    if sys.platform != "darwin":
        return lambda: None
    from .aqua import pinner
    return pinner()


def main() -> int:
    import queue as queuelib
    import threading
    import tkinter as tk

    inbox = queuelib.Queue()
    threading.Thread(target=_reader, args=(inbox,), daemon=True).start()

    root = tk.Tk()
    root.title("metamorse")
    root.configure(bg=BG)
    root.attributes("-topmost", True)
    root.overrideredirect(True)
    frame = tk.Frame(root, bg=BG, padx=16, pady=13,
                     highlightthickness=1, highlightbackground="#2e2e3a")
    frame.pack()
    view = View(frame, tk)

    # Stay mapped, parked off-screen. withdraw()/deiconify() unmaps the window,
    # so the server drops it and the WM re-maps from nothing on every show;
    # moving an already-rendered window is one request.
    OFFSCREEN = 32000
    root.geometry(f"+{OFFSCREEN}+{OFFSCREEN}")
    shown = {"at": None}
    monitors = _monitors()          # xrandr once: ~0.5s, never per keystroke
    root.update()                   # NSWindow must exist before pinning
    pin = _pinner()

    def place() -> None:
        """Centre on the monitor holding the pointer, recomputing size only
        when the row count changed. A layout pass per keystroke is this
        process's biggest cost."""
        root.update_idletasks()
        size = (root.winfo_width(), root.winfo_height())
        mx, my, mw, mh = _monitor(root, monitors)
        x = mx + (mw - size[0]) // 2
        y = my + int(mh * 0.70) - size[1] // 2
        if shown["at"] != (x, y):
            shown["at"] = (x, y)
            root.geometry(f"+{x}+{y}")
            pin()

    def hide() -> None:
        if shown["at"] is not None:
            shown["at"] = None
            root.geometry(f"+{OFFSCREEN}+{OFFSCREEN}")

    def poll() -> None:
        try:
            while True:                          # drain: only the last matters
                line = inbox.get_nowait()
                if line is None:
                    return root.destroy()
                message = json.loads(line)
                if message.get("close"):
                    return root.destroy()
                if message.get("hide"):
                    hide()
                    continue
                view.draw(message["rows"], message.get("path", ""),
                          message.get("keyed", ""), message.get("stray", ""))
                place()
        except queuelib.Empty:
            pass
        root.after(4, poll)

    root.after(4, poll)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
