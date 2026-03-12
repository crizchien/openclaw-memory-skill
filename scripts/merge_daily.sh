#!/usr/bin/env bash
# Merge today's session files into a daily summary file.
# Usage: merge_daily.sh <memory-repo-path> [YYYY-MM-DD]
# Designed to run via cron at end of day.
# Performs a mechanical merge — AI refines during consolidation.

set -euo pipefail

MEMORY_PATH="${1:?Usage: merge_daily.sh <memory-repo-path> [YYYY-MM-DD]}"
TARGET_DATE="${2:-$(date +%Y-%m-%d)}"

YEAR=$(echo "$TARGET_DATE" | cut -d'-' -f1)
MONTH=$(echo "$TARGET_DATE" | cut -d'-' -f2)
DAY=$(echo "$TARGET_DATE" | cut -d'-' -f3)

MONTH_DIR="$MEMORY_PATH/journal/$YEAR/$MONTH"
DAILY_FILE="$MONTH_DIR/$DAY.md"

# Guard: exit silently if month directory doesn't exist yet
if [ ! -d "$MONTH_DIR" ]; then
    exit 0
fi

# Find session files for this day
shopt -s nullglob
SESSION_FILES=("$MONTH_DIR/$DAY"-s*.md)
shopt -u nullglob

if [ ${#SESSION_FILES[@]} -eq 0 ]; then
    # No session files — nothing to merge
    exit 0
fi

if [ -f "$DAILY_FILE" ]; then
    # Re-merge only if any session file is newer than the merged file
    NEEDS_REMERGE=false
    for sf in "${SESSION_FILES[@]}"; do
        if [ "$sf" -nt "$DAILY_FILE" ]; then
            NEEDS_REMERGE=true
            break
        fi
    done
    if [ "$NEEDS_REMERGE" = false ]; then
        exit 0
    fi
    # Remove stale merged file before re-merging
    rm -f "$DAILY_FILE"
fi

# Collect unique description lines from all sessions
TEMP_DESC=$(mktemp)
for sf in "${SESSION_FILES[@]}"; do
    awk '/^## Description$/{found=1; next} /^## /{found=0} found && !/^<!--/ && !/^$/{print}' "$sf"
done | awk '!seen[$0]++' > "$TEMP_DESC"

# Build the merged daily file
{
    echo "# $TARGET_DATE"
    echo ""
    echo "## Description"
    cat "$TEMP_DESC"
    echo ""
    echo "## Conversations"

    for sf in "${SESSION_FILES[@]}"; do
        # Extract session number from filename (e.g. 27-s1.md → 1)
        SNUM=$(basename "$sf" .md | sed 's/.*-s//')
        echo ""
        # Extract conversations section, prefix conv headers with session number
        awk -v snum="$SNUM" '
            /^## Conversations$/{found=1; next}
            found {
                if ($0 ~ /^### \[conv-/) {
                    sub(/\[conv-/, "[s" snum "-conv-")
                }
                print
            }
        ' "$sf"
    done
} > "$DAILY_FILE"

rm -f "$TEMP_DESC"

echo "Merged ${#SESSION_FILES[@]} session file(s) → $DAILY_FILE"
