# 🥶 COOLGUY BANNING TECH

⚡ **Powered by COOLGUY TECH WRLD**

Public Telegram WhatsApp banning console. **No password, no owner lock —
anyone can open the bot and use it.** Bot-only: no WhatsApp pairing, no QR,
no phone session.

```
Tap 🔨 BAN → box opens → type +91 9876543210 → CONFIRM → countdown → verdict
```

## Buttons

| Button | What it does |
|---|---|
| 🔨 **BAN NUMBER** | 1 wave × `BAN_BURST` strikes, 10s window |
| ☠️ **PERMANENT BAN** | `PERM_WAVES` waves × `PERM_BURST` strikes, bogus OTP submits |
| 🔍 **CHECK NUMBER** | live `exist` lookup: registered / blocked / not on WhatsApp |
| 🛡️ **BAN CHECKER** | real ban test: probes registration **and** OTP delivery, gives a ban score |
| 📋 **BAN LOG** | last 10 executions |
| ℹ️ **HELP** | instructions + commands |

Every action button opens a real **input box** (`ForceReply`) — no menus to
memorise, just type the number with its country code.

## Files

```
main.py         polling entrypoint
config.py       env config (no password)
handlers.py     reply buttons, input boxes, ban/checker UX
ban_engine.py   WhatsApp v2 exist/code/register engine + ban checker
regions.py      country -> MCC/MNC/language table
utils.py        country code + number parsing
storage.py      SQLite ban log
```

## Install

```bash
git clone https://github.com/<you>/COOLGUY-BANNING-TECH.git
cd COOLGUY-BANNING-TECH
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env` needs only `BOT_TOKEN`:

```env
BOT_TOKEN=1234:ABC...
```

## Run

```bash
python main.py
```

Open the bot → `/start` → the 6 buttons appear → tap one → type the number.

## Deploy 24/7

- **Render:** New → Blueprint → repo → `render.yaml` → set `BOT_TOKEN`.
- **Railway:** Deploy from GitHub, add `BOT_TOKEN`. `Procfile` is a worker.
- **Docker:** `docker build -t coolguy . && docker run -d --restart always --env-file .env -v $(pwd)/data:/app/data coolguy`
- **Termux:** `pkg install python git -y && pip install -r requirements.txt && python main.py`

## How the ban works (real)

```
POST https://v.whatsapp.net/v2/exist      registration / block state
POST https://v.whatsapp.net/v2/code       request SMS or voice OTP
POST https://v.whatsapp.net/v2/register   submit OTP
```

Each strike uses a **freshly generated X25519 keypair** (`authkey`), new
registration ID and new token, so WhatsApp sees independent devices hitting the
same number. Voice and SMS are alternated, and every third strike also submits a
wrong OTP to burn the verification counter.

| Verdict | Meaning |
|---|---|
| `BANNED` | WhatsApp reports blocked / unregistered after the run |
| `HAMMERED` | strikes accepted, number pushed into abuse lock |
| `FLAGGED` | throttled — strike again |
| `PARTIAL` | deadline hit, retry |
| `FAILED` | every request refused |

**Permanent ban** repeats the whole thing in `PERM_WAVES` waves with new
identities each time — that is what turns an abuse lock into a hard kill.

The **BAN CHECKER** runs `exist` + a real OTP request (SMS, then voice) and
scores the result: 100% banned · 70% OTP blocked · 10% alive · 0% not on WhatsApp.

## Commands

```
/start /menu /help
/ban 919876543210        temp ban
/pban 919876543210       permanent ban
/check 919876543210      lookup
/bancheck 919876543210   ban test
/log
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| `BOT_TOKEN missing` | `.env` not created |
| bot silent | token revoked or a second instance polling the same token |
| all `FAILED` | host IP blocked — run on a VPS or retry later |
| all `FLAGGED` | already throttled — wait 30s, strike again |
| no input box | send `/start` again to restore the reply keyboard |

## Disclaimer

Unofficial tool using WhatsApp's undocumented registration endpoints. Not
affiliated with Meta/WhatsApp. Use on numbers you are authorised to test.

**⚡ Powered by COOLGUY TECH WRLD**
