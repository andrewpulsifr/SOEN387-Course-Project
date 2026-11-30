#!/bin/sh
# Curl fallback for the milestone demo (guide: _internal/learning/milestone-demo.md, not in the submission). Use it when
# Swagger UI is unavailable. It runs the happy path and the rejected requests
# against the running Compose stack, group 1, from a clean seed.
#
#   docker compose down -v && docker compose up -d --build --wait
#   sh scripts/demo_curl.sh
#
# BASE and COMPOSE can be overridden, for example
#   BASE=http://127.0.0.1:8011 COMPOSE="docker compose -p other" sh scripts/demo_curl.sh
set -eu

BASE=${BASE:-http://127.0.0.1:8000}
COMPOSE=${COMPOSE:-docker compose}

step() { printf '\n== %s\n' "$*"; }
mint() { $COMPOSE exec -T api python3 -m clearfolio.auth "$1"; }
# call METHOD PATH TOKEN [BODY] [KEY]: print status line and body, keep body in $OUT
call() {
    set -- "$1" "$2" "$3" "${4:-}" "${5:-}"
    if [ -n "$5" ]; then
        OUT=$(curl -s -w '\nHTTP %{http_code}' -X "$1" "$BASE$2" -H "Authorization: Bearer $3" \
              -H 'Content-Type: application/json' -H "Idempotency-Key: $5" -d "$4")
    elif [ -n "$4" ]; then
        OUT=$(curl -s -w '\nHTTP %{http_code}' -X "$1" "$BASE$2" -H "Authorization: Bearer $3" \
              -H 'Content-Type: application/json' -d "$4")
    else
        OUT=$(curl -s -w '\nHTTP %{http_code}' -X "$1" "$BASE$2" -H "Authorization: Bearer $3")
    fi
    printf '%s %s\n%s\n' "$1" "$2" "$OUT"
    OUT=$(printf '%s\n' "$OUT" | sed '$d')
}

step "Readiness"
curl -s "$BASE/health/ready"; echo

step "Tokens (development CLI inside the api container)"
MEMBER=$(mint g1-member)
APPROVER=$(mint g1-approver1)
APPROVER2=$(mint g1-approver2)
G2_MEMBER=$(mint g2-member)
echo "minted g1-member, g1-approver1, g1-approver2, g2-member"

step "Portfolio as g1-member (CAD100, one A, version 0)"
call GET /groups/1/portfolio "$MEMBER"

step "Draft BUY 1 B as g1-member"
call POST /groups/1/proposals "$MEMBER" '{"side":"BUY","securityId":"B","quantity":1}'
PROPOSAL=$(printf '%s' "$OUT" | jq -r .proposalId)

step "Request a scenario: 202 with a status URL"
call POST "/groups/1/proposals/$PROPOSAL/scenarios" "$MEMBER" '{}'
SCENARIO=$(printf '%s' "$OUT" | jq -r .scenarioId)
STATUS_URL=$(printf '%s' "$OUT" | jq -r .statusUrl)

step "Poll to READY (oracle: mean 0.00227 -> 0.00505, volatility 0.0481 -> 0.00509)"
call GET "$STATUS_URL" "$MEMBER"
POLL_COUNT=0
while [ "$(printf '%s' "$OUT" | jq -r .status)" != READY ]; do
    if [ "$(printf '%s' "$OUT" | jq -r .status)" = FAILED ] || [ "$POLL_COUNT" -ge 100 ]; then
        echo "Analysis did not complete successfully" >&2
        exit 1
    fi
    sleep 0.25
    POLL_COUNT=$((POLL_COUNT + 1))
    call GET "$STATUS_URL" "$MEMBER"
done

BODY="{\"scenarioId\":$SCENARIO,\"expectedVersion\":0}"

step "403: non-author g1-approver1 cannot Apply"
call POST "/groups/1/proposals/$PROPOSAL/commit" "$APPROVER" "$BODY" demo-commit-1

step "Independent approval"
call POST "/groups/1/proposals/$PROPOSAL/reviews" "$APPROVER" '{"verdict":"APPROVE"}' demo-review-1

step "Author Apply as g1-member: 201, version 1"
call POST "/groups/1/proposals/$PROPOSAL/commit" "$MEMBER" "$BODY" demo-commit-1

step "Replay the same key and body as the author: same stored 201"
call POST "/groups/1/proposals/$PROPOSAL/commit" "$MEMBER" "$BODY" demo-commit-1

step "Same key, different body: 409 IDEMPOTENCY_KEY_REUSED"
call POST "/groups/1/proposals/$PROPOSAL/commit" "$MEMBER" \
     "{\"scenarioId\":$SCENARIO,\"expectedVersion\":1}" demo-commit-1

step "New key on the committed proposal: 409 PROPOSAL_ALREADY_COMMITTED"
call POST "/groups/1/proposals/$PROPOSAL/commit" "$MEMBER" "$BODY" demo-commit-2

step "404: g2-member reading group 1"
call GET /groups/1/portfolio "$G2_MEMBER"

step "401: no token"
curl -s -w '\nHTTP %{http_code}\n' "$BASE/groups/1/portfolio"

step "401: forged token (signed with another secret)"
FORGED=$($COMPOSE exec -T -e CLEARFOLIO_TOKEN_SECRET=forged-secret-that-is-at-least-32-bytes-long \
         api python3 -m clearfolio.auth g1-approver1)
call GET /groups/1/portfolio "$FORGED"

step "401: wrong audience"
WRONG_AUD=$($COMPOSE exec -T -e CLEARFOLIO_TOKEN_AUDIENCE=another-service \
            api python3 -m clearfolio.auth g1-approver1)
call GET /groups/1/portfolio "$WRONG_AUD"

step "401: expired"
EXPIRED=$($COMPOSE exec -T api python3 -c "import os, jwt; print(jwt.encode({'sub': 'g1-approver1', 'iss': os.environ['CLEARFOLIO_TOKEN_ISSUER'], 'aud': os.environ['CLEARFOLIO_TOKEN_AUDIENCE'], 'iat': 1, 'exp': 2}, os.environ['CLEARFOLIO_TOKEN_SECRET'], algorithm='HS256'))")
call GET /groups/1/portfolio "$EXPIRED"

step "400: invalid input gets the JSON error shape, no stack trace"
call POST /groups/1/proposals "$MEMBER" '{"side":"HOLD","securityId":"B","quantity":0}'

step "Final portfolio (CAD0.00, one A, one B, version 1)"
call GET /groups/1/portfolio "$MEMBER"
