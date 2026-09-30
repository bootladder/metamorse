"""On-screen feedback. Implements `core.Observer`; the core never imports it."""
from .popup import PopupObserver
from .render import Row, Span, rows, spans

__all__ = ["PopupObserver", "Row", "Span", "rows", "spans"]
