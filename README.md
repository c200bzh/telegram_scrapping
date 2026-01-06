# Telegram Message Listener

A Python script that listens to Telegram messages via the Bot API and stores them in PostgreSQL. It also tracks **forum topics** and **group member counts** over time.

---

## Features

- **Real-time message polling** using Telegram's `getUpdates` long polling
- **PostgreSQL storage** for all messages with full JSON payload
- **Forum topic tracking** - automatically captures topic names when created/edited
- **Member count history** - tracks group/supergroup/channel member counts over time
- **Local file backup** - saves updates to `updates.json`

---

## Prerequisites

1. **Telegram Bot** - Create one via [@BotFather](https://t.me/botfather) see [bot_tutoriel.md](bot_tutoriel.md) for more details
2. **PostgreSQL** - Running instance with credentials
3. **Python 3.x** with pip

---

## Installation

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## Configuration

Create a `.env` file in the project directory:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=telegram
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_SCHEMA=telegram
```

---

## Usage

```bash
python telegram_script.py
```

The script will:
1. Connect to PostgreSQL and create tables if needed
2. Load cached topic names from database
3. Poll Telegram for new messages
4. For each message:
   - Extract and cache any topic info
   - Enrich message with topic name and member count
   - Print to console
   - Save to `updates.json` file
   - Save to `updates` table
   - Track member count in `chat_info` table

Press `Ctrl+C` to stop.

---

## Database Schema

The script automatically creates two tables:

### `updates` - Main message storage

| Column | Type | Description |
|--------|------|-------------|
| `update_id` | BIGINT | Telegram update ID (primary key) |
| `chat_id` | BIGINT | Chat/group/channel ID |
| `message_id` | BIGINT | Message ID within the chat |
| `from_user_id` | BIGINT | Sender's Telegram user ID |
| `from_username` | TEXT | Sender's username |
| `message_text` | TEXT | Message content |
| `message_date` | TIMESTAMP | When the message was sent |
| `member_count` | INTEGER | Group member count at time of message |
| `raw_json` | JSONB | Full Telegram update as JSON |
| `created_at` | TIMESTAMP | When the record was inserted |

### `chat_info` - Topics & member count history

| Column | Type | Description |
|--------|------|-------------|
| `id` | SERIAL | Auto-increment primary key |
| `chat_id` | BIGINT | Chat/group/channel ID |
| `chat_title` | TEXT | Group/channel title |
| `chat_type` | TEXT | `group`, `supergroup`, or `channel` |
| `thread_id` | BIGINT | Forum topic thread ID (NULL for member counts) |
| `topic_name` | TEXT | Forum topic name (NULL for member counts) |
| `member_count` | INTEGER | Member count (NULL for topic records) |
| `recorded_at` | TIMESTAMP | When the record was created |

---

## Important Notes

1. Check [bot_tutoriel.md](bot_tutoriel.md) to add the bot to the group

2. **Forum topics** - Topic names are captured when:
   - A topic is created (`forum_topic_created`)
   - A topic is renamed (`forum_topic_edited`)
   - A message replies to a topic creation message

---

## Future Improvements

- [ ] Send alerts if the script stops or errors occur
- [ ] Graceful shutdown handling
- [ ] Auto-restart on crash (systemd/supervisor)
- [ ] Web dashboard for viewing stats
- [ ] Rate limiting for API calls
