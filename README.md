# MA BOT 🤖

Discord bot with slash commands, anti-spam, anti-phishing, giveaways, and more.

## Features
- 🎮 Fun commands (joke, meme, rps, 8ball, coinflip)
- 📢 Admin (announce, mute, kick, ban, lock)
- 🎁 Giveaway system
- 🛡️ Anti-spam & anti-phishing
- 📊 Server stats
- 🔇 Auto DM on kick/ban
- 📋 Auto logging

## Deploy to Railway (free 24/7)
1. Upload all files to a GitHub repo
2. Go to https://railway.app → Login with GitHub
3. New Project → Deploy from GitHub repo
4. Add Variable: `DISCORD_TOKEN` = your bot token
5. Done! Bot runs 24/7

## Deploy to Render (free)
1. Upload to GitHub
2. Go to https://render.com → New Background Worker
3. Connect GitHub repo
4. Add env var: `DISCORD_TOKEN`
5. Deploy

## Run locally
```bash
pip install -r requirements.txt
python3 bot.py
```
