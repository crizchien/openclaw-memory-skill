# Memory Skill

A Git-backed, hierarchical memory system for **OpenClaw** agents. Inspired by human hippocampal memory consolidation — daily experiences are recorded as journal entries, then periodically promoted to long-term memory (P1/P2) through a consolidation process.

## Design Philosophy

The memory system mirrors hippocampal memory consolidation in neuroscience. Short-term experiences (journal entries) are recorded during daily work, then consolidated into durable long-term stores (P1/P2) through periodic review — similar to how the brain replays and strengthens memories during sleep. A weight system simulates natural reinforcement and forgetting: frequently accessed memories grow stronger while neglected ones gradually fade, keeping the knowledge base relevant and prunable.

---

## Architecture Overview

### Directory Structure

```
~/.openclaw/memory/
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

### Daily Memory Loading (Session Startup)

```
Read today + yesterday memory
    │
    ├─ Journal exists? → Read journal (summarized, efficient)
    │
    └─ No journal? → session-to-journal.py extracts from .jsonl
                      → Write reconstructed journal
                      → Read it
```

### Weight System

Simulates human memory reinforcement and natural forgetting:

- New entries start at **weight 0**
- AI loads a P1/P2 file during conversation → logged to `.weight-log`
- During `/memory consolidate` or `/memory sleep`: tally `.weight-log` → **increment weights** in `index.md` → clear log
- **Monthly decay** (sleep only): all weights **-1 per elapsed month** since last decay (floor 0). Tracked via `<!-- last-decay: YYYY-MM -->` in `index.md`.
- Higher weight = resist pruning; low weight = prune candidate

### Retrieval Priority

| Priority | What | Load Behavior |
|----------|------|--------------|
| 1 | P0 | Always loaded (via symlinks) |
| 2 | `index.md` | Always loaded — the memory map with weights |
| 3 | Daily memory (today + yesterday) | Always loaded — journal-first with session-fallback via `session-to-journal.py` |
| 4 | P1 / P2 | On-demand via index — load when topic is relevant, log access to `.weight-log` |
| 5 | Journal (past) | Lazy load: `summary.md` → daily description → full entry |

### File Naming

- Session files: `<DD>-s<N>.md` (e.g. `26-s1.md`)
- Merged daily: `<DD>.md` (zero-padded, e.g. `06.md`)
- Monthly summary: `summary.md`
- P1: AI-determined, lowercase, hyphenated (e.g. `coding-preferences.md`)
- P2: AI-determined topic dirs, lowercase, hyphenated (e.g. `terraform/`, `incident-response/`)

For full architecture details, see [references/architecture.md](references/architecture.md).

---

## Installation

```bash
# Clone the skills repo
git clone <your-skills-repo-url> /path/to/openclaw-skills

# Symlink the memory skill
ln -s /path/to/openclaw-skills/memory ~/.openclaw/skills/memory

# Initialize the memory repo
# (The agent will guide you through this via /memory init)
```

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
   - If journal exists for that day (`journal/YYYY/MM/DD-s*.md` or `DD.md`) → read the journal (already summarized, more efficient)
   - If journal does NOT exist but OpenClaw session records exist → run `<skill-dir>/scripts/session-to-journal.py --date YYYY-MM-DD --raw` to extract conversations from session `.jsonl` files, then summarize into a journal entry and write it (mark as `> Reconstructed from OpenClaw session records`)
   - This ensures continuity even when journal entries were missed
4. Use index to understand the full memory landscape; load specific P1/P2 files on-demand when the conversation topic matches an entry in the index

### Immediate Write — Journal + Long-term Memory

**Principle: write important things immediately, don't wait for session end.**

#### Journal (always write)

When a conversation produces important decisions, conclusions, or new practices, write to journal immediately:

1. Create or append to the session file (e.g., `journal/2026/02/27-s1.md`) using the format below
2. Use the Verb-Object-Outcome format for Description lines: `- [ACTION] target — detail → outcome`
3. Standard ACTIONs: IMPLEMENT, FIX, REFACTOR, DECIDE, DISCOVER, LEARN, CONFIGURE, INVESTIGATE, REVIEW, DISCUSS
4. Minor exchanges (clarifications, small corrections) don't need entries — use judgment
5. Do NOT commit after each append — accumulate within the session

**Session file rules:**

- **One session file per calendar day** by default: `<DD>-s1.md`
- Only create a new session (`<DD>-s2.md`) on clear breaks: agent restart, gateway restart, or >4 hours inactivity
- If today's session file exists, **append**; otherwise create it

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

```
YYYY-MM-DD <file-or-topic>
```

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

### Consolidation: Sleep vs Consolidate

| | `/memory sleep` | `/memory consolidate` |
|---|---|---|
| **Scope** | Full repo sweep | Time-scoped (days/month) |
| **Operations** | Promote + Merge + Connect + Prune + Decay | Promote only |
| **Weight decay** | Yes (-1 per elapsed month) | No |
| **Use when** | Periodic deep cleanup (e.g. weekly) | Quick promotion of recent entries |

See [references/consolidation.md](references/consolidation.md) for the detailed process.

---

## Journal Gap Detection

OpenClaw stores complete session transcripts in `.jsonl` files. If the AI forgets to write a journal entry (e.g., due to compaction or oversight), those sessions still exist and can be used to reconstruct the missing journal.

The `session-to-journal.py` script detects gaps (dates with session activity but no journal) and extracts conversations for summarization.

### Usage

```bash
# Find dates missing journal entries (last 2 days)
python3 scripts/session-to-journal.py --find-gaps --recent 2

# Find gaps in the last 7 days
python3 scripts/session-to-journal.py --find-gaps --recent 7

# Extract conversations for a specific date (raw format for AI summarization)
python3 scripts/session-to-journal.py --date 2026-03-03 --raw

# Extract as LLM summarization prompt
python3 scripts/session-to-journal.py --date 2026-03-03 --prompt

# Custom paths (for non-default installations)
python3 scripts/session-to-journal.py --find-gaps \
  --sessions-dir ~/.openclaw/agents/main/sessions \
  --journal-dir ~/.openclaw/memory/journal
```

### Recommended Automation

Integrate gap detection into your heartbeat and consolidation workflows to prevent lost memories:

#### Heartbeat (HEARTBEAT.md)

Add to your `HEARTBEAT.md` to check for gaps on every heartbeat cycle:

```markdown
## Journal Gap Detection
- Run: `python3 <skill-dir>/scripts/session-to-journal.py --find-gaps --recent 2`
- If gaps found (dates with sessions but no journal):
  - Use `--date YYYY-MM-DD --raw` to extract that day's conversations
  - Summarize and write to `<memory-repo>/journal/YYYY/MM/DD-s1.md`
  - Mark as `> Reconstructed from OpenClaw session records`
- Skip today (session still in progress)
- No gaps → skip silently
```

#### Consolidation Cron

Update your `memory-consolidate` cron job to run gap detection before consolidation:

```
1. Run journal gap backfill first:
   python3 <skill-dir>/scripts/session-to-journal.py --find-gaps --recent 7
   For each gap, use --date YYYY-MM-DD --raw to extract conversations
   and summarize them into journal entries
   (mark as "Reconstructed from OpenClaw session records").

2. After backfill, run /memory consolidate to promote
   recent unconsolidated journal entries to P1/P2.

3. Commit and push when done.
```

### How It Works

1. Scans OpenClaw session `.jsonl` files for user messages on each date
2. Scans the journal directory for existing entries
3. Reports dates that have sessions but no journal (gaps)
4. Can extract and format conversations for AI-driven summarization

The script filters out heartbeat polls, system prompts, and pre-compaction flushes automatically.

---

## Daily Merge (Cron Job)

Each conversation session writes to its own file (`<DD>-s<N>.md`). At end of day, these need to be merged into a single daily file (`<DD>.md`) which is the canonical source for consolidation.

The merge script performs a mechanical concatenation — AI refines the content during `/memory consolidate` or `/memory sleep`.

### Setup

```bash
# Make the script executable
chmod +x /path/to/memory/scripts/merge_daily.sh

# Add to crontab (runs at 23:55 daily)
crontab -e
```

```cron
55 23 * * * /path/to/memory/scripts/merge_daily.sh ~/.openclaw/memory
```

### Manual Usage

```bash
# Merge today's sessions
./scripts/merge_daily.sh ~/.openclaw/memory

# Merge a specific date
./scripts/merge_daily.sh ~/.openclaw/memory 2026-02-26
```

### Behavior

- Finds all `<DD>-s*.md` session files for the target date
- Collects and deduplicates Description lines from all sessions (preserving chronological order)
- Merges Conversations sections with session-prefixed headers (`[s1-conv-1]`, `[s2-conv-1]`, ...)
- Writes to `<DD>.md` — skips if already merged and no session file is newer
- If any session file has been modified after the existing merged file (e.g. late-night session), re-merges automatically
- Does NOT commit — you can commit manually or let `/memory commit` handle it

---

## Templates

All memory entries follow structured formats defined in [references/templates.md](references/templates.md):

- **P1 Entry**: `## <Title>` with id, created, updated, tags metadata
- **P2 Knowledge Entry**: Same as P1 plus `source` linking back to journal
- **P2 Topic Init**: `knowledge.md` + `journal-refs.md` scaffold
- **Journal Session Entry**: `# <YYYY-MM-DD> Session <N>` with Description (V-O-O) and Conversations
- **Journal Merged Daily**: Aggregated from session files with `[sN-conv-N]` prefixed headers
- **Monthly Summary**: Highlights (V-O-O), Topics Covered table, Consolidated tracking
- **Index**: Memory map with P1/P2 tables, Journal Status, and `last-decay` tracking

### Verb-Object-Outcome Format

All descriptions use `[ACTION] target — detail → outcome`:

| Action | Usage |
|--------|-------|
| `IMPLEMENT` | Built new functionality |
| `FIX` | Resolved a bug |
| `REFACTOR` | Restructured code/architecture |
| `DECIDE` | Made a decision |
| `DISCOVER` | Found a problem or pattern |
| `LEARN` | Acquired new knowledge |
| `CONFIGURE` | Adjusted settings/infra |
| `INVESTIGATE` | Analyzed or debugged |
| `REVIEW` | Code/architecture review |
| `DISCUSS` | Recorded discussion points |

---

## Git Conventions

- **Commits**: descriptive messages, e.g. `journal: add 2026-02-26 entry` or `p1: update coding preferences`
- **Tags**: daily snapshots as `v<YYYY-MM-DD>`, e.g. `v2026-02-26`
- **Branches**: `main` only — linear history for simplicity

---

## References

| File | Content |
|------|---------|
| [SKILL.md](SKILL.md) | Detailed command documentation and trigger config |
| [references/architecture.md](references/architecture.md) | Full architecture specification |
| [references/templates.md](references/templates.md) | All entry templates, format rules, and examples |
| [references/consolidation.md](references/consolidation.md) | Consolidation engine rules and step-by-step process |
