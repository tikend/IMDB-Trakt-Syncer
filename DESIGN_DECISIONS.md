# Design Decisions

## DD-001 — Revive the project as a personal fork built on upstream PR #228

**Decision.** This fork merges upstream pull requests #228, #226 and #216 and adds its own fixes. It is installed from GitHub and not published to PyPI. The update check reads `pyproject.toml` on the fork's `main` branch.

**Context.** Upstream 3.6.9 stopped working after Trakt and IMDb changes in 2026, and the pull requests with fixes were not merged.

**Alternatives.**
- #225: fixes the same IMDb export problem as #228 and conflicts with it.
- #229: conflicts with #228 in five files, and its cache reuses old Trakt data until a refresh flag is passed. Only the idea of reading every watchlist page was kept, reimplemented here.
- #205 (Docker) and #150 (formatting): not needed to make the tool work.
- Publishing to PyPI: needs a new package name and ongoing support.

**Consequences.**
- Upstream changes must be merged by hand.
- Raising the version in `pyproject.toml` on `main` is what announces an update.

## DD-002 — Stop the sync when a list cannot be read completely

**Decision.** A failed Trakt page or a missing IMDb export raises an error and ends the run. Neither is treated as an empty or shorter list.

**Context.** The sync copies whatever one side has and the other lacks. A list that is wrongly read as empty or cut short makes the tool write items that already exist, potentially thousands.

**Alternatives.**
- Warn and continue, as upstream did: it led to stale exports and repeated writes on every run.

**Consequences.**
- An IMDb list that is really empty also stops the sync until the tool can recognize IMDb's empty-list page.
- Missing dates are kept as unknown (`watched_at: "unknown"` on Trakt), never replaced with today's date.
