# Slack AI News Digest

Daily AI podcast digest posted to a team Slack channel. Monitors 3 YouTube sources, pulls transcripts, summarises into 7 categories with a "So what for your team" framing, and threads the results in Slack.

> Built by writing clear requirements to Claude, and letting Claude guide the build — then scheduling it via Claude Code's [Routines](https://claude.ai/code) in the claude.ai web app. That's it.

---

## What it posts

A daily threaded digest in Slack:

**Header:**
> hello. daily ai digest — 3 new episodes worth reading 🎉
> details in thread 👇

**Each episode (threaded reply):**
- Title, source, date, YouTube link
- 2-sentence overview
- "So what" — 1-2 sentences framed around your team's context
- Category bullets: AI × Product, Model updates, New tools, Big player moves, Autonomous agents, etc.

---

## Sources (default)

| Source | Format |
|---|---|
| [Lenny's Podcast](https://www.youtube.com/@LennysPodcast) | YouTube |
| [How I AI — Clare Vo](https://www.youtube.com/@howiaipodcast) | YouTube |
| [Aakash Gupta — How I Grow](https://www.youtube.com/@growproduct) | YouTube |

Swap in any YouTube channel by updating `config.json`.

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure

Copy the template and fill in your values:

```bash
cp config.template.json config.json
```

Edit `config.json`:
- `slack.channel` — your Slack channel name (e.g. `#ai-news`)
- `relevance.topics` — what's relevant to your team (customize these — they drive the "So what" framing)
- Sources are pre-filled with YouTube channel IDs — swap in your own if needed

### 3. Test the script

```bash
python3 digest.py --test
```

This fetches the latest episode per source, prints structured JSON to stdout, and does **not** update state. Use this to verify transcripts are fetching correctly.

### 4. Set up the Claude Code skill

1. Copy `SKILL.md` to your Claude Code skills directory:
   - Global: `~/.claude/skills/ai-news-digest.md`
   - Or project-local: `.claude/skills/ai-news-digest.md`
2. Update the `cd /path/to/this/project` line in Step 1 of the skill.
3. Update the Slack MCP tool name to match your setup (e.g. `mcp__slack__slack_send_message`).

### 5. Schedule it

In the [claude.ai web app](https://claude.ai/code), go to **Routines** and create a new scheduled task:

```
Run the AI news digest skill.

cd /path/to/this/project
python3 digest.py --config config.json

Follow all instructions in SKILL.md — Steps 2 through 6.
```

Set it to run daily at 8am (or whenever you want).

Hit **Run now** once first to pre-approve the Slack and other tool permissions — this prevents future scheduled runs from pausing on permission prompts.

---

## Multiple configs

The script supports multiple configs with separate state files:

```bash
python3 digest.py --config config.json         # -> state.json
python3 digest.py --config config-team.json    # -> state-team.json
```

Useful if you want to run the same digest to different Slack channels (e.g. a personal digest and a team digest) with independent state tracking.

---

## File reference

| File | Purpose |
|---|---|
| `digest.py` | Core script — fetches transcripts, outputs JSON |
| `config.template.json` | Template config — copy to `config.json` and fill in |
| `SKILL.md` | Claude Code skill — copy to your skills directory |
| `requirements.txt` | Python dependencies |
| `state.json` | Auto-generated — tracks seen episode IDs (gitignored) |
| `logs/` | Run logs (gitignored) |
