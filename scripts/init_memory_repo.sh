#!/usr/bin/env bash
# Initialize a memory repository with the standard directory structure.
# Usage: init_memory_repo.sh <path> [remote-url]
# Default path: ~/.openclaw/memory

set -euo pipefail

DEFAULT_PATH="$HOME/.openclaw/memory"

MEMORY_PATH="${1:-$DEFAULT_PATH}"
REMOTE_URL="${2:-}"

if [ -d "$MEMORY_PATH/.git" ]; then
    echo "ERROR: Memory repo already exists at $MEMORY_PATH"
    exit 1
fi

echo "Initializing memory repo at: $MEMORY_PATH"

# Create directory structure
mkdir -p "$MEMORY_PATH"/{p0,p1,p2,journal}

# Initialize git
cd "$MEMORY_PATH"
git init -b main

# --- Config file ---
cat > .memory.yml << EOF
# Memory Repo Configuration
repo:
  path: $MEMORY_PATH

remote:
  url: "${REMOTE_URL}"
  auth: $(if [[ "$REMOTE_URL" == git@* ]]; then echo "ssh"; elif [ -n "$REMOTE_URL" ]; then echo "https"; else echo ""; fi)
EOF

# --- .gitignore ---
cat > .gitignore << 'EOF'
# Credentials should never be committed
.git/credentials

# Weight log (runtime artifact)
.weight-log

# Cron logs
cron.log

# OS files
.DS_Store
Thumbs.db

# Editor swap/backup files
*.swp
*.swo
*~
EOF

# --- Index — Memory map ---
INIT_MONTH=$(date +%Y-%m)
cat > index.md << EOF
# Memory Index
<!-- last-decay: $INIT_MONTH -->

## P1 Files
| File | Theme | Entries | Last Updated | Weight |
|------|-------|---------|-------------|--------|

## P2 Topics
| Topic | Description | Entries | Last Updated | Weight |
|-------|-------------|---------|-------------|--------|

## Journal Status
| Month | Days Logged | Unconsolidated | Last Entry |
|-------|------------|---------------|------------|
EOF

# --- P0 — Core identity ---
cat > p0/links.md << 'EOF'
# Managed Symlinks

| P0 File | Symlink Target | Status |
|---------|---------------|--------|
EOF

# --- P1 & P2 — initially empty, AI creates files organically ---
touch p1/.gitkeep
touch p2/.gitkeep
touch journal/.gitkeep

# Add remote if provided
if [ -n "$REMOTE_URL" ]; then
    git remote add origin "$REMOTE_URL"
    echo "Git remote set to: $REMOTE_URL"
fi

# Initial commit
git add -A
git commit -m "init: initialize memory repository"

echo ""
echo "Memory repo initialized at: $MEMORY_PATH"
echo ""
echo "Structure:"
find . -not -path './.git/*' -not -path './.git' | sort | head -20
echo ""
if [ -n "$REMOTE_URL" ]; then
    echo "Remote: $REMOTE_URL"
    echo ""
    echo "Next steps:"
    echo "  1. Copy or symlink your AI assistant config into p0/"
    echo "  2. If using HTTPS with a private repo, configure credentials"
    echo "  3. Run 'git push -u origin main' when ready"
    echo "  4. Start writing journal entries with /memory journal"
else
    echo "Next steps:"
    echo "  1. Copy or symlink your AI assistant config into p0/"
    echo "  2. Configure a remote: /memory config remote.url <git-url>"
    echo "  3. Start writing journal entries with /memory journal"
fi
