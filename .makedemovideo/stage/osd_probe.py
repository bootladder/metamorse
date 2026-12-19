"""metamorse's OSD, unmodified, plus a dump of its widgets' screen geometry to $MMD_OSD (JSON) for anchors.
Polls its own widgets, so it depends only on View's public attributes (where, status, footer, rows).
Stage-only: raises the popup each time it comes on screen. Under the stage's xfwm4 (no compositor) windows that
raise themselves later (firefox, a maximized terminal) cover it; on the author's desktop they don't."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from metamorse.ui import osd  # noqa: E402

OUT = Path(os.environ["MMD_OSD"])
POLL_MS = 30
ON_SCREEN_X = 16000  # parked off-screen at 32000 between menus


def rect(w) -> list[int]:
    return [w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()]


def union(rs: list[list[int]]) -> list[int]:
    x0, y0 = min(r[0] for r in rs), min(r[1] for r in rs)
    return [x0, y0, max(r[0] + r[2] for r in rs) - x0, max(r[1] + r[3] for r in rs) - y0]


def facts(top, view) -> dict:
    rows = {code.cget("text")[-1]: union([rect(w) for w in ws])
            for ws in view.rows if (code := ws[1]).winfo_ismapped() and code.cget("text")}
    return {"wid": top.wm_frame(), "window": rect(top), "where": rect(view.where), "status": rect(view.status),
            "footer": rect(view.footer), "rows": rows}


def shown(f: dict | None) -> bool:
    return f is not None and f["window"][0] < ON_SCREEN_X


def watch(top, view, last=None) -> None:
    now = facts(top, view)
    if shown(now) and not shown(last):
        top.lift()
    if now != last:
        tmp = OUT.with_suffix(".tmp")
        tmp.write_text(json.dumps(now))
        tmp.replace(OUT)
    top.after(POLL_MS, watch, top, view, now)


class View(osd.View):
    def __init__(self, frame, tk):
        super().__init__(frame, tk)
        top = frame.winfo_toplevel()
        top.after(POLL_MS, watch, top, self)


osd.View = View
sys.exit(osd.main())
