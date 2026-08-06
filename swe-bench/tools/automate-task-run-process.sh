#!/usr/bin/env bash

# Stop on command errors, undefined variables, and failed pipeline commands.
set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# Replace REPO_URL and BASE_COMMIT with the repository and commit being tested.
# ---------------------------------------------------------------------------

ROOT="$HOME/Documents/Developer/CodexEvaluation"
TASK="SWE-02"
RUN_ID="run-02"

REPO_URL="https://github.com/psf/requests.git"
BASE_COMMIT="3c88e520da24ae6f736929a750876e7654accc3d"

SOURCE_DIR="$ROOT/private_benchmark_data/$TASK/source"
PRISTINE_REPO="$ROOT/pristine_repos/$TASK/repo"
RUN_REPO="$ROOT/runs/$TASK/$RUN_ID/repo"



if [[ -e "$RUN_REPO" ]]; then
  echo "Error: run repository already exists:"
  echo "  $RUN_REPO"
  exit 1
fi

# Create the parent directories required by the setup.
mkdir -p "$ROOT/private_benchmark_data/$TASK"
mkdir -p "$ROOT/pristine_repos/$TASK"
mkdir -p "$ROOT/runs/$TASK/$RUN_ID"

# ---------------------------------------------------------------------------
# 1. Clone the original repository and check out the exact base commit.
# ---------------------------------------------------------------------------
if [[ ! -d "$PRISTINE_REPO/.git" ]]; then
  echo "Creating pristine repository..."

  git clone "$REPO_URL" "$SOURCE_DIR"

  git -C "$SOURCE_DIR" checkout --detach "$BASE_COMMIT"

  mkdir -p "$PRISTINE_REPO"

  rsync -a --delete \
    --exclude=".git" \
    "$SOURCE_DIR/" \
    "$PRISTINE_REPO/"

  git -C "$PRISTINE_REPO" init
  git -C "$PRISTINE_REPO" add .

  git -C "$PRISTINE_REPO" \
    -c user.name="Sam231221" \
    -c user.email="samirshahi9882@gmail.com" \
    commit -m "SWE-bench base snapshot"

  rm -rf "$SOURCE_DIR"
else
  echo "Reusing existing pristine repository:"
  echo "  $PRISTINE_REPO"
fi
# ---------------------------------------------------------------------------
# 3. Copy the pristine repository into the run-specific working directory.
# ---------------------------------------------------------------------------

rsync -a --delete \
  "$PRISTINE_REPO/" \
  "$RUN_REPO/"

# ---------------------------------------------------------------------------
# 4. Add VS Code settings that reduce automatic edits and background actions.
# ---------------------------------------------------------------------------

mkdir -p "$RUN_REPO/.vscode"

cat > "$RUN_REPO/.vscode/settings.json" <<'JSON'
{
  "files.autoSave": "off",
  "editor.formatOnSave": false,
  "editor.codeActionsOnSave": {},
  "git.autofetch": false,
  "workbench.startupEditor": "none"
}
JSON

# Ignore the local VS Code configuration without changing .gitignore.
printf "\n.vscode/\n" >> "$RUN_REPO/.git/info/exclude"

# ---------------------------------------------------------------------------
# 5. Display the final repository status.
# ---------------------------------------------------------------------------

echo
echo "Setup completed successfully."
echo "Pristine repository: $PRISTINE_REPO"
echo "Run repository:      $RUN_REPO"
echo
echo "Git status:"

git -C "$RUN_REPO" status --short
