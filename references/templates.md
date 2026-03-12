# Memory Templates

## File Size Rule

All memory files should stay **within 500 lines**. When a file approaches this limit:

1. Find a logical section boundary (by topic, by time period, by sub-domain)
2. Split into separate files with descriptive names
3. Prefer topic-based splits over sequential numbering

**Split examples:**
- `p1/debugging-patterns.md` → `p1/debugging-patterns-backend.md` + `p1/debugging-patterns-infra.md`
- `p1/coding-preferences.md` → `p1/coding-preferences-golang.md` + `p1/coding-preferences-python.md`
- `p2/terraform/knowledge.md` → `p2/terraform/knowledge-state.md` + `p2/terraform/knowledge-modules.md`
- `journal/2026/02/26.md` → keep summary in `26.md`, overflow to `26-detail.md`

When splitting, update any cross-references and maintain a clear heading at the top of each file describing its scope.

---

## P1 Entry

P1 files are **AI-created and AI-named**. There are no predefined files. The AI creates a new file when a distinct theme of long-term knowledge emerges, or appends to an existing file when the topic fits.

**File-level header** (at the top of each P1 file):

```markdown
# <Descriptive Theme Title>

<!-- AI-generated: brief description of what this file covers -->

```

**Entry template**:

```markdown
## <Title>
- **id**: p1_<YYYYMMDD>_<seq>
- **created**: <YYYY-MM-DD>
- **updated**: <YYYY-MM-DD>
- **tags**: tag1, tag2

<Content — concise, actionable knowledge.>

---
```

**Example** — file `p1/coding-preferences.md`:

```markdown
# Coding Preferences

<!-- Development style, tool choices, workflow habits -->

## Prefer testify with table-driven tests
- **id**: p1_20260226_001
- **created**: 2026-02-26
- **updated**: 2026-02-26
- **tags**: golang, testing

Prefer using testify/assert with table-driven tests in Go projects.
Test naming follows the Test<Function>_<Scenario> convention.

---

## Prefer Makefile for project commands
- **id**: p1_20260226_002
- **created**: 2026-02-26
- **updated**: 2026-02-26
- **tags**: workflow, tooling

Each project uses a Makefile to manage common commands (build, test, lint, deploy).
Avoids memorizing long commands and lowers the onboarding barrier.

---
```

## P2 Topic Init

P2 topics are **AI-created and AI-named**. The AI creates a new P2 topic directory whenever it identifies a subject with enough associative connections to warrant its own knowledge cluster. This is NOT limited to technical skills — topics can be projects, systems, concepts, processes, or any recurring theme.

When creating a new P2 topic directory, scaffold it with these two files:

**knowledge.md**:

```markdown
# <Topic Name> Knowledge

<!-- AI-generated: brief description of what this topic covers and why it was created as a cluster -->

```

**journal-refs.md**:

```markdown
# <Topic Name> — Journal References

| Month | Summary | Key Topics |
|-------|---------|------------|
```

**Examples** of valid P2 topics:

```
p2/terraform/          # A technology
p2/auth-token-refresh/ # A project
p2/backend-service/    # A system
p2/incident-response/  # A process/concept
p2/cloud-cost-control/ # A cross-cutting concern
p2/team-onboarding/    # An organizational practice
```

---

## P2 Knowledge Entry

```markdown
## <Title>
- **id**: p2_<topic>_<YYYYMMDD>_<seq>
- **created**: <YYYY-MM-DD>
- **updated**: <YYYY-MM-DD>
- **tags**: tag1, tag2
- **source**: journal/<year>/<month>/summary.md

<Content — topic-specific knowledge with context.>

---
```

**Example** — in `p2/terraform/knowledge.md`:

```markdown
## Terraform state locking with DynamoDB
- **id**: p2_terraform_20260220_001
- **created**: 2026-02-20
- **updated**: 2026-02-26
- **tags**: terraform, aws, state
- **source**: journal/2026/02/summary.md

When using DynamoDB for Terraform state locking, the table needs a partition key named LockID (String).
The backend config's dynamodb_table must point to this table.

---
```

**Example** — in `p2/auth-token-refresh/knowledge.md`:

```markdown
## sync.Once ensures no race condition in token refresh
- **id**: p2_auth-token-refresh_20260226_001
- **created**: 2026-02-26
- **updated**: 2026-02-26
- **tags**: golang, concurrency, auth
- **source**: journal/2026/02/summary.md

Token renewal uses sync.Once to ensure only one goroutine refreshes the token at a time.
Renewal triggers 5 minutes before expiry to avoid edge cases.

---
```

## P2 Journal References

```markdown
# <Topic Name> — Journal References

| Month | Summary | Key Topics |
|-------|---------|------------|
| [2026/02](../../journal/2026/02/summary.md) | Refactored module architecture | modules, state |
| [2026/01](../../journal/2026/01/summary.md) | Initial Terraform adoption | init, plan, apply |
```

## Description Format: Verb-Object-Outcome

Daily and monthly descriptions use a structured **`[ACTION] target — detail → outcome`** format for AI search precision. Each line provides three independent retrieval dimensions: action type, target topic, and outcome status.

### Standard ACTION Vocabulary

| Action | Usage |
|--------|-------|
| `IMPLEMENT` | Built new functionality or system |
| `FIX` | Resolved a bug or issue |
| `REFACTOR` | Restructured existing code/architecture |
| `DECIDE` | Made a decision (may not be implemented yet) |
| `DISCOVER` | Found a problem, pattern, or phenomenon |
| `LEARN` | Acquired new knowledge or technique |
| `CONFIGURE` | Adjusted settings, infra, or environment |
| `INVESTIGATE` | Analyzed or debugged (may not have conclusion yet) |
| `REVIEW` | Code review, architecture review, PR review |
| `DISCUSS` | Recorded discussion points and perspectives |

AI may extend this vocabulary when none of the above fit, but should prefer reusing existing actions for search consistency.

### Format

```
- [ACTION] target — detail → outcome
```

- **`[ACTION]`**: one of the standard verbs above
- **`target`**: the object of the action, using `/` for hierarchy to align with P2 topic naming (e.g. `terraform/vpc-module`, `ci/lint-pipeline`)
- **`detail`**: brief context of what was done
- **`→ outcome`**: result or current status

---

## Index Template

The `index.md` at the repo root. Created during `/memory init`, updated whenever P1/P2 changes.

```markdown
# Memory Index
<!-- last-decay: YYYY-MM -->

## P1 Files
| File | Theme | Entries | Last Updated | Weight |
|------|-------|---------|-------------|--------|

## P2 Topics
| Topic | Description | Entries | Last Updated | Weight |
|-------|-------------|---------|-------------|--------|

## Journal Status
| Month | Days Logged | Unconsolidated | Last Entry |
|-------|------------|---------------|------------|
```

**Weight rules:**
- New entry starts at **0**
- AI loads memory and judges it useful for current task → **+1**
- **Monthly decay**: during `/memory sleep`, subtract 1 per elapsed month since last decay (floor at 0). Tracked via `<!-- last-decay: YYYY-MM -->` in index.md.
- During `/memory sleep`, weight informs pruning: high weight = resist pruning, low weight = prune candidate

---

## Journal — Session Entry

Each conversation session creates its own file (`<DD>-s<N>.md`).

```markdown
# <YYYY-MM-DD> Session <N>

## Description
<!-- Verb-Object-Outcome format for AI search precision -->
- [ACTION] target — detail → outcome

## Conversations

### [conv-1] <Topic Title>
- **tags**: tag1, tag2
- **outcome**: <brief outcome>
- **consolidated**: false

<Detail — what was discussed, decided, learned.>
```

**Example** — file `journal/2026/02/26-s1.md`:

```markdown
# 2026-02-26 Session 1

## Description
- [IMPLEMENT] auth-token-refresh — sync.Once auto-renewal mechanism → PR #42 merged

## Conversations

### [conv-1] Auth Token Refresh Development
- **tags**: golang, auth, concurrency
- **outcome**: PR #42 merged
- **consolidated**: false

Implemented automatic token renewal mechanism.
Used sync.Once to ensure only one goroutine refreshes the token at a time.
Renewal triggers 5 minutes before expiry to avoid edge cases.
```

## Journal — Merged Daily Entry

Created during end-of-day merge or consolidation. Combines all session files.

```markdown
# <YYYY-MM-DD>

## Description
<!-- Deduplicated, aggregated from all sessions -->
- [ACTION] target — detail → outcome
- [ACTION] target — detail → outcome

## Conversations
<!-- All conversation entries from all sessions, in chronological order -->
```

**Example** — file `journal/2026/02/26.md` (merged from s1, s2, s3):

```markdown
# 2026-02-26

## Description
- [IMPLEMENT] auth-token-refresh — sync.Once auto-renewal mechanism → PR #42 merged
- [DECIDE] terraform/vpc-module — split into 3 sub-modules → direction confirmed
- [FIX] ci/lint-pipeline — timeout 1m→5m + --fast flag → resolved

## Conversations

### [s1-conv-1] Auth Token Refresh Development
- **tags**: golang, auth, concurrency
- **outcome**: PR #42 merged
- **consolidated**: false

Implemented automatic token renewal mechanism.
Used sync.Once to ensure only one goroutine refreshes the token at a time.
Renewal triggers 5 minutes before expiry to avoid edge cases.

### [s2-conv-1] Terraform Module Refactoring Discussion
- **tags**: terraform, infra, architecture
- **outcome**: direction confirmed, to be continued
- **consolidated**: false

Decided to split the networking module into vpc, subnet, and security-group sub-modules.
Reason: the single module exceeds 500 lines, making the blast radius of changes too large.

### [s3-conv-1] CI Pipeline Lint Timeout
- **tags**: ci, golang, lint
- **outcome**: resolved
- **consolidated**: false

Linter was timing out in CI because the default 1m was insufficient.
Fixed by increasing to 5m and adding the --fast flag.
```

## Journal — Monthly Summary

Monthly highlights also use the Verb-Object-Outcome format, aggregated from daily descriptions.

```markdown
# <YYYY-MM> Summary

## Highlights
<!-- Aggregated Verb-Object-Outcome from the month's daily descriptions -->
- [ACTION] target — detail → outcome
- [ACTION] target — detail → outcome

## Topics Covered
| Topic | Days | Key Outcomes |
|-------|------|-------------|

## Consolidated
<!-- Tracking of what has been promoted to P1/P2 -->
```

**Example**:

```markdown
# 2026-02 Summary

## Highlights
- [IMPLEMENT] auth-token-refresh — full auto-renewal with sync.Once → PR #42 merged
- [DECIDE] terraform/vpc-module — split into 3 sub-modules → direction confirmed
- [FIX] ci/lint-pipeline — timeout + --fast flag → resolved
- [INVESTIGATE] backend-service/api-latency — profiled p95 spikes → root cause identified, fix pending
- [LEARN] golang/sync-patterns — sync.Once, errgroup, singleflight → documented in P2

## Topics Covered
| Topic | Days | Key Outcomes |
|-------|------|-------------|
| auth-token-refresh | 24, 25, 26 | PR merged |
| terraform/vpc-module | 20, 26 | direction confirmed |
| ci/lint-pipeline | 26 | resolved |

## Consolidated
- [x] p1: Go lint timeout lesson → ci-cd-lessons.md (AI created new file)
- [x] p2/terraform: module split strategy → knowledge.md
- [x] p2/auth-token-refresh: sync.Once pattern → knowledge.md (AI created new topic)
- [ ] pending: team standup format change — AI unsure, awaiting user input
```
