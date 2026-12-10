import asyncio
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import make_app
from app.tv import TV, TVError, _match


class FakeClient:
    client_key = "k"
    def __init__(self):
        self.calls = []
        s = type("S", (), {})()
        s.apps = {"netflix": {"title": "Netflix"}, "youtube.leanback.v4": {"title": "YouTube"}}
        s.inputs = {"HDMI_2": {"label": "HDMI 2"}}
        s.is_on, s.volume, s.muted, s.current_app_id = True, 12, False, "netflix"
        self.tv_state = s
    def is_connected(self): return True
    async def disconnect(self): pass
    def __getattr__(self, name):
        async def f(*a): self.calls.append((name, a))
        return f


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.delenv("REMOTE_TOKEN", raising=False)
    tv = TV("1.2.3.4", "aa:bb:cc:dd:ee:ff", tmp_path / "key.json")
    tv.client = FakeClient()
    return tv, TestClient(make_app(tv))


def test_status(setup):
    _, c = setup
    j = c.get("/api/status").json()
    assert j["volume"] == 12 and j["app"] == "Netflix" and "YouTube" in j["apps"]


def test_actions(setup):
    tv, c = setup
    assert c.post("/api/action", json={"action": "launch_app", "value": "youtube"}).status_code == 200
    assert ("launch_app", ("youtube.leanback.v4",)) in tv.client.calls
    c.post("/api/action", json={"action": "volume_set", "value": 150})
    assert ("set_volume", (100,)) in tv.client.calls
    c.post("/api/action", json={"action": "key", "value": "home"})
    assert ("button", ("HOME",)) in tv.client.calls
    c.post("/api/action", json={"action": "set_input", "value": "hdmi2"})
    assert ("set_input", ("HDMI_2",)) in tv.client.calls


def test_bad_inputs(setup):
    _, c = setup
    assert c.post("/api/action", json={"action": "explode"}).status_code == 400
    assert c.post("/api/action", json={"action": "key", "value": "NOPE"}).status_code == 400
    assert c.post("/api/action", json={"action": "launch_app", "value": "zzzzzz"}).status_code == 400


def test_token(setup, monkeypatch):
    _, c = setup
    monkeypatch.setenv("REMOTE_TOKEN", "s3cret")
    assert c.get("/api/status").status_code == 401
    assert c.get("/api/status", headers={"X-Token": "s3cret"}).status_code == 200


def test_match():
    assert _match("you tube", {"a": "YouTube"}) == "a"
    with pytest.raises(TVError):
        _match("x", {"a": "YouTube"})


from app.commands import parse


def test_parse():
    assert parse("Open YouTube and set volume to 15") == [("launch_app", "youtube"), ("volume_set", 15)]
    assert parse("Please turn the TV off.") == [("power_off", None)]
    assert parse("unmute") == [("unmute", None)]
    assert parse("switch to HDMI 2") == [("set_input", "hdmi 2")]
    assert parse("zet de tv aan") == [("power_on", None)]
    assert parse("volume 20") == [("volume_set", 20)]
    assert parse("tell me a joke") is None


def test_ask_local(setup, monkeypatch):
    tv, c = setup
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    j = c.post("/api/ask", json={"text": "open netflix and mute"}).json()
    assert j["via"] == "local"
    assert ("launch_app", ("netflix",)) in tv.client.calls and ("set_mute", (True,)) in tv.client.calls
    assert c.post("/api/ask", json={"text": "tell me a joke"}).status_code == 422


def test_open_coding(tmp_path):
    tv = TV("1.2.3.4", None, tmp_path / "k.json", "http://h:4096")
    tv.client = FakeClient()
    assert parse("open coding") == [("open_url", None)]
    asyncio.run(tv.do("open_url"))
    assert ("launch_app_with_params", ("com.webos.app.browser", {"target": "http://h:4096"})) in tv.client.calls
    with pytest.raises(TVError):
        asyncio.run(tv.do("open_url", "file:///etc/passwd"))
