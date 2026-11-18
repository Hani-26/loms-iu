# Security review — 2026-11-13

This is a source/configuration review and regression check, not a penetration test or certification.

Verified: service-layer role and section checks; approved-report write locks; CSRF middleware; standard Django password hashing and validators; POST-only mutations; ORM persistence; private/no-store application responses; expiring, signed user/section-bound import confirmations; roster preview has no writes and rejects changed baselines. Existing permission and import tests plus the full suite passed (111 tests).

Fixed: production HTTPS redirect now defaults on when DEBUG=0. Local DEBUG mode remains usable over HTTP. `manage.py check --deploy` passed under temporary production settings with an ephemeral strong key and explicit hostname. This does not verify the eventual server or TLS proxy. Configure trusted proxy headers only after the deployment topology is known.

Outstanding before university launch: login brute-force rate limiting at the application/shared gateway; dependency vulnerability scanning; real TLS/reverse-proxy configuration; production credentials and removal of demo accounts; PostgreSQL concurrency and restore drills; external backup storage and access policy; independent security testing. Do not describe the system as production-certified.

Reference: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
