# 🥶 COOLGUY REPORT DESK

⚡ Powered by COOLGUY TECH WRLD — private, owner-only Telegram desk that runs
WhatsApp reporting campaigns and proves they happened.

It does **not** press a ban button (no external tool can). It keeps the number,
the reason, and a dated log of every report you file from real WhatsApp
accounts — which is what actually accumulates in WhatsApp's abuse review.

## Buttons

| Button | Action |
|---|---|
| ➕ ADD NUMBER | number + reason → new campaign |
| 📋 CAMPAIGNS | progress bar per number, last report date |
| ✅ LOG A REPORT | one tap per report you filed |
| 📊 STATS | campaigns + reports total |

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env     # BOT_TOKEN + OWNER_ID
python main.py
```

Get your numeric ID from @userinfobot. Only that ID can use the bot.

## The flow that works

1. Save the number here (➕ ADD NUMBER).
2. In WhatsApp: open the chat → contact info → **Report** → pick a reason.
   Add a short note if prompted.
3. Tap ✅ LOG A REPORT.
4. Repeat from **different WhatsApp accounts**, on **different days** —
   1 report from 1 account is noise; 5 spread over a week is a pattern.
5. Keep screenshots of the abuse; they matter if it escalates.

## Files

```
main.py       polling entrypoint
handlers.py   buttons, input boxes, views
storage.py    SQLite: targets + reports
config.py     env config
```
