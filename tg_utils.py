"""Telegram Bot API utilities."""

import os
import requests

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"


def get_updates(offset=None, timeout=30):
    """Fetch updates from Telegram API using long polling.
    Args:
        offset: Update ID to start from (acknowledges previous updates)
        timeout: Long polling timeout in seconds
    Returns:
        API response as dict with 'ok' and 'result' keys
    """
    params = {"timeout": timeout}
    if offset:
        params["offset"] = offset

    response = requests.get(f"{API_URL}/getUpdates", params=params)
    return response.json()


def get_member_count(chat_id):
    """Get the number of members in a group/supergroup/channel.
    Args:
        chat_id: The chat ID to query
    Returns:
        Member count as integer, or None on error
    """
    response = requests.get(f"{API_URL}/getChatMemberCount", params={"chat_id": chat_id})
    data = response.json()
    if data.get("ok"):
        return data.get("result")
    else:
        print(f"Error getting member count: {data}")
        return None


def get_chat_info(chat_id):
    """Get detailed chat information.

    Args:
        chat_id: The chat ID to query

    Returns:
        Chat info dict with title, type, description, etc. or None on error
    """
    response = requests.get(f"{API_URL}/getChat", params={"chat_id": chat_id})
    data = response.json()
    if data.get("ok"):
        return data.get("result")
    return None


def extract_topic_info(message):
    """Extract topic info from a message if present.

    Checks for forum_topic_created and forum_topic_edited events
    in both the main message and reply_to_message.

    Args:
        message: Telegram message dict

    Returns:
        List of (thread_id, topic_name) tuples found in the message
    """
    topics = []
    chat_id = message.get("chat", {}).get("id")

    # Check main message for forum_topic_created
    if "forum_topic_created" in message:
        thread_id = message.get("message_thread_id")
        topic_name = message["forum_topic_created"].get("name")
        if thread_id and topic_name:
            topics.append((thread_id, topic_name))

    # Check main message for forum_topic_edited
    if "forum_topic_edited" in message:
        thread_id = message.get("message_thread_id")
        topic_name = message["forum_topic_edited"].get("name")
        if thread_id and topic_name:
            topics.append((thread_id, topic_name))

    # Check reply_to_message for topic info
    reply = message.get("reply_to_message", {})
    if "forum_topic_created" in reply:
        thread_id = reply.get("message_thread_id")
        topic_name = reply["forum_topic_created"].get("name")
        if thread_id and topic_name:
            topics.append((thread_id, topic_name))

    return topics
