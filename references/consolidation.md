# Consolidation Process

> Similar to how the hippocampus transforms short-term memories into long-term memories during human sleep,
> consolidation extracts, classifies, and writes journal entries into P1/P2.

## Two Modes

### `/memory sleep` — Full Consolidation

A comprehensive, whole-repo memory reorganization session. The AI reads `index.md` for the full landscape, then selectively reads journals and P1/P2 files as needed to perform a full sweep: promote, merge, connect, prune.

Designed to be run periodically (e.g. weekly).

### `/memory consolidate` — Scoped Consolidation

A lightweight, time-scoped version that only processes a specific range of journal entries.

```
/memory consolidate              # Process all unconsolidated journal entries
/memory consolidate --days 7     # Only process the last 7 days
/memory consolidate --month 2025-02  # Only process the specified month
```

---

## `/memory sleep` Full Process

### Step 0: Enter Consolidation Mode

1. **Load `index.md`** — this provides the full memory landscape: all P1 files, P2 topics, and journal consolidation status.
2. **Selectively load** based on index:
   - Read unconsolidated journal entries (use Journal Status in index to identify which months have unconsolidated entries)
   - Only load specific P1/P2 files when needed during classification (not all at once)
3. Present a scope summary to the user: how many unconsolidated entries, how many P1 files, how many P2 topics

### Step 1: Promote — Journal → P1/P2

Process unconsolidated journal entries (same workflow as `/memory consolidate`):

1. Scan journal entries within scope
2. Parse `[ACTION] target — detail → outcome` descriptions to quickly identify topics
3. For each unconsolidated conversation, classify as P1 (standalone insight), P2 (topic knowledge), or skip (routine)
4. Write promoted entries to P1/P2 following templates in [templates.md](templates.md)
5. Update monthly summaries
6. **Mark conversations as consolidated only after all P1/P2 writes are complete** (idempotent safety)

### Step 2: Merge — Deduplicate & Refine

Review existing P1 and P2 entries for:

1. **Overlapping P1 entries** — entries across different files that cover the same knowledge. Merge into one.
2. **Overlapping P2 entries** — knowledge entries within a topic that have evolved or been superseded.
3. **P1 ↔ P2 overlap** — if a P1 entry clearly belongs in an existing P2 topic, migrate it.

### Step 3: Connect — Identify Associations

1. Scan across P2 topics for **cross-references** — knowledge in one topic that relates to another
2. Identify **emerging clusters** — P1 entries that share enough thematic connection to warrant a new P2 topic
3. Identify P2 topics that have grown large enough to split into sub-topics

### Step 4: Prune — Suggest Cleanup

1. Identify entries that may be **outdated** (old decisions that were reversed, tools no longer used)
2. Identify P2 topics with very few entries that might be absorbed into a broader topic or P1
3. **Never auto-delete** — present pruning suggestions to the user for approval

### Step 5: Report & Review

Present a consolidation report:

```
=== Memory Sleep Report ===

## Promoted (Journal → P1/P2)
- [NEW P1] ci-cd-lessons.md: 3 entries from journal/2025/02
- [UPDATE P2] terraform/knowledge.md: 2 new entries
- [NEW P2] incident-response/: created with 4 entries

## Merged
- P1: merged "Go error handling" entries from 2 files → error-handling-patterns.md

## Connected
- P2/terraform ↔ P2/cloud-cost-control: cross-reference added

## Prune Candidates
- P1 entry "prefer dep over go modules" (2024) — likely outdated

## Summary
- Entries processed: 23
- Promoted: 12 (5 P1, 7 P2)
- Merged: 4
- Skipped: 7 (routine work)
```

User reviews each section and approves/rejects changes. Do NOT auto-commit.

### Step 6: Update Index

After user approval:

1. Reconcile `index.md` with actual file system state
2. Update P1 table: add new files, update entry counts, update last-modified dates
3. Update P2 table: add new topics, update entry counts, update last-modified dates
4. Update Journal Status: refresh unconsolidated counts

---

## `/memory consolidate` Scoped Process

### Step 1: Scan Unconsolidated Entries

1. Read journal entries within the specified scope
2. **First pass — scan Description lines**: parse `[ACTION] target — detail → outcome` to quickly identify topics
3. Identify conversations where `consolidated: false`
4. Present a summary of what will be processed, ask user to confirm

### Step 2: AI Classifies Each Conversation

The AI autonomously analyzes each unconsolidated conversation:

| Decision | Target | Criteria |
|----------|--------|----------|
| Standalone insight | **P1** | Knowledge independently valuable across contexts: principles, patterns, lessons |
| Topic knowledge | **P2** | Knowledge that belongs to a recurring theme or cluster |
| Not promotable | skip | Routine work, one-off tasks with no lasting insight |

### Step 3: Write to P1/P2

For each promotable item:

1. Draft the memory entry following templates in [templates.md](templates.md)
2. Append to the target file (or create new file/topic)
3. For P2: update `journal-refs.md` with the source month reference

### Step 4: Update Monthly Summary

1. Read or create `journal/<year>/<month>/summary.md`
2. Update the Highlights and Topics Covered sections

### Step 5: Update Index

1. Update `index.md`: add/update P1 file entries, P2 topic entries, refresh Journal Status
2. Stage all changes

### Step 6: Mark as Consolidated (LAST STEP)

**This must be the final write step.** If interrupted before this point, unfinished entries will be reprocessed on the next run (safe — merge step handles duplicates).

1. Set `consolidated: true` on each processed conversation
2. Stage the changes
3. Do NOT auto-commit — user decides when to commit

## Consolidation Principles

1. **Extract, don't copy** — Distill the journal into concise, actionable knowledge
2. **Link, don't duplicate** — P2 entries reference journal months via journal-refs.md
3. **Merge, don't duplicate** — If a P1/P2 entry already covers the topic, update it
4. **Respect user intent** — When classification is ambiguous, ask the user
5. **Idempotent** — Running consolidation twice on the same entries should produce the same result
