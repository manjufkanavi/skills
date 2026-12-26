# Seeded dev-instance test logins

Use when the user asks for the login of a dev/test instance whose accounts were created by a repo seed script.

## Procedure

1. **Find the seed script.** Search the repo for files matching `seed`, `demo`, or `test account` naming. Seed scripts document which accounts they create and usually print the shared dev password at the end of seeding.
2. **Confirm accounts against the running database.** E2E test runs leave many junk rows, so query the live DB for the account list rather than trusting the script alone. Read `POSTGRES_USER`/`POSTGRES_DB` from the container environment first — guessing `postgres` fails on images that create an app-owned role.
3. **Resolve passwords stored as runtime expressions.** Some repos keep seed values out of tracked files by assembling them at runtime from character codes (a workaround for tooling that rewrites literal strings). Evaluate the expression locally to recover the intended value; do not conclude it is unrecoverable.
4. **Discover the real API route before testing.** A guessed path can return 404 when the router is mounted under a prefix; fetch `/openapi.json` and pick the exact login path from it.
5. **Test each account against the live API** and report only the ones that returned a token. Prefer the data-rich demo/group-admin account over pytest-suite accounts when the user just wants to look around the app.

## Rules

- Never write a recovered value into git-tracked files or commit messages — seeded values stay as runtime expressions on purpose.
- Distinguish account classes when reporting: demo accounts carry seeded groups/expenses; suite accounts have a password pinned by the test config.

