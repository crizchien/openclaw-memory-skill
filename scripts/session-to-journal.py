#!/usr/bin/env python3
"""
session-to-journal.py — Extract conversation summaries from OpenClaw session .jsonl files.

Reads session JSONL files, extracts user↔assistant dialogue (skipping tool calls),
and outputs a structured conversation log that can be used as journal source material.

Usage:
    # Extract a specific date's conversations
    python3 session-to-journal.py --date 2026-03-03

    # Extract from a specific session file
    python3 session-to-journal.py --session <session-id>

    # Find sessions with no corresponding journal entry (gap detection)
    python3 session-to-journal.py --find-gaps

    # Output raw extraction (for piping to LLM summarization)
    python3 session-to-journal.py --date 2026-03-03 --raw
"""

import json
import os
import sys
import glob
import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path

# "main" is the default OpenClaw agent name. If your agent uses a different name,
# override with --sessions-dir or change this value.
DEFAULT_SESSIONS_DIR = os.path.expanduser("~/.openclaw/agents/main/sessions")
DEFAULT_JOURNAL_DIR = os.path.expanduser("~/.openclaw/memory/journal")


def load_session(filepath):
    """Load and parse a session JSONL file."""
    entries = []
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def get_session_date_range(entries):
    """Get the start and end timestamps of a session."""
    timestamps = []
    for e in entries:
        ts = e.get("timestamp")
        if ts:
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                timestamps.append(dt)
            except ValueError:
                continue
    if not timestamps:
        return None, None
    return min(timestamps), max(timestamps)


def extract_conversations(entries, skip_system=True, skip_heartbeat=True):
    """Extract user and assistant messages from session entries."""
    conversations = []
    for e in entries:
        if e.get("type") != "message":
            continue
        msg = e.get("message", {})
        role = msg.get("role", "")
        if role not in ("user", "assistant"):
            continue

        content = msg.get("content", "")
        if isinstance(content, list):
            # Extract text parts only
            text_parts = []
            for part in content:
                if isinstance(part, dict):
                    if part.get("type") == "text":
                        text_parts.append(part.get("text", ""))
                    elif part.get("type") == "tool_use":
                        # Skip tool calls in output, but note they happened
                        text_parts.append(f"[tool: {part.get('name', '?')}]")
                elif isinstance(part, str):
                    text_parts.append(part)
            text = "\n".join(text_parts)
        else:
            text = str(content)

        # Skip empty
        if not text.strip():
            continue

        # Skip heartbeat prompts
        if skip_heartbeat and "HEARTBEAT" in text and "Read HEARTBEAT.md" in text:
            continue

        # Skip system prompts (session init)
        if skip_system and role == "user" and "Execute your Session Startup sequence" in text:
            continue

        # Skip pre-compaction flushes
        if "Pre-compaction memory flush" in text:
            continue

        timestamp = e.get("timestamp", "")

        conversations.append({
            "timestamp": timestamp,
            "role": role,
            "text": text,
        })

    return conversations


def find_sessions_for_date(target_date, sessions_dir=None):
    """Find all session files that contain messages on the target date."""
    if sessions_dir is None:
        sessions_dir = DEFAULT_SESSIONS_DIR
    date_str = target_date.strftime("%Y-%m-%d")
    matching = []

    for jsonl_path in glob.glob(os.path.join(sessions_dir, "*.jsonl")):
        if ".lock" in jsonl_path or ".reset." in jsonl_path:
            continue

        # Quick grep first for performance
        with open(jsonl_path, "r") as f:
            content = f.read()
            if date_str not in content:
                continue

        entries = load_session(jsonl_path)
        session_id = os.path.basename(jsonl_path).replace(".jsonl", "")

        # Check if any user message falls on this date
        has_date = False
        for e in entries:
            if e.get("type") == "message":
                ts = e.get("timestamp", "")
                if date_str in ts:
                    msg = e.get("message", {})
                    role = msg.get("role", "")
                    if role == "user":
                        has_date = True
                        break

        if has_date:
            start, end = get_session_date_range(entries)
            matching.append({
                "session_id": session_id,
                "path": jsonl_path,
                "start": start,
                "end": end,
                "entries": entries,
            })

    # Sort by start time
    matching.sort(key=lambda x: x["start"] or datetime.min.replace(tzinfo=timezone.utc))
    return matching


def find_gaps(sessions_dir=None, journal_dir=None):
    """Find dates that have session activity but no journal entry."""
    if sessions_dir is None:
        sessions_dir = DEFAULT_SESSIONS_DIR
    if journal_dir is None:
        journal_dir = DEFAULT_JOURNAL_DIR
    # Collect all dates with session activity
    session_dates = set()
    for jsonl_path in glob.glob(os.path.join(sessions_dir, "*.jsonl")):
        if ".lock" in jsonl_path or ".reset." in jsonl_path:
            continue
        with open(jsonl_path, "r") as f:
            for line in f:
                if '"role":"user"' not in line and '"role": "user"' not in line:
                    continue
                try:
                    obj = json.loads(line)
                    ts = obj.get("timestamp", "")
                    if ts and "T" in ts:
                        date_part = ts[:10]
                        # Skip heartbeat / system
                        msg = obj.get("message", {})
                        content = msg.get("content", "")
                        if isinstance(content, list):
                            text = content[0].get("text", "") if content else ""
                        else:
                            text = str(content)
                        if "HEARTBEAT" in text or "Execute your Session Startup" in text or "Pre-compaction" in text:
                            continue
                        # Must be a real user message with timestamp tag like [Mon 2026-03-03
                        if msg.get("role") == "user":
                            session_dates.add(date_part)
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue

    # Collect all dates with journal entries
    journal_dates = set()
    for root, dirs, files in os.walk(journal_dir):
        for f in files:
            if f.endswith(".md") and f != ".gitkeep" and not f.startswith("summary"):
                # Extract date from path: journal/YYYY/MM/DD-s1.md or DD.md
                parts = Path(root).parts
                try:
                    year_idx = next(i for i, p in enumerate(parts) if len(p) == 4 and p.isdigit())
                    year = parts[year_idx]
                    month = parts[year_idx + 1]
                    day = f.split("-")[0].split(".")[0]
                    if len(day) <= 2:
                        journal_dates.add(f"{year}-{month}-{day.zfill(2)}")
                except (StopIteration, IndexError):
                    continue

    # Find gaps
    gaps = sorted(session_dates - journal_dates)
    return gaps, session_dates, journal_dates


def format_raw(conversations, session_id=None):
    """Format conversations as raw text for LLM summarization."""
    lines = []
    if session_id:
        lines.append(f"## Session: {session_id}")
        lines.append("")

    for msg in conversations:
        ts = msg["timestamp"][:19].replace("T", " ") if msg["timestamp"] else "?"
        role_label = "👤 User" if msg["role"] == "user" else "🤖 Assistant"
        text = msg["text"]

        # Truncate very long messages (like pasted logs)
        if len(text) > 500:
            text = text[:500] + f"\n... [truncated, {len(msg['text'])} chars total]"

        lines.append(f"**{role_label}** ({ts} UTC):")
        lines.append(text)
        lines.append("")

    return "\n".join(lines)


def format_summary_prompt(date_str, all_conversations):
    """Generate a prompt for LLM to summarize into journal format."""
    lines = [
        f"Below are the OpenClaw session conversation logs for {date_str}.",
        "Summarize them into the following journal format:",
        "",
        "1. Title: `# YYYY-MM-DD Session N`",
        "2. `## Description` section using Verb-Object-Outcome format:",
        "   - `[ACTION] target — detail → outcome`",
        "   - Standard actions: IMPLEMENT, FIX, REFACTOR, DECIDE, DISCOVER, LEARN, CONFIGURE, INVESTIGATE, REVIEW, DISCUSS",
        "3. `## Conversations` section with entries like:",
        "   - `### [conv-N] Topic Title`",
        "   - `- **tags**: tag1, tag2`",
        "   - `- **outcome**: brief outcome`",
        "   - `- **consolidated**: false`",
        "   - followed by a concise summary of what was discussed, decided, or learned",
        "4. Skip heartbeat prompts, system startup, and tool call details",
        "5. Preserve key decisions and conclusions",
        "",
        "---",
        "",
    ]
    lines.append(all_conversations)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Extract journal from OpenClaw sessions")
    parser.add_argument("--date", help="Target date (YYYY-MM-DD)")
    parser.add_argument("--session", help="Specific session ID")
    parser.add_argument("--find-gaps", action="store_true", help="Find dates missing journals")
    parser.add_argument("--recent", type=int, default=0, help="Only check last N days (0=all)")
    parser.add_argument("--raw", action="store_true", help="Output raw conversation (for LLM)")
    parser.add_argument("--prompt", action="store_true", help="Output as LLM summarization prompt")
    parser.add_argument("--sessions-dir", default=DEFAULT_SESSIONS_DIR, help="OpenClaw sessions directory")
    parser.add_argument("--journal-dir", default=DEFAULT_JOURNAL_DIR, help="Memory journal directory")
    args = parser.parse_args()

    sessions_dir = args.sessions_dir
    journal_dir = args.journal_dir

    if args.find_gaps:
        gaps, session_dates, journal_dates = find_gaps(sessions_dir, journal_dir)
        if args.recent > 0:
            cutoff = (datetime.now(timezone.utc) - timedelta(days=args.recent)).strftime("%Y-%m-%d")
            gaps = [d for d in gaps if d >= cutoff]
            session_dates = {d for d in session_dates if d >= cutoff}
            journal_dates = {d for d in journal_dates if d >= cutoff}
        print(f"Session dates: {sorted(session_dates)}")
        print(f"Journal dates: {sorted(journal_dates)}")
        print(f"Gaps (have session, no journal): {gaps}")
        return

    if args.session:
        path = os.path.join(sessions_dir, f"{args.session}.jsonl")
        if not os.path.exists(path):
            print(f"Session not found: {path}", file=sys.stderr)
            sys.exit(1)
        entries = load_session(path)
        convos = extract_conversations(entries)
        print(format_raw(convos, args.session))
        return

    if args.date:
        try:
            target = datetime.strptime(args.date, "%Y-%m-%d")
        except ValueError:
            print(f"Invalid date format: {args.date}", file=sys.stderr)
            sys.exit(1)

        sessions = find_sessions_for_date(target, sessions_dir)
        if not sessions:
            print(f"No sessions found for {args.date}", file=sys.stderr)
            sys.exit(1)

        all_raw = []
        for i, sess in enumerate(sessions):
            convos = extract_conversations(sess["entries"])
            # Filter to only messages on target date
            date_str = args.date
            convos = [c for c in convos if date_str in c.get("timestamp", "")]
            if not convos:
                continue
            raw = format_raw(convos, sess["session_id"])
            all_raw.append(raw)
            if not args.prompt:
                print(f"### Session {i+1}: {sess['session_id']}")
                print(f"  Period: {sess['start']} → {sess['end']}")
                print(f"  Messages on {date_str}: {len(convos)}")
                print()

        combined = "\n---\n\n".join(all_raw)

        if args.raw:
            print(combined)
        elif args.prompt:
            print(format_summary_prompt(args.date, combined))
        else:
            print(combined)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
