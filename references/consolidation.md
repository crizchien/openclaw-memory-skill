# Consolidation Process

> This document defines the rules and process for the "consolidation engine." Similar to how the hippocampus transforms short-term memories into long-term memories during human sleep,
> consolidation extracts, classifies, and writes raw journal entries into P1/P2.

## Two Modes

### `/memory sleep` — Full Consolidation (Deep Sleep)

A comprehensive, whole-repo memory reorganization session. The AI loads `index.md` for the full landscape, then selectively reads journals and P1/P2 files as needed to perform a full sweep: promote, merge, connect, create, prune.

This is the primary consolidation command — designed to be run periodically (e.g. weekly, or when the user has time to let the AI "sleep and digest").

### `/memory consolidate` — Scoped Consolidation (Light Sleep)

A lightweight, time-scoped version that only processes a specific range of journal entries.

```
/memory consolidate              # Process all unconsolidated journal entries
/memory consolidate --days 7     # Only process the last 7 days
/memory consolidate --month 2026-02  # Only process the specified month
```

---

## `/memory sleep` Full Process

### Step 0: Enter Consolidation Mode

1. Create/open today's journal session and log a consolidation session entry:
   ```
   ### [conv-N] Memory Consolidation Session
   - **tags**: memory, consolidation, sleep
   - **outcome**: (updated after completion)
   - **consolidated**: true
   ```
2. **Load `index.md`** — this provides the full memory landscape: all P1 files, P2 topics, their weights, and journal consolidation status. This is sufficient to plan the consolidation without loading everything into context.
3. **Selectively load** based on index:
   - Read unconsolidated journal entries (use Journal Status in index to identify which months have unconsolidated entries, then scan those)
   - Only load specific P1/P2 files when needed during classification (not all at once)
4. Present a scope summary to the user: how many unconsolidated entries, how many P1 files, how many P2 topics, total weight distribution

### Step 1: Promote — Journal → P1/P2

Process unconsolidated journal entries (same workflow as `/memory consolidate`):

1. Scan journal entries within scope, preferring merged daily files (`<DD>.md`) over session files to avoid duplicates
2. Parse `[ACTION] target — detail → outcome` descriptions to quickly identify topics
3. For each unconsolidated conversation, classify as P1 (standalone insight), P2 (topic knowledge), or skip (routine)
4. Write promoted entries to P1/P2 following templates in [templates.md](templates.md)
5. Update monthly summaries
6. **Mark conversations as consolidated only after all P1/P2 writes are complete** (idempotent safety — if interrupted, unfinished entries will be reprocessed)

### Step 2: Merge — Deduplicate & Refine

Review existing P1 and P2 entries for:

1. **Overlapping P1 entries** — entries across different files that cover the same knowledge. Merge into one, keeping the most refined version, bump `updated` date.
2. **Overlapping P2 entries** — knowledge entries within a topic that have evolved or been superseded. Consolidate into a single, current entry.
3. **P1 ↔ P2 overlap** — if a P1 entry clearly belongs in an existing P2 topic, migrate it.

### Step 3: Connect — Identify Associations

1. Scan across P2 topics for **cross-references** — knowledge in one topic that relates to another
2. Identify **emerging clusters** — P1 entries that share enough thematic connection to warrant a new P2 topic
3. Identify P2 topics that have grown large enough to split into sub-topics

### Step 4: Prune — Suggest Cleanup

1. Identify entries that may be **outdated** (old decisions that were reversed, tools no longer used)
2. Identify P2 topics with very few entries that might be **absorbed** into a broader topic or P1
3. **Never auto-delete** — present pruning suggestions to the user for approval

### Step 5: Report & Review

Present a consolidation report with sections:

```
=== Memory Sleep Report ===

## Promoted (Journal → P1/P2)
- [NEW P1] ci-cd-lessons.md: 3 entries from journal/2026/02
- [UPDATE P2] terraform/knowledge.md: 2 new entries
- [NEW P2] incident-response/: created with 4 entries (reasoning: ...)

## Merged
- P1: merged "Go error handling" entries from 2 files → error-handling-patterns.md
- P2/terraform: merged 2 overlapping state-management entries

## Connected
- P2/terraform ↔ P2/cloud-cost-control: cross-reference added (infra cost relates to module design)
- Emerging cluster detected: 5 P1 entries about "code review" → suggest creating P2/code-review

## Prune Candidates (low weight, potentially outdated)
- P1 entry "prefer dep over go modules" (2024, weight: 0) — likely outdated, never used
- P2/legacy-api/ (weight: 1) — only 1 entry, suggest absorbing into P2/backend-service

## Weight Highlights
- P2/terraform (weight: 15) — most reinforced topic
- P1/coding-preferences.md (weight: 12) — frequently referenced
- P2/auth-token-refresh (weight: 3) — project-specific, expected to plateau

## Summary
- Entries processed: 23
- Promoted: 12 (5 P1, 7 P2)
- Merged: 4
- Skipped: 7 (routine work)
- Index updated: weights reconciled, journal status refreshed
```

User reviews each section and approves/rejects changes. Do NOT auto-commit.

### Step 6: Update Index & Apply Weight Decay

After user approval:

1. Reconcile `index.md` with actual file system state
2. Update P1 table: add new files, update entry counts, update last-modified dates
3. Update P2 table: add new topics, update entry counts, update last-modified dates
4. Update Journal Status: refresh unconsolidated counts
5. **Weight decay**: read `<!-- last-decay: YYYY-MM -->` from index.md. For each month elapsed since that date, subtract 1 from all weights (floor at 0). Update `last-decay` to current month.
6. **Weight reinforcement (from .weight-log)**: read `<memory-repo>/.weight-log`, tally access counts per file/topic, and increment weights in `index.md` accordingly. Clear `.weight-log` after processing. If `.weight-log` doesn't exist or is empty, skip this step.

---

## `/memory consolidate` Scoped Process

### Step 1: Scan Unconsolidated Entries

1. Read journal entries within the specified scope. **Prefer merged daily files (`<DD>.md`)** over session files to avoid processing duplicates. If no merged file exists for a day, fall back to session files (`<DD>-s*.md`).
2. **First pass — scan Description lines**: parse the `[ACTION] target — detail → outcome` lines to quickly identify topics, action types, and outcomes. Use the `target` field to pre-match against existing P2 topic directories.
3. Identify conversations where `consolidated: false`
4. Present a summary of what will be processed, ask user to confirm

### Step 2: AI Classifies Each Conversation

The AI autonomously analyzes each unconsolidated conversation and determines its fate. There are no predefined categories — the AI judges what is worth persisting and where it belongs.

**Decision framework:**

| Decision | Target | AI Judgment Criteria |
|----------|--------|---------------------|
| Standalone long-term insight | **P1** `<ai-named>.md` | Knowledge that is independently valuable across contexts: principles, preferences, patterns, lessons, reflections. AI decides the file name and whether to use an existing file or create a new one. |
| Associative topic knowledge | **P2** `<topic>/knowledge.md` | Knowledge that belongs to a cluster of related concepts. AI determines the topic name. Could be a technology, project, system, process, or any recurring theme that has enough connections to warrant its own node. |
| Not promotable | — | Routine work, one-off tasks with no lasting insight, ephemeral information. |

**AI naming guidelines:**
- P1 file names: descriptive of the knowledge theme (`debugging-philosophy.md`, `code-review-insights.md`, `infra-cost-patterns.md`)
- P2 topic names: descriptive of the cluster identity (`terraform`, `auth-token-refresh`, `backend-service`, `incident-response`)
- Prefer reusing existing files/topics when the new knowledge fits; create new ones when a distinct theme emerges
- When unsure, ask the user

**Leveraging structured descriptions:**
- The `[ACTION]` tag helps determine P1 vs P2: `LEARN`, `DECIDE` entries often map to P1; `IMPLEMENT`, `FIX`, `CONFIGURE` with a specific `target` often map to P2
- The `target` field with `/` hierarchy directly hints at P2 topic naming (e.g. `terraform/vpc-module` → `p2/terraform/`)
- The `→ outcome` helps determine if knowledge is complete enough to promote (e.g. `→ resolved` vs `→ pending investigation`)

### Step 3: Write to P1/P2

For each promotable item:

1. Draft the memory entry following templates in [templates.md](templates.md)
2. Append to the target file
3. For P2: update `journal-refs.md` with the source month reference

### Step 4: Update Monthly Summary

1. Read or create `journal/<year>/<month>/summary.md`
2. Update the Highlights and Topics Covered sections
3. Add consolidation tracking in the Consolidated section

### Step 5: Update Index

1. Update `index.md`:
   - Add/update P1 file entries (file name, theme, entry count, last updated)
   - Add/update P2 topic entries (topic name, description, entry count, last updated)
   - Refresh Journal Status `Unconsolidated` counts for affected months
2. **Process `.weight-log`**: if `<memory-repo>/.weight-log` exists and is non-empty, tally access counts per file/topic and increment weights in `index.md`. Then clear (truncate) the file.
3. Stage all changes

### Step 6: Mark as Consolidated (LAST STEP)

**This must be the final write step before review.** If the process is interrupted before this point, unfinished entries will be reprocessed on the next run (safe — merge step handles duplicates).

1. Set `consolidated: true` on each processed conversation in the **merged daily file** (`<DD>.md`). If processing session files directly (no merge yet), mark in the session files.
2. Stage the changes

### Step 7: Review

1. Show the user a summary of all changes:
   - New/updated P1 entries (including any new files created and the reasoning)
   - New/updated P2 entries (including any new topics created and the reasoning)
   - Updated journal-refs
   - Updated monthly summaries
2. User reviews and approves
3. Do NOT auto-commit — user decides when to commit

> **Note:** `/memory consolidate` **does process `.weight-log`** (tally + clear) but does **not** perform weight decay. Decay is only applied during `/memory sleep` (Step 6). If you only use consolidate for an extended period, run `/memory sleep` occasionally to keep weights balanced.

## Consolidation Principles

1. **Extract, don't copy** — Distill the journal into concise, actionable knowledge. Remove conversational noise.
2. **Link, don't duplicate** — P2 entries reference journal months via journal-refs.md. Don't repeat full journal content in P2.
3. **Merge, don't duplicate** — If a P1/P2 entry already covers the topic, update it rather than creating a new one. Bump the `updated` date.
4. **Respect user intent** — When classification is ambiguous, ask the user rather than guessing.
5. **Idempotent** — Running consolidation twice on the same entries should produce the same result (skip already-consolidated items).
