# LG webOS remote (home server)

Self-hosted web remote for an LG webOS TV, with optional natural-language control
("put on Netflix and set volume to 15") through the Claude API.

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

## API
- `GET /api/status`
- `POST /api/action` `{"action": "launch_app", "value": "YouTube"}`; actions: see `app/tv.py` `ACTIONS`
- `POST /api/ask` `{"text": "mute the TV"}` (needs `ANTHROPIC_API_KEY`)

Send `X-Token: <REMOTE_TOKEN>` when a token is set.

## Security
No TLS and a single shared token. Keep it on the LAN or behind a VPN/reverse proxy with auth. The AI endpoint sends your command text, and TV app/input names via tool results, to Anthropic.

## Status
Unit tests (`pytest`) use a fake TV. **Not yet tested against a real TV**: pairing, Wake-on-LAN and button codes need a first run on your set. Home Assistant's `webostv` integration is an alternative if you already run it.
