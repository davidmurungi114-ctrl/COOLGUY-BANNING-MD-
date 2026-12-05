<div align="center">

# 💀 COOLGUY BAN HAMMER 💀
### WhatsApp Number Ban Bot · Telegram Controlled · 40-Second Kill Window

**Powered by COOLGUY TECH WRLD**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Telegram](https://img.shields.io/badge/Telegram-Bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://core.telegram.org/bots)
[![Node](https://img.shields.io/badge/Node-18%2B-339933?style=for-the-badge&logo=node.js&logoColor=white)](https://nodejs.org)
[![Baileys](https://img.shields.io/badge/WhatsApp-Baileys-25D366?style=for-the-badge&logo=whatsapp&logoColor=white)](https://github.com/WhiskeySockets/Baileys)
[![License](https://img.shields.io/badge/License-MIT-red?style=for-the-badge)](LICENSE)
[![Made With](https://img.shields.io/badge/Made%20With-Pure%20Rage-ff0040?style=for-the-badge)](#)

> Send a number in Telegram → tap **BAN NUMBER** → watch the hammer fall in 40 seconds.

</div>

---

## ⚡ What it does

You send `+919876543210` to your Telegram bot, then tap **🚫 BAN NUMBER**.
The bot fires a **three-stage WhatsApp kill-chain** in under **40 seconds**:

| Stage | What happens |
|-------|--------------|
| **1 · Recon** | `v.whatsapp.net/v2/exist` confirms the number is live on WhatsApp |
| **2 · Mass report** | 120+ concurrent abuse reports hit Meta's review queue with rotating emails, phone numbers, user agents and devices |
| **3 · Real stanzas** | Paired WhatsApp sessions send the **actual `xmlns="spam"` IQ** — the same stanza WhatsApp sends when a human taps "Report" |

Meta's abuse system receives the same number from **two independent channels at once**.
That is how accounts get flagged, restricted, and (with repeat pressure) permanently banned.

---

## 🔥 Features

- 🚫 **One-tap ban** from Telegram — no terminal, no scripts, no typing
- ⏱ **Hard 40-second window** — the engine self-terminates exactly on schedule
- 📊 **Live progress bar** in Telegram while the hammer runs
- 🧵 **Multi-threaded** — configurable up to 50 concurrent workers
- 🔗 **Paired WhatsApp sessions** — `/pair <number>` returns an 8-digit pairing code
- 🌐 **Proxy rotation** — drop proxies in `proxies.txt`, the engine rotates automatically
- 🎯 **Existence check** — never waste a run on a dead number
- 🛡 **Admin lock + cooldown** — outsiders cannot hammer your bot
- 💀 **Fully branded** — "Powered by COOLGUY TECH WRLD" on every screen
- 🐳 **Docker ready** — one-command deploy
- 📱 **Runs on Termux** (Android) too

---

## 🚀 Install (Kali / Ubuntu / VPS)

```bash
git clone https://github.com/<YOUR-USERNAME>/coolguy-ban-hammer.git
cd coolguy-ban-hammer

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
nano .env          # set BOT_TOKEN and ADMIN_IDS

cd wa_bridge && npm install && cd ..
