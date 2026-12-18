# Persistent workflow implementation

`pse/db.py` and `pse/service.py` implement the project workflow with standard-library SQLite. The code uses Python 3.12-compatible syntax. The available default interpreter for verification was Python 3.14; `py -3.12` reported no installed matching runtime. No installation was performed.

## Persistence

`PSEService(root: Path, seed=False)` stores `root/pse.sqlite3`. Seed data is created explicitly by the server through `pse.seed`; reopening does not modify users or project work. SQLite enables foreign keys and uses `BEGIN IMMEDIATE` for mutation transactions. Reads use a consistent snapshot. `DATABASE_URL` beginning with `postgres://` or `postgresql://` selects the optional psycopg 3 adapter; it uses the same schema, bound SQL parameters, repeatable-read snapshots and project row locks. PostgreSQL was not available for verification.

Tables are normalized by persistent identity and relationship. Historical payloads are immutable JSON in revision rows, preserving the original domain fields without a schema column for each calculator input.

| Table | Stored identity and purpose |
| --- | --- |
| users | Unique username, salted PBKDF2 password hash, stored role, active flag |
| sessions | SHA-256 of random session token, user FK, expiration |
| projects | Project data, creator, current optimistic version |
| subjects | Item, quantity and cost identity, project FK, parent item, active revision |
| revisions | Composite subject/revision key, exact payload, author, timestamp |
| reviews | Kind/subject/revision, exact dependency fingerprint, reviewer, decision |
| dispositions | Item/finding/fingerprint, submission or resolution, reason and evidence |
| imports | Project/source hash/design revision uniqueness, original text, optional binary original, parsed staging and reconciliation |
| sources | Immutable evidence identity, project/global scope, canonical local path/hash or URL metadata |
| bids | Source FK, comparable identity hash, exact observation; conflicting identities remain available for pricing exclusion |
| rule_versions | Source FK, unique key/version, active package selection, typed predicate payload |
| releases | Project/version, unique idempotency key, immutable snapshot and hash |
| audit | Project/actor/event/subject and historical event payload |

Every project mutation validates its user inside the same transaction, increments the project version and appends audit evidence. Failed import application rolls back items, quantities and state together. Review and release history is append-only through the API; there is no edit or deletion endpoint for stored releases.

## Service contract

Public signatures used by the HTTP layer:

```python
PSEService(root: Path, seed=False)
create_user(username, password, role)
login(username, password)                 # token, user, expires_at
authenticate(token)                      # stored active user
logout(token)
create_project(actor, values)
project(pid)
projects()
create_item(pid, actor, values)
update_item(pid, sid, actor, values)
create_quantity(pid, actor, values)
update_quantity(pid, sid, actor, values)
create_cost(pid, actor, values)
update_cost(pid, sid, actor, values)
detail(pid)
review(pid, actor, values)
disposition(pid, actor, values)
stage_import(pid, actor, values)
apply_import(pid, iid, actor, values)
import_source(pid, iid)                   # normalized CSV str
import_original(pid, iid)                 # bytes, filename, mime_type, sha256
history(pid, sid)
release(pid, actor, values)
sources()
register_source(actor, values)
rules()
register_rule(actor, values)
import_bids(actor, text, source)
catalog(query='')
price_suggestion(pid, item_id)
```

`Conflict`, `Forbidden`, `Validation` and `NotFound` are `ValueError` subclasses mapped by the HTTP layer. Values for subject edits require integer `expected_revision`. Quantity edits require `change_reason`. Reviews require `kind`, `subject_id`, exact displayed `fingerprint`, `revision` except for discipline, and `decision` (`accepted` or `rejected`; `changes_requested` is an alias). Every successful review records its own fingerprint. Roles are reloaded from users; actor-supplied roles cannot authorize an action.

Engineer and Administrator can prepare work and release it. Reviewer and Administrator can review work they did not author. Historical authors of item revisions and all contained quantity revisions cannot review the parent item; discipline independence also includes its quantities and cost authors. Quantity acceptance requires a design revision and evidence note. Item acceptance requires current quantity reviews and resolved current findings. Discipline acceptance requires current item and cost reviews. A cost needs a documented basis before acceptance.

Quantity fingerprints include its exact revision and calculated evidence. Item review fingerprints include the item revision, active quantity fingerprints, quantity review IDs/status, active rule versions and current finding dispositions. Discipline fingerprints include item and cost review IDs/status and calculation fingerprints. Changes to price preserve quantity approval; quantity edits or changed/rejected quantity reviews reopen item and discipline. Percentage costs include the current base amount in their fingerprint. Changed independent scope dispositions reopen their item. Unrelated item edits preserve unrelated resolved findings.

Findings are deterministic projections of current revisions and source-backed rule packages; dispositions are durable rows tied to finding/item/specification evidence. Client-written proprietary review-looking fields cannot clear findings. Custom/modified and applicable proprietary decisions require a specification, price basis and structured justification with nonempty text in `reason`, `benefit`, `measurement_payment`, and `supporting_references`. `Proprietary` classification forces an applicability candidate even if the description has no keyword.

Disposition values require `finding_id`, exact `fingerprint`, nonempty `reason` and `evidence`. `resolution='submitted'` lets an engineer preserve a proposed decision while the finding stays open; `resolution='resolved'` requires an independent reviewer. Decisions support accepted/applicable/not_applicable/included_elsewhere/included/excluded/incidental/separately_paid. UI reason-code aliases are normalized. Included or incidental recommendations need a current `paying_item_id`. If the user marks `external_approval_required=True`, resolution requires approval reference and approval evidence; the service does not infer any official external approval mandate. Both `approval_reference`/`external_approval_reference` and `approval_evidence`/`external_approval_evidence` are accepted.

Costs accept `name` or UI `label`, `kind` or UI `category` (`allowance`/`allowances`, `non_bid`, `contingency`), method fixed/percentage, amount or fractional rate, basis subtotal/inclusive and basis_note. Percentage base defaults to bid_total; explicit contract_subtotal includes bid plus fixed contract components. Amounts round to cents with Decimal ROUND_HALF_UP after exact line arithmetic. Bid plus allowances and contingency produces contract_total; non_bid is added for project_total. Aggregation uses a bounded 500-digit Decimal context before rounding.

Cost method revisions honor an explicit method selection and remove incompatible fields: fixed clears rate/base/inclusive and percentage calculation basis; percentage clears fixed amount. Free-text fixed documentation basis is preserved. Changing percentage basis from inclusive to subtotal clears the prior inclusive flag. `totals.base_estimate` is bid_total plus allowances, with contingency reported separately and then added for the existing contract_total convention. Scenario calculations remain independent of these entered costs.

`detail` returns project, items, quantities, disciplines, findings, cost_components, totals, readiness, imports, releases, audit, and the applicable source package. Items expose quantity/extended_cost/review_status/fingerprint; quantities expose calculated_quantity/calculation/review_status/fingerprint. Release aliases `version`/`created` support exporters; canonical names are project_version/created_at. The release snapshot stores the evidence package and hash in the release transaction. Authorization runs before idempotency-key lookup; retrying does not authorize a different role. New release requires expected_version and current readiness.

## Source and import behavior

Stage imports with filename, text, design_revision and optional column mapping. For XLSX conversion the HTTP layer supplies normalized CSV text and `original_base64`; both original binary bytes and normalized text are retained, with separate original and normalized hashes. Staging changes no quantities. Same original hash/design revision returns the previous stage. Applying an already-applied import conflicts.

Apply uses replace/supplement and an explicit reason. Duplicate source IDs and invalid rows block application. Supplement cannot duplicate an active source ID. Replace requires `matches` mapping real source_id to current quantity_id for existing identities. Matches must preserve item code, unit and source identity. Synthetic CSV `row:` IDs cannot identify stable geometry for replacement. Unmatched existing geometry remains preserved; the service never claims it was deleted from design merely because an export omits it. Replacement adds an immutable revision of the matched subject rather than creating a duplicate.

Original source_id/import_id/source_import_id/source_hash/synthetic identity/source design revision are immutable on quantity edits; only the import application workflow can attach import provenance. Imported measurement changes require override_category design_change/measurement_correction/unit_correction/other plus reason. The original design revision is separately preserved from the revised measurement's design revision.

Registered local source paths must resolve to existing files inside PSE_Tool; path and local_path are canonicalized together. The service computes the file SHA-256 and preserves supplied authority/version/effective date metadata. Only administrators may verify source authority or register a rule version. There is no automatic authority claim. The catalog reads the local Old/ECMS_0201_Items.csv; historical suggestions read Old/PDDownloadFile.csv and stored bid observations without modifying those files. The archived bid extract lacks named bidder identity, so rank is explicitly labelled as export-bid-rank and no award/bidder identity is invented. Pricing suggestions preserve cohort rules and require human review before entering a price.

## Verification evidence

Initial workflow tests failed against the NotImplementedError constructor. Subsequent regression tests were run failing before their fixes: omitted dependency fingerprint, incomplete external approval/evidence, malformed/scalar justification, provenance rewrite, parent self-approval, quantity rejection invalidation, disposition change invalidation, conflicting source paths, and Decimal aggregation precision.

Disposable test databases use normal mkdir-created UUID directories under tmp/tests, because this Windows sandbox rejected Python tempfile's private-directory permissions even inside the workspace. No external temporary directories or source writes were used.

Latest complete targeted run before the Decimal precision regression: `python -m unittest discover -s tests -p test_workflow.py -v` — **31 tests passed**, 21.896 seconds. The subsequent long-decimal regression failed as expected with default 28-digit rounding, then passed after bounded exact aggregation. Final complete-run evidence is appended below.

- `python -m unittest discover -s tests -p test_workflow.py -v` — **32 tests passed**, 19.804 seconds, exit 0.
- `python -m unittest discover -s tests -p test_server.py -v` — **4 tests passed**, 3.440 seconds, exit 0. Python 3.14 emitted ResourceWarning for HTTPError responses left open by these HTTP tests; no service failure occurred.
- `python -m py_compile pse/db.py pse/service.py` — exit 0.
- Final authority-gate regression: engineer bid import initially bypassed administrator source verification through an internal source helper. The failing regression was fixed by enforcing the role in that helper. Final `python -m unittest discover -s tests -p test_workflow.py -v` — **33 tests passed**, 23.452 seconds, exit 0.
- Cost method switch and base estimate regressions failed before implementation. Latest final `python -m unittest discover -s tests -p test_workflow.py -v` — **35 tests passed**, 24.244 seconds, exit 0. The switch test covers percentage to fixed, fixed to percentage, and inclusive to subtotal; existing fixed-basis review behavior also passes.
