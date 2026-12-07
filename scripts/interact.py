#!/usr/bin/env python3
"""Handle a viewer's issue: 'remote|N' switches the TV channel, 'guestbook' adds a message.

Reads ISSUE_TITLE, ISSUE_BODY, ISSUE_USER from the environment and updates data/*.json.
Prints the reply that the workflow posts on the issue.
"""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
MAX_MESSAGES = 20
MAX_LEN = 100
CHANNELS = {0: "AUTO", 1: "STATS", 2: "LANGUAGES", 3: "NOW SHOWING", 4: "ACTIVITY"}


def load(name, default):
    path = os.path.join(DATA, name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def save(name, value):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)


def clean_message(body):
    lines = [l for l in (body or "").splitlines() if not l.lower().startswith("write your message")]
    text = " ".join(" ".join(lines).split())
    text = re.sub(r"<[^>]*>", "", text)                 # no html
    text = re.sub(r"https?://\S+", "", text)            # no links
    text = "".join(ch for ch in text if ch.isprintable())
    return text.strip()[:MAX_LEN]


def main():
    title = (os.environ.get("ISSUE_TITLE") or "").strip().lower()
    user = os.environ.get("ISSUE_USER") or "someone"
    today = dt.date.today().isoformat()

    if title.startswith("remote|"):
        try:
            ch = int(title.split("|", 1)[1])
        except ValueError:
            ch = -1
        if ch not in CHANNELS:
            print("📺 That channel doesn't exist. Try one of the remote buttons on the profile.")
            return
        save("state.json", {"channel": ch, "by": user, "at": today})
        print(f"📺 Thanks @{user}! The TV is now on **CH {ch:02d} · {CHANNELS[ch]}**. "
              f"Refresh the profile in a minute to see it.")
    elif title == "guestbook":
        msg = clean_message(os.environ.get("ISSUE_BODY"))
        if not msg:
            print("✉️ Looks like the message was empty, so nothing was added. Try again!")
            return
        book = load("guestbook.json", [])
        book.insert(0, {"user": user, "msg": msg, "at": today})
        save("guestbook.json", book[:MAX_MESSAGES])
        print(f"✉️ Thanks @{user}! Your message is on the air in **VIEWER MAIL**.")
    else:
        print("Not a TV command, nothing changed.")


if __name__ == "__main__":
    main()
