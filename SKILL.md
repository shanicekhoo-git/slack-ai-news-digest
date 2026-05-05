# AI News Digest Skill

## Purpose
Daily AI podcast digest for a team Slack channel. Checks 3 sources (Lenny's Podcast, How I AI, Aakash Gupta — all via YouTube) for new episodes, summarises each into 7 AI-relevant categories + relevance tags, and posts to a channel.

## When to use
- Scheduled daily run (via Claude Code Routines in the claude.ai web app)
- Manual trigger: `/ai-news-digest` — runs the full pipeline
- Optional arg: `/ai-news-digest test` — runs in test mode (latest episode per source, doesn't update state)

---

## Instructions

### Step 1 — Run the fetch script

```
cd /path/to/this/project
python3 digest.py --config config.json              # normal
python3 digest.py --config config.json --test       # test mode
```

Capture stdout (JSON). Also capture stderr and write it to `logs/YYYY-MM-DD.log`.

If the script fails or returns non-zero, stop and report the error.

### Step 2 — Parse the output

The JSON has this shape:
```json
{
  "run_at": "...",
  "test_mode": false,
  "first_run": false,
  "config": {
    "categories": [...7 categories...],
    "projects_for_relevance": [...topics...],
    "slack_channel": "#your-channel"
  },
  "episode_count": N,
  "episodes": [
    {
      "source": "...",
      "source_key": "lenny|how_i_ai|aakash",
      "id": "...",
      "title": "...",
      "url": "...",
      "published": "...",
      "transcript": "...",
      "transcript_truncated": false
    }
  ]
}
```

**If `first_run` is true**: The script seeded state with current episodes. Report:
> "First run — seeded state with current episodes, no digest sent. Next run will pick up any new episodes."

**If `episode_count` is 0**: No new episodes. Silently exit — do NOT post anything.

### Step 3 — Summarise each episode

For each episode, use the transcript to produce:

**Overview (2 sentences):** what the episode is about + the main takeaway.

**Category bullets**: Go through the 7 categories from `config.categories`. For each category where the episode has substantive content, write 1–3 bullet takeaways. Skip categories with no content.

The 7 categories:
1. **AI × Product/Eng/Design/Data** — how to transform product orgs
2. **AI × Marketing** — Perf, SEO, Brand, Creative
3. **New AI tools worth trying**
4. **Model updates** — new releases, capability jumps
5. **Big player moves** — OpenAI, Anthropic, Google, Meta, Microsoft
6. **Autonomous agents** — agentic tools & frameworks
7. **Frontier / superintelligence** discourse

**So what — SCOPE RULES**:

Frame all relevance and takeaways around what's useful for your team — not personal workflows or tools.

Use only the work-focused angles from `config.projects_for_relevance`. Customise these in your `config.json` to match your team's context.

In **So what**: 1-2 sentences — what should a team member consider or apply from this episode? Frame around your company's product, growth, or operations.

**If transcript is empty**: Note "(transcript unavailable)" and summarise from the title only.

### Step 4 — Assemble the Slack message

**Delivery structure**: post a short header message to the channel, then each episode as a threaded reply.

**Markdown format**: use *standard markdown* (not Slack mrkdwn):
- `**bold**` — not `*bold*`
- `_italic_`
- `[text](url)` — not `<url|text>`
- `-` for bullets

**Header message**:
```
hello. daily ai digest — {N} new episode{s} worth reading 🎉

details in thread 👇
```

**Per-episode threaded reply** (keep each <5000 chars):
```
📻 **{episode title}**
{source} · {published date, e.g. "apr 22"} · [watch]({url})

{2-sentence overview}

❓ **So what:** {1-2 sentence takeaway for your team}

**What's in it:**
- **_{Category 1}_**
  - bullet
- **_{Category 2}_**
  - bullet
```

Notes:
- `So what` goes **above** `What's in it`
- Categories are **bold + italic** (`**_Category_**`)
- Keep bullets tight — 1 sentence each
- Date format: "apr 22" (short, lowercase)

### Step 5 — Send the Slack message

Use your Slack MCP's `slack_send_message` tool.

Target: `config.slack_channel`. Look up channel_id via `slack_search_channels` if not cached (cache it back to your `config.json` once found).

**Sequence**:
1. Send the header message. Capture `message_ts` from the response.
2. For each episode, send a threaded reply using `thread_ts={header_ts}`.
3. If a reply hits a transient error, retry once.

### Step 6 — Log the run

Append to `logs/YYYY-MM-DD.log`:
- Run timestamp
- Episodes processed (source + title)
- Slack send status
- Any warnings

---

## Error handling

- **YouTube transcript unavailable**: summarise from title only, flag in output.
- **Script crashes**: report stderr, stop. Don't post partial messages.
- **Slack MCP fails**: save formatted message to `logs/YYYY-MM-DD-undelivered.md`.

## Do not
- Never post with 0 episodes.
- Never edit `config.json` or `state.json` from this skill.
- Never dump raw transcripts into Slack.
