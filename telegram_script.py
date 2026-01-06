"""
Telegram Message Listener

Polls Telegram for messages and stores them in PostgreSQL.
Also tracks forum topics and member counts over time.
"""

import json
import time
import requests
from dotenv import load_dotenv

load_dotenv()

import pg_utils
import tg_utils

OUTPUT_FILE = "updates.json"

# In-memory cache: {chat_id: {thread_id: topic_name}}
topics_cache = {}


def cache_topic(chat_id, thread_id, topic_name):
    if not (chat_id and thread_id and topic_name):
        return False

    chat_id_str = str(chat_id)
    thread_id_str = str(thread_id)

    if chat_id_str not in topics_cache:
        topics_cache[chat_id_str] = {}

    if topics_cache[chat_id_str].get(thread_id_str) != topic_name:
        topics_cache[chat_id_str][thread_id_str] = topic_name
        print(f"[Topic cached] {topic_name} (thread_id: {thread_id})")
        return True
    return False


def get_topic_name(chat_id, thread_id):
    return topics_cache.get(str(chat_id), {}).get(str(thread_id))


# --------------------------------------------------------------------------
# Message Processing
# --------------------------------------------------------------------------

def enrich_message(message):
    """Add topic name and member count to message."""
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    thread_id = message.get("message_thread_id")

    if thread_id and chat_id:
        message["_thread_id"] = thread_id
        message["_topic_name"] = get_topic_name(chat_id, thread_id) or "Unknown"

    if chat_id and chat.get("type") in ("group", "supergroup", "channel"):
        member_count = tg_utils.get_member_count(chat_id)
        if member_count is not None:
            message["_member_count"] = member_count


def process_update(conn, update):
    """Process a single Telegram update."""
    message = update.get("message", {})
    if not message:
        return

    chat = message.get("chat", {})
    chat_id = chat.get("id")
    chat_title = chat.get("title")
    chat_type = chat.get("type")

    # Extract and save topic info
    for thread_id, topic_name in tg_utils.extract_topic_info(message):
        cache_topic(chat_id, thread_id, topic_name)
        pg_utils.insert_topic(conn, chat_id, chat_title, chat_type, thread_id, topic_name)

    # Enrich message with topic name and member count
    enrich_message(message)

    # Print to console
    print(json.dumps(update, indent=2, ensure_ascii=False))
    print("-" * 50)

    # Save to JSON file
    with open(OUTPUT_FILE, "a") as f:
        f.write(json.dumps(update, ensure_ascii=False) + "\n")

    # Save to database
    pg_utils.insert_update(conn, update)

    # Track member count history
    member_count = message.get("_member_count")
    if member_count is not None:
        pg_utils.insert_member_count(conn, chat_id, chat_title, chat_type, member_count)


def main():
    if not tg_utils.BOT_TOKEN:
        print("Error: Set TELEGRAM_BOT_TOKEN environment variable")
        return

    try:
        conn = pg_utils.connect()
        pg_utils.init_tables(conn)
        print("Connected to PostgreSQL")
    except Exception as e:
        print(f"Database error: {e}")
        return

    # Load topics from database into cache
    topics_cache.update(pg_utils.load_topics(conn))
    print(f"Loaded {sum(len(v) for v in topics_cache.values())} topics from database")

    print("Listening for Telegram messages... (Ctrl+C to stop)")
    offset = None

    while True:
        try:
            data = tg_utils.get_updates(offset)

            if not data.get("ok"):
                print(f"API Error: {data}")
                time.sleep(5)
                continue

            for update in data.get("result", []):
                process_update(conn, update)
                offset = update["update_id"] + 1

        except requests.RequestException as e:
            print(f"Request error: {e}")
            time.sleep(5)
        except KeyboardInterrupt:
            print("\nStopped.")
            conn.close()
            break


if __name__ == "__main__":
    main()
