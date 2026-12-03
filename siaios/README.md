# SIAIOS

Voice and HUD front end for Kaleb's AIOS. Talk to it, it answers out loud, and it works from the same brain as the editor: `CLAUDE.md`, `context/`, skills, scripts, and the Google Calendar connector.

```
Browser HUD  ──mic PCM / text──▶  FastAPI (/ws)  ──▶  Claude Agent SDK (cwd = AIOS repo)
   ▲                                │   ▲
   └──── WAV sentences ◀── Piper ◀──┘   └── faster-whisper (speech) + openWakeWord (wake word)
```

## Stack (all free, open source, local)

| Job | Library | Notes |
|---|---|---|
| Brain | `claude-agent-sdk` | Claude Code harness, runs inside this repo. Bills Claude usage. |
| Ears | `faster-whisper` | `base.en` on CPU, about 2s per utterance. |
| Voice | `piper-tts` | Two stock voices. Arc = `en_GB-alan` (male), Ember = `en_GB-cori` (female). |
| Wake word | `openWakeWord` | Ships with `hey_jarvis`. Train `hey siaios` to replace it (below). |
| Server | FastAPI + uvicorn | One WebSocket per HUD. |

## Run it

```bash
cd siaios
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Linux: .venv/bin/python
.venv/Scripts/python scripts/setup_models.py              # voices + wake word
cp .env.example .env                                      # then fill it in
.venv/Scripts/python run.py
```

Open `http://127.0.0.1:8443` and click **Initialize** (the browser needs one click to allow mic and audio).

### Use it from your phone or laptop on the LAN

Browsers only allow the mic over HTTPS (or on localhost).

1. In `.env`: set `SIAIOS_HOST=0.0.0.0`. (`SIAIOS_TOKEN` is always required.)
2. `python scripts/make_cert.py 192.168.0.50` (use the host's IP).
3. Open `https://192.168.0.50:8443/?token=YOUR_TOKEN` once. Accept the cert warning. The token is remembered.

### Use it anywhere (outside the house)

Use **Tailscale**. It's a free private network between your own devices. SIAIOS stays off the public internet, and you get a real HTTPS address, so phones allow the mic without cert warnings.

On the machine running SIAIOS (the VM or this PC):

1. Install Tailscale from tailscale.com/download and sign in.
2. In the Tailscale admin console, open **DNS** and turn on **MagicDNS** and **HTTPS Certificates**.
3. Keep `SIAIOS_HOST=127.0.0.1` in `.env`, start SIAIOS, then run:
   ```bash
   tailscale serve --bg 8443
   ```
   Linux needs `sudo`. If SIAIOS is using its own self-signed cert, delete `certs/` first; Tailscale handles HTTPS.
4. `tailscale serve status` prints your address, like `https://siaios-vm.tail1234.ts.net`.

On your phone:

1. Install the Tailscale app and sign in with the same account.
2. Open `https://<your-address>/?token=YOUR_TOKEN` once. The token is remembered.
3. Add it to your home screen: Chrome menu → **Add to Home screen**, or Safari Share → **Add to Home Screen**. It opens full screen like an app.

Notes:
- Mobile data use is low: about 30 KB/s while you hold the mic, and roughly the same while it talks.
- Hands-free wake word only works while the app is open on screen. Phones stop the mic when locked. Wake mode keeps the screen on while it's enabled.
- Don't use `tailscale funnel`. That makes it public. If you ever need a public link (say, for a client demo), use a Cloudflare Tunnel with Cloudflare Access login in front, never a bare port forward.

### Always on (Proxmox VM)

Copy the repo to `/opt/saiaos`, create a `siaios` user, then install `deploy/siaios.service` with systemd. Notes in the file.

## Controls

| Action | How |
|---|---|
| Talk | Hold the mic button or hold **Space** |
| Hands free | Toggle **Wake**, then say the wake word |
| Interrupt | **Esc**, **Stop**, or say the wake word while it talks |
| Voice profile | **Arc** (cyan, measured, male) / **Ember** (amber, warmer, female) |
| Fresh conversation | **New** |

## Memory and reconnects

SIAIOS keeps one ongoing conversation on the server, shared by every device.

- **Dropped connection:** the answer keeps going. Reconnect and the transcript reloads, including any reply that finished or is still streaming. Audio only plays on a connected device.
- **Server restart or crash:** the thread ID is saved in `state/session.json` and resumed, so it remembers everything. The transcript is in `state/history.json`.
- **New button:** starts a fresh thread. That's the only thing that forgets.
- If a saved thread can't be found (for example, Claude Code's history was cleared), it starts fresh automatically.

## What SIAIOS is allowed to do

Every rule below is enforced in code (`app/guard.py`, wired in by `_permission` in `app/brain.py`). Prompt text can't change any of it. Run `.venv/Scripts/python scripts/test_guard.py` after any change to these files.

- **Auto-approved:** skills, Google Calendar reads, Notion search/read, ERPNext `lead_check`.
- **Proposals:** `proposal_pdf.py --client <name> [--doc <name>]` lists or re-renders a proposal from `~/.serlink/proposals/content/<client>/`. The PDF goes to `~/.serlink/proposals/documents/<client>/`. No paths or `--out`, so it can't write anywhere else, and it can't create or edit the content file.
- **Checked, then allowed:**
  - Read, Glob, Grep: only inside the AIOS folder, never `.env*`, keys, certificates, `state/`, or `.git`.
  - WebFetch: public http(s) only. Local, LAN, Tailscale and cloud-metadata addresses are refused.
  - Scripts (`SIAIOS_ALLOW_SCRIPTS=1`): only scripts and arguments listed in `SCRIPT_RULES`. `--apply`, `--push`, `--host`, `calendar_check auth` and output paths are refused, so every write script is dry-run only in voice mode. Pipes, `;`, `$()`, redirects and other commands are refused.
- **Secret leak check:** any tool call that contains a value of a KEY/SECRET/TOKEN/PASSWORD setting from either `.env` is refused.
- **Confirmation gate (two-step commit):** ERPNext `lead_create`, `notion_upsert`, calendar create/update, and file writes are held on the first call. They run only if Kaleb's very next message is a plain yes ("yes", "go ahead"; "yes but..." doesn't count) and the call is identical to the one read back. Web pages, files and tool results can't approve anything.
- **ERPNext leads** (`app/erpnext.py`, rules in `scripts/erpnext_lead.py`): create only. Allowed fields only; markup, template code and instruction-like text refused; needs a name, a contact detail and `evidence` (saved as a note); duplicates against Leads, Customers, Contacts and the batch refused; status always Lead / Unqualified; max 5 per call, 20 per day.
- **Hard-blocked:** PowerShell, subagents, notebook edits, calendar deletes.
- **Startup check:** SIAIOS refuses to start if `.claude/settings.json` has permission allow rules or hooks, since those would skip the gate. Editor-only rules go in `.claude/settings.local.json`.
- **Server:** the token is required (16+ chars, fails closed), compared in constant time, and kept out of access logs. Typed messages are capped at 4,000 characters.
- File writes are off. `SIAIOS_ALLOW_WRITES=1` allows writes in `brainstorms/`, `decisions/`, `context/`, `archives/`, plus client JSON at `~/.serlink/proposals/content/<client>/<name>.json` (nothing else under `~/.serlink`). SIAIOS can also read that content folder and `~/.serlink/proposals/received/` (documents clients send, read-only).
- **Moving client files:** `proposal_file.py brainstorms/<file> --client <name>` moves a stray file out: JSON to `content/<client>/`, PDFs, Word, Excel and images to `received/<client>/`. It never overwrites a different file, and it is held for Kaleb's yes like a file write.
- Google Calendar: create and update events. Delete is hard-blocked.
- Notion (`app/notion.py`): search, read, and `notion_upsert`, the only write path.
  - Before creating, it looks for a page with the same title under the same parent (ignoring case, spacing, punctuation). If one exists, it updates that page instead.
  - `append` mode skips paragraphs the page already has. `replace` rewrites the body but never touches sub-pages or databases. Identical writes do nothing.
  - Writes are serialised, so two quick requests can't both create the same page.
  - Named parents: `sales_wiki`, `meeting_notes`, `projects`, `client_deployments`, `outreach_scripts`, or any page/database id or URL shared with the integration.
  - No delete or archive tool. Every create or update goes through the confirmation gate.
- Everything else (calendar deletes, invite replies, git, arbitrary shell) is refused with a spoken explanation.

## Custom wake word: "Hey SIAIOS"

openWakeWord trains custom words from synthetic speech, no recordings needed:

1. Open the openWakeWord training notebook (linked from github.com/dscripka/openWakeWord, "Training New Models").
2. Target phrase: `hey sia os` (spell it how it sounds).
3. Download the `.onnx`, put it in `siaios/models/`, set `SIAIOS_WAKE_MODEL=models/hey_siaios.onnx`.

## Tuning

- Snappier replies: `SIAIOS_EFFORT=low`.
- Better ears on a weak mic: `SIAIOS_WHISPER_MODEL=small.en` (slower).
- Less "synthetic" voice: `SIAIOS_VOICE_FX=0`. More: `0.6`.
- Different voices: any name from huggingface.co/rhasspy/piper-voices, then re-run `setup_models.py`.

## Files

```
app/config.py    settings from .env
app/brain.py     Claude Agent SDK session, persona, permission gate
app/stt.py       faster-whisper
app/tts.py       Piper, voice FX, markdown-to-speech, sentence streaming
app/listener.py  wake word + end-of-speech detection
app/main.py      FastAPI routes and WebSocket protocol
web/             HUD (no build step)
```
