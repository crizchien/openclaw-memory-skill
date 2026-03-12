---
name: memory
description: >
  Hierarchical memory management for OpenClaw. Manages a Git-backed memory repo
  with four layers: P0 (core identity), P1 (long-term), P2 (associative topics), and Journal (daily logs).
  Trigger on: /memory, memory repo, journal, 記憶, 日誌, consolidate, sleep, 整理記憶.
---

# Memory

A Git-backed, layered memory system for AI agents. Memories are stored as Markdown, version-controlled with Git, and organized by priority for efficient retrieval.

OpenClaw skill — see [README.md](README.md) for architecture and installation.

## Compatibility

This skill is designed for **OpenClaw**.

## Memory Repo Path

Default path: `~/.openclaw/memory`. Users can specify a custom path during `/memory init`.

Throughout this document, `<memory-repo>` refers to whichever path the user chose.

## Architecture Overview

The memory repo uses four layers: **P0** (core identity, always loaded), **P1** (long-term insights, on-demand), **P2** (associative topic clusters, topic-triggered), and **Journal** (daily session logs, lazy load). An `index.md` at the repo root serves as the memory map with weights, loaded at every session start.

For the full directory structure, layer design, and data flow, see [references/architecture.md](references/architecture.md) and [README.md](README.md).

## Command Invocation

Commands are triggered by natural language or slash syntax. The user says "/memory sleep", "consolidate my memory", or any trigger keyword, and the skill activates. The slash is optional.

## Always-on Behaviors

The following behaviors run during **all conversations**, not just when `/memory` commands are used. They must be configured in your agent's `AGENTS.md`. See [README.md](README.md) for the required snippet.

- **Session Startup**: Load `index.md` + recent daily memory (today + yesterday). For daily memory, use **journal-first, session-fallback**: if a journal entry exists, read it; if not, extract from OpenClaw session `.jsonl` via `session-to-journal.py` and write the missing journal entry.
- **Immediate Write (Journal)**: When a conversation produces important decisions, conclusions, or new practices, **write to journal immediately** — do not wait for session end. Minor exchanges do not need entries.
- **Immediate Write (MEMORY.md / P1 / P2)**: If a decision will affect future behavior (new rules, conventions, infrastructure changes), **also update MEMORY.md or the relevant P1/P2 file in the same moment**. Sleep/consolidate only handles leftovers and deduplication.
- **Weight Tracking**: When loading a P1/P2 file during conversation, append a line to `<memory-repo>/.weight-log` to record the access (format: `YYYY-MM-DD <file-or-topic>`). Weight is tallied and applied to `index.md` during consolidation/sleep cycles. The `.weight-log` file is git-ignored and cleared after each consolidation.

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

View journal entries or manually catch up.

- **No date arg**: show today's session files (current state)
- **With date** (e.g. `/memory journal 2026-02-25`): view the specified day's merged journal or session files

Note: daily writing is handled by the **Auto-journaling** behavior (see [README.md](README.md) for setup).

**Session file rules:**

- **One session file per calendar day** by default: `<DD>-s1.md`
- Only create a new session (`<DD>-s2.md`) if there is a clear break: agent restart, gateway restart, or >4 hours of inactivity
- When writing to today's session file: if it already exists, **append**; if not, create it
- Write immediately when important decisions or outcomes occur — do not wait for session end
- Minor exchanges (clarifications, small corrections) do not need entries — use judgment

**Manual catch-up:**

If the user points out something was missed:

1. Scan the current conversation for unrecorded events
2. Draft the missing entries in Verb-Object-Outcome format
3. Present to user for review, then append to current session file

**File size rule**: each session file should stay within 500 lines. Sessions that are exceptionally long should keep only Description + key details, with overflow in a detail file (e.g. `26-s1-detail.md`).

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

**Config keys:**

| Key | Description | Example |
|-----|-------------|---------|
| `remote.url` | Git remote URL | `git@github.com:<user>/memory.git` |
| `remote.auth` | Auth method | `ssh` or `https` |
| `repo.path` | Memory repo path | `~/.openclaw/memory` |

When `remote.url` changes, run `git -C <path> remote set-url origin <new-url>`.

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

**The hippocampal consolidation session.** A dedicated command that triggers comprehensive memory reorganization — analogous to how the human brain consolidates memories during sleep.

When invoked, the AI enters a **consolidation-only mode**:

1. **Create today's journal entry** (if not already done) as a session log for the consolidation work itself
2. **Load `index.md`** to get the full memory landscape (P1 files, P2 topics, weights, journal status). Then **selectively load** based on index:
   - Read unconsolidated journal entries (use Journal Status to identify months with unconsolidated entries, prefer merged daily files `<DD>.md` over session files)
   - Only load specific P1/P2 files when needed during classification (not all at once)
3. **Full-sweep analysis** — the AI reviews the accumulated journal entries holistically and performs:
   - **Promote**: extract valuable knowledge from journals to P1/P2
   - **Merge**: consolidate overlapping P1 entries or P2 entries into unified, refined versions
   - **Connect**: identify new associations between existing P2 topics, or between P1 and P2
   - **Create**: establish new P2 topic nodes when the AI identifies emerging clusters
   - **Prune**: suggest entries that may be outdated or superseded (present to user, never auto-delete)
   - **Update monthly summaries**: ensure each month's summary.md accurately reflects its content
4. **Present a consolidation report** to the user:
   - New P1 files/entries created (with reasoning)
   - New P2 topics created (with reasoning)
   - Existing entries merged or updated
   - New connections identified
   - Suggested pruning candidates
5. User reviews and approves each category of change
6. Apply approved changes, mark journal entries as consolidated
7. Do NOT auto-commit — let user decide

See [references/consolidation.md](references/consolidation.md) for the detailed process.

### `/memory consolidate [--days <n>] [--month <YYYY-MM>]`

**Lightweight consolidation** — a scoped version of `/memory sleep` that only processes a specific time range rather than a full sweep.

1. Read unconsolidated journal entries within the specified scope
2. For each entry, the AI autonomously determines if content should be promoted:
   - Standalone long-term insight → P1 (AI chooses or creates the appropriate file)
   - Knowledge that belongs to an associative topic cluster → P2 (AI chooses or creates the topic directory)
   - Routine work with no lasting value → skip
3. Update P2 `journal-refs.md` with references to source journal months
4. Update monthly `summary.md` if it does not reflect consolidated content
5. Mark journal entries as consolidated
6. Stage all changes, do NOT commit — let user review first

## Journal Gap Detection

OpenClaw stores complete session transcripts as `.jsonl` files in `~/.openclaw/agents/main/sessions/`. If a journal entry is missed, the original conversation data still exists.

Use `scripts/session-to-journal.py` to detect and fill gaps:

```bash
# Find gaps in the last N days
python3 <skill-dir>/scripts/session-to-journal.py --find-gaps --recent 2

# Extract raw conversation for a missing date
python3 <skill-dir>/scripts/session-to-journal.py --date YYYY-MM-DD --raw
```

See [README.md](README.md) for recommended heartbeat and cron integration.

---

## Retrieval Priority

When starting a conversation:

| Priority | What | Load Behavior |
|----------|------|--------------|
| 1 | P0 | Always loaded (via symlinks) |
| 2 | `index.md` | **Always loaded** — the memory map with weights |
| 3 | Daily memory (today + yesterday) | **Always loaded** — journal-first: read `<DD>-s*.md` or `<DD>.md` if exists; session-fallback: if no journal, extract from OpenClaw session `.jsonl` via `session-to-journal.py` and write the missing journal |
| 4 | P1 / P2 | **Load via index** — when topic is relevant, use index to find the right file, then load it. Log the access to `.weight-log`. When writing new knowledge, update the relevant P1/P2 file directly if the decision affects future behavior. |
| 5 | Journal (past) | Lazy load: monthly `summary.md` first, then daily `description`, then full entry only if needed |

## Git Conventions

- **Commits**: descriptive messages, e.g. `journal: add 2026-02-26 entry` or `p1: update coding preferences`
- **Tags**: daily snapshots as `v<YYYY-MM-DD>`, e.g. `v2026-02-26`
- **Branches**: `main` only — linear history for simplicity
