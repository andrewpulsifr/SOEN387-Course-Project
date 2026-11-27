# Class-alignment checks sourced by scripts/run-tickets.sh (docs/agents/class-alignment.md).
# Functions only; no side effects on source. Requires $GH (gh binary) for the comment check.

# The register path resolves from this file's own repo root, so callers may run from any folder.
ALIGN_REGISTER="${ALIGN_REGISTER:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/docs/agents/course-sources.sha256}"

# <A2> is read from git at this pin: the last pushed A2 revision (origin/main), not the graded one.
A2_PIN="${ALIGN_A2_PIN:-971c1f4}"

# Print the Drive course folder (<Drive>), or nothing if it cannot be resolved.
align_drive() {
  local drive="${ALIGN_DRIVE:-}" d
  if [ -z "$drive" ]; then
    for d in "$HOME"/Library/CloudStorage/GoogleDrive-*/"My Drive/Concordia Files/5th Year/SOEN387"; do
      [ -d "$d" ] && { drive="$d"; break; }
    done
  fi
  [ -n "$drive" ] && echo "$drive"
  return 0
}

# Print the A2 checkout folder (git is run there), or nothing if <Drive> cannot be resolved.
a2_root() {
  local drive
  if [ -n "${ALIGN_A2:-}" ]; then echo "$ALIGN_A2"; return 0; fi
  drive="$(align_drive)"
  [ -n "$drive" ] && echo "$drive/Assignments/SOEN387-Assignment1"
  return 0
}

# For "<A2>/path" print "$A2_PIN:path"; for "<A2>@REV/path" print "REV:path"; nothing for other aliases.
a2_ref() {
  local p="$1" rest
  case "$p" in
    "<A2>/"*)   echo "$A2_PIN:${p#<A2>/}" ;;
    "<A2>@"*/*) rest="${p#<A2>@}"; echo "${rest%%/*}:${rest#*/}" ;;
  esac
  return 0
}

# Expand a register path such as "<Ref>/chapter7/race.py" to a real path.
# Prints nothing if <Drive> cannot be resolved. <A2> expands to the working tree; the helper
# and check_sources read A2 from git at the pin instead (a2_ref).
expand_source_alias() {
  local p="$1" drive
  drive="$(align_drive)"
  case "$p" in
    "<Notes>/"*)     [ -n "$drive" ] && echo "$drive/ChatGPT Workspace/10-course-notes/${p#<Notes>/}" ;;
    "<KB>/"*)        [ -n "$drive" ] && echo "$drive/ChatGPT Workspace/${p#<KB>/}" ;;
    "<Ref>/"*)       [ -n "$drive" ] && echo "$drive/ChatGPT Workspace/40-code-examples/EnterpriseApplicationDesign_CodeBase-main/${p#<Ref>/}" ;;
    "<A2>/"*)        [ -n "$drive" ] && echo "$(a2_root)/${p#<A2>/}" ;;
    "<Drive>/"*)     [ -n "$drive" ] && echo "$drive/${p#<Drive>/}" ;;
    "<Ch8>/"*)       echo "${ALIGN_CH8:-$HOME/Documents/Codex/Moodle Weekly Sync/staging/SOEN387/4709967}/${p#<Ch8>/}" ;;
    "<Milestone>/"*) echo "${ALIGN_MILESTONE:-$HOME/Desktop/SOEN387_Milestone_Material}/${p#<Milestone>/}" ;;
    *)               echo "$p" ;;
  esac
  return 0
}

# Print one "missing:" or "changed:" line per register entry that fails (an <A2> entry is hashed from its
# pinned git blob). Always returns 0:
# a missing or changed source is a warning, never a blocker.
check_sources() {
  local line hash src real actual ref root
  [ -f "$ALIGN_REGISTER" ] || { echo "missing: register $ALIGN_REGISTER"; return 0; }
  while IFS= read -r line; do
    case "$line" in ''|'#'*) continue ;; esac
    hash="${line%%  *}"; src="${line#*  }"
    ref="$(a2_ref "$src")"
    if [ -n "$ref" ]; then
      root="$(a2_root)"
      if [ -z "$root" ] || ! git -C "$root" cat-file -e "$ref" 2>/dev/null; then echo "missing: $src"; continue; fi
      actual="$(git -C "$root" show "$ref" 2>/dev/null | shasum -a 256 | cut -d' ' -f1)"
    else
      real="$(expand_source_alias "$src")"
      if [ -z "$real" ] || [ ! -r "$real" ]; then echo "missing: $src"; continue; fi
      actual="$(shasum -a 256 "$real" 2>/dev/null | cut -d' ' -f1)"
    fi
    [ "$actual" = "$hash" ] || echo "changed: $src"
  done < "$ALIGN_REGISTER"
  return 0
}

# Exit 0 if issue $1 has a "Class alignment" comment posted at or after its most recent
# "claimed by claude" comment; 1 if not; 2 if the comments could not be fetched or read.
# The heading may be on any line and may carry Markdown (##, **, backticks, a trailing colon).
alignment_comment_ok() {
  local n="$1" raw
  raw="$("$GH" api --paginate "repos/{owner}/{repo}/issues/$n/comments" 2>/dev/null)" || return 2
  printf '%s' "$raw" | python3 -c '
import json, re, sys
try:
    data, dec, i, comments = sys.stdin.read(), json.JSONDecoder(), 0, []
    while True:
        while i < len(data) and data[i].isspace():
            i += 1
        if i >= len(data):
            break
        obj, i = dec.raw_decode(data, i)
        comments.extend(obj if isinstance(obj, list) else [obj])
    norm = lambda s: re.sub(r"[#*`:\s]", "", s).lower()
    claimed, ok = "", False
    for c in sorted(comments, key=lambda c: c["created_at"]):
        lines = [norm(l) for l in (c.get("body") or "").splitlines()]
        if lines and lines[0].startswith("claimedbyclaude"):
            claimed, ok = c["created_at"], False
        elif "classalignment" in lines and c["created_at"] >= claimed:
            ok = True
except Exception:
    sys.exit(2)
sys.exit(0 if ok else 1)
'
}

# True if commits since $2 add a journal entry titled "Class alignment #$1".
alignment_journal_ok() {
  local n="$1" start="$2"
  git diff "$start"..HEAD -- _internal/docs/project-journal.md \
    | grep -qE "^\+- \*\*Title:\*\* Class alignment #$n([^0-9]|$)"
}
