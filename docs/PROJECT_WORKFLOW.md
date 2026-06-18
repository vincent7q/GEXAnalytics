# Project Management Workflow (Idea → PRD → Spec → Iteration)

> This section defines how AI assistants (Claude Code or similar) should plan, propose, and implement changes to this project. It applies to any non-trivial feature request, modification, or architectural change. Read this BEFORE making non-trivial code changes.

---

## 0. Onboarding (Existing Projects Without a Baseline Spec)

If `docs/SPEC.md` does NOT exist yet, this project has not been onboarded to this workflow. Before doing anything else:

1. Review the current codebase, existing docs, and commit history.
2. Generate a baseline `docs/SPEC.md` describing the **current ("as-is") behavior and architecture** — this becomes the source of truth (treat as v1.0 baseline, even if the code is older).
3. If `docs/PRD.md` does not exist, generate a baseline version (vision, scope, target users, known constraints). Ask the user for anything that can't be inferred from the code.
4. Present both to the user for confirmation/correction before treating them as authoritative.
5. Initialize `docs/CHANGELOG.md` starting from this baseline version.
6. Create empty `docs/decisions/` and `docs/changes/` directories.

Once `docs/SPEC.md` exists, skip this section and use the workflow below.

---

## 1. Document Structure

```
docs/
  PRD.md            # Product Requirements Document (living doc: vision, scope, personas, decisions)
  SPEC.md           # Baseline technical spec — current source of truth
  CHANGELOG.md      # Version history, one entry per shipped change
  decisions/        # Architecture Decision Records (ADRs), one file per significant decision
  changes/          # Active change proposals (delta specs)
  changes/archive/  # Completed change proposals, moved here after merge
```

---

## 2. Workflow Phases (Reference)

| Phase | Name | Output | When to use |
|---|---|---|---|
| 1 | Requirements | Update `docs/PRD.md` | New feature area / major pivot in scope or users |
| 2 | Technical Proposal | New file in `docs/decisions/` | New tech choice, framework, or major architectural change |
| 3 | Spec | Update/extend `docs/SPEC.md` | Before implementing anything non-trivial |
| 4 | Implementation | Code | Per approved spec/delta-spec |
| 5 | Testing | Test results | After implementation |
| 6 | Iteration | `docs/changes/<name>/delta-spec.md` | ANY modification to existing functionality |
| 7 | Release | `docs/CHANGELOG.md` entry + version tag | Ready to ship |

**Default path for most requests = Phase 6 (Iteration Loop) below.**
Only escalate to Phase 1/2 if the change affects product scope, target users, or core architecture — in that case, pause, update `docs/PRD.md` / write an ADR, get user confirmation, THEN proceed to Phase 3.

---

## 3. Phase 6 Loop: Handling Change Requests (Iteration)

When the user requests a modification to existing functionality:

1. **Do not immediately rewrite code or the entire spec.**
2. Create `docs/changes/<short-name>/` containing:
   - `proposal.md` — what is changing and why (2-5 sentences)
   - `delta-spec.md` — ONLY the requirements that change, using OpenSpec-style format:

     ```markdown
     ## ADDED Requirements
     ### Requirement: <name>
     <description of new behavior>

     ## MODIFIED Requirements
     ### Requirement: <name>
     - Before: <old behavior>
     - After: <new behavior>

     ## REMOVED Requirements
     ### Requirement: <name>
     <what is removed and why>
     ```

3. **Impact analysis** — list affected modules/files/tests. If the change touches multiple modules or has non-obvious side effects, confirm with the user before implementing.
4. Implement strictly per the delta spec — avoid unrelated "while I'm at it" changes.
5. **Regression check** — verify existing behavior described in `docs/SPEC.md` still holds.
6. On completion:
   - Append an entry to `docs/CHANGELOG.md` (format in §4)
   - Merge the delta spec into `docs/SPEC.md` (baseline now reflects the new state)
   - Move `docs/changes/<short-name>/` → `docs/changes/archive/<short-name>/`

---

## 4. Changelog Format

```markdown
## [vX.Y.Z] - YYYY-MM-DD
### Added
- ...
### Changed
- ...
### Fixed
- ...
### Removed
- ...
```

---

## 5. Decision Log / ADR Format

For each significant technical decision, create `docs/decisions/YYYY-MM-DD-<short-title>.md`:

```markdown
# Decision: <title>
Date: YYYY-MM-DD
Status: Accepted

## Context
<what prompted this decision / what problem it solves>

## Decision
<what was decided>

## Consequences
<tradeoffs — what this enables, what it constrains, future migration notes>
```

---

## 6. Versioning

Semantic versioning (MAJOR.MINOR.PATCH):
- **MAJOR** — breaking changes / architecture overhaul
- **MINOR** — new features, backward compatible
- **PATCH** — bug fixes, no behavior change to existing features

---

## 7. General Principles

- Treat `docs/PRD.md`, `docs/SPEC.md`, and `docs/CHANGELOG.md` as living documents — keep them in sync with the code, not one-time artifacts.
- For small changes, a precise delta spec is faster and safer than re-reading/re-explaining the whole project.
- When uncertain whether a request is "Phase 6 (iteration)" or "Phase 1/2 (re-scope)", default to Phase 6, but flag to the user if the change seems to imply a scope/architecture shift.
- Never delete information from `docs/CHANGELOG.md` — only append.