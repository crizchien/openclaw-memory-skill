# Memory Architecture

## Index — Memory Map (Always Loaded)

The `index.md` file at the repo root is the **memory map**. It is always loaded at session start, providing the AI with a complete overview of all stored knowledge without loading the actual content.

```markdown
# Memory Index
<!-- last-decay: 2026-02 -->

## P1 Files
| File | Theme | Entries | Last Updated | Weight |
|------|-------|---------|-------------|--------|
| coding-preferences.md | Development preferences | 5 | 2026-02-26 | 12 |
| debugging-patterns.md | Debugging experience | 3 | 2026-02-25 | 7 |

## P2 Topics
| Topic | Description | Entries | Last Updated | Weight |
|-------|-------------|---------|-------------|--------|
| terraform | IaC knowledge and patterns | 8 | 2026-02-26 | 15 |
| auth-token-refresh | Token auto-renewal project | 4 | 2026-02-26 | 3 |

## Journal Status
| Month | Days Logged | Unconsolidated | Last Entry |
|-------|------------|---------------|------------|
| 2026-02 | 15 | 8 | 2026-02-26 |
| 2026-01 | 12 | 0 | 2026-01-31 |
```

**Weight system**: Simulates human memory reinforcement and natural forgetting.
- **Real-time tracking**: when the AI loads a P1/P2 file during conversation, it appends a line to `<memory-repo>/.weight-log` (format: `YYYY-MM-DD <file-or-topic>`). This file is git-ignored.
- **Batch reinforcement**: during `/memory sleep` or `/memory consolidate`, the AI reads `.weight-log`, tallies access counts per file/topic, and increments weights in `index.md` accordingly. The `.weight-log` is then cleared.
- **Monthly decay**: during `/memory sleep`, all weights -1 per elapsed month since last decay (floor 0)
- Higher weight = more frequently useful = resist pruning during `/memory sleep`
- Low weight over time = candidate for pruning or merging
- New entries start at weight 0

**Index maintenance**: Updated whenever P1/P2 files are created, modified, or removed. Checked and reconciled during `/memory sleep`.

---

## Layer Design

### P0 — Core Identity (Always Loaded)

The most critical layer. Contains identity and configuration files that should always be present in context.

```
p0/
├── links.md           # Registry of all symlinks managed by this system
├── SOUL.md            # Agent personality and tone (recommended)
├── MEMORY.md          # Long-term curated memory (recommended)
├── USER.md            # About the human user (recommended)
├── IDENTITY.md        # Agent identity definition (recommended)
└── <other>.md         # Any other always-loaded config
```

**Recommended P0 files:**

| File | Purpose | Why P0 |
|------|---------|--------|
| `SOUL.md` | Agent personality, tone, boundaries | Core identity — defines who the agent is |
| `MEMORY.md` | Curated long-term memory | Evolving knowledge, benefits from version history |
| `USER.md` | About the human user | Understanding of user evolves over time |
| `IDENTITY.md` | Agent name, role, emoji | Core identity metadata |
| `links.md` | Symlink registry | Tracks all P0 ↔ workspace connections |

**Files that should NOT be in P0:**

| File | Reason |
|------|--------|
| `AGENTS.md` | Framework behavior config — controlled by OpenClaw, not memory |
| `TOOLS.md` | Environment-specific tool notes — varies per machine |
| `HEARTBEAT.md` | Ephemeral task queue — not a memory |

**Symlink strategy**: P0 files are the source of truth. External locations (e.g. `~/.openclaw/workspace/SOUL.md`) point to P0 files via symlink. This centralizes version control while keeping the agent framework happy.

**Editing**: P0 files do not require any special write flow. Since they are symlinked, editing either the P0 file or the symlink target modifies the same underlying file. Changes are tracked automatically by Git in the memory repo.

### MEMORY.md — Include Pattern

MEMORY.md is always loaded by the agent framework (OpenClaw injects workspace files at session start). To keep context lightweight, MEMORY.md should contain:

- **Quick reference**: essential facts (user info, infra summary, conventions, rules)
- **Pointers to detailed knowledge**: paths to P1/P2 files in the memory repo
- **Critical rules**: anything that must be always-on (e.g. development rules)

**What NOT to put in MEMORY.md:**
- Full infrastructure details (put in P1 or P2, reference by path)
- Project-specific knowledge (put in P2 topics)
- Anything that grows unboundedly

**Example structure:**

```markdown
# MEMORY.md - Long-term Memory

## User
- Name, timezone, role, preferences (brief)

## Infrastructure (quick ref)
- Key IPs, ports, one-liner summary
- Full details: /path/to/memory/p2/infra-topic/knowledge.md

## Detailed Knowledge (load on-demand from memory repo)
- P1: /path/to/memory/p1/ — standalone insights
- P2: /path/to/memory/p2/ — topic clusters  
- Index: /path/to/memory/index.md — full memory map
- When a conversation topic matches, read the specific file

## ⚠️ Critical Rules
- Always-on rules that must never be missed
```

This way, MEMORY.md stays under ~80 lines. The agent reads it at session start for orientation, then loads specific P1/P2 files on-demand when needed.

**links.md format**:

```markdown
# Managed Symlinks

| P0 File | Symlink Target | Status |
|---------|---------------|--------|
| MEMORY.md | ~/.openclaw/workspace/MEMORY.md | active |
| SOUL.md | ~/.openclaw/workspace/SOUL.md | active |
| USER.md | ~/.openclaw/workspace/USER.md | active |
| IDENTITY.md | ~/.openclaw/workspace/IDENTITY.md | active |
```

### P1 — Long-term Memory (On-demand)

AI-determined persistent knowledge that spans across projects and time. **P1 has no predefined files.** The AI autonomously creates and names files based on the nature of the knowledge being stored.

```
p1/
├── <ai-determined>.md   # Files emerge organically from journal consolidation
└── ...
```

**Naming principle**: file names should be descriptive and reflect the content's theme. Examples of files the AI might create:

- `coding-preferences.md` — tool choices, style decisions, recurring habits
- `debugging-patterns.md` — lessons learned from debugging across projects
- `architecture-decisions.md` — cross-project architectural principles
- `team-dynamics.md` — team structure, collaboration patterns
- `career-reflections.md` — growth insights, personal development
- `ci-cd-lessons.md` — pipeline-related learnings

The AI decides when a topic deserves its own file vs. being added to an existing one. Each file contains entries with metadata headers. See templates.md for format.

### P2 — Associative Memory Nodes (Topic-triggered)

AI-determined knowledge clusters linked to journal evidence. **P2 is not limited to technical skills.** The AI creates a P2 topic whenever it identifies a subject that has accumulated enough related knowledge to warrant its own associative node — this could be a technology, a project, a system, a concept, or any recurring theme.

```
p2/
├── terraform/                  # A technology
│   ├── knowledge.md
│   └── journal-refs.md
├── auth-token-refresh/          # A project
│   ├── knowledge.md
│   └── journal-refs.md
├── backend-service/             # A system
│   ├── knowledge.md
│   └── journal-refs.md
├── incident-response/          # A concept/process
│   ├── knowledge.md
│   └── journal-refs.md
└── <topic>/
    ├── knowledge.md
    └── journal-refs.md
```

**When to create a P2 node**: The AI should create a new P2 topic when:
- A subject appears across multiple journal entries (pattern of recurrence)
- A single conversation produces deep, interconnected knowledge worth clustering
- Journal consolidation reveals a recurring theme worth clustering
- A topic would benefit from having its own retrieval path back to journal evidence

**Retrieval chain**: `index.md` (find topic + weight) → P2 `knowledge.md` → `journal-refs.md` → monthly `summary.md` → daily entry description → full daily entry. Each step is loaded only when the user or context demands deeper detail.

### Journal — Session-based Daily Logs (Lazy Load)

Raw material for memory consolidation. Each conversation session writes to its own file within the day. Organized by year/month.

```
journal/
└── 2026/
    ├── 01/
    │   ├── summary.md         # January highlights
    │   ├── 06.md              # Merged daily (from sessions)
    │   ├── 06-s1.md           # Session 1
    │   ├── 06-s2.md           # Session 2
    │   └── ...
    └── 02/
        ├── summary.md         # February highlights
        ├── 26.md              # Merged daily
        ├── 26-s1.md           # Session 1
        ├── 26-s2.md           # Session 2
        └── 26-s3.md           # Session 3
```

**Session files (`<DD>-s<N>.md`)**: Created per conversation session. The primary write target during daily work.

**Merged daily (`<DD>.md`)**: Created during end-of-day merge or consolidation. Combines all session files into a single deduplicated summary.

**Monthly summary.md**: Generated/updated during consolidation. Acts as an index for the month — P2 references point here first.

## Data Flow

```
Session conversations
       │
       ▼ [auto-write per session]
   Journal session files (<DD>-s<N>.md)
       │
       ▼ [end-of-day merge]
   Journal daily merged (<DD>.md)
       │
       ▼ [/memory sleep or /memory consolidate]
   ┌───┴───┐
   ▼       ▼
  P1      P2
   │       │
   └───┬───┘
       ▼
   index.md (weight +1 when memory is used)
       │
       ▼ [next session startup]
   AI reads index → knows full memory landscape
```

## File Naming

- Journal session: `<DD>-s<N>.md` (e.g. `26-s1.md`, `26-s2.md`)
- Journal daily merged: `<DD>.md` (zero-padded, e.g. `06.md`)
- Journal monthly summary: `summary.md`
- P1 files: AI-determined descriptive names, lowercase, hyphenated (`coding-preferences.md`, `debugging-patterns.md`)
- P2 topic dirs: AI-determined descriptive names, lowercase, hyphenated (`terraform`, `auth-token-refresh`, `incident-response`)
