"""Author's outline (2026-12-19): Meta → Morse menu dispatch; T is menu, E ignored; terminal, browser, submenus,
config file, single binary on three platforms, get it here. Browser: author clip on the live desktop."""
from demo.model import Banner, Beat, Board, Key, Morse, Pulse, Scene, Settle, Type, Wait

from ._common import INSTALL_CARD

BOARD = Board("tour", (
    Scene("intro", (
        Beat("intro", "metamorse turns your Meta key into a Morse code menu.", (Wait(0.4),),
             marks=(Banner("metamorse"),)),
    )),
    Scene("ignored", (
        Beat("e", "A dot is E. E is ignored: it's still just your Meta key.", (Wait(0.6), Morse("e"))),
    ), features=("e-contract",)),
    Scene("menu", (
        Beat("t", "A dash is T. T is the menu!", (Wait(0.4), Morse("t"), Settle("osd")),
             marks=(Pulse("osd", delay=0.6),)),
    ), features=("help", "osd")),
    Scene("select", (
        Beat("terminal", "Let's pick one. Terminal!", (Wait(0.5), Morse("a"), Settle("term")),
             marks=(Pulse("osd.row.a"), Pulse("term", "a → terminal", delay=1.0))),
    ), features=("dispatch",)),
    Scene("submenu", (
        Beat("submenus", "Navigate submenus!", (Morse("tw"), Settle("osd")),
             marks=(Pulse("osd.row.w"), Pulse("osd.where", delay=1.4))),
        Beat("maximize", "Window... maximize.", (Wait(0.2), Morse("m"), Wait(0.5)),
             marks=(Pulse("osd.row.m"),)),
    ), features=("branches", "live")),
    Scene("config", (
        Beat("config", "Here's the config file. Plain TOML.",
             (Type("metamorse edit", 0.06), Key("Return"), Settle("term"), Wait(2.0)),
             marks=(Pulse("term", delay=1.6),)),
    ), features=("config",)),
    Scene("browser", (
        Beat("browser", "Or browser!", (Morse("tn"),), min_s=4.0),
        Beat("get", "Single binary on Mac, Linux and Windows. Get it here!", min_s=3.0),
    ), clip=True, features=("platforms",)),
    Scene("outro", (Beat("outro", min_s=3.0),), card=INSTALL_CARD),
), prelude=(Wait(0.5),))
