# Archive Report: extract-email-service

**Archived**: 2026-06-13
**Branch**: `email-smtp-utf8-auth-and-icon-fix-emilio`
**Delivery strategy**: exception-ok (single PR with size:exception)
**Verdict**: PASS WITH WARNINGS (test cleanup gaps fixed post-verify)

## Engram Observation IDs

| Artifact | ID | Found |
|----------|----|-------|
| Proposal | — | Filesystem only (not persisted to Engram) |
| Spec | — | Filesystem only (not persisted to Engram) |
| Design | #376 | ✅ Engram `sdd/extract-email-service/design` |
| Tasks | #377 | ✅ Engram `sdd/extract-email-service/tasks` |
| Verify Report | #381 | ✅ Engram `sdd/extract-email-service/verify-report` |
| Archive Report | (this) | New — persisted to both Engram and filesystem |

## Specs Synced

| Domain | Action | Details |
|--------|--------|---------|
| email-service | **Created** | New domain spec. 4 requirements (R1–R4), 10 scenarios. Copied to `openspec/specs/email-service/spec.md` |

## Archive Contents

- proposal.md ✅
- specs/ ✅ (email-service/spec.md — 4 requirements, 10 scenarios)
- design.md ✅
- tasks.md ✅ (27/27 tasks complete)
- verify-report.md ✅

## Implementation Summary

- New `unq-cert-email` service created (Python FastAPI, port 8011)
- Auth cleanup: email_credentials_crypto.py, EmailSettingsRepository, email settings endpoints, _create_email_settings_table removed
- Issuer cleanup: mailer.py, email_credentials_crypto.py, email_settings_repo.py, migrations 0005/0006 removed; microsite_routes.py now calls email service via httpx
- Frontend: api/email.ts created; UsersPage.tsx and ActionIcons.tsx updated to import from api/email.ts
- Infrastructure: docker-compose.yml, nginx.conf, config.yml, .env.sample updated
- Setup wizard: new formEmail section in scripts/setup/main.go
- 3 mock test failures fixed post-verify; leftover test files cleaned up

## Source of Truth Updated

The following specs now reflect the new behavior:
- `openspec/specs/email-service/spec.md`

## SDD Cycle Complete

The change has been fully planned, implemented, verified, and archived.
