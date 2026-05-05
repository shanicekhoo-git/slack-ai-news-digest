#!/usr/bin/env python3
"""Podcast digest: detect new episodes across Lenny (YouTube), How I AI (YT), Aakash (YT),
pull transcripts, print structured JSON to stdout, update state.json.

Usage:
    python3 digest.py                            # normal run (uses config.json)
    python3 digest.py --config config-team.json  # use a different config (and matching state file)
    python3 digest.py --test                     # latest episode per source, don't update state
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent


def log(msg: str) -> None:
    print(f"[{datetime.now().isoformat(timespec='seconds')}] {msg}", file=sys.stderr)


def load_env() -> dict:
    env_path = HERE / ".env"
    env = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def load_config(config_file: str = "config.json") -> dict:
    return json.loads((HERE / config_file).read_text())


def _state_path(config_file: str) -> Path:
    # config.json -> state.json, config-team.json -> state-team.json
    name = config_file.replace("config", "state")
    return HERE / name


def load_state(config_file: str = "config.json") -> dict:
    p = _state_path(config_file)
    if not p.exists():
        return {"last_run": None, "seen_ids": {}}
    return json.loads(p.read_text())


def save_state(state: dict, config_file: str = "config.json") -> None:
    _state_path(config_file).write_text(json.dumps(state, indent=2) + "\n")


# ---------- YouTube ----------

def fetch_youtube(name: str, source_key: str, channel_id: str, seen_ids: list, test_mode: bool) -> list:
    try:
        import feedparser
    except ImportError:
        log("ERROR: feedparser not installed — pip install feedparser")
        return []

    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound
    except ImportError:
        log("ERROR: youtube-transcript-api not installed — pip install youtube-transcript-api")
        return []

    feed_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    feed = feedparser.parse(feed_url)
    if feed.bozo:
        log(f"WARN: feed parse issue for {name}: {feed.bozo_exception}")

    # Filter out YouTube Shorts — we only want full episodes
    full_entries = [e for e in feed.entries if "/shorts/" not in e.get("link", "")]

    new_entries = []
    if test_mode and full_entries:
        new_entries = [full_entries[0]]
    else:
        for entry in full_entries:
            video_id = entry.get("yt_videoid")
            if video_id and video_id not in seen_ids:
                new_entries.append(entry)

    api = YouTubeTranscriptApi()
    episodes = []
    for entry in new_entries:
        video_id = entry.get("yt_videoid")
        title = entry.get("title", "")
        link = entry.get("link", f"https://www.youtube.com/watch?v={video_id}")
        published = entry.get("published", "")
        log(f"{name}: fetching transcript for '{title}' ({video_id})")

        transcript = ""
        try:
            fetched = api.fetch(video_id, languages=["en", "en-US", "en-GB"])
            transcript = " ".join(snippet.text for snippet in fetched.snippets)
        except (TranscriptsDisabled, NoTranscriptFound):
            log(f"WARN: no transcript available for '{title}'")
        except Exception as e:
            log(f"WARN: transcript fetch failed for '{title}': {e}")

        episodes.append({
            "source": name,
            "source_key": source_key,
            "id": video_id,
            "title": title,
            "url": link,
            "published": published,
            "transcript": transcript,
        })
    return episodes


# ---------- Main ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true",
                    help="Include latest episode per source regardless of state; don't update state.")
    ap.add_argument("--config", default="config.json",
                    help="Config file to use (relative to project dir). Defaults to config.json.")
    args = ap.parse_args()

    config = load_config(args.config)
    state = load_state(args.config)
    env = load_env()

    first_run = state.get("last_run") is None

    all_episodes = []

    # Lenny's Podcast
    lenny = config["sources"]["lenny"]
    lenny_eps = fetch_youtube(
        name=lenny["name"],
        source_key="lenny",
        channel_id=lenny["youtube_channel_id"],
        seen_ids=state["seen_ids"].get("lenny", []),
        test_mode=args.test,
    )
    all_episodes.extend(lenny_eps)

    # How I AI
    howiai = config["sources"]["how_i_ai"]
    howiai_eps = fetch_youtube(
        name=howiai["name"],
        source_key="how_i_ai",
        channel_id=howiai["channel_id"],
        seen_ids=state["seen_ids"].get("how_i_ai", []),
        test_mode=args.test,
    )
    all_episodes.extend(howiai_eps)

    # Aakash Gupta
    aakash = config["sources"]["aakash"]
    aakash_eps = fetch_youtube(
        name=aakash["name"],
        source_key="aakash",
        channel_id=aakash["channel_id"],
        seen_ids=state["seen_ids"].get("aakash", []),
        test_mode=args.test,
    )
    all_episodes.extend(aakash_eps)

    # Truncate long transcripts
    char_limit = config.get("transcript_char_limit", 120000)
    for ep in all_episodes:
        if ep["transcript"] and len(ep["transcript"]) > char_limit:
            ep["transcript_truncated"] = True
            ep["transcript"] = ep["transcript"][:char_limit]
        else:
            ep["transcript_truncated"] = False

    # First-run: seed state, emit no episodes (avoids a huge first digest)
    output_episodes = all_episodes
    if first_run and not args.test:
        log("First run: seeding state with current episodes; emitting empty digest.")
        output_episodes = []

    # Update state (unless --test)
    if not args.test:
        for ep in all_episodes:
            key = ep["source_key"]
            if ep["id"] and ep["id"] not in state["seen_ids"].get(key, []):
                state["seen_ids"].setdefault(key, []).append(ep["id"])
        for key in state["seen_ids"]:
            state["seen_ids"][key] = state["seen_ids"][key][-200:]
        state["last_run"] = datetime.now(timezone.utc).isoformat()
        save_state(state, args.config)

    output = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "test_mode": args.test,
        "first_run": first_run and not args.test,
        "config": {
            "categories": config["categories"],
            "projects_for_relevance": config["relevance"]["topics"],
            "slack_channel": config["slack"]["channel"],
        },
        "episode_count": len(output_episodes),
        "episodes": output_episodes,
    }
    print(json.dumps(output, indent=2, default=str))


if __name__ == "__main__":
    main()
