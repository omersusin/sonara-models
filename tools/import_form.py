#!/usr/bin/env python3
"""Imports the answers of Sonara's contribution form (a CSV export of its response sheet).

Each answer has three columns after the timestamp: text, outcome, app version.

* Commands the on-device model (Needle) did not understand, or that went to the cloud model:
  outcome "not_understood", "cloud:<what was done>", "undone", "needle:<...>".
  They go to commands/commands.jsonl, one per line, without repeats, for the next training.
* What a song's lyrics are about, written by someone's AI: text "meaning|<lang>|<title>|<artist>",
  outcome "meaning:<sentence>". They go to meanings/<lang>/<first two hex of the song id>.json,
  {song id: sentence}. The song id is md5("title|artist"), lower case, spaces squeezed: the same
  as LyricsMeaning.songId in the app. The first sentence for a song stays; later ones are ignored.
  Only these sentences are published, never lyrics.

Usage: python3 tools/import_form.py responses.csv
"""
import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAVA_SPACE = re.compile(r"[ \t\n\x0b\f\r]+")  # Java's \s, as the app's Regex("\\s+")
LINK = re.compile(r"https?://|www\.|\.com\b|\.net\b|t\.me/", re.I)


def norm(s: str) -> str:
    return JAVA_SPACE.sub(" ", s.strip().lower())


def song_id(title: str, artist: str) -> str:
    return hashlib.md5(f"{norm(title)}|{norm(artist)}".encode("utf-8")).hexdigest()


def clean_sentence(s: str):
    s = s.strip().strip('"').strip()
    if not 12 <= len(s) <= 220 or LINK.search(s) or "\n" in s:
        return None
    return s


def main(path: str) -> None:
    rows = list(csv.reader(open(path, encoding="utf-8")))
    if not rows:
        return
    commands_file = ROOT / "commands" / "commands.jsonl"
    commands_file.parent.mkdir(exist_ok=True)
    seen = set()
    if commands_file.exists():
        for line in commands_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                o = json.loads(line)
                seen.add((o["text"], o["outcome"]))
    new_commands, shards = [], {}
    for row in rows[1:]:
        if len(row) < 3:
            continue
        at, text, outcome = row[0], row[1].strip(), row[2].strip()
        version = row[3].strip() if len(row) > 3 else ""
        if text.startswith("meaning|") and outcome.startswith("meaning:"):
            parts = text.split("|", 3)
            if len(parts) != 4:
                continue
            _, lang, title, artist = parts
            lang = lang.strip().lower()
            sentence = clean_sentence(outcome[len("meaning:"):])
            if not re.fullmatch(r"[a-z]{2,3}", lang) or not title.strip() or not sentence:
                continue
            sid = song_id(title, artist)
            shards.setdefault((lang, sid[:2]), {}).setdefault(sid, sentence)
            continue
        if text and (text, outcome) not in seen:
            seen.add((text, outcome))
            new_commands.append({"text": text, "outcome": outcome, "version": version, "at": at})
    if new_commands:
        with open(commands_file, "a", encoding="utf-8") as f:
            for c in new_commands:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
    added = 0
    for (lang, shard), entries in shards.items():
        f = ROOT / "meanings" / lang / f"{shard}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        current = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        for sid, sentence in entries.items():
            if sid not in current:
                current[sid] = sentence
                added += 1
        f.write_text(json.dumps(dict(sorted(current.items())), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(new_commands)} new commands, {added} new meanings")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("RESPONSES_CSV", "responses.csv"))
