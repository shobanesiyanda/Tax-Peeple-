# EOSES EEL v1.1 — Engineering Closure Enforcement
Approved 27 November 2026. Supplements EOSES, existing EEL and project-specific controls; the stricter rule prevails.

## Execution mandate
The approved macro, not a chat turn, test count, commit count or arbitrary interval, defines the milestone. Preserve the existing scope, baseline, branch, accepted work and evidence. Standing approval continues for unchanged scope. Reconcile approved requirements before engineering; never invent a pin or reduce scope to make a report pass.

1. Resolve the current checkpoint, actual branch head, owner-approved contract and environment. Probe required runtime, repository access, dependencies, credentials/permissions and acceptance capability before relying on them. Do not include credentials in receipts. A missing native environment must be escalated, not hidden by synthetic substitutes.
2. Engineer complete requirements in dependency order: business logic, durable state, interfaces, integration, errors, authority and security. Existing valid work remains reusable. A held preview is not a released or complete functional workflow unless the approved requirement explicitly says so.
3. Integrate continuously. Verify completed functional paths and fix discovered defects. Do not run unchanged tests repeatedly; retain prior EEL test-input and history controls. Mandatory regression, recovery and defect reproduction remain legitimate.
4. Independently accept against the actual approved project gates and authentic native evidence. Never fabricate evidence, reviewer identity, source rights, policy, bank/provider acceptance or owner authority.
5. Close only when every required objective and requirement is accepted. No advance or release on partial completion. When a requirement is blocked, complete unrelated authorized work; escalate the specific dependency, accountable owner, evidence and unblock action. If no executable work remains, stop resource consumption and present an actionable escalation, preserving the same macro.
6. Report separate requirement/objective counts for engineered, integrated, verified and accepted; outstanding and blocked IDs, defects opened/resolved/remaining, exact checkpoint, and remaining full scope. Component tests and commits are supporting evidence only. Compare with the prior checkpoint; zero closure is explicitly zero closure, not a completed batch.

## Executable local gate
Python 3.10+ and Git, no hosted CI or dependencies.
    python scripts/governance/closure_gate.py start --approval-sha PIN --contract CONTRACT --ledger CLOSURE_LEDGER
    python scripts/governance/closure_gate.py status --approval-sha PIN --contract CONTRACT --ledger CLOSURE_LEDGER
    python scripts/governance/closure_gate.py close --approval-sha PIN --contract CONTRACT --ledger CLOSURE_LEDGER
    python -B scripts/governance/test_closure_gate.py

Use the existing independently confirmed approved schema-1 contract: project, batch_id, approval_reference, baseline_sha, ordered objectives with id, kind, requirements (unique IDs), deliverables (repository paths), acceptance_ids, depends_on and test_inputs. Preserve all existing additional fields. A missing map or owner pin denies formal admission; reconcile the existing scope and execute feasible authorized work without claiming formal admission. Do not request reapproval for unchanged scope merely because a chat ended.

Closure ledger schema "eel-closure-1.1": project, batch_id, approval_sha, readiness and objectives keyed by exact contract IDs. Each objective has requirements keyed by its exact approved requirement IDs. Each requirement has stage (not_started, in_engineering, engineered, integrated, verified, accepted), evidence keyed by all achieved phases, optional blocker (dependency, owner, unblock_action, evidence_reference), and explicit regression_reason or blocker_resolution if applicable. A blocker is orthogonal to engineering state. Missing evidence must not be backfilled as passed.

Each phase receipt contains author, environment, outcome, result=passed, source_sha, path (committed evidence), sha256, objective_id, requirement_id, phase and inputs (repository path to SHA-256 of exact source/dependency bytes); accepted receipts also require independent reviewer, review_reference, qualification=native_independent and all approved acceptance_ids. Acceptance inputs cover the whole approved deliverable/test-input set; evidence content must independently support these claims. Readiness keys are phases; each ready=true requires evidence with author, environment, outcome, result, phase, source_sha, path and sha256. Commit ledger/evidence before invoking the gate; keep previous history and do not overwrite prior evidence.

Integrate the closure gate into existing admission/status/close and final release entry points, alongside (not instead of) prior validation. Where no project runner exists, the local command is mandatory before claiming admission or closure. No new governance-only macro or test-only batch is authorized by this upgrade. Keep native diagnostic builds available. Do not trigger deployment merely for governance publication.

## Enforcement boundary
This is a local fail-closed consistency gate, not an autonomous host-level execution controller. It cannot authenticate human reviewers, prove external source authenticity, inspect actual tool consumption, enforce session length, or intercept arbitrary tools/commits. Independent functional review, actual native verification, stricter project gates and an independently supplied approval pin remain mandatory. Deployment/merge hook wiring is repository-specific and must be verified separately. Publication is not operational adoption or application acceptance.
