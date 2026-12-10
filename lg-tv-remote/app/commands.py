"""Deterministic, local parser for spoken or typed TV commands (English + some Dutch).

Returns a list of (action, value) steps, or None if any clause is not understood.
"""
from __future__ import annotations

import re

KEYS = {
    "home": "HOME", "back": "BACK", "terug": "BACK", "ok": "ENTER", "enter": "ENTER",
    "select": "ENTER", "up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT",
    "omhoog": "UP", "omlaag": "DOWN", "links": "LEFT", "rechts": "RIGHT",
    "menu": "MENU", "info": "INFO", "exit": "EXIT", "guide": "GUIDE",
}
FIXED = [  # (regex over the whole clause, action) checked in order
    (r"(?:open |show |start )?(?:the )?(?:coding(?: environment)?|opencode|open code|code editor)", "open_url"),
    (r"(?:un ?mute|geluid aan|demp uit)", "unmute"),
    (r"(?:mute|silence|geluid uit|dempen|demp)", "mute"),
    (r"(?:volume up|louder|turn (?:it )?up|harder|luider|volume omhoog)", "volume_up"),
    (r"(?:volume down|quieter|softer|turn (?:it )?down|zachter|stiller|volume omlaag)", "volume_down"),
    (r"(?:(?:turn|switch|power|shut)(?: the)?(?: tv)? off|zet (?:de )?(?:tv )?uit|tv uit)", "power_off"),
    (r"(?:(?:turn|switch|power)(?: the)?(?: tv)? on|zet (?:de )?(?:tv )?aan|tv aan)", "power_on"),
    (r"(?:pause|pauze)", "pause"),
    (r"(?:play|resume|speel af|afspelen)", "play"),
    (r"stop", "stop"),
    (r"(?:channel up|next channel|volgende zender)", "channel_up"),
    (r"(?:channel down|previous channel|vorige zender)", "channel_down"),
]


def _clause(c: str) -> tuple[str, str | int | None] | None:
    c = c.strip()
    if not c:
        return None
    m = re.fullmatch(r"(?:set |put )?(?:the )?(?:volume|volume to|volume op|volume naar)(?: to| op| naar)?\s*(\d{1,3})(?: percent| procent)?", c)
    if m:
        return "volume_set", int(m.group(1))
    for rx, action in FIXED:
        if re.fullmatch(rx, c):
            return action, None
    if c in KEYS:
        return "key", KEYS[c]
    m = re.fullmatch(r"(?:input|source|bron|switch to|go to|ga naar)\s+(hdmi\s*\d|av|tuner|antenna)", c)
    if m:
        return "set_input", m.group(1)
    m = re.fullmatch(r"(?:open|launch|start|watch|put on|go to|play|speel|ga naar|zet)\s+(.+)", c)
    if m:
        target = re.sub(r"^(?:the|de|het)\s+", "", m.group(1))
        return ("set_input", target) if re.fullmatch(r"hdmi\s*\d", target) else ("launch_app", target)
    return None


def parse(text: str) -> list[tuple[str, str | int | None]] | None:
    t = re.sub(r"[^\w\s%]", " ", text.lower())
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"^(?:please|alsjeblieft|hey tv|tv)\s+", "", t)
    clauses = [c for c in re.split(r"\s+(?:and then|and|then|en dan|en)\s+", t) if c.strip()]
    steps = [_clause(c) for c in clauses]
    if not steps or any(s is None for s in steps):
        return None
    return steps  # type: ignore[return-value]
