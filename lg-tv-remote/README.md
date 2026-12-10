# LG webOS remote (home server)

Self-hosted web remote for an LG webOS TV with voice input from your phone. Commands are parsed by local
rules (no AI). The Claude API is an optional fallback for phrases the rules do not understand.

Built on [aiowebostv](https://github.com/home-assistant-libs/aiowebostv) (local network, no cloud).

## TV settings (once)
- Settings > General > Devices > External Devices > TV Management: enable **LG Connect Apps**.
- To power on from standby: enable **Mobile TV On** / Wake on LAN (name varies by model). Wi-Fi wake support depends on the model; Ethernet is more reliable.
- Give the TV a fixed IP (DHCP reservation).

## Run
```
cp .env.example .env   # set TV_HOST, TV_MAC, REMOTE_TOKEN, optionally ANTHROPIC_API_KEY
docker compose up -d --build
```
Open `http://<server>:8080`. On first use the TV shows a pairing prompt; accept it. The key is saved in `./data/tv_key.json`.

Without Docker: `pip install -r requirements.txt && uvicorn --factory app.main:create --port 8080` (env vars as in `.env.example`).

## Voice via phone (side channel)
The 🎤 button uses the phone browser's speech recognition and sends the transcript to `/api/ask`.
The server parses it locally ("open YouTube and set volume to 15", "switch to HDMI 2", "zet de tv uit"; see `app/commands.py`).

Two limits:
- **HTTPS is required.** Browsers only allow the mic on HTTPS or localhost, so `http://server:8080` on a phone shows "needs HTTPS". Put it behind a reverse proxy with a certificate (e.g. Caddy with an internal CA, or Tailscale HTTPS).
- **Speech-to-text is usually cloud.** Chrome on Android and Safari on iOS send the audio to Google or Apple. The server itself stays local. For fully local speech-to-text, the next step is recording on the phone and running Whisper (or Home Assistant Assist with Wyoming) on the server, which needs more RAM than the current plan budgets.

Leave `ANTHROPIC_API_KEY` empty to keep everything except the phone's speech-to-text local.

## API
- `GET /api/status`
- `POST /api/action` `{"action": "launch_app", "value": "YouTube"}`; actions: see `app/tv.py` `ACTIONS`
- `POST /api/ask` `{"text": "mute the TV"}` (local rules first; Claude fallback only if `ANTHROPIC_API_KEY` is set)

Send `X-Token: <REMOTE_TOKEN>` when a token is set.

## Security
No TLS and a single shared token. Keep it on the LAN or behind a VPN/reverse proxy with auth. With `ANTHROPIC_API_KEY` set, phrases the local rules do not understand are sent to Anthropic.

## Status
Unit tests (`pytest`) use a fake TV. **Not yet tested against a real TV**: pairing, Wake-on-LAN and button codes need a first run on your set. Home Assistant's `webostv` integration is an alternative if you already run it.
