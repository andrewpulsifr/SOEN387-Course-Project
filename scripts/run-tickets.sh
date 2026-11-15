#!/usr/bin/env bash
# Driver: runs one ready-for-agent ticket headlessly (stage plan, section 7).
#
#   scripts/run-tickets.sh --next
#   scripts/run-tickets.sh --retry N [--model <id>]
#
# Exit codes: 0 passed, 10 failed, 20 queue empty, 21 only blocked tickets
# remain, 30 usage limit or other tool error.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT" || exit 30
GH="${GH_BIN:-gh}"                      # GH_BIN: test hook only
STATUS_FILE="_internal/docs/driver-status.md"
LOG_DIR="_internal/driver-logs"
# shellcheck source=scripts/alignment-checks.sh
. "$REPO_ROOT/scripts/alignment-checks.sh" || exit 30

die() { echo "run-tickets: $*" >&2; exit 30; }

usage() {
  echo "usage: $0 --next | --retry N [--model <id>]" >&2
  exit 30
}

MODE="" ; RETRY_N="" ; MODEL_OVERRIDE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --next) MODE=next ;;
    --retry) MODE=retry; RETRY_N="${2:-}"; shift ;;
    --model) MODEL_OVERRIDE="${2:-}"; shift ;;
    *) usage ;;
  esac
  shift
done
[ -n "$MODE" ] || usage
if [ "$MODE" = retry ]; then
  [[ "$RETRY_N" =~ ^[0-9]+$ ]] || usage
elif [ -n "$MODEL_OVERRIDE" ]; then
  usage
fi

# Resolve claude: PATH first, then ~/.local/bin (not on the login PATH).
resolve_claude() {
  if [ -n "${CLAUDE_BIN:-}" ] && [ -x "$CLAUDE_BIN" ]; then echo "$CLAUDE_BIN"; return; fi
  local c; c="$(command -v claude 2>/dev/null || true)"
  if [ -z "$c" ] && [ -x "$HOME/.local/bin/claude" ]; then c="$HOME/.local/bin/claude"; fi
  echo "$c"
}

# Refuse to run on a dirty tree: step 7 resets main.
[ -z "$(git status --porcelain)" ] || die "working tree is not clean; commit or stash first"
[ "$(git rev-parse --abbrev-ref HEAD)" = main ] || die "not on main"
git pull --ff-only >/dev/null 2>&1 || die "git pull --ff-only failed"
START_SHA="$(git rev-parse HEAD)"

# ---- source pre-flight (warning only, never blocks) -------------------------
SRC_WARN="$(check_sources)"
if [ -n "$SRC_WARN" ]; then
  echo "run-tickets: course source warning (not blocking):" >&2
  printf '%s\n' "$SRC_WARN" | sed 's/^/  /' >&2
  mkdir -p "$(dirname "$STATUS_FILE")"
  printf '%s | sources | WARN | %s\n' "$(date '+%Y-%m-%d %H:%M')" \
    "$(printf '%s' "$SRC_WARN" | tr '\n' ';')" >>"$STATUS_FILE"
fi

# ---- pick the ticket --------------------------------------------------------
if [ "$MODE" = retry ]; then
  N="$RETRY_N"
  "$GH" issue view "$N" --json number >/dev/null 2>&1 || die "issue #$N not found"
  "$GH" issue edit "$N" --remove-label ready-for-human --remove-label owner:claude \
    --remove-label owner:codex --add-label ready-for-agent >/dev/null 2>&1 \
    || die "could not clear failure labels on #$N"
else
  LIST="$("$GH" issue list --state open --label ready-for-agent --limit 200 --json number,labels \
    --jq '.[] | select([.labels[].name | startswith("owner:")] | any | not) | .number' 2>/dev/null)" \
    || die "gh issue list failed"
  LIST="$(printf '%s\n' "$LIST" | sed '/^$/d' | sort -n)"
  [ -n "$LIST" ] || { echo "queue empty"; exit 20; }
  N=""
  for cand in $LIST; do
    blockers="$("$GH" api "repos/{owner}/{repo}/issues/$cand" \
      --jq '.issue_dependencies_summary.blocked_by // 0' 2>/dev/null)" || die "gh api failed for #$cand"
    if [ "${blockers:-0}" = 0 ]; then N="$cand"; break; fi
  done
  [ -n "$N" ] || { echo "only blocked tickets remain"; exit 21; }
fi

LABELS="$("$GH" issue view "$N" --json labels --jq '[.labels[].name] | join(" ")' 2>/dev/null)" \
  || die "could not read labels of #$N"
if [ -n "$MODEL_OVERRIDE" ]; then MODEL="$MODEL_OVERRIDE"
elif [[ " $LABELS " == *" model:sonnet "* ]]; then MODEL=sonnet
else MODEL=opus; fi

CLAUDE="$(resolve_claude)"
[ -n "$CLAUDE" ] || die "claude binary not found (checked PATH and ~/.local/bin/claude)"

# ---- claim ------------------------------------------------------------------
"$GH" issue edit "$N" --add-label owner:claude >/dev/null 2>&1 || die "could not claim #$N"
"$GH" issue comment "$N" --body "claimed by claude" >/dev/null 2>&1 || true

PROMPT="/implement #$N"
if [ "$MODE" = retry ]; then
  PROMPT="$PROMPT

This is a retry. The earlier attempt is on branch failed/$N and its failing output is in a comment on issue #$N. Read both before starting."
fi
# Work parked by a usage limit or tool error: point the new run at it.
if git rev-parse --verify --quiet "refs/heads/interrupted/$N" >/dev/null; then
  PROMPT="$PROMPT

An earlier attempt stopped on a usage limit or tool error. Its work is on branch interrupted/$N (see git diff main...interrupted/$N). Read it before starting and reuse what is sound."
fi

mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/$N.log"
T0=$(date +%s)
echo "run-tickets: #$N on $MODEL, log $LOG"
caffeinate -i "$CLAUDE" -p "$PROMPT" --model "$MODEL" >"$LOG" 2>&1
CLAUDE_RC=$?
DURATION=$(( $(date +%s) - T0 ))

# Park any attempt: commit stray work and move it to a branch, restore main.
park_attempt() { # $1 = branch name
  if [ -n "$(git status --porcelain)" ]; then
    git add -A && git commit -q -m "WIP from failed attempt on #$N" || true
  fi
  git branch -f "$1" HEAD >/dev/null 2>&1
  git checkout -q main 2>/dev/null
  git reset -q --hard "$START_SHA"
}

release_claim() {
  "$GH" issue edit "$N" --remove-label owner:claude >/dev/null 2>&1 || true
}

# Usage limit or tool error: stop the queue, keep the work, free the ticket.
# A limit can end the run with status 0, so a run that made no commit counts too.
if grep -qiE 'usage limit|rate limit|limit reached|out of (extra )?usage|credit balance' "$LOG" \
   && { [ "$CLAUDE_RC" -ne 0 ] || [ "$(git rev-parse HEAD)" = "$START_SHA" ]; }; then
  park_attempt "interrupted/$N"; release_claim
  die "usage limit hit on #$N (work kept on interrupted/$N)"
fi

# ---- verify -----------------------------------------------------------------
FAIL_REASON=""
if [ "$CLAUDE_RC" -ne 0 ]; then
  FAIL_REASON="claude exited with status $CLAUDE_RC"
elif [ "$(git rev-parse HEAD)" = "$START_SHA" ]; then
  FAIL_REASON="the agent made no commit"
else
  TEST_OUT="$(python3 -m pytest -q 2>&1)"; TEST_RC=$?
  if [ "$TEST_RC" -ne 0 ]; then
    FAIL_REASON="test suite failed:
$(printf '%s\n' "$TEST_OUT" | tail -40)"
  elif ! git log -1 --format=%B | grep -qE "(^|[^[:alnum:]])Closes #$N([^0-9]|$)"; then
    FAIL_REASON="the last commit does not say 'Closes #$N'"
  elif ! alignment_journal_ok "$N" "$START_SHA"; then
    FAIL_REASON="no 'Class alignment #$N' journal entry in this run's commits (docs/agents/class-alignment.md)"
  else
    alignment_comment_ok "$N"; ALIGN_RC=$?
    if [ "$ALIGN_RC" -eq 2 ]; then
      # GitHub unreachable or unreadable: a tool error, not a ticket failure.
      park_attempt "interrupted/$N"; release_claim
      die "could not read comments on #$N to check alignment (work kept on interrupted/$N)"
    elif [ "$ALIGN_RC" -ne 0 ]; then
      FAIL_REASON="no 'Class alignment' comment on #$N from this run (docs/agents/class-alignment.md)"
    fi
  fi
fi

if [ -z "$FAIL_REASON" ]; then
  git push >/dev/null 2>&1 || die "push failed after #$N passed (commits are local on main)"
  STATE=""
  for _ in 1 2 3 4 5; do
    STATE="$("$GH" issue view "$N" --json state --jq .state 2>/dev/null)"
    [ "$STATE" = CLOSED ] && break
    sleep 2
  done
  if [ "$STATE" != CLOSED ]; then
    "$GH" issue close "$N" --comment "Closed by driver after push of $(git rev-parse --short HEAD)." >/dev/null 2>&1 \
      || die "pushed #$N but could not confirm it closed"
  fi
  mkdir -p "$(dirname "$STATUS_FILE")"
  printf '%s | #%s | passed | %s | %ss | %s\n' "$(date '+%Y-%m-%d %H:%M')" "$N" "$MODEL" "$DURATION" \
    "$(git rev-parse --short HEAD)" >>"$STATUS_FILE"
  echo "#$N passed"
  exit 0
fi

# Fail path: nothing is pushed.
park_attempt "failed/$N"
"$GH" issue edit "$N" --remove-label ready-for-agent --add-label ready-for-human >/dev/null 2>&1 || true
"$GH" issue comment "$N" --body "Driver attempt failed (model: $MODEL). Work is on branch failed/$N.

$FAIL_REASON" >/dev/null 2>&1 || true
mkdir -p "$(dirname "$STATUS_FILE")"
printf '%s | #%s | FAILED | %s | %ss | %s\n' "$(date '+%Y-%m-%d %H:%M')" "$N" "$MODEL" "$DURATION" \
  "$(printf '%s' "$FAIL_REASON" | head -1)" >>"$STATUS_FILE"
echo "#$N failed: $(printf '%s' "$FAIL_REASON" | head -1)" >&2
exit 10
