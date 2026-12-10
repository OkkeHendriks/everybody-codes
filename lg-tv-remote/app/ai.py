"""Natural-language control: Claude picks TV actions via tool use."""
from __future__ import annotations

import os

from anthropic import AsyncAnthropic

from .tv import ACTIONS, TV, TVError

TOOL = {
    "name": "tv",
    "description": (
        "Control the LG webOS TV. `value` meaning per action: key=button name "
        "(HOME, BACK, ENTER, UP, DOWN, LEFT, RIGHT, MENU, INFO, 0-9...), "
        "volume_set=0-100, launch_app=app name (e.g. Netflix, YouTube), "
        "set_input=input label (e.g. HDMI 2), notify=text to show. "
        "Other actions need no value. Use status first if you need the app or input list."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ACTIONS},
            "value": {"type": ["string", "integer", "null"]},
        },
        "required": ["action"],
    },
}


async def run(tv: TV, command: str) -> str:
    client = AsyncAnthropic()  # reads ANTHROPIC_API_KEY
    model = os.environ.get("AI_MODEL", "claude-haiku-5-5")
    messages = [{"role": "user", "content": command}]
    system = "You operate a living-room TV. Execute the request with the tv tool, then reply in one short sentence."
    for _ in range(6):
        resp = await client.messages.create(
            model=model, max_tokens=512, system=system, tools=[TOOL], messages=messages)
        messages.append({"role": "assistant", "content": resp.content})
        calls = [b for b in resp.content if b.type == "tool_use"]
        if not calls:
            return "".join(b.text for b in resp.content if b.type == "text") or "Done."
        results = []
        for b in calls:
            try:
                out = str(await tv.do(b.input["action"], b.input.get("value")))
                err = False
            except (TVError, ValueError) as exc:
                out, err = str(exc), True
            results.append({"type": "tool_result", "tool_use_id": b.id, "content": out, "is_error": err})
        messages.append({"role": "user", "content": results})
    return "Stopped after too many steps."
