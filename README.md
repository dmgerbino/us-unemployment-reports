# The Unemployment Ladder

A monthly, plain-language explainer of the U.S. jobs report from the Bureau of Labor Statistics (BLS): the six unemployment measures (U-1 to U-6) and how they relate, the month's headline numbers, one featured story, and how earlier numbers were revised.

Served with GitHub Pages from the root of the `main` branch. No build tools beyond Python 3.

## Files

| File | What it is |
|---|---|
| `YYYY-MM.html` | One report per data month (for example `2026-11.html` is November 2026 data, released December 4, 2026). |
| `index.html` | A copy of the newest monthly report. Made by `tools/build.py`; don't edit it by hand. |
| `archive.html` | List of all monthly reports. Made by `tools/build.py`. |
| `changes.json` | The public change log: every change to the site, newest first. The one place changes are recorded. |
| `changes.html` | The Changes page readers see, made from `changes.json` by `tools/build.py`. Linked from the footer of every page. |
| `tools/build.py` | Rebuilds `index.html`, `archive.html` and `changes.html`, draws missing share images, writes the share tags and footer links into every page, and keeps the change log. |
| `tools/og.py` | Draws one month's 1200x630 share image into `og/` from the numbers on its page. |
| `og/YYYY-MM.png` | Share image for each month, used by link previews on X, LinkedIn and others. |
| `tools/fonts/` | Inter (SIL Open Font License) for the share image. |
| `.nojekyll` | Tells GitHub Pages to serve the files as they are. |

## Adding a month

Each new report is drafted for approval first and is only committed after it's approved.

1. Copy the previous month: `cp 2026-11.html 2026-12.html`.
2. Update the header: data month, release date, USDL number, next release date, and the "Checked against BLS tables on" date.
3. Update the `D` data object in the script at the bottom of the page:
   - `months` and `u`: the six seasonally adjusted columns of [Table A-15](https://www.bls.gov/news.release/empsit.t15.htm) (same month a year ago, then the last five months).
   - `stats`: headline tiles from the [release summary](https://www.bls.gov/news.release/empsit.nr0.htm) and [Table A-1](https://www.bls.gov/news.release/empsit.t01.htm).
   - `ages` (or the data for whatever the month's story is about): [Table A-10](https://www.bls.gov/news.release/empsit.t10.htm) or the table the story uses.
   - `payroll`: add the new month's first estimate and update the latest estimate for the two months BLS revised, from [CES revisions to total nonfarm](https://www.bls.gov/web/empsit/cesnaicsrev.htm). The last field is which estimate is current (1 first, 2 second, 3 final).
4. Rewrite the prose: top-line headline and takeaways, the month's story, the "This month" lines under each measure, the step-by-step "What it shows now" lines, and the back-calculated numbers in the formulas (they use that month's labor force).
5. Check every figure against the BLS tables.
6. Run `python3 tools/build.py`. It adds a "New report" entry to the change log for the new month, draws `og/YYYY-MM.png` and writes the share tags (Open Graph, X card, canonical link, description) into the new page, `index.html` and `archive.html`. Look at the page and the image, then commit.

The share image keeps the bottom 100 px empty, because X shows the site name over that part of the picture. If you correct a number that the image shows, run `python3 tools/build.py --images` so the image matches.

## The change log

Every change readers can see goes in the public change log, however small: a new monthly report, a BLS revision, a corrected number, a wording fix, a color or typography change. The log lives in `changes.json`; the build turns it into the Changes page (`changes.html`) and fills each report's "What changed on this page" list from the entries tagged with that report, so the two never disagree.

- **New monthly report:** logged automatically. The build adds a "New report" entry the first time it sees a new `YYYY-MM.html`.
- **Everything else:** log it with the build, in plain words, then commit both together:

  ```sh
  python3 tools/build.py --log "October payrolls revised from +144K to +130K (final estimate)." --kind revision --page 2026-11
  python3 tools/build.py --log "Made the table's month labels easier to read on phones." --kind design
  ```

  Kinds: `report`, `revision`, `correction`, `fix`, `design`, `typography`, `wording`, `site`. Add `--page YYYY-MM` when the change is to one report's content, so it also shows on that report's page. Entries are dated today in Eastern time (`--date YYYY-MM-DD` to set it). You can add a `"commit"` field to an entry afterward to link "See the code change" to GitHub.
- **Safety net:** the build stops if a report page or a build script changed since the last commit and the log has no new entry. Use `--no-log` only for changes readers can't see (for example this README).

## Recording revisions

BLS changes numbers after they are first published. When it does, fix the affected page and log the change with `--kind revision` rather than silently overwriting.

- **Payroll jobs (every month):** each report revises the two months before it. Update the `payroll` rows on the new month's page. Older monthly pages stay as published, with a log entry (`--page` set to that month) if a figure they show was revised.
- **Household-survey rates, U-1 to U-6 (once a year):** the January release, with December data, revises five years of seasonally adjusted household data. After it, check the U-1 to U-6 history on the latest page and log any changed values.
- **Payroll benchmark (once a year):** the February release, with January data, benchmarks payroll levels to tax records and revises prior months. Update the `payroll` rows and log it.

## Sources

All data is from the U.S. Bureau of Labor Statistics, The Employment Situation (monthly), seasonally adjusted unless noted.
