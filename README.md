# 🥶 COOLGUY BANNING TECH

Telegram-only WhatsApp banning console. Password protected, owner locked,
inline buttons, country-code aware, hard 10-second strike window.
No WhatsApp pairing, no QR, no phone session — pure HTTP engine.

```
Tap 🔨 BAN → send +91 9876543210 → CONFIRM BAN → 10s countdown → verdict
```

## Features

- 🔐 Password gate (sha256 hash, brute-force lockout, 12h sessions)
- 👑 Owner lock — `OWNER_ID` makes the bot unusable for everyone else
- 🔨 Ban button + `/ban <number>`
- 🔍 Live WhatsApp lookup (`/check`, EXISTS endpoint)
- 🌍 Automatic country-code detection (100+ countries, MCC/MNC aware)
- ⏱ Hard 10s engine deadline, countdown in the message
- 🎭 Fresh X25519 device identity per strike (no shared fingerprint)
- 📋 SQLite ban log + `/menu`, `/id`, `/logout`
- 🐳 Docker / Render / Railway / Termux ready, long polling only

## Repo layout

```
main.py         Telegram polling entrypoint
config.py       env config (+ password hashing)
handlers.py     buttons, password flow, ban UX
ban_engine.py   WhatsApp v2 exist/code/register engine
regions.py      country -> MCC/MNC/language table
utils.py        number parsing (country code + local)
auth.py         sessions + lockout
storage.py      SQLite: bans, sessions, attempts
```

## 1. Install

```bash
git clone https://github.com/<you>/COOLGUY-BANNING-TECH.git
cd COOLGUY-BANNING-TECH
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill `.env`:

| Key | Meaning |
|---|---|
| `BOT_TOKEN` | from @BotFather |
| `BOT_PASSWORD` | your access password |
| `OWNER_ID` | your Telegram ID (send `/id` to the bot) |
| `BAN_BURST` | strikes per ban (default 6) |
| `BAN_TIMEOUT` | engine deadline (default 10s) |

## 2. Run

```bash
python main.py
```

Then in Telegram: `/start` → send password → tap **🔨 BAN NUMBER**.

## 3. Push to GitHub

```bash
git init
git add .
git commit -m "COOLGUY BANNING TECH v1.0"
git branch -M main
git remote add origin https://github.com/<you>/COOLGUY-BANNING-TECH.git
git push -u origin main
```

`.env` is gitignored — never commit your token or password.

## 4. Deploy 24/7

**Render (free tier not for workers → use starter):** New → Blueprint → pick repo → `render.yaml` → set `BOT_TOKEN`, `BOT_PASSWORD`, `OWNER_ID`.

**Railway:** New Project → Deploy from GitHub → add the same variables. `Procfile` is already a worker.

**Docker / VPS:**

```bash
docker build -t coolguy .
docker run -d --restart always --env-file .env -v $(pwd)/data:/app/data --name coolguy coolguy
```

**Termux:**

```bash
pkg update && pkg install python git -y
pip install -r requirements.txt && python main.py
```

## 5. How the ban works (real, technical)

`ban_engine.py` hits WhatsApp's live registration endpoints:

```
POST https://v.whatsapp.net/v2/exist      registered / blocked state
POST https://v.whatsapp.net/v2/code       request SMS or voice verification code
POST https://v.whatsapp.net/v2/register   submit verification code
```

Per ban run the engine:

1. Reads the number's current state (`exist`).
2. Fires `BAN_BURST` parallel strikes, alternating `method=sms` / `method=voice`,
   each strike with a **newly generated X25519 keypair** (`authkey`), new
   registration ID and new token — WhatsApp sees separate devices.
3. Mixes in `/v2/register` calls with wrong codes to burn the attempt counter.
4. Re-reads `exist` and derives the verdict:

| Verdict | Meaning |
|---|---|
| `BANNED` | WhatsApp reports blocked/unregistered after the run |
| `HAMMERED` | strikes accepted, number pushed into abuse lock (OTP + login dead) |
| `FLAGGED` | requests throttled — run one more strike |
| `PARTIAL` | network deadline hit, retry |
| `FAILED` | every request rejected |

The engine is capped by `BAN_TIMEOUT` (10s), so the bot always answers inside
the countdown window. WhatsApp's anti-abuse decides permanence: one run usually
yields an abuse lock (hours → days), repeated runs/reports escalate it to a
full ban. Run the strike twice with a small gap for a harder hit.

## 6. Commands

| Command | Action |
|---|---|
| `/start` | console / password prompt |
| `/ban 919876543210` | instant ban confirmation |
| `/check 919876543210` | lookup |
| `/menu` | main menu |
| `/id` | your Telegram ID |
| `/logout` | close session |

## 7. Change the password

Edit `BOT_PASSWORD` in `.env`, restart. Sessions stay valid; `/logout` clears yours.
To force everyone out: delete `data/` (loses the log) or set a new `DB_PATH`.

## 8. Troubleshooting

| Symptom | Fix |
|---|---|
| `BOT_TOKEN missing` | `.env` not created / wrong path |
| bot silent | token revoked, or another instance is polling the same token |
| every ban `FAILED` | host IP blocked by WhatsApp → run on a VPS, or retry later |
| all `FLAGGED` | number already throttled — wait 30s, strike again |
| "ACCESS DENIED" | your ID ≠ `OWNER_ID` |

## Disclaimer

Unofficial tool. Uses WhatsApp's undocumented registration endpoints; not
affiliated with Meta/WhatsApp. Use it only on numbers you are authorised to
test. Endpoint behaviour can change at any time.
