# Copilot instructions – rozvrh-mladez

Static GitHub Pages site (custom domain in `CNAME`) with the training schedule and match results of TJ Sokol Vratimov. The UI and comments are in Czech.

## Architecture
- `index.html`: landing page with two big buttons, Sokol (`sokol/`) and Volejbal (`volejbal.html`).
- `volejbal.html`: the whole volleyball frontend (HTML, CSS and JS in one file, no build step). It shows a static training schedule. It also loads `current.json` with `fetch` and renders two sections: "Aktuální a budoucí zápasy" and "Odehrané zápasy". `tym.html`, `historie.html` and `fotogalerie.html` link back to it.
- `sokol/`: TJ Sokol Vratimov site migrated from the old WordPress sokolvratimov.cz (all assets stored locally). Plain static pages, edit them directly. `sokol/sokol.css` holds the shared look; `sokol/layout.js` injects header, menu (active item from `body[data-stranka]`), sidebar and footer via `sokolHlavicka()`, `sokolPanel()`, `sokolPaticka()`, and provides the lightbox `sokolProhlizec()` and Markdown helper `sokolMarkdown()` (marked + DOMPurify). Galleries come from `sokol/fotogalerie.json` (photos in `sokol/foto/<id>/` + `nahled/`). The WP "Volejbal" page is `pronajem-sportovist.html`.
- `current.json`: generated data, **do not edit by hand**. Schema: `updated`, `days[]` (today + 8 days, empty days kept) and `past_days[]` (last 8 days, only days that have matches). Each match has `skupina`, `cislo`, `tymy`, `stav`, `badge` and `href`.
- `scripts/fetch_current.py`: standard library only, no dependencies. It scrapes `https://ezapis.cvf.cz/online/?search=YYYY-MM-DD` with a custom `HTMLParser` (`table.match-table`, `tr[data-href]`). It keeps only rows whose teams cell contains `FILTER = "Sokol Vratimov"`. It uses the Europe/Prague timezone. If a day fails to download, it keeps that day's old data. It rewrites the file only when the matches change, which avoids needless commits.
- `.github/workflows/current.yml`: GitHub Actions workflow that runs the scraper every 5 minutes (and manually via `workflow_dispatch`). It commits and pushes `current.json` only when it changed.
- `sitemap.xml`, `robots.txt` and `_config.yml` are SEO and Pages config.
- `scripts/fetch_history.py` reuses `fetch_team.fetch_season()` to save past seasons (2025/26–2022/23; older seasons are empty in the API) into `historyRRRRRR.json` (e.g. `history202526.json`), same schema as `team.json`. Run manually via `.github/workflows/history.yml`.
- `historie.html` lists past seasons (`SEASONS` array) grouped by season, then team. Team links go to the separate page `historie-tym.html?sezona=RRRRRR&id=…` (based on `tym.html`, but a standalone copy; `tym.html` is only for the current season). It loads `historyRRRRRR.json` (back link to `historie.html`, no auto-refresh, all group matches shown). When adding a season, update `SEASONS` and `fetch_history.py` together.
- Aktuality (Sokol news): authors write them in Decap CMS (`admin/index.html` + `admin/config.yml`, open authoring, editorial workflow) and submit them as PRs from forks. Each item is `sokol/aktuality/RRRR-MM-DD-slug.json` (`nadpis`, `datum`, `autor`, `perex`, `obrazek`, `text` as Markdown), images go to `sokol/img/aktuality/` (absolute paths `/sokol/img/aktuality/…`). `scripts/build_aktuality.py` (stdlib only) builds the index `sokol/aktuality.json` (including `text`, because items without a perex are shown in full in the list) and deletes images in `sokol/img/aktuality/` that no aktualita references; it is run by `.github/workflows/aktuality.yml` on push to `main`. `.github/workflows/aktuality-autori.yml` (`pull_request_target`, never checks out PR code) closes PRs from authors not in `.github/aktuality-autori.txt` and comments a preview link. `sokol/index.html` lists aktuality (`?strana=N`); `sokol/aktualita.html?id=…` shows one and `?pr=N` previews an unpublished PR via the GitHub API. `oauth/worker.js` is the Cloudflare Worker OAuth proxy for the CMS login. If you change fields, update `admin/config.yml`, `admin/index.html` preview, `build_aktuality.py`, both pages and the README together.

## Commands
- Run the scraper: `python3 scripts/fetch_current.py`. It needs network access and writes `current.json`.
- Build the aktuality index: `python3 scripts/build_aktuality.py`.
- Test the aktuality editor locally: `npx decap-server` plus `python3 -m http.server`, then open `http://localhost:8000/admin/`.
- Preview the site: `python3 -m http.server`. `fetch` of `current.json` does not work from `file://`.

## Conventions
- Keep the Python script free of external dependencies.
- Constants `DAYS_AHEAD` and `DAYS_BACK` control the date window. If you change them, update the README and the section titles in `volejbal.html`.
- If you change the JSON schema, update the scraper, `volejbal.html` and the README together.
- Write user-facing text and comments in Czech.
- Today's matches show the result and sets. Later matches show only the teams. Past matches always show results.

