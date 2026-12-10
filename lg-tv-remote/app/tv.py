"""Thin async wrapper around aiowebostv with a single action dispatcher."""
from __future__ import annotations

import asyncio
import difflib
import json
import os
from pathlib import Path

from aiowebostv import WebOsClient
from aiowebostv.buttons import BUTTONS

ACTIONS = [
    "key", "volume_set", "volume_up", "volume_down", "mute", "unmute",
    "power_on", "power_off", "launch_app", "set_input", "notify",
    "channel_up", "channel_down", "play", "pause", "stop", "status", "open_url",
]


class TVError(Exception):
    pass


def _match(query: str, options: dict[str, str]) -> str:
    """Return the id whose title best matches `query` (options: id -> title)."""
    q = query.strip().lower()
    by_title = {t.lower(): i for i, t in options.items()}
    if q in options:
        return q
    if q in by_title:
        return by_title[q]
    for t, i in by_title.items():
        if q in t:
            return i
    close = difflib.get_close_matches(q, list(by_title), n=1, cutoff=0.6)
    if close:
        return by_title[close[0]]
    raise TVError(f"No match for '{query}'. Options: {', '.join(sorted(options.values()))}")


class TV:
    def __init__(self, host: str, mac: str | None, key_file: Path, coding_url: str | None = None):
        self.host, self.mac, self.key_file, self.coding_url = host, mac, key_file, coding_url
        self.client: WebOsClient | None = None
        self._lock = asyncio.Lock()

    def _load_key(self) -> str | None:
        try:
            return json.loads(self.key_file.read_text()).get("client_key")
        except (OSError, ValueError):
            return None

    async def connect(self) -> None:
        """Connect and register. First run shows a pairing prompt on the TV."""
        async with self._lock:
            if self.client and self.client.is_connected():
                return
            if self.client:
                await self.client.disconnect()
            self.client = WebOsClient(self.host, client_key=self._load_key())
            try:
                await self.client.connect()
            except Exception as exc:  # TV off, wrong IP, pairing refused
                raise TVError(f"Cannot reach TV at {self.host}: {exc!r}") from exc
            if self.client.client_key:
                self.key_file.parent.mkdir(parents=True, exist_ok=True)
                self.key_file.write_text(json.dumps({"client_key": self.client.client_key}))
                os.chmod(self.key_file, 0o600)

    async def close(self) -> None:
        if self.client:
            await self.client.disconnect()

    def status(self) -> dict:
        c = self.client
        if not c or not c.is_connected():
            return {"connected": False}
        s = c.tv_state
        apps = {i: a.get("title", i) for i, a in s.apps.items()}
        inputs = {i: a.get("label", i) for i, a in s.inputs.items()}
        return {
            "connected": True, "on": s.is_on, "volume": s.volume, "muted": s.muted,
            "app": apps.get(s.current_app_id, s.current_app_id),
            "apps": sorted(apps.values()), "inputs": sorted(inputs.values()),
        }

    async def do(self, action: str, value: str | int | None = None) -> dict:
        if action not in ACTIONS:
            raise TVError(f"Unknown action '{action}'")
        if action == "power_on":  # works while the TV is off
            if not self.mac:
                raise TVError("TV_MAC is not set; cannot send Wake-on-LAN")
            await WebOsClient(self.host).turn_on([self.mac])
            return {"ok": True, "note": "Wake-on-LAN sent; TV needs ~10-20 s"}
        await self.connect()
        c = self.client
        assert c
        if action == "status":
            return self.status()
        if action == "key":
            name = str(value or "").upper()
            if name not in BUTTONS:
                raise TVError(f"Unknown key '{name}'")
            await c.button(name)
        elif action == "volume_set":
            await c.set_volume(max(0, min(100, int(value))))
        elif action == "volume_up":
            await c.volume_up()
        elif action == "volume_down":
            await c.volume_down()
        elif action in ("mute", "unmute"):
            await c.set_mute(action == "mute")
        elif action == "power_off":
            await c.power_off()
        elif action == "launch_app":
            apps = {i: a.get("title", i) for i, a in c.tv_state.apps.items()}
            await c.launch_app(_match(str(value), apps))
        elif action == "set_input":
            ins = {i: a.get("label", i) for i, a in c.tv_state.inputs.items()}
            await c.set_input(_match(str(value), ins))
        elif action == "open_url":
            url = str(value or self.coding_url or "")
            if not url.startswith(("http://", "https://")):
                raise TVError("open_url needs an http(s) URL or CODING_URL to be set")
            await c.launch_app_with_params("com.webos.app.browser", {"target": url})
        elif action == "notify":
            await c.send_message(str(value))
        elif action == "channel_up":
            await c.channel_up()
        elif action == "channel_down":
            await c.channel_down()
        elif action == "play":
            await c.play()
        elif action == "pause":
            await c.pause()
        elif action == "stop":
            await c.stop()
        return {"ok": True}
