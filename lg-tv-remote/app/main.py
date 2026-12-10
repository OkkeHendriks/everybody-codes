from __future__ import annotations

import hmac
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ai
from .tv import TV, TVError

class Act(BaseModel):
    action: str
    value: str | int | None = None


class Say(BaseModel):
    text: str


STATIC = Path(__file__).parent.parent / "static"


def make_app(tv: TV | None = None) -> FastAPI:
    tv = tv or TV(os.environ["TV_HOST"], os.environ.get("TV_MAC"),
                  Path(os.environ.get("DATA_DIR", "data")) / "tv_key.json")

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        await tv.close()

    app = FastAPI(title="LG webOS remote", lifespan=lifespan)

    def auth(x_token: str | None = Header(default=None)) -> None:
        want = os.environ.get("REMOTE_TOKEN", "")
        if want and not hmac.compare_digest(x_token or "", want):
            raise HTTPException(401, "Bad or missing X-Token")

    @app.get("/api/status", dependencies=[Depends(auth)])
    async def status():
        try:
            await tv.connect()
        except TVError:
            pass
        return tv.status()

    @app.post("/api/action", dependencies=[Depends(auth)])
    async def action(a: Act):
        try:
            return await tv.do(a.action, a.value)
        except (TVError, ValueError) as exc:
            raise HTTPException(400, str(exc))

    @app.post("/api/ask", dependencies=[Depends(auth)])
    async def ask(s: Say):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise HTTPException(503, "ANTHROPIC_API_KEY not set")
        return {"reply": await ai.run(tv, s.text)}

    @app.get("/")
    async def index():
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


def create() -> FastAPI:  # uvicorn --factory app.main:create
    return make_app()
