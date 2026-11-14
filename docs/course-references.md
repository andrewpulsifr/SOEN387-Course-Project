# Course references

Where each pattern lives in the course notes and the reference code. `<Notes>` is `<Drive>/ChatGPT Workspace/10-course-notes/`; `<Ref>` is `<Drive>/ChatGPT Workspace/40-code-examples/EnterpriseApplicationDesign_CodeBase-main/`; `<A2>` is `<Drive>/Assignments/SOEN387-Assignment1/` (Assignment 2's Encore seat-hold service). Page numbers are PDF pages. The reference code uses the textbook's Encore domain (events, seats); ClearFolio's domain is portfolios, proposals and a ledger.

Source status: the catalog marks the code's provenance "pending verification" and the Chapter 2 and 4 slides as preview. The notes are the authority; the slides and extracted text are search aids.

## Contract (ch. 2-3)

| Concept | Notes | Reference code | How ClearFolio extends it |
| --- | --- | --- | --- |
| Resources as nouns, contract first | `<Notes>/ch02-the-contract-student-notes.pdf` 2.2 (p3), 2.8 contract-first workflow (p18) | `<Ref>/chapter2/` (`encore-openapi.yaml`, `listing_2_2_server.py`) | Six operations under `/groups/{g}`, nested resources, bearer auth in the contract |
| OpenAPI and JSON Schema | same, 2.6 (p12), 2.7 (p13-16) | `<Ref>/chapter2/encore-openapi.yaml` | Adds a security scheme, a 202 status-URL response and one error schema shared by all 4xx |
| Conformance check against the running service | same, 2.8 | `<Ref>/chapter2/listing_2_3_conformance.py`: `schema_for` (line 12) picks the response schema, `Draft202012Validator` validates | Run over HTTP against the Flask service for every operation and status code |
| Idempotency key | `<Notes>/SOEN387_Ch3_LectureNotes_student.pdf` 3.2-3.4 (p3-5) | `<Ref>/chapter3/listing_3_1_server.py` `create_reservation` (line 38) stores request hash per key; replay sets `Idempotency-Replayed` | Key is scoped to `(group, key)`; stored in PostgreSQL in the commit transaction; same key with different bytes returns 409 |
| Errors are contract | Ch. 3 notes 3.6 (p7) | `<Ref>/chapter3/encore-openapi-v1.1.yaml` | One JSON shape with `code`, `message`, optional `currentVersion` |
| Backward-compatible evolution | Ch. 3 notes 3.7 (p7-8) | `<Ref>/chapter3/encore-openapi-v1.1.yaml` | Optional metric unit field (the proposal's version 1 change); not due at the milestone |
| 202 and status resource (long operations) | Ch. 3 notes 3.5 (p6), ch. 9 | none in ch. 3; ch. 9 outbox is deferred | The 202 contract is kept; internals are synchronous so READY on first poll |

## Layers (ch. 5-6)

| Concept | Notes | Reference code | How ClearFolio extends it |
| --- | --- | --- | --- |
| Three layers, one dependency rule | `<Notes>/SOEN387_Ch5_LectureNotes_student.pdf` 5.3 (p4) | `<Ref>/chapter5/app.py`, `service.py`, `domain.py` | Routes import services only; services import the data layer; a test enforces the rule |
| Service Layer vs Domain Model | Ch. 5 notes 5.4.3-5.4.5 (p9-15) | `<Ref>/chapter5/domain.py` `Event.reserve` (line 23); `service.py` `EncoreService.reserve` (line 45) | Domain holds cash and share rules (a trade cannot overdraw); service holds authorization and the idempotency record |
| Idempotency belongs in the service | comment at `<Ref>/chapter5/service.py` line 5 | `service.py` `Outcome` (line 10) | Same placement for commit |
| Testable layers | Ch. 5 notes 5.5 (p16) | `<Ref>/chapter5/listing_5_1_divergence.py` | Domain and finance tests with no Flask and no database |

## Persistence (ch. 6-7)

| Concept | Notes | Reference code | How ClearFolio extends it |
| --- | --- | --- | --- |
| Repository seam, who talks to the database | `<Notes>/versions/4698596/SOEN387_Ch6_LectureNotes_instructor.pdf` 6.3 (p4-6) | `<Ref>/chapter6/repository.py` (abstract `EventRepository`, `IdempotencyStore`); `sqlite_repository.py` | Plain SQL data layer on PostgreSQL, as in Assignment 2 |
| Ordered, recorded migrations | Ch. 6 notes 6.8 (p14) | `<Ref>/chapter6/migrate.py` (`schema_version` table), `migrations/001_initial.sql`, `002_add_venue.sql` | Two ordered files; PostgreSQL ledger table; no outbox table (Week 12) |
| Durability and restart | Ch. 6 notes 6.9 (p15); ch. 7 notes 7.1.5 (p12) | `<A2>/tests/run_restart.py` | Data survives a Compose restart |

## Concurrency (ch. 7)

| Concept | Notes | Reference code | How ClearFolio extends it |
| --- | --- | --- | --- |
| ACID, isolation, the lost update | `<Notes>/chapter7.pdf` 7.1.1-7.1.3 (p2-7) | `<Ref>/chapter7/service.py` `reserve_unsafe` (line 33) | The oversell is the cash and share overdraw instead of the last seat |
| Pessimistic: row lock `FOR UPDATE` | Ch. 7 notes 7.1.4 (p8-11) | `<Ref>/chapter7/service.py` `reserve_pessimistic` (line 49, lock at line 53); `storage.py` | Lock the portfolio row at commit |
| Optimistic: version column | Ch. 7 notes 7.1.4 | `<Ref>/chapter7/storage.py` `get_versioned` (line 97), `save_versioned` (line 103, `version = version + 1`) | Version check against `expectedVersion`; the loser gets 409 with `currentVersion`. The proposal uses lock and version together; the grill decides why |
| Race harness | Ch. 7 notes 7.1.6 (p12) | `<Ref>/chapter7/race.py` (`run(discipline)`, line 23); `<A2>/tests/run_races.py` | Three cases from the definition of done |
| Isolation level, retry on abort | Ch. 7 notes 7.1.3 | `<A2>/postgres_booking.py` line 69 `REPEATABLE_READ`, line 117 `FOR UPDATE`, line 254 idempotency row `FOR UPDATE`; `<A2>/idempotency.py` `run_command` (line 61) retries SQLSTATE 40001 and 40P01 | Open decision for the grill |

## Authentication and authorization (ch. 8)

Ch. 8 notes are not in the knowledge base yet; they are staged at `~/Documents/Codex/Moodle Weekly Sync/staging/SOEN387/4709967/chapter8.pdf` (activity 4709967). Do not use `<Drive>/ChatGPT Workspace/90-review-needed/chapters-08-09-python-flask.pdf`; it covers Python and Flask.

| Concept | Notes (`chapter8.pdf`) | Reference code | How ClearFolio extends it |
| --- | --- | --- | --- |
| Authentication, authorization, delegation are three questions | 8.1 (p1) | none | Tokens say who; the service layer decides what |
| JWT structure and signing | 8.2-8.3 (p2-5) | `<Ref>/chapter8/auth.py` `issue` (line 36, RS256) | Signed, expiring bearer tokens with issuer and audience; secret from the environment; dev-only CLI mints tokens. Algorithm and claims are open for the grill; the reference uses RS256 |
| Verification is the security | 8.4 (p5) | `auth.py` `verify` (line 51) checks signature, issuer, audience, expiry | Forged, expired and wrong-audience tokens return 401 |
| The three attacks | 8.4 | `<Ref>/chapter8/attacks.py`: `alg: none` (line 34), skipped verification, wrong audience (line 44) | Reused as test cases |
| Scopes, per-route checks | 8.5 (p6) | `<Ref>/chapter8/app.py` `authenticated` (line 15), `requires_scope` (line 29) | Replaced by group membership and an approver role; the check also lives in the service layer, as the outline requires |
| Delegation | 8.6 (p7-9) | `auth.py` `issue(..., actor=)` | Out of scope |

## Not for this milestone

Ch. 9 outbox worker and compensation (`<Ref>/chapter9/`), ch. 10 observability and consumer contracts, ch. 11 rollout (health endpoints are an open grill decision, not out of scope), ch. 12 rate limiting and circuit breaker. Chapter 11's Dockerfile and compose listings may inform the Compose setup.
