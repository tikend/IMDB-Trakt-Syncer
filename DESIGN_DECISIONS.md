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
- A list counts as empty only when its IMDb page says "This list is empty." and shows no titles. If IMDb changes that text, an empty list stops the sync again.
- Missing dates are kept as unknown (`watched_at: "unknown"` on Trakt), never replaced with today's date.

## DD-003 — Run Chrome in a visible window

**Decision.** `get_browser_type()` returns `headless = False`, and the user completes IMDb's human verification in that window.

**Context.** On 2026-12-29 IMDb answered hidden Chrome with 403 and visible Chrome with a "Let's confirm you are human" page.

**Alternatives.**
- Hidden Chrome with a normal browser's user agent, as upstream did: it disguises automation to get around IMDb's check, and breaks whenever the check changes.

**Consequences.**
- A window is open during every sync, and unattended runs can stop at the verification page.
- A check that nobody completes within five minutes ends the whole sync, because every next page would show it too. The next run continues with the remaining items. IMDb language or reference view settings that the sync changed temporarily are not restored in that case.
