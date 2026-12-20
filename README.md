# CPNS Quant V11.1 — Graphite Decision Workspace

Static, offline-capable, mobile-responsive decision-support prototype. No server, API key, personal applicant dataset, external CDN, or runtime Python required for the site.

## Graphite workspace

Navigation, the screener and SVG plots live in `assets/workspace.js`. Simulation and worker fallback remain in `assets/app.js`. Risk Analytics samples five evenly spaced ranks by default. Choose the top five for a closer comparison. The frontier always uses all simulated formations. Open the scope summary to change qualification and category.

For browser regression tests, serve the repository with `python -m http.server 8000` and run `TEST_URL=http://localhost:8000/ python tests/workspace.py` with Playwright and Chromium installed.

## Quick start

1. Open `index.html` locally (or use the standalone HTML).
2. Enter TWK, TIU and TKP. The first simulation uses the Balanced preset on the S1 Kimia/Umum dataset.
3. Explore formasi, watchlist, Risk Analytics, Historical Research, Prodi Intelligence, and Strategic Competition.
4. Change dataset, qualification search, category, model settings or presets. Kementan defaults to Umum; special categories require independent eligibility verification.
5. Use Data Center for batch JSON import and CSV export. Qualification search is text matching, not an eligibility determination.

## GitHub Pages

Create a repository, extract this ZIP into its root, and push the files to the main branch. In repository Settings → Pages choose deployment from a branch, main, /(root). No build command is required. The included .nojekyll avoids a Jekyll build. The Validate model workflow runs mathematical and programmatic interface smoke tests on pushes. GitHub Pages will serve the root index.html. For initial local preview, serve the directory using `python -m http.server 8000`, or open index.html directly.

Do not upload any raw PDF/XLSX, download manifest containing Drive IDs, user credentials, token, or intermediate participant-level cache. They are neither necessary nor included in the deployable ZIP. Use a private repo or review publication rights separately if relevant. The public release contains aggregates and formation metadata only.

## Data coverage on 20 December 2026

- 4 user-provided Drive folders plus 24 institution subfolders; 167 documents (166 PDFs + 1 workbook), 1,754,511,038 source bytes.
- All 167 downloaded and content/header inspected; 138 unique hashes, 29 identical documents. Not all score rows/forms could be recovered from every layout.
- 309,314 validated numeric SKD stage records from the Kemenag CPNS 2024 PDF; geometry-aware parsing processed its 20,440 pages. 3,891 participant occurrences lacked reliable cohort metadata and 14,753 had no valid four-field score on the matched row, including absent or unavailable scores. These are not imputed.
- 47,097 deduplicated validated numeric integration-stage records from a subset of 2024 reports, covering 40 distinct institution names with published profiles (minimum group size 20). Finalists are a selected population. They must not substitute for all exam takers.
- 356,411 participant-stage records in aggregate; not 356,411 unique individuals because stages can overlap. Duplicate records with equal scores (tolerance 0.05 SKB scale points for rounding variants) are collapsed. Conflicting records are excluded. No names, dates of birth, participant numbers, hashes of participant IDs, or raw participant rows are in the deployable artifacts.
- Separate curated datasets: 245 prior V10 rows (691 seats), 23 workbook rows after exact duplicate removal (852 seats), 1,013 Kementan rows (2,364 seats, verified against summary: 935 Umum/2,274 seats, 24 Cumlaude/31 seats, 46 Disabilitas/48 seats, 8 Papua/11 seats). Kementan source is a user-supplied secondary recap, not independently verified. These are separate universes with possible overlap, so counts/seats must not be interpreted as unique nationwide vacancies.
- KNMP and KDKMP are a different 2026 selection (not CPNS): excluded from CPNS score calibration. Other formation/regulation/schedule documents are inventoried and classified, not all converted to normalized formasi. Some parser layouts yield no valid records. See Historical Research → Source Audit.

## Methodology and limits

The default simulation estimates applicant demand using sublinear quota elasticity 0.85, institution ratio, regional heuristic, optional manual exposure or observations, and iterative congestion redistribution. Pool is optional; if zero, use the heuristic total across the selected dataset. Filters do not redistribute the pool. Parameter choices are assumptions, not estimated from longitudinal choice data.

For exact-name matches in general-category historical profiles with a sufficient sample, SKD uses the mean/SD of scores meeting default reference gate (TWK≥65, TIU≥80, TKP≥166), and their observed fraction among general valid scores. Changing thresholds disables SKD historical profile selection; non-general selections are not calibrated using general data. Finalist profiles use separate SKD and SKB distributions from integrated reports, including correlation when available. Minimum N: 40 job-level or 100 institution-level; SKD qualified N≥20. No crosswalk is assumed for renamed/reorganized agencies. Profiles absent or too small fall back to adjustable assumptions. Historical 2024 data are not automatically representative of 2026.

The simulation uses a stable binomial CDF for conditional rank probabilities, lognormal uncertainty in counts, selected-score approximation for the final stage, and scenario weighting (not a fully simulated individual ranking or calibrated forecast). Stress, P10–P90, and CVaR describe conditional model uncertainty, not empirical confidence intervals. User's SKB is assumed; admission eligibility, detailed job-specific rules, tie-break, absence and personal administrative pass risk are not fully modeled. Do not interpret the percentages as promises of passing. Model settings let users vary assumptions. The program does not read live applicant totals from SSCASN or guarantee a Nash equilibrium.

## Project layout

- index.html — UI shell and onboarding
- assets/style.css — responsive Graphite UI
- assets/app.js — applicant allocation, simulation, Web Worker with local fallback, ranking
- assets/research.js — empirical profile selection and historical/prodi visualizations
- data/formations.js — structured current formation rows and prior market snapshot
- data/history.json + history.js — aggregate historical dataset; JS copy enables file:// offline
- scripts/ — reproducible extraction and publishing tools
- tests/ — Node mathematical and DOM-mock UI smoke tests; optional browser smoke test if Chromium/Playwright installed

## Local pipeline update

Work **outside the repository** with source_manifest_private.json, raw/ and cache/ directories. The manifest is a separate private handoff, not public GitHub content. Raw filenames use their Drive ID and original extension. To download via your own Google OAuth Desktop app, configure a readonly Drive client in Google Cloud, place client secret and token outside the repository, and install requirements. Alternatively download the files manually into the same private filenames.

Install Python dependencies with `pip install -r requirements.txt` and Poppler (pdftotext). Optional OAuth download:

    python scripts/download_sources.py --manifest ../private/source_manifest_private.json --client-secret ../private/client_secret.json --token ../private/token.json --raw ../private/raw

Run standard extraction, then run the specialized Kemenag geometry parser for the large SKD PDF (replace ID placeholder with its manifest ID; file names must match). Keep caches private.

    python scripts/extract.py --manifest ../private/source_manifest_private.json --raw ../private/raw --cache ../private/cache --out ../private/intermediate.json --jobs 5
    python scripts/extract_large_skd.py --pdf ../private/raw/DRIVE_ID.pdf --id DRIVE_ID --cache ../private/skd_geometry --output ../private/cache/DRIVE_ID.json --jobs 8
    python scripts/publish.py --manifest ../private/source_manifest_private.json --raw ../private/raw --cache ../private/cache --out data

If refreshing the formation assets, build the specific Kementan recap JSON first, then use the prior V10 source HTML and workbook:

    python scripts/extract_kementan.py --pdf ../private/raw/KEMENTAN_RECAP_ID.pdf --out ../private/kementan.json
    python scripts/build_base.py --html ../private/cpns_quant_v10.html --workbook ../private/WORKBOOK_ID.xlsx --kementan-json ../private/kementan.json --out data/formations.js

New PDF layouts will require additional parser adapters. Do not run the Kemenag geometry parser on other layouts without inspecting columns. Reconcile any extracted quota totals against source documents. Review the audit and deduplication before publishing new aggregates. The historical dataset is not an automated live update.

## Validation

    node tests/model.test.cjs
    node tests/ui_smoke.cjs
    python scripts/build_standalone.py --root . --out ../cpns_quant_v11_offline.html

Passed mathematical checks: bounds; reproducibility; sample monotonic quota/competitors/score; no-competitor passing case; passing gate; large pool numerical stability. Programmatic DOM-mock test exercises first score entry, fallback simulation, chart markup, switching datasets, and prodi filtering. A visual full browser test requires Chromium; it was not available in this execution environment. Browser smoke script provided as optional, not a claim of Android device verification.

Original source documents and the historical model have not been independently certified; this project remains research and decision support.
