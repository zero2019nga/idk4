# limits free bot — x.2re upgrade

Railway/Docker-ready Discord bot.

## Commands

- `/freelink` — link app.at token for this runtime session only.
- `/freeunlink` — remove linked token.
- `/setmethod` — choose x.2re.
- `/freemines` — prediction embed.
- `/update` — latest update embed.
- `/ping` — health check.
- `/maintenancestart` / `/maintenanceend` — owner only.

## Important

This bot keeps links RAM-only. No database. No file token storage.
If Railway restarts/redeploys, users must `/freelink` again.

## Railway variables

BOT_TOKEN=your Discord bot token
ALLOWED_CHANNEL_ID=your prediction channel ID
ANNOUNCEMENT_CHANNEL_ID=your announcement channel ID
OWNER_ID=your Discord user ID

Optional:
MAX_MINES=5
MAX_SAFE_SPOTS=7
HISTORY_COUNT=500

## Start

Dockerfile is included. Railway should auto-build with Docker.

Local:
pip install -r requirements.txt
python main.py
