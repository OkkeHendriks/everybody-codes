# AI coding environment on the TV

OpenCode runs in a locked-down container on a server. The TV only displays its web UI in the built-in browser.
Nothing runs on the TV.

## Run
```
cp .env.example .env     # password, BIND_IP, optional API key
mkdir -p workspace && git clone <a repo> workspace/<name>
docker compose up -d --build
```
Open `http://<BIND_IP>:4096` on a phone first (user `opencode`, your password), choose a project folder, add a model provider.

## Show it on the TV
With the `lg-tv-remote` app configured with `CODING_URL=http://<BIND_IP>:4096`, say or type "open coding" (or POST `{"action":"open_url"}`).
It launches the TV browser at that URL. Manual route: open the TV's Web Browser and type the URL.
Input: send prompts from the phone (same URL, same session) and use the TV as the big screen.

## Safety
- The agent runs shell commands. Mount only throwaway or code-only repositories in `workspace/`. No secrets, no Home Assistant config, no `.env` files.
- Plain HTTP with Basic auth: the password crosses the LAN in clear text, and the TV cannot easily trust a private CA. Restrict the port by firewall to the phone and TV addresses. No port forwarding.
- A container is weaker isolation than a VM. Run this compose project inside its own VM.
- OpenCode contacts `models.opencode.ai` (seen when testing) and your chosen model provider. Your code and prompts go to that provider.

## Status
Verified here: `opencode web` and `opencode serve` flags and Basic-auth behaviour (401 without password, 200 with it) on version 1.19.6.
Not verified: the Docker build, rendering in an LG TV browser (depends on webOS version), and the TV browser launch parameter.
