"""PostgreSQL database utilities for Telegram message storage."""

import json
import os
from datetime import datetime

import psycopg2

# Database configuration
DB_CONFIG = {
    "host": os.environ.get("POSTGRES_HOST", "localhost"),
    "port": os.environ.get("POSTGRES_PORT", "5432"),
    "database": os.environ.get("POSTGRES_DB", "telegram"),
    "user": os.environ.get("POSTGRES_USER", "postgres"),
    "password": os.environ.get("POSTGRES_PASSWORD", ""),
}
DB_SCHEMA = os.environ.get("POSTGRES_SCHEMA", "public")

# Table names
UPDATES_TABLE = f"{DB_SCHEMA}.updates"
CHAT_INFO_TABLE = f"{DB_SCHEMA}.chat_info"


def connect():
    return psycopg2.connect(**DB_CONFIG)


def init_tables(conn):
    with conn.cursor() as cur:
        cur.execute(f"CREATE SCHEMA IF NOT EXISTS {DB_SCHEMA}")

        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {UPDATES_TABLE} (
                update_id BIGINT PRIMARY KEY,
                chat_id BIGINT,
                message_id BIGINT,
                from_user_id BIGINT,
                from_username TEXT,
                message_text TEXT,
                message_date TIMESTAMP,
                member_count INTEGER,
                raw_json JSONB,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)

        cur.execute(f"""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema = '{DB_SCHEMA}'
                    AND table_name = 'updates'
                    AND column_name = 'member_count'
                ) THEN
                    ALTER TABLE {UPDATES_TABLE} ADD COLUMN member_count INTEGER;
                END IF;
            END $$;
        """)

        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {CHAT_INFO_TABLE} (
                id SERIAL PRIMARY KEY,
                chat_id BIGINT NOT NULL,
                chat_title TEXT,
                chat_type TEXT,
                thread_id BIGINT,
                topic_name TEXT,
                member_count INTEGER,
                recorded_at TIMESTAMP DEFAULT NOW()
            )
        """)

        conn.commit()


def insert_update(conn, update):
    message = update.get("message", {})
    from_user = message.get("from", {})

    with conn.cursor() as cur:
        cur.execute(f"""
            INSERT INTO {UPDATES_TABLE}
                (update_id, chat_id, message_id, from_user_id, from_username,
                 message_text, message_date, member_count, raw_json)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (update_id) DO NOTHING
        """, (
            update.get("update_id"),
            message.get("chat", {}).get("id"),
            message.get("message_id"),
            from_user.get("id"),
            from_user.get("username"),
            message.get("text"),
            datetime.fromtimestamp(message["date"]) if message.get("date") else None,
            message.get("_member_count"),
            json.dumps(update),
        ))
        conn.commit()


def insert_topic(conn, chat_id, chat_title, chat_type, thread_id, topic_name):
    if not (chat_id and thread_id and topic_name):
        return

    with conn.cursor() as cur:
        cur.execute(f"""
            INSERT INTO {CHAT_INFO_TABLE}
                (chat_id, chat_title, chat_type, thread_id, topic_name)
            VALUES (%s, %s, %s, %s, %s)
        """, (chat_id, chat_title, chat_type, thread_id, topic_name))
        conn.commit()


def insert_member_count(conn, chat_id, chat_title, chat_type, member_count):
    if not (chat_id and member_count is not None):
        return

    with conn.cursor() as cur:
        cur.execute(f"""
            INSERT INTO {CHAT_INFO_TABLE}
                (chat_id, chat_title, chat_type, member_count)
            VALUES (%s, %s, %s, %s)
        """, (chat_id, chat_title, chat_type, member_count))
        conn.commit()


def load_topics(conn):
    topics = {}
    with conn.cursor() as cur:
        cur.execute(f"""
            SELECT DISTINCT ON (chat_id, thread_id)
                chat_id, thread_id, topic_name
            FROM {CHAT_INFO_TABLE}
            WHERE thread_id IS NOT NULL AND topic_name IS NOT NULL
            ORDER BY chat_id, thread_id, recorded_at DESC
        """)
        for chat_id, thread_id, topic_name in cur.fetchall():
            chat_id_str = str(chat_id)
            thread_id_str = str(thread_id)
            if chat_id_str not in topics:
                topics[chat_id_str] = {}
            topics[chat_id_str][thread_id_str] = topic_name
    return topics
