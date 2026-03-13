---
name: memory
description: >
  Hierarchical memory management for OpenClaw. Manages a Git-backed memory repo
  with long-term layers: P0 (core identity), P1 (insights), P2 (topic clusters), and Journal (daily logs from cron).
  The AI queries this on demand for historical context beyond OpenClaw's native short-term memory.
  Trigger on: /memory, memory repo, journal, 記憶, 日誌, consolidate, sleep, 整理記憶.
---

# Memory

A Git-backed, layered long-term memory system for AI agents. Builds on top of OpenClaw's native short-term memory. Journals are generated automatically by cron from session transcripts — the AI does not need to write them during conversations.

OpenClaw skill — see [README.md](README.md) for architecture and installation.

## Compatibility

This skill is designed for **OpenClaw**.

## Memory Repo Path

Default path: `~/.openclaw/memory`. Users can specify a custom path during `/memory init`.

Throughout this document, `<memory-repo>` refers to whichever path the user chose.

## Two-Layer Memory Model

- **Short-term (OpenClaw native)**: Session transcripts, daily memory, MEMORY.md — the AI reads these by default at session start.
- **Long-term (this skill)**: Git-backed repo with journals (cron-generated), P1 (insights), P2 (topic clusters), and index.md (memory map). The AI queries these on demand when it needs historical context or topic-specific knowledge.

For the full directory structure and data flow, see [references/architecture.md](references/architecture.md) and [README.md](README.md).

## Command Invocation

Commands are triggered by natural language or slash syntax. The user says "/memory sleep", "consolidate my memory", or any trigger keyword, and the skill activates. The slash is optional.

## AI Behavior During Conversations

The AI's responsibilities are minimal:

1. **Read on demand**: When the conversation needs historical context or topic knowledge, read `<memory-repo>/index.md` to find the relevant P1/P2 file or journal entry, then load it.
2. **Write MEMORY.md**: When a decision affects future behavior (new rules, conventions, infrastructure changes), update MEMORY.md immediately.
3. **Everything else is automatic**: Journal generation, consolidation, and indexing are handled by cron jobs. The AI does not need to write journal entries during conversations.

---

## Commands

### `/memory init`

Initialize a new memory repository.

1. Confirm the following with the user before proceeding:
   - **Repo path** (default: `~/.openclaw/memory`)
   - **Git remote URL** — ask whether to use SSH or HTTPS:
     - SSH: `git@github.com:<user>/<repo>.git`
     - HTTPS: `https://github.com/<user>/<repo>.git`
   - **Personal access token** (only if HTTPS) — for private repo authentication
2. Run `scripts/init_memory_repo.sh <path> [remote-url]` to scaffold and configure
3. If HTTPS with token, configure the credential helper:
   ```bash
   git -C <path> config credential.helper 'store --file <path>/.git/credentials'
   ```
   Then write the credential: `https://<user>:<token>@<host>` to `<path>/.git/credentials` (chmod 600)
4. The script creates the Git repo, directory tree, config file, and initial commit
5. Remind user: tokens stored in `.git/credentials` are local-only and excluded from commits

After init, guide the user to set up P0 symlinks for core identity files. Recommended files to move into `p0/` and symlink back:
- `SOUL.md` — agent personality
- `MEMORY.md` — long-term curated memory
- `USER.md` — about the human user
- `IDENTITY.md` — agent identity metadata

See [references/architecture.md](references/architecture.md) for P0 guidance on what belongs vs. what should stay in the workspace.

### `/memory list [--layer <p0|p1|p2|journal>] [--topic <name>]`

List memories with optional filtering.

- No args: show summary of all layers (file count, last modified)
- `--layer p1`: list all P1 memory files and their entry count
- `--layer p2`: list all topic directories under P2
- `--layer p2 --topic terraform`: list entries in p2/terraform/
- `--layer journal`: list recent journal months and their summaries

### `/memory forget <id-or-query>`

Remove a specific memory entry.

1. Search for the entry by ID or keyword
2. Show the match and confirm deletion with the user
3. Remove the entry from the file (or the entire file if it becomes empty)
4. Update `index.md` accordingly (entry count, remove row if file/topic is deleted)
5. Do NOT commit — inform the user the change is staged

### `/memory edit <id-or-query>`

Edit an existing memory entry.

1. Search for the entry
2. Show current content
3. Apply the user's requested changes
4. Update `index.md` if the edit affects metadata (theme, tags, entry count, last updated)
5. Do NOT commit — inform the user the change is staged

### `/memory journal [date]`

View journal entries.

- **No date arg**: show today's or yesterday's journal
- **With date** (e.g. `/memory journal 2025-02-25`): view the specified day's journal

Journal entries are generated daily by the `daily-journal` cron job from OpenClaw session transcripts. If a journal is missing, the AI can generate it manually:

```bash
python3 <skill-dir>/scripts/session-to-journal.py --date YYYY-MM-DD --raw
```

Then summarize the output into a journal entry and write it to `<memory-repo>/journal/YYYY/MM/<DD>.md`.

### `/memory commit [--tag]`

Commit current changes and optionally tag.

1. Run `git add -A` in the memory repo
2. Generate a commit message summarizing what changed
3. Confirm the commit message with the user
4. After commit, if `--tag` is specified or it is end-of-day, suggest tagging: `git tag v<YYYY-MM-DD>`

### `/memory link <p0-file> <target-path>`

Create a symlink from a target path to a P0 file.

1. Validate the P0 file exists
2. Create symlink: `target-path → memory-repo/p0/<file>`
3. Record the link in `p0/links.md` for tracking

### `/memory links`

List all managed symlinks and their status (valid / broken).

### `/memory config [key] [value]`

View or update memory repo configuration (stored in `<memory-repo>/.memory.yml`).

- No args: show all config
- One arg: show value for that key
- Two args: set key to value

### `/memory push`

Push committed changes to remote.

1. Validate remote is configured (`git -C <path> remote -v`)
2. Run `git -C <path> push origin main --tags`
3. Report success or failure

### `/memory pull`

Pull latest from remote.

1. Run `git -C <path> pull origin main --tags`
2. Report what changed

### `/memory sleep`

**Full consolidation session.** When invoked, the AI:

1. Read `index.md` to get the full memory landscape
2. Read unconsolidated journal entries
3. Perform a full sweep: **promote** (journal → P1/P2), **merge** (deduplicate), **connect** (cross-references), **prune** (suggest outdated entries for removal)
4. Update monthly summaries and index.md
5. Present a consolidation report to the user for review
6. Do NOT auto-commit — let user decide

See [references/consolidation.md](references/consolidation.md) for the detailed process.

### `/memory consolidate [--days <n>] [--month <YYYY-MM>]`

**Lightweight scoped consolidation** — processes a specific time range rather than a full sweep. Only promotes journal entries to P1/P2. Does not merge, connect, or prune.

1. Read unconsolidated journal entries within the specified scope
2. Classify each entry: P1 (standalone insight), P2 (topic knowledge), or skip
3. Write promoted entries, update index
4. Mark journal entries as consolidated
5. Do NOT auto-commit

---

## Retrieval

When the AI needs historical context beyond OpenClaw's native short-term memory:

| Priority | What | How |
|----------|------|-----|
| 1 | P0 (MEMORY.md, SOUL.md) | Always loaded by OpenClaw via symlinks |
| 2 | `index.md` | Read when querying long-term memory — provides overview of all P1/P2/journal |
| 3 | P1 / P2 | Load specific files based on index when topic matches conversation |
| 4 | Journal | Load specific days based on index when historical context is needed |
| 5 | Monthly summaries | Read `summary.md` for a month-level overview before diving into daily entries |

## Git Conventions

- **Commits**: descriptive messages, e.g. `journal: add 2025-02-26 entry` or `p1: update coding preferences`
- **Tags**: daily snapshots as `v<YYYY-MM-DD>`, e.g. `v2025-02-26`
- **Branches**: `main` only — linear history for simplicity
