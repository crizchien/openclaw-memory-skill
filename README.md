# Memory Skill

A Git-backed, hierarchical memory system for **OpenClaw** agents. Inspired by human hippocampal memory consolidation — daily experiences are recorded as journal entries, then periodically promoted to long-term memory (P1/P2) through a consolidation process.

## Quick Start

1. `git clone https://github.com/crizchien/openclaw-memory-skill.git ~/.openclaw/skills/memory`
2. Create an **empty** GitHub repo for your memory data (no README, no .gitignore)
3. Add the [AGENTS.md snippet](#agentsmd-snippet) to your workspace
4. Tell your agent: `/memory init`
5. Set up [P0 symlinks](#5-set-up-p0-symlinks) for core identity files
6. Set up [automation](#automation) (daily merge cron, heartbeat, consolidation cron)
7. Start chatting — the agent will auto-journal your conversations

## Design Philosophy

The memory system mirrors hippocampal memory consolidation in neuroscience. Short-term experiences (journal entries) are recorded during daily work, then consolidated into durable long-term stores (P1/P2) through periodic review — similar to how the brain replays and strengthens memories during sleep. A weight system simulates natural reinforcement and forgetting: frequently accessed memories grow stronger while neglected ones gradually fade, keeping the knowledge base relevant and prunable.

---

## Architecture Overview

### Directory Structure

```
<memory-repo>/                          (default: ~/.openclaw/memory)
├── index.md                # Memory map with weights (always loaded)
├── .memory.yml             # Repo configuration
├── .gitignore
├── p0/                     # Core identity (always loaded via symlinks)
│   ├── MEMORY.md           # Long-term curated memory
│   ├── SOUL.md             # Agent personality and tone
│   └── links.md            # Registry of managed symlinks
├── p1/                     # AI-determined long-term memory (on-demand)
│   └── <ai-named>.md       # Files emerge organically from consolidation
├── p2/                     # AI-determined associative topic clusters (on-demand)
│   └── <topic>/
│       ├── knowledge.md    # Topic-specific knowledge entries
│       └── journal-refs.md # Links back to journal months
└── journal/
    └── <year>/<month>/
        ├── summary.md      # Monthly highlights
        ├── <day>.md        # Merged daily (from cron)
        └── <day>-s<N>.md   # Session files (from auto-journaling)
```

### Four Memory Layers

| Layer | Load Behavior | Write Method | Purpose |
|-------|--------------|-------------|---------|
| **P0** | Always loaded (via symlink) | Manual edit | Core identity, config |
| **P1** | On-demand via index | Immediate write + Consolidation | AI-determined standalone long-term knowledge |
| **P2** | On-demand via index | Immediate write + Consolidation | AI-determined associative topic clusters |
| **Journal** | Today: always; Past: lazy load | Immediate write | Raw daily session logs |

**index.md** is always loaded at session start — it is the memory map providing an overview of all P1 files, P2 topics, their weights, and journal consolidation status without loading actual content.

### Data Flow

```
Session conversations
       │
       ├──▼ [auto-write per session]
       │  Journal session files (<DD>-s<N>.md)
       │     │
       │     ▼ [end-of-day cron merge]
       │  Journal daily merged (<DD>.md)
       │     │
       │     ▼ [/memory sleep or /memory consolidate]
       │  ┌───┴───┐
       │  ▼       ▼
       │  P1      P2
       │  │       │
       │  └───┬───┘
       │      ▼
       │  index.md (weight +1 when memory is used)
       │
       └──▼ [OpenClaw native]
          Session .jsonl files (complete transcript)
              │
              ▼ [next session startup — fallback if journal missing]
          session-to-journal.py → reconstruct journal
```

### Weight System

Simulates human memory reinforcement and natural forgetting:

- New entries start at **weight 0**
- AI loads a P1/P2 file during conversation → logged to `.weight-log`
- During `/memory consolidate` or `/memory sleep`: tally `.weight-log` → **increment weights** in `index.md` → clear log
- **Monthly decay** (sleep only): all weights **-1 per elapsed month** since last decay (floor 0). Tracked via `<!-- last-decay: YYYY-MM -->` in `index.md`.
- Higher weight = resist pruning; low weight = prune candidate

For full architecture details, see [references/architecture.md](references/architecture.md).

---

## Installation

### Prerequisites

- Git
- Python 3 (for `session-to-journal.py`)
- OpenClaw installed and running

### Steps

#### 1. Install the skill

```bash
git clone https://github.com/crizchien/openclaw-memory-skill.git ~/.openclaw/skills/memory
```

#### 2. Create a remote repo for your memory data

Create a new **empty** repository on GitHub / GitLab / Gitea (no README, no .gitignore). This stores your memory data, not the skill itself.

#### 3. Add the AGENTS.md snippet

Copy the [AGENTS.md snippet](#agentsmd-snippet) into your workspace's `AGENTS.md`. This is **required** — without it, the agent won't know how to use the memory system during conversations.

#### 4. Initialize your memory repo

Tell your agent `/memory init`. It will:
- Create the directory structure at `~/.openclaw/memory`
- Ask for your remote URL (the empty repo from step 2)
- Set up Git + initial commit

#### 5. Set up P0 symlinks

After init, move core identity files into `p0/` and symlink back. **P0 is the source of truth** — workspace files point to P0 via symlink:

```bash
# Move workspace files into p0 (p0 becomes source of truth)
mv ~/.openclaw/workspace/MEMORY.md ~/.openclaw/memory/p0/MEMORY.md
mv ~/.openclaw/workspace/SOUL.md   ~/.openclaw/memory/p0/SOUL.md

# Symlink back so OpenClaw still finds them in workspace
ln -s ~/.openclaw/memory/p0/MEMORY.md ~/.openclaw/workspace/MEMORY.md
ln -s ~/.openclaw/memory/p0/SOUL.md   ~/.openclaw/workspace/SOUL.md
```

Or use the command: `/memory link MEMORY.md ~/.openclaw/workspace/MEMORY.md`

#### 6. Set up automation

See the [Automation](#automation) section for:
- Daily merge cron (merges session files into daily summaries)
- Heartbeat integration (catches missed journal entries)
- Consolidation cron (promotes journal → P1/P2)

> **Path placeholders used throughout this document:**
> - `<skill-dir>` = where you cloned this skill (default: `~/.openclaw/skills/memory`)
> - `<memory-repo>` = your memory data repo (default: `~/.openclaw/memory`)

---

## AGENTS.md Snippet

The following block **must** be added to `AGENTS.md` in your workspace. These behaviors need to be always-on during all conversations — they cannot live in the skill because skills are only activated on trigger.

```markdown
## Memory System

Memory repository: `~/.openclaw/memory`

### Session Startup

At the start of every conversation:

1. MEMORY.md is already loaded by the agent framework (OpenClaw injects it at session start). It contains quick-reference facts and pointers to detailed knowledge — **do not duplicate detailed content in MEMORY.md**.
2. Read `<memory-repo>/index.md` — the memory map showing all P1 files, P2 topics, their weights, and journal consolidation status
3. **Load recent daily memory** (today + yesterday) using journal-first, session-fallback strategy:
   - If journal exists for that day (e.g., `journal/2025/03/13-s1.md` or `journal/2025/03/13.md`) → read the journal (already summarized, more efficient)
   - If journal does NOT exist but OpenClaw session records exist → run `<skill-dir>/scripts/session-to-journal.py --date YYYY-MM-DD --raw` to extract conversations from session `.jsonl` files, then summarize into a journal entry and write it (mark as `> Reconstructed from OpenClaw session records`)
   - This ensures continuity even when journal entries were missed
4. Use index to understand the full memory landscape; load specific P1/P2 files on-demand when the conversation topic matches an entry in the index

### Immediate Write — Journal + Long-term Memory

**Principle: write important things immediately, don't wait for session end.**

#### Journal (always write)

When a conversation produces important decisions, conclusions, or new practices, write to journal immediately:

1. Create or append to the session file (e.g., `journal/2025/03/13-s1.md`) using the format below
2. Use the Verb-Object-Outcome format for Description lines: `- [ACTION] target — detail → outcome`
3. Standard ACTIONs: IMPLEMENT, FIX, REFACTOR, DECIDE, DISCOVER, LEARN, CONFIGURE, INVESTIGATE, REVIEW, DISCUSS
4. Minor exchanges (clarifications, small corrections) don't need entries — use judgment
5. Do NOT commit after each append — accumulate within the session

**Session file rules:**

- **One session file per calendar day** by default: `<DD>-s1.md`
- Only create a new session (`<DD>-s2.md`) on clear breaks: agent restart, gateway restart, or >4 hours inactivity
- If today's session file exists, **append**; otherwise create it

⚠️ **Journal format is strict** — the `merge_daily.sh` script uses `awk` to extract content by matching `^## Description$` and `^## Conversations$` exactly. Using alternative headers (e.g., "Summary", "Overview", "Key Points") will cause the merge to produce empty files.

Session file format:

    # <YYYY-MM-DD> Session <N>

    ## Description
    - [ACTION] target — detail → outcome

    ## Conversations

    ### [conv-1] <Topic Title>
    - **tags**: tag1, tag2
    - **outcome**: <brief outcome>
    - **consolidated**: false

    <Detail — what was discussed, decided, learned.>

#### MEMORY.md / P1 / P2 (when it affects future behavior)

If a decision will affect how the AI should behave in future sessions (new rules, conventions, infrastructure changes), **also update the relevant long-term file in the same moment**:

- **MEMORY.md** — for things every future session needs to know (quick-reference facts, rules, reminders)
- **P1** — for standalone long-term knowledge worth persisting
- **P2** — for knowledge that belongs to an existing topic cluster

Sleep/consolidate then only handles leftovers: journal entries that weren't immediately promoted, deduplication, and weight balancing.

### Weight Tracking

When loading a P1/P2 file during conversation, append a line to `<memory-repo>/.weight-log` to record the access:

    YYYY-MM-DD <file-or-topic>

- `.weight-log` is git-ignored (transient tracking data)
- During `/memory consolidate`: tally access counts from `.weight-log`, update weights in `index.md`, then clear the file
- During `/memory sleep`: same as consolidate, plus monthly decay (-1 per elapsed month, floor 0)
- Higher weight = resist pruning; low weight = prune candidate
```

---

## Commands

| Command | Description |
|---------|-------------|
| `/memory init` | Initialize memory repo with Git, directory structure, and optional remote |
| `/memory list` | List memories by layer or topic |
| `/memory forget` | Remove a specific memory entry and update index |
| `/memory edit` | Edit an existing memory entry and update index |
| `/memory journal` | View today's journal or catch up on missed entries |
| `/memory commit` | Commit changes with optional daily tag |
| `/memory link` | Create a symlink from a target path to a P0 file |
| `/memory links` | List all managed symlinks and their status |
| `/memory config` | View or update repo config (`.memory.yml`) |
| `/memory push` | Push to remote |
| `/memory pull` | Pull from remote |
| `/memory sleep` | Full consolidation: promote, merge, connect, prune, decay |
| `/memory consolidate` | Lightweight scoped consolidation (no decay) |

See [SKILL.md](SKILL.md) for detailed command documentation.

---

## Automation

The memory system relies on three layers of automation working together:

```
Every ~30 min (Heartbeat)
  ├─ 1. Journal gap detection — catch missed entries
  ├─ 2. Memory repo sync — commit + push changes
  └─ 3. PR review — check for feedback on open PRs

End of day (System cron)
  └─ merge_daily.sh — combine session files into daily summary

Periodic (OpenClaw cron, e.g. twice/week)
  └─ memory-consolidate — gap backfill (7 days) → promote journal → P1/P2

Weekly (OpenClaw cron)
  └─ memory-sleep — full consolidation + weight decay
```

### Daily Merge (System Cron)

Each conversation session writes to its own file (`<DD>-s<N>.md`). At end of day, these are merged into a single daily file (`<DD>.md`) — the canonical source for consolidation.

> ⚠️ The merge script depends on strict journal format. It uses `awk` to match `^## Description$` exactly. If session files use alternative headers (e.g., "Summary", "Overview"), the merge will produce empty files. See the [AGENTS.md snippet](#agentsmd-snippet) for the required format.

```bash
# Make the script executable
chmod +x <skill-dir>/scripts/merge_daily.sh

# Add to crontab (runs at 23:55 daily, adjust timezone as needed)
crontab -e
```

```cron
55 23 * * * <skill-dir>/scripts/merge_daily.sh <memory-repo>
```

Manual usage:

```bash
# Merge today's sessions
<skill-dir>/scripts/merge_daily.sh <memory-repo>

# Merge a specific date
<skill-dir>/scripts/merge_daily.sh <memory-repo> 2025-02-26
```

### Heartbeat Integration (HEARTBEAT.md)

> **Why heartbeat?** AI agents frequently forget to write journal entries during conversations, especially when focused on complex multi-step tasks. The heartbeat serves as a safety net — periodically scanning for gaps between session activity and journal records, then reconstructing missing entries from the raw session transcripts that OpenClaw automatically stores.

Add the following to your `HEARTBEAT.md`. The order matters — gap detection creates files, repo sync commits and pushes them:

```markdown
## Journal Gap Detection (run first)
- Run: `python3 <skill-dir>/scripts/session-to-journal.py --find-gaps --recent 2`
- If gaps found (dates with sessions but no journal):
  - Use `--date YYYY-MM-DD --raw` to extract that day's conversations
  - Summarize and write to `<memory-repo>/journal/YYYY/MM/<DD>-s1.md`
  - ⚠️ Use strict format: `## Description` + `## Conversations` headers
  - Mark as `> Reconstructed from OpenClaw session records`
- Skip today (session still in progress)
- No gaps → skip silently

## Memory Repo Sync (run after gap detection)
- Check `<memory-repo>/` for uncommitted changes (`git status --porcelain`)
- If changes: `git add -A` → commit (descriptive message) → `git push origin main`
- No changes → skip silently
```

### Consolidation Cron (OpenClaw Cron)

Set up two OpenClaw cron jobs for periodic consolidation:

**memory-consolidate** (e.g., twice per week):

```
Schedule: 0 18 * * 2,6 UTC (Tuesday + Saturday)
Target: isolated
Message:
  1. Run journal gap backfill:
     python3 <skill-dir>/scripts/session-to-journal.py --find-gaps --recent 7
     For each gap, extract with --date YYYY-MM-DD --raw and summarize
     into journal entries (use strict format, mark as reconstructed).
  2. Run /memory consolidate to promote recent journal → P1/P2.
  3. Commit and push.
```

**memory-sleep** (e.g., weekly):

```
Schedule: 0 19 * * 6 UTC (Saturday, after consolidate)
Target: isolated
Message:
  Run /memory sleep — full consolidation: promote, merge, connect,
  prune, weight decay. Commit and push.
```

---

## Git Conventions

- **Commits**: descriptive messages, e.g. `journal: add 2025-02-26 entry` or `p1: update coding preferences`
- **Tags**: daily snapshots as `v<YYYY-MM-DD>`, e.g. `v2025-02-26`
- **Branches**: `main` only — linear history for simplicity

---

## References

| File | Content |
|------|---------|
| [SKILL.md](SKILL.md) | Detailed command documentation and trigger config |
| [references/architecture.md](references/architecture.md) | Full architecture specification |
| [references/templates.md](references/templates.md) | All entry templates, format rules, and examples |
| [references/consolidation.md](references/consolidation.md) | Consolidation engine rules and step-by-step process |
