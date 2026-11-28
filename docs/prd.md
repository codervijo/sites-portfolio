---
project: portfolio
prd_version: 2
project_version: v12.A
status: in-progress
owner: Vijo
last_updated: 2026-05-18
---

# portfolio — PRD

## 1. Purpose

`portfolio` (CLI name `lamill`) is the **inventory + standards enforcer
+ production line** for the `sites/` workspace. As the number of
sibling projects under `sites/` grows, it becomes infeasible to
remember per-project state, deploy quirks, build conventions, or where
each one is in its lifecycle. portfolio is the single place to:

1. **Ask "what is the status of project X?"** and get an answer drawn
   from git, project docs (Prompts.md, prd.md), `data/portfolio.json`,
   live HTTP checks, GSC analytics, and (later) deploy verification.
2. **Detect and flag deviations from sites/* conventions** so the
   workspace stays uniform rather than drifting into N bespoke setups.
   portfolio's status output is a conformance report; gaps are surfaced
   and (from v6.D) optionally fixed.
3. **Manage the domain portfolio itself** — categorize, track
   expirations across multiple registrars (GoDaddy, Namecheap,
   Porkbun), cross-reference with Google Search Console.

**Two populations, one fleet (v45).** The sites lamill manages are of
two kinds, distinguished by the `owner` field on each domain
(`data/portfolio.json`):

- **`owner = "lamill"` — the operator's own sites.** The default, and
  everything the tool managed before v45. The operator holds the
  domain *and* runs everything else.
- **`owner = <client name>` — agency-client sites.** The client owns
  only the domain; the operator builds, deploys, and hosts the site and
  runs Cloudflare, GSC, GA4, and GitHub under their own accounts
  (model (A) — see § v45). The client points their domain's
  nameservers at the operator's Cloudflare; from there the entire
  deploy + conformance stack applies unchanged.

The distinction is deliberately thin. A client site is an ordinary
fleet member: every check, fixer, deploy step, and SEO probe treats it
exactly like an operator-owned one. `owner` records *who holds the
domain*, which matters for three things only — where the inventory row
comes from (`data/domains/clients.csv` rather than a registrar export),
what registrar truth is available (none: no operator credential covers
a client's registrar account), and which rollups a domain belongs in.
A missing or blank `owner` always reads as `"lamill"`, so nothing in
the tool can fail on its absence.
4. **Find the right domain to register for any new idea** *(Power 1,
   v2)* — brainstorm SEO-quality candidates from a topic via OpenAI,
   score them, check availability via RDAP. Prevents bad registrations.
5. **Bootstrap a new commercial site to ship-ready state** *(Power 2,
   v3)* — given a registered domain + topic, scaffold the project at
   full conformance: stack (Astro/Vite/etc.) via the central builder,
   SEO baseline (sitemap/robots/OG/JSON-LD/favicon), deploy-target
   abstraction (Cloudflare Pages default, swappable), optional LLM-
   seeded content. The actual scaling lever for the 30-commercial-sites
   goal — turns "I have an idea" into "indexed live site" in under an
   hour.
6. **Validate a niche before committing to a build** *(v8 + v12)* —
   `lamill new validate <topic>` walks a mechanical SERP gate plus an
   LLM interpretive verdict; `--verify` (v12) adds an adversarial audit
   pass against a different model. REVIEW_REQUIRED is a first-class
   verdict when models disagree — visibility over false confidence.

## 2. Goals & non-goals

**Goals**:

- Single CLI surface for status, conformance, drift, and (from v6.D)
  remediation across all `sites/*` projects.
- Multi-registrar consolidation with normalization (GoDaddy, Namecheap,
  Porkbun).
- Skill-friendly JSON outputs for natural-language wrapping (v1.E
  ships the project-status skill).
- Read-only by default; the **two write surfaces** (`new bootstrap`,
  `project fix`) are explicit and dry-run-by-default (ADR-0003).
- Versioning convention canonicalized in `AI_AGENTS.md` and propagated
  to other `sites/*` projects opt-in (`vN.X` two-level, ADR-0004,
  CHECK_013).
- **Standard project scaffolding required across all sites/* projects**
  — `docs/`, `docs/prd.md`, `docs/Prompts.md`, `AI_AGENTS.md`,
  `README.md`, `.gitignore` — produced by `new bootstrap` and enforced
  via the universal check catalog (~85 rules, v5).
- Five-canonical-doc model (ADR-0010) — `docs/prd.md` (this file),
  `docs/architecture.md`, `docs/shipping-history.md`, `docs/decisions/`
  ADRs, `docs/CLAUDE.md`, plus `AI_AGENTS.md` at the root for agents.

**Non-goals (intentionally never)**:

| Item | Why |
|---|---|
| Real SEO analytics (Ahrefs/SEMrush/Moz) | $$ APIs; manual remains best |
| GA4 Data API consumption (per-page metrics, fleet rollup, acquisition/funnel) | Google's GA4 UI does this well for one operator; reading analytics into the CLI duplicates UI without compressing time. *Install enforcement (v18.B) is in scope — that's conformance, not consumption.* |
| Trademark search (USPTO) | manual at purchase time |
| Domain history (Wayback parsing) | niche |
| Social handle availability | different problem domain |
| Wide registrar API auto-sync | dropped — manual CSV exports cover it |
| ~~Live Porkbun pricing API~~ | reinstated 2026-05-02 — buying-side price is a critical decision criterion (≠ owned-domain valuation, which stays out of scope) |
| Multi-tenancy / permissions / public surface | single user; CLI-only |
| Google Indexing API key-rotation (multi-service-account) | dropped 2026-06-05 (v30) — the API is documented as `JobPosting`/`BroadcastEvent`-only; key-rotation exists solely to circumvent the 200/day per-project quota for an unsanctioned use. No fleet site qualifies. Opt-in escape hatch behind `[index] google_indexing = true` only; resurface if Google opens it for general URLs. IndexNow (sanctioned, free) is the indexing channel portfolio builds — see v30 + `docs/indexing-module-plan.md`. |

## 3. Problem statement

**The fleet outgrew the operator.** Across 54 domains at 3 registrars
and 34 sibling `sites/<domain>/` projects, manual fleet management
hits four breakdowns:

1. **State amnesia.** Per-project state (deploy platform, build status,
   last commit, conformance, live status, GSC ranking) lives in N
   different places — no single answer to "what's the status of X?"
2. **Drift between projects.** Without enforcement, every site ends
   up bespoke — different scaffolding, lockfiles, build conventions.
   That kills the "ship a new site in under an hour" goal.
3. **Bad domain registrations.** Picking a domain by gut → over-paying,
   buying brand-poisoned `.com`-taken names, missing keyword-cluster
   opportunities. Costs compound (renewals × N years).
4. **Bad niche bets.** Shipping a site before validating the SERP
   landscape → week+ of work on niches owned by programmatic
   incumbents, or zero-traffic informational queries.

portfolio is the single tool that addresses all four — inventory +
standards + acquisition + validation — for one operator.

## 4. Target user

Sole user: Vijo. No multi-tenancy, no permissions, no public surface.
CLI-only. **Clients are not users** — an agency client never touches
the CLI and has no login; they own a domain and receive a site. The
operator remains the only operator (v45 model (A)).

Daily-driver workflow:

- Domain ideation → `lamill new domain <topic>` (v2/v4 Power 1).
- Niche validation → `lamill new validate <topic>` (v8 + v12).
- Project scaffold → `lamill new bootstrap <domain>` (v3 Power 2).
- Deploy → `lamill new deploy <domain>` (v3.C).
- Daily fleet ops → `lamill fleet focus`, `lamill fleet dashboard`,
  `lamill project diagnose <domain>` (v7).
- Conformance → `lamill project check <domain>`, `lamill project fix
  <domain> --apply` (v5 + v6).
- Client onboarding → `lamill new bootstrap <domain> --owner "<client>"`
  then `lamill new deploy <domain>`; the client sets their registrar's
  nameservers to the operator's Cloudflare (v45).

## 5. Spec discipline

**Reality + code + all five canonical doc surfaces must match.**

The five surfaces, by purpose:

| Doc | Holds | Update when |
|---|---|---|
| `docs/prd.md` (this file) | WHY (purpose, problem, target user) + WHAT (goals, conformance rules) + WHEN (versions/phases, open questions) | Goals shift, a new phase is planned/shipped, an open question is resolved, conformance rules change |
| `docs/architecture.md` | HOW (project layout, mechanisms, schemas, modules, CLI/UX, integrations, stack baselines, active implementation plans, risks, tracked refactors) | A schema changes, a module is added/removed/renamed, a mechanism is altered, a new external integration lands |
| `docs/shipping-history.md` | Archived design rationale + resolved open questions for shipped phases (append-only) | A phase ships — move its design notes + resolved opens here |
| `docs/decisions/` (ADRs) | Load-bearing architectural decisions (Nygard format; see ADR-0001 and `decisions/README.md`) | A new load-bearing decision is made or reversed — write an ADR **in the same commit** |
| `docs/CLAUDE.md` | Claude-specific orientation: decisions, locked target shapes, deferred decisions, heading hygiene rule, ADR workflow | A Claude-specific convention changes, a target shape is locked/unlocked, a decision is deferred or revisited |

Plus `AI_AGENTS.md` at the repo root — agent orientation; canonical
versioning rule (per ADR-0004).

**Stale docs are a conformance failure, not a backlog item.** If a
change touches a mechanism or schema, update `architecture.md` in the
same commit. If a phase ships, move its design notes from this file
to `shipping-history.md`. If a new load-bearing decision is made,
write an ADR in `docs/decisions/` in the same commit. Never defer doc
updates.

**Heading hygiene** (per `docs/CLAUDE.md § Heading hygiene` and
CHECK_043): before adding any heading to any long-lived `.md` file,
grep the outline first (`grep -nE '^#+ ' path/to/file.md`) and
confirm the planned new heading's depth + label don't collide. Applies
especially to `prd.md`, `AI_AGENTS.md`, `architecture.md`,
`docs/CLAUDE.md`.

## 6. Versions

Tier-grouped roadmap. Each `### vN` is a major capability tier; each
`#### Phases` row is a shippable slice (`vN.X`). Two-level only —
never `vN.X.Y` (ADR-0004; CHECK_013).

Read/write surface note: portfolio is **read-only** through v2.
**v3** (bootstrap) is the first write surface; **v6.D** (remediation)
is the second. Everything else — `fleet *`, `project check`,
`project diagnose`, `new domain`, `new validate`, `settings *` — is
read-only.

### v1 — project status + multi-registrar inventory ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v1.A | ✅ | Skeleton + repo-isolation gate. `portfolio project status <name>` subcommand · fuzzy resolver against plan.md · `--json` schema_version=1 · C1 own-git-repo gate · last commit (sha, subject, age, author) · binary verdict (Misconfigured / Active). |
| v1.B | ✅ | Full git pulse + Prompts.md + deploy-detect + live. Activity rate (7d/30d) · branch + clean/dirty · uncommitted count · last Prompts.md entry (dated-H2 parser) · plan category · full verdict ladder (Active / Quiet / Stalled / Dormant / Fresh / Misconfigured) · C2 in-plan-md · C3 has-prompts-md · C4 prompts-md-format · C5 has-makefile · C6 has-ai-agents-md · deploy-platform detection (cloudflare / vercel / netlify / unknown / n/a) via filesystem markers · live-site HTTP class joined from `data/checks/` · platform-declared + live-site conformance · rich TTY view. |
| v1.C | ✅ | Registrar consolidation. `data/domains/{godaddy,namecheap,porkbun}.csv` · 3 adapters with format normalization (3 date formats; auto-renew yes/no/ON/OFF) · Porkbun disclaimer-line skip · `Domain` schema gains `registrar` (required), `privacy`, `transfer_locked` · `domain_to_registrar()` shared lookup · `summary` warns on missing renewal_price · Porkbun rows excluded from value rollups (low-value TLDs). |
| v1.D | ✅ | Cleanup + classification migration (plan.md → portfolio.json). `portfolio cleanup` subcommand · reads raw registrar CSVs + plan.md · writes `data/portfolio.json` (single canonical record per domain: name, registrar, category, expires, created, auto_renew, renewal_price, estimated_value, privacy, transfer_locked, nameservers, forwarding_url, raw passthrough for forensics) · auto-classification rules: Namecheap rows → "Under build", Porkbun rows → "Under build", GoDaddy rows → plan.md category (or warn if uncategorized) · `load_domains()` pivots to read from `portfolio.json` after cleanup · `load_plan()` is removed · plan.md gets a deprecation comment in v1.D; actual file deletion happens in a later cleanup commit · drift output surfaces uncategorized domains as warnings · resolver continues to fuzzy-match against `portfolio.json` keys instead of plan.md. |
| v1.E | ✅ | NLP skill. `~/.claude/skills/project-status/SKILL.md` (global; works from any cwd) — routes natural-language questions like "what's the status of iotnews" → `make run ARGS="project status <name> --json"` → short prose answer (1-line headline + up to 3 contextual bullets). Disambiguation: lists `candidates` and asks the user. Read-only by design. |
| v1.F | ✅ | Parked-detection accuracy. Extend `check.py` `_classify()` with body-content inspection: detect GoDaddy in-line parking (sub-1KB body containing `window.location.href = "/lander"` or similar JS redirect) and reclassify spurious `live-site` → `parked` with reason `js-redirect-to-parking-page` · capture truncated body excerpt in `CheckResult` so future re-classifications run offline against the snapshot · re-run `check --only all` to refresh the 53-domain dataset. |

### v2 — acquisition — domain suggest (Power 1) ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v2.A | ✅ | Multi-strategy brainstorm + score + already-own. `portfolio domain suggest <topic>` interactive subcommand · OpenAI `gpt-5-mini` brainstorm looped through configurable naming strategies (5 default: trendy / dev-technical / benefit-driven / metaphor / abstract-brandable; extensible via config) · per-strategy: ~12 candidates → strict gen rules (≤12 chars, no hyphens, brandable) → SEO-weighted scoring (TLD tier · length · keyword presence · hyphen/digit penalty) → top-5 sorted · `history` deduplication · already-own intersection against `data/portfolio.json` (depends on v1.C) · 7-day caching by topic-hash · `--non-interactive` flag dumps ranked candidates for piping; default is interactive. |
| v2.B | ✅ | Availability + price via Porkbun (RDAP fallback). Porkbun `domain/checkAvailability` API by default if `PORKBUN_API_KEY` + `PORKBUN_SECRET_API_KEY` env vars present (returns availability and price in one call) · RDAP fallback when Porkbun keys unset (availability only, no price) · TLD ladder per the SEO tier config: `.com / .ai / .io / .app / .dev / .co` default; `--tlds=` overrides · stop-at-first-available-TLD per name · rate-limited (~3/sec, matching script convention) · per-TLD endpoint cache · `--max-price=$N` filter so premium-priced names get excluded. |

### v3 — bootstrap — ship-ready scaffold (Power 2) ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v3.A | ✅ | Bootstrap — scaffold a new project. `portfolio bootstrap <domain>` typer command with three paths: (1) template (default empty target → minimal Astro or `--stack=vite` React+JSX scaffold); (2) `--from-genai` (target dir + `genai/` subdir exist → copy `genai/*` to project root + CF Pages safety fixes — Vite ≥6 bump, `_redirects` removal, `wrangler.toml` add); (3) `--git-url=<url>` (clone into `genai/` then `--from-genai`). All paths write standard scaffolding (AI_AGENTS with Building/Deployment, docs/prd.md, docs/Prompts.md, README, .gitignore, local Makefile with `BUILDER_PATH=../../builder`) + `git init` + initial commit. `--with-ingester` adds `scripts/ingest.py`. `--topic` injects into AI_AGENTS + PRD. |
| v3.B | ✅ | SEO baseline pack. Meta-tag template (title, description, canonical, OG, Twitter card) injected stack-aware into `index.html` (Vite) and `src/pages/index.astro` (Astro); JSON-LD structured data (Organization + WebSite @id graph); favicon SVG monogram (deterministic color from a 12-color palette, hash-picked per domain); `public/robots.txt`; `public/sitemap.xml` stub. **v3.B follow-up (2026-05-04):** sitemap-generation: Vite path adds `scripts/generate-sitemap.mjs` (post-build dist/-scan, no deps) chained into `build`; Astro path adds `@astrojs/sitemap` integration with `site` URL set. Technical-SEO regression check `src/__tests__/seo.test.js` asserts the baseline. |
| v3.C | ✅ | Deploy abstraction + Cloudflare Pages impl. `DeployTarget` Protocol (`verify_local_config` / `create_github_repo` / `create_project`); `CloudflarePagesDeploy` concrete impl. `portfolio deploy <domain>` CLI: verifies local config (wrangler.jsonc, public/_headers, package.json build script, pnpm-lock.yaml, no bun/npm/yarn lockfiles, .git initialized) → `gh repo create` (idempotent) → POST to `/accounts/{id}/pages/projects` with `build_command="pnpm run build"` and `destination_dir="dist"` set explicitly (avoids the bun-detection trap). `CF_API_TOKEN` (Pages:Edit) + `CF_ACCOUNT_ID` env. `--dry-run` shows planned API calls; `--skip-{verify,repo,pages}` for partial runs. Idempotent throughout. |
| v3.D | ✅ | Validation-mode suggest (vocab anchor + registrar grid + cheap-first score). One-shot LLM vocabulary extraction (12-15 practitioner-register concrete-noun/verb terms, ≤9 chars, no topic-word echo); vocab injected as must-reference anchors. Registrar-grid output: rows = names, columns = TLDs; cells: `✓ $N` / `✗ live` / `✗ park` / `?` / `$N!`. Pick + Why columns recommend a TLD per row. Score reweighted (`.app`/`.dev` tier-9, `.xyz` tier-6, etc.). Auto-register via Porkbun `/domain/create` after pick (one-domain auto-register only; defense-bundle is manual cart URL). |
| v3.E | ✅ | Validation-mode polishing — post-grid menu + porn screen + TLD reference card. Replaces inline pickers with a numbered menu after each grid update (slots 1, 2, 5, 8, q; 3/4/6/7 reserved for v4). 3-layer strict porn screen always-on (local blocklist · OpenAI moderation · gpt-5-mini adjacency/brand-collision). TLD reference card surface (option 8). |

### v4 — validation pipeline + launcher (Power 1 refined) ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v4.A | ✅ | Mark/unmark shortlist + grid alphabetical sort + AI seed-expansion. (1) Grid sort flips from score-desc to alphabetical-by-name. (2) Mark/unmark shortlist with multi-target input (`m N1 N2`, `m alpha beta`, `m 1,3,5`); shortlist persists across menu iterations; shortlist count shown in menu label when nonzero. (3) AI seed-expansion in option 5 — after seed names entered, prompt `Expand with AI to get plurals, near-synonyms, etc.? [Y/n]`; on Y, send seeds + topic + vocab to gpt-5-mini for 12-18 closely-related variants. |
| v4.B | ✅ | Decide from shortlist — guided 6-step decision aid. Menu item 7 activates. Six steps: (1) gpt-5-mini brand-collision check per finalist; (2) USPTO TESS URL print per finalist (manual click-through); (3) gpt-5-mini brand-extensibility per finalist; (4) 5-year cost projection (reg + 4×renewal); (5) phone-test prompt (user says each name out loud, types any that tripped); (6) memory-test prompt (look away 30s, type any finalists they couldn't recall). One-block "Test concerns:" summary then pick prompt. New `src/portfolio/decide.py` module. |
| v4.C | ✅ | Widen search + ask AI. Menu items 3 (ask AI about a name) + 4 (widen search). Ask AI: gpt-5-mini call given topic + vocab + name + question, returns 1-3 sentence explanation; cached by (topic, name, question) hash. Widen: LLM call with existing names as history-dedup + optional user guidance ("shorter", "foreign roots"); returns 12-24 fresh candidates merged into the grid. Both pass through v3.E porn screen. |
| v4.D | ✅ | Interactive launcher (menu). `portfolio` invoked with no subcommand drops into a grouped, rich-rendered menu. Groups: Manage (summary, project status, cleanup, check) · Build (domain suggest, bootstrap, deploy) · Reports (expiring, category, wip, list). Per-command flow: prompt for required positional args first, then `use defaults for everything else? [Y/n]`. After command exits, returns to menu. Implementation: `app(invoke_without_command=True)` with callback running `menu()` from new `src/portfolio/menu.py`. |

### v5 — universal check catalog + check flags ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v5.A | ✅ | Universal check catalog foundation + scaffold/git checks. New `src/portfolio/checks/` package: file-per-check registry with auto-discovery (`check_NNN_<slug>.py` modules each declaring `CHECK_ID`, `CHECK_NAME`, `CATEGORY`, `SEVERITY`, `DESCRIPTION`, `run(repo_path) -> CheckResult`). `CheckResult` dataclass. `~/.config/portfolio/config.toml` loader (repos_dir, github_token, skip_checks). Initial 17 checks: scaffold (CHECK_001-012) + git (CHECK_020-024). Read-only. |
| v5.B | ✅ | `check --git` command. New `--git` flag on `check` subcommand. Runs scaffold + git subset over all sibling repos. Output: summary table (Repo · Score · Fails · Warns) sorted by score ascending; `--detail` for full per-repo breakdown; `--check CHECK_xxx` to run one check across all repos; `--repo <name>` for one repo, all checks. |
| v5.C | ✅ | Stack/deploy/SEO checks + cross-repo aggregate view (CHECK_025–CHECK_080). Extended catalog: docs-quality (CHECK_025-027), git (CHECK_028 last-deploy-date), stack (CHECK_029 has-live-url + CHECK_030-039 pnpm-only lockfile discipline, Vite ≥6 / Astro ≥5, build+dev scripts, tsconfig), deploy (CHECK_050-056), SEO assets (CHECK_060-064), SEO meta (CHECK_070-080). Recategorized CHECK_005-008 from `scaffold` to new `docs` category and CHECK_024 from `git` to new `ci`. `check --git` adds "Most common failures across N repos" block. Config gains `[git] ignore_repos = ["portfolio"]` default. |
| v5.D | ✅ | `check --seo` (live HTTP + GSC + CrUX). New `--seo` flag on `check`. Per-domain runtime probe — separate runner from per-repo registry. Picks live-site/forwarder domains, dedupes bare/www. Live HTTP: HTTPS status, HSTS, `/robots.txt` (must be text/plain), `/sitemap.xml`. GSC probe via existing `gsc.py` OAuth: aggregates clicks/imp/CTR/avg-position across multi-property domains. CrUX probe via `chromeuxreport.googleapis.com/v1/records:queryRecord` (`CRUX_API_KEY`, mobile-only). Web Vitals thresholds (LCP 2.5/4/6s, INP 200/500/1000ms, CLS 0.1/0.25/0.5, position 10/30/50). Sorted by impressions desc. |
| v5.E | ✅ | Refactor `project status` onto the catalog. `project status <name>` drives its conformance section from the registry. 9 hand-rolled legacy rules replaced by `run_checks()` across scaffold + docs + git + ci + stack + deploy + seo categories — every project gets ~50 catalog checks instead of 9. Output shape preserved; rule names migrated to CHECK_* IDs. `has-category` (portfolio.json) + `live-site` (snapshot) kept under legacy names. |
| v5.F | ✅ | Revamp CLI structure — four-group rename. Top-level groups: `focus` (queued v5.G) · `check {--live,--git,--seo}` · `new {suggest,bootstrap,deploy}` · `info {summary,status,expiring,wip,list,category,cleanup}`. Old top-level names keep working via deprecation aliases. `--live` added as the explicit form of legacy default-no-flag mode. Menu rebuilt to 14-item structure. |
| v5.G | ✅ | focus + SEO cache + menu-trim follow-ups. (1) `portfolio focus` shipped: ranks domains by 🔴 site-down · ⚠️ expiring ≤30d · 🟠 indexed-zero-impressions · 🟡 position >20. (2) SEO cache layer: `check seo` persists to `data/seo/<date>.json`; `--refresh` forces re-probe. (3) `check live --domain <one>` one-shot HTTP probe doesn't overwrite the shared snapshot. (4) `info wip` removed; `info category` merged into `info list`. Menu trimmed 14 → 12 items. |
| v5.H | ✅ | `check live/git/seo` as real subcommands. Made `check` symmetric with `new` and `info`. The flag form (`check --live`) kept as deprecation alias. |
| v5.I | ✅ | Content-pipeline checks (hybridautopart pattern). CHECK_130-CHECK_137 (new `content` category): has-seo-dir, seo-pyproject, seo-uv-lock, seo-claude-md, seo-pipeline-prompt, content-plan-json, seo-makefile-pipeline, seo-tests-dir. Auto-skip pattern: every check returns warn-skip when `seo/` is absent. CHECK_130 is the gate. |

### v6 — drift + per-stack + remediation

#### Phases

| # | Status | Feature |
|---|---|---|
| v6.A | ✅ | Drift detection — `info drift`. New `portfolio info drift` subcommand cross-checks four sources of truth (portfolio.json, registrar CSVs, sites/* dirs, GSC properties, latest check snapshot) and surfaces six signals: registered-but-never-bootstrapped, CSV-only domains, expiry mismatch, GSC orphans, deployed-but-flagged-for-deletion, duplicate across registrars. New `src/portfolio/drift.py` module is pure data analysis (no CLI side effects). |
| v6.B | ✅ | Catalog↔bootstrap reconciliation. New CHECK_013 `ai-agents-references-versioning` (warn). Bootstrap output reconciled with catalog: previously, freshly-bootstrapped projects failed CHECK_006 (no docs/CLAUDE.md), CHECK_011 (no .env.example), CHECK_024 (no .github/workflows), CHECK_029 (no homepage in package.json), CHECK_003/004 (heading mismatch), and CHECK_079 (Astro JSON-LD parser miss). All seven gaps closed. New regression test `test_template_path_passes_day_zero_catalog` locks in zero day-zero failures. |
| v6.C | ✅ | Per-stack rules — submodules + gitignore-build-output. CHECK_141 `no-git-submodules` (deploy/error): CF Pages doesn't clone submodules, so gitlinks silently produce broken deploys. CHECK_142 `gitignore-covers-build-output` (stack/warn): extends CHECK_038 — at minimum `dist/` must be in `.gitignore`. Tier 1 fixer appends `dist/`, `build/`, `.next/`, `.astro/` (idempotent). |
| v6.D | ✅ | Remediation Tier 1 (templated; second project-dir write surface). `portfolio project fix <name>` — 16 templated fixers. Dry-run by default; `--apply` to write; `--rule CHECK_xxx` for surgical fixes; `--yes` skips lockfile-deletion confirmations. All fixers idempotent. New `templates.py` + `fixers.py`. Fixable: CHECK_001/002/003/004/005/006/007/008/009/011/012/026/027/032/033/034. Manual-only items printed in plan with one-line reason. **`project` namespace revived** (it was retired in v5.F when its only command was the read-only `status`); now hosts `project fix`. |
| v6.E | ✅ | Remediation Tier 2 — Claude subprocess for content-quality fixes + co-located fixer architecture. (1) Architecture migration: per-check co-location — each check module declares `fix_tier_1` and/or `fix_tier_2`; new `fix_registry.py` discovers them. Old `fixers.py` and `ai_fixers.py` deleted. (2) Tier 2 wired live: `--ai` flag spawns `claude -p` non-interactively in the project dir with `--allowedTools "Read Edit Glob Grep"` and `--max-budget-usd`. Three Tier 2 fixers shipped: CHECK_025 (growth experiments), CHECK_026 (CLAUDE.md content), CHECK_027 (prd.md content). |
| v6.F | ✗ dropped *(dropped 2026-11-25 (operator) — the dirs without their own repo are archived or backups; fix any live one by hand)* | own-git-repo guided migration. `portfolio project fix --rule CHECK_020` carved out as its own phase — touches the parent repo (parent `git rm --cached` + parent `.gitignore` entry + project `git init` + initial commit). Explicit confirmation each step touching parent repo. |
| v6.G | ✅ | Fleetwide `project fix --all`. New `--all` flag iterates every fleetwide-eligible project (`repos_dir` minus `ignore_repos` minus domains in 'To be deleted immediately'). Default: dry-run plan + fleet totals; `--apply` writes; single confirm-once prompt. Continue-on-error. Lockfile deletions auto-skipped in fleetwide mode unless `--yes`. |

### v7 — fleet operations layer ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v7.A | ✅ | CLI restructure — scope-first (`project` / `fleet` / `new` / `settings`). Reorganized the CLI surface around scope-first namespaces. New commands: `project check` (replaces `info status`), `project fix`, `project seo` (replaces `check seo --domain`), `fleet focus`/`live`/`seo`/`check`/`fix`/`drift`, `fleet info {summary,expiring,cleanup}`, `settings catalog {list,describe,run}`, `settings gsc {auth,status}`, `settings apikeys {list,set,delete}` (NEW — replaces manual `portfolio.env` editing). Old paths kept as additive aliases. |
| v7.B | ✅ | `fleet dashboard` — unified live + SEO + git view. Single per-domain row joining `data/checks/<date>.json` + `data/seo/<date>.json` + local git state. Worst-of rollup dot leftmost. Sort modes: attention (worst rollup first — default), name, imp, age. |
| v7.C | ✅ | Age tracking — `launched` + `domain_created`. Two new fields on each row in `data/portfolio.json`. `launched` manual via `lamill settings deploy set-launched <domain> <YYYY-MM-DD>`, falls back to first-commit-date inference; `domain_created` via RDAP `registration` event date. `fleet sync --refresh-rdap`. Both surface as columns in `fleet dashboard` (Site age + Domain age). |
| v7.D | ✅ | `fleet focus` enhancements + P4 age-aware SEO grading. Five fixes: (1) variant-aware site-down; (2) platform-aware action text; (3) `--refresh` flag; (4) age-aware SEO signal suppression for sites <90d old with `--include-young` to override; (5) idle (🟡) signal for forwarder/parked. P4 closed the age-awareness loop in `seo_runtime.overall_status` — masks imp + pos cells when site is young. |
| v7.E | ✅ | `fleet repos` audit + naming-consistency cluster + archived state. Read-only audit of every `sites/<domain>/`'s git-layer state. Three new git-category catalog checks: CHECK_040 (git-remote-name-matches-domain), CHECK_041 (dir-matches-portfolio-entry), CHECK_042 (live-final-url-matches-domain). Archived support via `TOMBSTONE.md` marker or portfolio.json category in `{to be deleted immediately, archived, tombstoned}`. |
| v7.F | ✅ | `project diagnose <domain>` — five-layer auto-investigate. Probes DNS / HTTP / TLS / repo / inventory and synthesizes a root cause + suggested fix. Seven heuristics catching real-world patterns: Vercel deployment-not-found, Namecheap parking, intent-vs-actual mismatch, TLS alert 112 on intended platform, no-DNS-at-all, normal live site, forwarder/parked decision. |
| v7.G | ✅ | Tool rename: `portfolio` → `lamill` (light). `[project.scripts]` entry exposes both `lamill` (canonical) and `portfolio` (legacy alias). Python package stays `portfolio` internally. Installed system-wide via `uv tool install --editable`. |
| v7.H | ✅ | GSC sitemap health + dark-site detection + CF edge-cache check (CHECK_057). (1) GSC sitemap health: `probe_gsc` keeps per-sitemap `errors`/`warnings`/`isPending`/`lastDownloaded`; new `gsc_sitemap_health` signal. (2) Dark-site detection from robots.txt: classifies as `dark` when `User-agent: *` carries `Disallow: /` with no overriding `Allow: /`. (3) `CHECK_057 cf-edge-cache-fresh` + tier-1 fix + `settings cloudflare {token,status}`. |

### v8 — SERP research for new projects ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v8.A | ✅ | `new validate <topic>` core command. *(absorbed by v8.D 2026-05-14)* |
| v8.B | ✅ | Multi-keyword cluster mode. *(absorbed by v8.D 2026-05-14)* |
| v8.D | ✅ | Research module v2 — real SERP + three-gate framework + operator profile. Rebuild from AI-only synthesis to SerpAPI primary with synthesis fallback. Phase 1 (SerpAPI fetch + per-query dated snapshots); Phase 2 (three-gate logic — Market / SERP-with-7-classifiers / Moat-interactive-prompt); Phase 3 (operator profile read from `sites/portfolio/lamill.toml [operator]`). Verdict vocabulary: GO / NICHE-DOWN / NO-GO. Schema bumped; old caches archived. |
| v8.E | ✅ | Primary-pass payload assembly. `interpretive_pass.build_payload(cluster, operator_profile)`. Pure data-shaping helper. |
| v8.F | ✅ | Primary-pass prompt rendering. `interpretive_pass.render_primary_prompt(payload, operator_profile)`. Operator-var placeholders substituted; payload JSON in a fenced block. `UnfilledPlaceholderError` raised at render time on drift. |
| v8.G | ✅ | Primary-pass response parser. `interpretive_pass.parse_verdict(markdown)` + `ParsedVerdict` dataclass + `VerdictParseError`. Splits on `### <header>` boundaries. Strict on `verdict` / `confidence` / `reasoning` and canonical token sets; tolerant on optional sections, bullet markers, header case, NICHE-DOWN separator variants. |
| v8.H | ✅ | Primary interpretive pass runner. `interpretive_pass.run_primary_pass(cluster, ...)`. End-to-end build_payload → render → run_claude_text → parse_verdict. Returns `InterpretivePassResult`. |
| v8.I | ✅ | Wire primary pass into `new validate` orchestrator. First user-visible v8.E-series feature. Renders "Interpretive verdict (Claude):" section in human output. Snapshot schema bumped to v2.1. |
| v8.J | ✅ | Adversarial audit payload builder. `audit_pass.build_audit_payload(cluster, *, primary_verdict, operator_profile)` — extends the v8.E primary payload with `primary_response_markdown` reconstructed from the persisted parsed verdict. `_reconstruct_primary_markdown` strips `blind_spot_self_report` by default (anti-anchoring). |

### v9 — bootstrap UX — canonical AI_AGENTS + interactive prompts ✅

#### Phases

| # | Status | Feature |
|---|---|---|
| v9.A | ✅ | Canonical AI_AGENTS.md section schema + conformance check + tier-1 fix. Lock the 10-section AI_AGENTS canonical schema: Summary / Audience / ICP / Goals / Tech stack / Building info / Deployment info / Content strategy / Versioning / Conventions (4 operator-input + 6 template-driven). New conformance check `ai-agents-md-has-canonical-sections`; tier-1 fix injects missing sections with `(to be filled in)` placeholders. |
| v9.B | ✅ | `new bootstrap` interactive prompts for operator-input AI_AGENTS sections. Prompts for the 5 operator-input sections (Summary / Audience / ICP / Goals / Content strategy). Defaults to `(to be filled in)` when blank; `--non-interactive` skips all prompts; per-section flags pre-populate. |
| v9.C | ✅ | `new bootstrap` domain-registration prompt + portfolio.json auto-update. Bootstrap asks "Is `<domain>` registered? [Y/n]" + registrar (porkbun / godaddy / namecheap / other) and auto-appends the row to `data/portfolio.json` with conservative placeholders. Closes the "new domain on disk but not in portfolio.json" gap. |
| v9.D | ✅ | `new bootstrap` growth-hypothesis prompt → seeded `docs/growth.md`. Prompts for the initial growth hypothesis (one paragraph) and writes it as the first dated H2 entry in `docs/growth.md`. `--non-interactive` / `--growth-hypothesis "X"` flags for scripted use. |
| v9.E | ✅ | Canonical-sections TOML-driven single source of truth. Refactor v9.A's in-code canonical-sections list to a TOML file. Loader module reads at runtime; conformance check, interactive prompts, and bootstrap template renderer all consume from the loader. |

### v10 — per-site deploy declarations ✅ *(wrapped 2026-05-18; renumbered 2026-05-17, was v9)*

Visible TOML file at each `sites/<domain>/` repo root declaring where
the site deploys. Closes the gap for hosts without canonical configs
(HostGator, WordPress, custom VPS). Scope expanded 2026-05-17 to
include a `[backend]` section for non-JS-rendering server stacks.

The v10 tier shipped across **v10.A-E** (foundation → CLI → auto-write
→ real-fleet validation → drift detection + conformance checks) on
2026-05-18. The originally-planned **v10.F** (HostGator cPanel
integration) was absorbed into v11.A — the unified 3-provider hosting
walker is the more coherent home for inventory. **v10.G** (SFTP deploy
abstraction) was renumbered **v11.B**; the active-hosting-operations
cluster belongs in v11 alongside the read-only walker.

Tier-level design notes moved to `docs/shipping-history.md`. See
`docs/architecture.md § 4 Schemas / § 9 Active implementation plans
/ § 10 Risks` for the technical mechanism.

#### Phases

| # | Status | Feature |
|---|---|---|
| v10.A | ✅ | `lamill.toml` foundation — schema constants (`PLATFORM_VALUES`, `DB_VALUES`, `FRAMEWORK_VALUES`, `BACKEND_HOSTING_VALUES`), dataclasses (`DeployBlock` / `HostingBlock` / `BackendBlock` / `LamillToml`), `load()` (strict-on-read, raises `ParseError`), atomic `write()` (tmpfile + rename, round-trip determinism), `infer_from_existing_configs()` + `detect_platform_signals()` (filesystem-marker classification with ambiguous-case detection). Shipped `4395e1d` → `c9d543b` → `be10787` 2026-05-18. 70 tests. |
| v10.B | ✅ | Operator CLI surfaces — `lamill settings deploy set <name> <platform>` (interactive prompts when stdin is TTY; `--non-interactive` rejects on missing required fields; hostgator/custom walks cpanel + FTP breadcrumbs) + `lamill settings deploy show <name>` (pretty table renderer + `--json`). `set-launched` also moved into the same `settings project` namespace 2026-05-18 for consistency (was `project set-launched` v7.C). Shipped 2026-05-18 across `d28c516` → `890841e` → show-deploy commit. |
| v10.C | ✅ | Auto-write integration — `new bootstrap` writes `lamill.toml` as part of scaffolding (platform priority: `--platform <X>` flag → infer-from-existing-configs → `cf-pages` default; `hostgator/custom` rejected at bootstrap, use `settings deploy set` instead). `fleet repos --add-deploy-declarations [--dry-run/--apply] [--include-ambiguous]` migration sweep walks every `sites/<dir>/`, classifies (unambiguous / ambiguous / manual / already-declared / archived), writes safe cases. Shipped 2026-05-18 across `fd725ff` + migration-sweep commit. v10.D validation phase next — runs this against the real fleet. |
| v10.D | ✅ | **Validation phase** — real-fleet sweep. Run the migration against the actual ~22-domain fleet; review the dry-run plan; `--apply` the unambiguous cases; handle ambiguous + manual-entry cases interactively via `settings deploy set`. End state: every applicable sibling `sites/<domain>/` repo has a valid `lamill.toml` committed. Surfaces bugs / edge cases that only appear against real config files. ~2-3h (mostly running the tools, fixing edge cases that surface). |
| v10.E | ✅ | Drift detection + lamill.toml conformance checks. Three deploy-category checks: `CHECK_058 has-lamill-toml`, `CHECK_059 lamill-toml-valid`, `CHECK_143 deploy-drift`. Drift compares declared platform against a best-effort classification of the live HTTP snapshot (WordPress generator / title / wp-includes paths → hostgator; `*.vercel.app` / `*.pages.dev` / `*.netlify.app` in final URL or redirect chain → that provider). Canonical drift case `iotnews.today` (declared=vercel, classified=hostgator via WP title) fires `fail`. 26 tests. |
| v10.F | ✅ *(absorbed by v11.A-L 2026-05-18)* | HostGator cPanel integration — folded into v11's unified hosting walker cluster (Vercel + CF Pages + CF Workers + HostGator). One `fleet hosting` command replaces two (`fleet hosting` + `fleet hostgator`); single rollup table; operator no longer has to remember which command surfaces which provider. HG-specific walker work lives in v11.D. See v11 below. |
| v10.G | ✅ *(absorbed by v11.M-N 2026-05-18)* | SFTP deploy abstraction — split into v11.M (`new deploy` polymorphic dispatch for CF/Vercel/Workers) + v11.N (UAPI file-upload for `hostgator`/`custom`). Different risk profiles: M reuses v3.C; N adds a third deploy verb surface, gated on ADR-0011 (originally specced as ADR-0009; that slot was already taken). See v11 below. |

### v11 — active hosting layer *(renumbered 2026-05-17, was v10; scope expanded 2026-05-18 to absorb v10.F + v10.G; sub-phases re-split 2026-05-19; v11.A-N ✅ shipped 2026-05-18 → 2026-05-19; tier complete)*

The hosting cluster — read-only inventory across every provider in
the fleet, plus the active deploy verb that operates against those
providers. **All 14 sub-phases shipped** over two days. The walker
cluster (v11.A-L) walks Vercel + Cloudflare Pages + Cloudflare
Workers + HostGator UAPI in parallel and writes
`data/hosting/<date>.json` snapshots. The deploy half (v11.M-N)
adds polymorphic `new deploy` that dispatches by `lamill.toml`
platform — `cf-pages` reuses v3.C; `cf-workers` shells out to
`pnpm run deploy`; `vercel` shells out to `vercel deploy --prod`;
`hostgator` / `custom` upload via cPanel UAPI with stage-then-rename
atomicity (ADR-0011). Tier-level design rationale (problem statement,
goals, non-goals, user journey, all resolved 11.A-T questions,
effort + approval) lives in `docs/shipping-history.md § v11 — active
hosting layer`. Per-phase rationale in the same file under
`## v11.X · ...` sections. Technical mechanisms in
`docs/architecture.md § 2 Write surfaces / § 3 Mechanisms / § 4
Schemas`. Remote-write category in ADR-0011.

Real-fleet hand test 2026-05-19 verified the cluster end-to-end:
walked operator's actual Vercel + CF accounts; surfaced two
post-ship bugs immediately patched (v11.C single-shot pagination,
v11.H new CF Workers walker after `/pages/projects` returned
`result: []`). 11 fleet rows populate against the live API.

The original 2-phase split (v11.A read-only + v11.B deploy) bundled
14 commits under v11.A — much chunkier than the v3 / v5 / v6 / v9
norm of 1-3 commits per sub-phase. Re-split 2026-05-19 into 14
granular phases (then 15 after v11.H insertion); commits `139fb63`
(apikeys plumbing) and `1b59e85` (`HostingRow` dataclass + constants)
stay correctly labeled `v11.A` and roll up as the foundation phase.

#### Phases

| # | Status | Feature |
|---|---|---|
| v11.A | ✅ | Foundation — `apikeys` plumbing (`VERCEL_TOKEN` + `HOSTGATOR_TOKEN_GATOR3164` + `HOSTGATOR_TOKEN_GATOR4216` known-keys + `_probe_vercel()` / `_probe_hostgator()` connectivity probes) + `HostingRow` dataclass + constants (`PROVIDERS`, `RECENT_DAYS=30`, `STALE_DAYS=90`, `MAX_DEPLOY_LOOKBACK=10`). Shipped `139fb63` + `1b59e85` 2026-05-18. 25 new tests (14 apikeys + 11 hosting). |
| v11.B | ✅ | Vercel walker — `walk_vercel(token, fleet_domains, *, only_domain)` paginates `/v9/projects`, extracts `targets.production.alias` custom domains, bare-host-normalizes per 11.E, matches against fleet_domains, walks deploy history via `/v6/deployments` up to `MAX_DEPLOY_LOOKBACK`, classifies states (READY=success / ERROR-CANCELED=failure / BUILDING-INITIALIZING-QUEUED=in-flight per 11.D), emits `HostingRow`s. `VercelAuthError` raised on 401 (orchestrator skips walker per 11.H); per-project failures attach to row `error`. 25 tests. |
| v11.C | ✅ | Cloudflare Pages walker — `walk_cf_pages(api_token, account_id, fleet_domains, *, only_domain)`. Mirrors v11.B's contract against CF Pages API (`/accounts/{id}/pages/projects` + `/.../deployments`). Reuses `CF_API_TOKEN` / `CF_ACCOUNT_ID`. CF-specific: `latest_stage.{name,status}` deploy classification — SUCCESS only when `(deploy, success)`; FAILURE when `stage.status==failure` at any stage; everything else IN_PROGRESS. `CFPagesAuthError` for 401 / empty inputs; `CFPagesWalkError` for 5xx / envelope `success=false` / non-JSON. 25 tests. |
| v11.D | ✅ | HostGator walker — `walk_hostgator(token, account_id, fleet_domains, *, only_domain)`. cPanel UAPI: `DomainInfo/list_domains` (main + addon + parked + sub) with `documentroot` extraction, `Quota/get_quota_info` for account-level `disk_used_mb`, `WordPressManager/list_installations` for `wp_version` + `install_path` (404-tolerant — WPM plugin isn't on every cPanel). Custom `cpanel <user>:<token>` auth scheme. Tolerant of both modern (dict) and legacy (string) addon-domain entry shapes. `HostGatorAuthError` on 401 / empty inputs; `HostGatorWalkError` on `list_domains` 5xx + UAPI status=0. Closes the v10.F use case. 16 tests. |
| v11.E | ✅ | Orchestrator + match logic — `run_hosting(fleet_domains, *, only_domain) -> HostingResult`. ThreadPoolExecutor fan-out across Vercel + CF Pages + N per-account HG walkers. Reads tokens from `apikeys.get_key`; pre-checks each provider's required keys and records skip-reasons (`HostingResult.skipped`) when missing. Catches `*AuthError` / `*WalkError` per walker and records the failure without crashing the run. `_flag_provider_conflicts` post-pass sets `provider_conflict=True` on every row whose domain is matched by ≥2 distinct providers (resolution 11.F — two-row drift surface). 15 tests. |
| v11.F | ✅ | Snapshot cache — `src/portfolio/hosting_cache.py` mirroring `seo_cache.py`. `save_snapshot(HostingResult)` writes `data/hosting/<UTC-today>.json` (rows + skipped + fetched_at); `list_snapshots()` / `latest_snapshot()` / `load_snapshot()` / `result_from_snapshot()` / `is_stale(path, max_age_hours=24)`. Forward-compat — unknown row keys dropped on load so a newer HostingRow field doesn't break older snapshots. One file per UTC date, overwrites same-day. Git-tracked, kept forever (11.I). 14 tests. |
| v11.G | ✅ | CLI shell — `lamill fleet hosting` Typer command + `--refresh` / `--only DOMAIN` / `--provider {vercel\|cloudflare-pages\|hostgator}` / `--json` flags. Cache-eligibility: re-use latest snapshot if fresh (<24h) unless `--refresh` or `--only` is set; fleet-wide walks persist; single-domain probes don't overwrite the fleet snapshot. `--provider` validated against `PROVIDERS` (exit 2 on unknown). Minimal table renderer in place — v11.H upgrades with status emoji + walker error footers. 11 tests via Typer's CliRunner. |
| v11.H | ✅ | Cloudflare Workers walker — `walk_cf_workers(token, account_id, fleet_domains, *, only_domain)`. Net-new phase inserted 2026-05-19 after the real-fleet hand test surfaced that operator's CF sites are deployed as **Workers (with static assets)**, not legacy Pages — `/accounts/{id}/pages/projects` returned `result: []` for these accounts. Hits `/workers/scripts` (script metadata + `modified_on`) and `/workers/domains` (hostname → script mapping — the matching layer). No per-script deploy-history walk: Workers deploys are atomic (success or wrangler-publish error caught locally), so `consecutive_failures` stays `0` and `last_successful_deploy_at == latest_deploy_at == script.modified_on`. Filters to `environment="production"`. Reuses `CF_API_TOKEN` / `CF_ACCOUNT_ID`. New `PROVIDER_CF_WORKERS = "cloudflare-workers"`; orchestrator (v11.E) calls both `walk_cf_pages` AND `walk_cf_workers` against the same CF account. Hand-test verification: 6 CF Workers rows populate against operator's real fleet (airsucks, cricketfansite, donready, isitholiday, kwizicle, voltloop). 19 tests. |
| v11.I | ✅ *(renumbered 2026-05-19 — was v11.H)* | Table renderer + walker error surfaces. `hosting.hosting_status_emoji(row)` cascade: provider=None → `—`; provider_conflict → `🤐`; consecutive_failures ≥ MAX_DEPLOY_LOOKBACK → `✗`; else age-from-last-success (<30d `✓`, <90d `⚠`, ≥90d `💤`, None `—`). `hosting.hosting_footer_summary()` one-line tally below the table. Conditional `HG-extra` column (only present when ≥1 HG row). Filter-empty distinction — when `--provider X` returns 0 but pre-filter had N>0, show the breakdown. Closed bugs 2/3/4 from the 2026-05-19 hand test. 28 new tests (20 emoji/footer/counts helpers + 8 CLI). |
| v11.J | ✅ *(renumbered 2026-05-19 — was v11.I)* | `--apply-declarations` writer — `apply_hg_declarations(rows, *, dry_run, sites_root, plan)` data-layer function + `fleet hosting --apply-declarations [--apply]` CLI flag. For HG rows from the walker, writes `lamill.toml` via v10.A's `lamill_toml.write()` when the local `sites/<domain>/` exists, the site isn't archived (TOMBSTONE.md / portfolio.json category), and no `lamill.toml` already exists. Mirrors v10.C's migration-sweep dry-run/apply convention. Scoped "missing-only" per resolution 11.N — never overwrites. Render breaks down per-action (would_write / wrote / skipped_no_site_dir / skipped_already / skipped_archived) plus footer + `--apply` next-step hint. 15 tests. |
| v11.K | ✅ *(renumbered 2026-05-19 — was v11.J)* | `fleet dashboard` + `project diagnose` integration. Dashboard gains Host (🟢/🟡/🔴/—) + Prov (VC/CFP/CFW/HG, `+` suffix on conflict) columns plus a `host=` entry in the freshness footer; rollup widens to 4 dimensions. Diagnose gains a sixth `HostingLayer` (snapshot-read only — never re-walks); renders provider / project_slug / hg_account_id / status / last_ok date / failures / disk / WP per matching row; surfaces 🤐 conflict on multi-row drift. Both reuse v11.F's `hosting_cache.result_from_snapshot()`. New `_host_dot()` cascade mirrors `hosting_status_emoji` but maps to the dashboard's 🟢/🟡/🔴/— vocabulary. 19 tests. |
| v11.L | ✅ *(renumbered 2026-05-19 — was v11.K)* | Docs sync closing the v11.A-K read-only walker cluster. Per-phase entries for v11.I (renderer upgrade), v11.J (`--apply-declarations` writer), v11.K (dashboard + diagnose integrations) added to `shipping-history.md`. v11.D entry expanded with post-ship-fix notes (`42bb98b` HG auth username decoupling + `d3bae51` megabytes_used / conflict-detection / install_path). v11 tier-level design notes deferred to v11.U (full tier-level migration once v11.M-N also ship). Operator hand-test verified all integrations 2026-05-19 (dashboard `HG+` conflict flag, diagnose `🤐 conflict` rows for hybridautopart, diagnose `provider=hostgator` for declared-vercel iotnews.today). |
| v11.M | ✅ | `new deploy` polymorphic dispatch — reads `lamill.toml`, dispatches `cf-pages` → existing v3.C `CloudflarePagesDeploy` (extracted into private `_deploy_cf_pages_v3c()`); `cf-workers` → `deploy_cf_workers_via_shell()` which runs `pnpm run deploy` in the project dir (delegates to wrangler — replicating the assets-upload pipeline against raw HTTP is non-trivial maintenance burden); `vercel` → `deploy_vercel_via_shell()` which runs `vercel deploy --prod`; `hostgator` / `custom` → v11.N placeholder (until that ships); `netlify` / `github-pages` → "not implemented yet" with a clear hint; `none` → reject with `set-deploy` hint; missing `lamill.toml` → assumes `cf-pages` (legacy default) with a notice. `--dry-run` propagates to every branch. Shell helpers use a `runner=` injection seam for tests (no real subprocesses). 22 new tests (8 shell-helper + 14 CLI dispatcher). |
| v11.N | ✅ | UAPI file-upload deploy for `hostgator` / `custom`. Adds `deploy_source: str = "dist/"` to `HostingBlock` in `lamill_toml.py` (operator-configurable per site). New `hosting.py` helpers — `_hg_upload_file` (multipart POST to `Fileman/upload_files`), `_hg_mkdir`, `_hg_rename`, `_hg_delete_dir` (all via existing `_call_hg_uapi` for GETs). Orchestrator `deploy_hg_files(row, *, lamill_toml, token, cpanel_user, sites_root, dry_run, client) -> HgDeployRow` is single-row by design (ADR-0011's per-site allowlist). Stage-then-rename atomicity: mkdir `<path>.next/` → upload all files (lazy subdir mkdirs) → rename current to `.prev/` → rename `.next/` to current → delete `.prev/`. Rollback on swap failure: rename `.prev/` back to current so prod stays up. Action vocabulary mirrors `HgApplyRow`: `would_deploy` / `deployed` / `skipped_wp` / `skipped_no_source` / `skipped_no_path` / `failed`. WP-skip when `wp_version` set on the snapshot row (resolution 11.R). CLI wired in `cli.py::_deploy_hostgator_v11n` — reads token via `apikeys.get_key("HOSTGATOR_TOKEN_<account>")`, cpanel_user via `apikeys.hg_user_for_account`, snapshot via `hosting_cache.latest_snapshot()`; new `--apply` flag flips dry-run-default → push. Third deploy verb surface; gated on **ADR-0011** (PRD originally referenced ADR-0009 but that slot was already taken; ADR-0011 establishes remote-host writes as a separate category from ADR-0003's local-FS scope). 35 new tests (4 lamill_toml `deploy_source` + 31 `test_hosting_deploy.py` + ~6 CLI integration in `test_new_deploy_dispatch.py`). |
| v11.U | ✅ | Docs sync closing v11 tier. architecture.md adds active-deploy-verb mechanism section + `HgDeployRow` schema + `deploy_source` field; CLAUDE.md + AI_AGENTS.md qualify "two write surfaces" as ADR-0003 local-FS scope (+ ADR-0011 remote-host pointer); per-phase v11.M + v11.N entries added to shipping-history.md; full v11 tier-level design block migrated from prd.md → shipping-history.md following the v10 wrap pattern; v10.G row's stale "ADR-0009" reference corrected to ADR-0011. Tier closed (read-only walker v11.A-L + active deploy v11.M-N + tier doc-sync v11.U = 15 sub-phases total). |


### v12 — adversarial audit pass + reconciliation *(new 2026-05-17 PM)*

Continuation of v8's research-module interpretive layer. GPT-4o
adversarial audit pass against `prompts/adversarial_audit_v1.md`,
`REVIEW_REQUIRED` first-class verdict when the two models disagree,
`--verify` opt-in flag, cost ledger + granular cache invalidation.
v8.E-I shipped the primary interpretive pass; v8.J shipped the audit
payload builder; v12.A onward picks up the audit arc. **See
`docs/architecture.md § 3 Mechanisms (Research module) / § 4 Schemas
(research-cluster-v2.1) / § 9 Active implementation plans / § 10
Risks` for the technical design.**

#### Phases

| # | Status | Feature |
|---|---|---|
| v12.A | ✅ | Adversarial audit prompt rendering. `audit_pass.render_audit_prompt(payload)` — loads `prompts/adversarial_audit_v1.md`, appends the audit payload JSON (built by v8.J) in a fenced block. Parallel to v8.F's `render_primary_prompt`. Renderer runs `render_prompt()` anyway as drift protection. 12 tests. |
| v12.B | ✅ | Adversarial audit response parser. `audit_pass.parse_audit(markdown) → ParsedAudit` + `AuditParseError`. Different schema from `parse_verdict`: required `### agreement_level` ∈ {full, partial, disagree}, `### confidence`, `### specific_concerns` (≥1 bullet). Optional `### counter_verdict` (only on `disagree`, split into `counter_verdict_token` + `counter_verdict_reasoning`), `### audit_self_check`. Same tolerances as parse_verdict — reuses `_split_sections` / `_parse_bullets` / `_normalize_verdict_token`. 24 tests. |
| v12.C | ✅ | Adversarial audit pass runner. `audit_pass.run_audit_pass(cluster, *, primary_verdict, operator_profile, model, timeout_s, openai_caller, api_key) → AuditPassResult`. Orchestrates build_audit_payload → render_audit_prompt → OpenAI Responses-API call → parse_audit + cost computation. Default model `gpt-4o`, override via `model=` (CLI `--audit-model` wiring is v12.E). `AuditPassError` wraps HTTP/transport/parse failures. Per-1M-token pricing table covers `gpt-4o` / `gpt-4o-mini` / `gpt-4-turbo` / `gpt-4.1` plus dated-alias prefix match; unknown models record cost=0 rather than crash. `openai_caller=` injection seam for tests. 19 tests. |
| v12.D | ✅ | Reconciliation + REVIEW_REQUIRED first-class verdict. New `reconciliation.py` module: pure logic, no I/O. `reconcile(primary, audit) → Reconciliation`. Full → primary verdict + confidence preserved, no caveats. Partial → primary verdict, confidence downgraded one notch (HIGH→MEDIUM→LOW→LOW saturates), caveats = audit.specific_concerns. Disagree → `REVIEW_REQUIRED` (new fourth verdict token), confidence LOW, caveats surfaced. Intentionally NO auto-resolution per the human-tiebreaker principle. `requires_review` convenience property. Primary + audit dataclasses preserved on the result for the v12.E renderer to show side-by-side. 20 tests. |
| v12.E | ✅ | CLI `--verify` flag + `--audit-model` override (default `gpt-4o`) wired into `new validate` orchestrator. New `_run_audit_pass_and_reconcile()` helper runs after primary pass; new `_render_reconciliation_block()` renders below the primary block (full/partial/disagree shapes; REVIEW_REQUIRED in magenta to distinguish from red NO-GO). Same-model rejection: errors when `--audit-model X` matches the primary's `model_id`. Cache-aware: `from_cache + audit` short-circuits the audit on subsequent runs. Persists `audit` + `audit_pass_meta` + `reconciliation` blocks into the cluster snapshot. 17 tests. |
| v12.F | ✅ | Polish — cost ledger + `verify_by_default` + granular cache invalidation. (a) `costs` block on the cluster snapshot — `{primary_usd, audit_usd, total_usd, currency}` — populated idempotently by `_update_cost_summary(payload)` after each pass writes its meta. Render-footer shows breakdown when both passes contributed; omitted on zero-cost / old snapshots. (b) `verify_by_default` field on `OperatorProfile` (loaded from `lamill.toml [operator]`); new `--no-verify` CLI flag overrides for a single run. `effective_verify = (verify or profile.verify_by_default) and not no_verify`. (c) New `--invalidate {none, interpretive, audit, all}` CLI flag; granular per-pass cache short-circuit on a cached cluster. `--no-cache` (boolean) still bypasses the SerpAPI cluster cache wholesale. 30 tests. |
| v12.G | ✅ | Docs sync — closes v12 tier. Migrated v12 tier-level design notes (problem, goals, non-goals, user journey, resolved 12.A-J open questions, effort+approval) from `prd.md` to `docs/shipping-history.md § v12` following the v10 + v11 wrap pattern. Added per-phase entries in `shipping-history.md` for v12.A (fleshed out from placeholder) and v12.B/C/D/E/F (new). Updated `architecture.md § 3 Mechanisms (Research module)` with the v12.A-G end-state (cost notes, `--invalidate` semantics, REVIEW_REQUIRED dispatch, audit-failure semantics). Rewrote `architecture.md § 4 Schemas` cluster-snapshot block to reflect the actual field shape that shipped (`primary_verdict` + `primary_pass_meta` + `audit` + `audit_pass_meta` + `reconciliation` + `costs`) — replaced the v2.1 prediction with the as-shipped additive schema. Added `lamill new validate --verify` capability line to `AI_AGENTS.md § Current capabilities`. Doc-only. |

*Tier-level design notes (problem statement, goals, non-goals, user
journey scenarios, resolved 12.A-J open questions, effort, approval)
migrated to `docs/shipping-history.md § v12 — adversarial audit pass
+ reconciliation` on 2026-05-19 as part of v12.G — same pattern as
v10 + v11 wraps.*
v8.D shipped 2026-05-15; v8.E-J shipped 2026-05-16/17 (full primary
interpretive pass + audit payload builder); v12.A shipped 2026-05-17.

### v13 — per-project GSC diagnostics *(retheme 2026-05-20; was "analytical roll-ups"; v13.A absorbed by v16.D (fleet rollup; was --trend pre-v16-reshape 2026-05-20); old v13.B `project list` roll-up + draft GSC-ownership-conformance retheme both dropped 2026-05-20; old v13.C moved to v15.F)*

Diagnostics drill-down for `lamill project seo <domain>`. When
`fleet focus` flags "GSC: sitemap parse errors (4)" or "Stale CF
edge cache" for a site, today there's no command to see *what
specifically* is broken — operator must open the GSC web UI.
v13 closes that loop: `project seo <domain>` becomes a one-shot
diagnostics view by default (no flag), itemizing sitemap parse
errors, manual actions, mobile usability, and per-URL coverage
failures with actionable hints.

This is the **diagnostics** angle on `project seo`. Distinct from
v16's **analytics** angle (impressions / clicks / position /
trend / opportunities — what's working). Both live on the same
command; v13's content is the new no-flag default, v16's
content is composed in via section flags (`--queries`, `--pages`,
`--trend`, …).

Behavior change: today's `project seo <domain>` renders only a
1-row 28-day aggregate. After v13.B, the aggregate stays as a
header line above the new diagnostics block. Backwards-
incompatible for any consumer that scraped the 1-row output —
but scripts that scraped the 1-row output will need to adapt (a future `--json` mode would be a clean answer; not in v16 scope).

**Kickoff gate.** Before starting `v13.B`, re-validate the plan
against existing GSC infrastructure (auth scope, cache shape) +
what `fleet focus`'s existing sitemap-error detector reports
(don't duplicate; rendering should be consistent across the two
surfaces).

#### Phases

| # | Status | Feature |
|---|---|---|
| v13.A | ✅ *(absorbed by v16.D 2026-05-19; v16.D subsequently reshaped 2026-05-20 from `--trend` section flag to fleet rollup)* | GSC trend correlation — the persisted `data/gsc/` snapshots + w/w delta computation feed into v16.D's fleet-aggregated `W/w Δimp` column on `fleet dashboard`. Per-property trend rendering dropped in v16's 2026-05-20 reshape (GSC UI does single-property trend well). |
| v13.B | ✅ | Per-project GSC diagnostics shipped as the new `project seo <domain>` default. New module `src/portfolio/project_seo_diagnostics.py` — `ProjectSeoDiagnostics` dataclass + `build_diagnostics(domain, *, top_n=10)` orchestrator + `fetch_sitemap_details()` (GSC Sitemaps API per-sitemap status/errors/warnings/last-fetch) + `fetch_coverage_details()` (top-N URLs from live sitemap → URL Inspection API per URL via existing `gsc_recrawl.inspect_one_url`). Hardcoded `_COVERAGE_HINTS` mapping by coverage_state ({crawled_not_indexed, discovered_not_indexed, not_found_404, redirect_error, server_error, blocked_by_robots, soft_404}) — deterministic, no LLM cost. Sitemap-error hints reference `project fix --apply` for CF-cache clearing. New per-domain cache `src/portfolio/gsc_detail_cache.py` writing `data/gsc/<domain>/<UTC-today>.json` (24h TTL, mirrors `hosting_cache` shape with per-domain subdirs). Manual actions + security issues NOT shipped — no public GSC API; mobile usability folded inline with per-URL coverage detail (from `urlInspection.mobileUsabilityResult`). Render block `_render_project_seo_diagnostics()` in `cli.py` — sitemap status cascade (OK / WARN / PENDING / ERROR) with glyph+color; coverage rows with truncate-middle URL formatting; hints with severity-colored bullets; supports both dataclass and dict-from-cache shapes. 33 tests including consistency predicate test (focus's sitemap-error detector and v13.B's per-sitemap ERROR status fire on the same condition). |

#### Design notes

**Sample output.**

```text
$ lamill project seo homeloom.app

  Property: https://homeloom.app/  ·  Verified ✓  ·  Last fetch: 2026-05-19
  28-day totals: 466 imp · 12 clicks · 2.6% CTR · pos 16.5

  📋 Sitemaps (3 submitted)
    ✓ /sitemap.xml          OK     · 47 URLs · 47 indexed · fetched 1d ago
    ✗ /sitemap-pages.xml    ERROR  · "Unparseable XML at line 14" · last OK 12d ago
    ⚠ /sitemap-blog.xml     WARN   · 12 URLs · 8 indexed · 4 crawled-not-indexed

  🚨 Manual actions: none
  📱 Mobile usability: 47 of 47 URLs pass

  📊 Coverage (47 of 51 submitted URLs indexed — 92%)
    ✗ /about                crawled-not-indexed       (last crawled 3d ago)
    ✗ /pricing              discovered-not-indexed
    ✗ /docs/old-guide       404-not-found
    ✗ /api/v1               redirect-error

  💡 Hints
    · /sitemap-pages.xml parse error → re-deploy with valid XML; current
      build is probably serving a stale prerender. Run
      `lamill project fix homeloom.app --apply` to clear CF edge cache.
    · /about crawled-not-indexed → likely thin content; expand to ≥300
      words or remove from sitemap.

  Run with --queries · --pages · --trend · --opportunities for analytics (v16)
```

**Why no flag.** The operator wants diagnostics surfaced
unconditionally when running `project seo <domain>`. Hiding them
behind a `--diagnose` flag would defeat the workflow — `fleet
focus` flags a site, operator runs `project seo <site>`,
diagnostics must be there. Flag-gating would be one more thing to
remember.

**Relationship to other GSC tiers.**
| Tier | Angle | Surface |
|---|---|---|
| v5.D | Runtime live SEO probe | `project seo` 1-row aggregate (today) |
| **v13** | **Diagnostics (what's broken)** | **`project seo` default block** |
| v16.C | Per-URL index conformance (binary check) | `project check`, `project seo` |
| v16.D | Fleet-level GSC rollup (coverage / crawl errors / opportunity counts) | `fleet dashboard` + `fleet seo --detail` |
| ~~v23~~ | ~~Fleet-level sitemap status~~ | *Dropped 2026-05-22 — pre-empted by v13.B + v16.C + v16.D; see § v23 placeholder for the audit.* |

Some overlap with v16.C (URL Inspection coverage) — the v13.B kickoff
gate validated that v16.C wouldn't prematurely commit to the same
Sitemaps API wrapper. v13.B's `fetch_sitemap_details()` is the
shipped wrap; v16.C reuses the same `gsc.py` OAuth plumbing. v23
turned out to be redundant — see the v23 placeholder.

**Open questions** (resolved at v13.B kickoff):
| # | Question |
|---|---|
| 13.A | Cap on per-URL coverage detail — top 10 / 25 / all submitted URLs? Default 10 (matches v16.C's planned default). |
| 13.B | Hints — hardcoded mapping by error type vs LLM-generated per finding? Hardcoded first (deterministic, no LLM cost); LLM-generated could be a v13.B+ polish. |
| 13.C | Domain has no GSC property — show "not registered" hint + suggest manual setup vs error out? Show hint; defer auto-registration to a future tier (the old v13 GSC-ownership theme is parked for revisit). |
| 13.D | `fleet focus` ↔ `project seo` consistency — when focus says "GSC: sitemap parse errors (4)", the diagnostics block should show those exact 4 errors. Wire the focus detector to the same sitemap-API call (or shared cache) so the counts match. |

### v14 — CLI rethink after drift *(new 2026-05-20)*

The v7.A scope-first design locked the CLI shape on 2026-05-10.
v8-v13 added nodes opportunistically without re-validating against
that design. v14 is the audit + re-alignment pass — not a re-write,
a deliberate re-validation of which nodes earn their slot, which
need to move, and which can fold into a peer.

**Kickoff gate.** `v14.A` planning catalogs the drift, locks the
target tree, and decides the cutover style before any code moves.

#### Phases

| # | Status | Feature |
|---|---|---|
| v14.A | ✅ | **Kickoff planning.** Locked the target CLI tree from the 2026-05-20 design pass. Resolved still-open items: (a) verb trim under `settings deploy` — `set`/`show` (drop the redundant `-deploy` suffix), (b) `set-launched` stays under `settings deploy` despite the mild lifecycle-vs-deploy semantic mismatch (revisit if a 2nd lifecycle verb appears — then split into `settings lifecycle`), (c) **hard cutover** — no deprecation aliases (operator's own tool, no third-party consumers, daily-driver muscle memory will adjust in days). See `#### Design notes` for the locked tree and the migration map. |
| v14.B | ✅ | **Apply renames + namespace moves (hard cutover).** Wired the locked target tree into `cli.py` — `new suggest`→`new domain`, `new research`→`new validate`, fold `fleet info summary`/`expiring` into flags on `fleet domains`, rename `fleet info cleanup`→`fleet sync` (promoted out of `info` since it writes), delete the `fleet info` typer, rename `settings project`→`settings deploy`, trim its verbs to `set`/`show`/`set-launched`. No deprecation aliases — old paths return typer's standard "no such command" error. Full code-side sweep: `cli.py` + `menu.py` (CmdSpec entries + group preamble) + every test referencing an old command path + `project_deploy.py` / `bootstrap.py` / `diagnose.py` + check messages (CHECK_058 / CHECK_143) — 28 files touched. Suite stayed at 2251 / 1. |
| v14.C | ✅ | **Docs sync.** Rewrote `architecture.md § Projected CLI surface` with the v14.B-shipped tree + planned-by-phase annotations. Marked the v7.A locked-target-shape section in `CLAUDE.md` as superseded (preserved as archeology). Updated `AI_AGENTS.md` capability lines + usage examples. Migrated v14 design notes from `prd.md` to `shipping-history.md § v14`. Phase-table rows in `prd.md` updated to reflect new names where they describe planned/active work; historical entries (v7.A, v8.A, v10.B) annotated rather than rewritten. Doc-only. |

*Tier-level design notes (locked target tree, migration map, deliberate keeps, parked items, resolved open questions) migrated to `docs/shipping-history.md § v14 — CLI rethink after drift` 2026-05-20 as part of v14.C — same pattern as v10 + v11 + v12 wraps.*

### v15 — deploy verification + DNS/translation automation ✅ *(renumbered 2026-05-17 PM; deprioritized; absorbed v13.C 2026-05-20 then dropped same day; renumbered 2026-05-20, was v14; v15.F LLM content seeding dropped 2026-05-20 per `§ 2 Non-goals` audit — automating content bypasses the operator's scarce-hours scaling lever; new v15.B inserted 2026-05-20 for `project hosting` CLI symmetry, bumped v15.B-E → v15.C-F; **v15.A-F tier complete 2026-05-20**; **v15.G + v15.H + v15.I + v15.J added + shipped 2026-05-20** — bootstrap stack-translation + `new deploy` end-to-end automation via Pages-API per ADR-0012 and Astro-only stack policy per ADR-0013; **v15.K-R added + shipped 2026-05-20** during `agesdk.dev` real-world testing — resilience + budget + tooling + decoupled translation + scope probe + env-first token + Workers Services + GET-then-PUT + pain removal; **v15.S added + shipped 2026-05-21** — translate output quality fixes from `disclosur.dev` port run; **v15.T added + shipped 2026-06-08** — file-activity progress feed on `project translate` after the verb sat on a silent prompt during `mspproof.com`'s port)*

Build-time stamping convention + HEAD vs deployed SHA + Pages/Vercel
API integration (v15.C-F — original tier scope; heavy overlap with
v11's `fleet hosting`; revisit at v15.A kickoff). New v15.B inserted
2026-05-20 to restore CLI symmetry — `fleet hosting --only <domain>`
is a fleet verb pretending to be per-project; `project hosting
<domain>` makes the symmetry explicit (`project check ↔ fleet check`,
`project seo ↔ fleet seo`, `project fix ↔ fleet fix`, `project
hosting ↔ fleet hosting`). The previously-parked LLM content seeding
sub-phase (briefly v15.F, originally v13.C) was dropped 2026-05-20 —
automating starter content bypasses the operator's scarce-hours
scaling lever (per § 2 Non-goals: content is where operator time
goes; this tool automates the parts that don't scale, not the parts
that do).

#### Phases

| # | Status | Feature |
|---|---|---|
| v15.A | ✅ | **Kickoff planning.** Locked four decisions 2026-05-20: (a) `project hosting <domain>` uses **vertical-sections layout** (matches v13.B's `project seo` GSC-diagnostics pattern; sections grow incrementally as v15.D + v15.E land). (b) v15.E `last-build-success` **folds into the existing `fleet hosting` walker** — surface as a new `Last build` column on `fleet hosting` + matching row on `project hosting`; no new platform-API infra. CF Pages + Vercel deployment-list endpoints already return this state; CF Workers and HostGator render `—` (no build concept). (c) v15.F ships **both** `--refresh` (live Porkbun pull; GoDaddy/Namecheap deferred until account-API setup) and `--watch` (filesystem watcher on `data/domains/*.csv`) on `fleet sync`. (d) Sequential execution A→B→C→D→E→F. See `#### Design notes` for the locked `project hosting` mockup. |
| v15.B | ✅ | **CLI symmetry — `project hosting <domain>`** (new verb) + **drop `fleet hosting --only`** (hard cutover, matching v14.B posture). Single-domain view of the existing fleet-hosting probe data, rendered as vertical sections: Property / Account / branch header · 📦 Deploy · 📌 Domains. Sections 📋 Freshness (v15.D) + 🔧 Build (v15.E) layer in as later phases land. New module `src/portfolio/project_hosting_render.py` (modeled after v13.B's `project_seo` diagnostics renderer). `_project_hosting_impl` helper extracts the single-domain probe out of `_fleet_hosting_impl` (which loses its `only_domain` parameter entirely — hard cutover). Becomes the surface for v15.D + v15.E — both signals are per-site and belong on `project hosting`, not on `project diagnose` (diagnose = "what's broken"; hosting = "what's the state"). 10 new tests (happy path · JSON · unknown domain · case-insensitive lookup · cache reuse · `--refresh` triggers single-domain probe · stale snapshot fallback · no-fleet-snapshot-clobber invariant · conflict rendering · `--only` hard-cutover guard). Suite 2251 → 2261. |
| v15.C | ✅ | Build-time stamping. Convention: every sites/* project's Vite build writes `dist/version.json` containing `{schema:1, commit, built_at}`. Generation lives in `~/work/projects/builder/vite-version-stamp.ts` (canonical reference; sites inline a copy in their `vite.config.{ts,js,mjs}` so CF Pages / Vercel deploy environments can run it). Commit-SHA resolution: native git → `CF_PAGES_COMMIT_SHA` → `VERCEL_GIT_COMMIT_SHA` → `GITHUB_SHA` → literal `"unknown"`. New conformance check `CHECK_144 has-version-stamp` (deploy category, warn severity) fetches `<live_url>/version.json` and validates shape — fails on 404 / non-200 / non-JSON / missing required fields; warns on network errors (matches v090 posture). 14 new tests; suite 2261 → 2275. Per-site rollout (updating each site's `vite.config` + redeploying) is operational work that follows the convention; not gated on this commit. |
| v15.D | ✅ | HEAD vs deployed. New shared `src/portfolio/version_stamp.py` owns `/version.json` fetch + parse + HEAD-vs-live comparison (refactored CHECK_144 to use it). New conformance check **CHECK_145 `deploy-fresh`** (deploy/warn) — passes when local HEAD matches live commit, fails on drift with a "push + redeploy" hint, warns when one side undetermined. `_project_hosting_impl` fetches freshness data and passes to renderer; `render_project_hosting` gains a 📋 Freshness section between Deploy and Domains (omitted when freshness unavailable). 8 new tests on CHECK_145; suite 2275 → 2283. |
| v15.E | ✅ | Build status. New conformance check **CHECK_146 `last-build-success`** (deploy/warn) — reads the operator's `fleet hosting` cache and surfaces the `latest_deploy_status` per-project. Passes on READY/SUCCESS/ACTIVE; fails on ERROR/CANCELED with consecutive-failures count; warns when in-flight / no snapshot / CFW or HG provider (no build pipeline). Folded purely into the existing snapshot; no new platform-API infra per v15.A. **No new `Last build` column on `fleet hosting`** — the existing `Deploy state` + `Last Success` + `Failures` columns already surface the same signal; adding a column would be redundant. **No new 🔧 Build section on `project hosting <domain>`** — same reasoning; the existing 📦 Deploy block already shows status/when/failures. Operator can revisit if a dedicated framing proves valuable. 9 new tests on CHECK_146; suite 2283 → 2292. |
| v15.F | ✅ | Domain-list refresh tooling. `lamill fleet sync` gains two flags: `--refresh` (pulls live Porkbun owned-domain list via the API, writes `data/domains/porkbun.csv`, then runs the existing CSV merge) and `--watch` (polls `data/domains/*.csv` mtimes at `--interval` seconds, re-runs merge on any change, Ctrl-C exits — no `watchdog` dep, mtime polling is good enough for the CSV-edit cadence). GoDaddy/Namecheap deferred until those registrars' account-API setup lands. New `src/portfolio/porkbun_list.py` module wraps `domain/listAll` (handles missing creds / network / non-200 / non-SUCCESS / shape errors via typed `PorkbunListError`). 11 new tests on porkbun_list (watch loop is integration-tested manually); suite 2292 → 2303. |
| v15.G | ✅ | **Kickoff planning** for the v15.G-J extension. Locked six decisions 2026-05-20: (a) cf-workers becomes the bootstrap default (was cf-pages); (b) Astro+Vite is the only supported `sites/*` stack — non-Astro `--git-url` repos translated via Claude subprocess (see ADR-0013); (c) `lamill new deploy` is the single entry point for the entire deploy lifecycle — no new commands, no `wrangler deploy` calls; uses git-integrated CF Pages-API for all CF deploys (see ADR-0012); (d) `agesdk.dev` nuked + re-bootstrapped blank Astro; (e) existing 5 cf-pages sites + airsucks.com left as legacy (no migration); (f) Lovable workflow: operator pushes Lovable to prefer Astro exports going forward. Two ADRs written (0012 + 0013). API endpoints pre-verified against current CF + GitHub + Porkbun docs to avoid course-correction during code. Doc-only phase. |
| v15.H | ✅ | **Bootstrap stack normalization via Claude subprocess.** New module `src/portfolio/stack_translate.py` — `detect_stack(genai_dir)` returns one of `{astro, vite-react, tanstack-start, nextjs, sveltekit, unknown}` by inspecting `package.json` deps + presence of config files (`astro.config.{mjs,ts}`, `next.config.*`, `svelte.config.*`, `wrangler.jsonc` + `src/server.ts` pattern). `translate_to_astro(project_dir, *, detection)` spawns `claude` CLI (same Tier-2-fixer subprocess pattern as ADR-0006) with a translation prompt — read genai source, emit equivalent Astro+Vite project at root, drop framework-specific server code with `TODO:` markers, preserve pages/components/copy/styles. `validate_translation(project_dir)` runs basic shape checks (package.json mentions `astro`; `astro.config.*` exists; no `tanstack`/`next`/`@sveltejs` deps remain; no `wrangler.jsonc` at root — that's v15.I's territory) and bails with `StackTranslationError` on failure. Hooked into `bootstrap.py` `--from-genai` / `--git-url` flow between `_clone_to_genai()` and `_copy_from_genai()`. 26 new tests (12 detector + 9 validator + 5 orchestration). **Known issue (bugs.md 2026-05-20):** default `$0.50` budget cap is too low for real-world TanStack→Astro translations; operator's `agesdk.dev` hit `error_max_budget_usd` after 22 turns / $0.524. v15.K candidate: bump default + add `--budget` flag. |
| v15.I | ✅ | **`new deploy` end-to-end automation (git-integrated, no wrangler).** Replaced `_deploy_cf_pages_v3c()` and `_deploy_cf_workers()` with one unified `_deploy_cf_unified()` orchestrator routing both `platform ∈ {cf-pages, cf-workers}` through the same git-integrated CF Pages-API pipeline (the old functions were left as dead code at v15.I ship time, then removed in v15.K's cleanup pass — see `## Phases` v15.K row for the deletion record). New `src/portfolio/gh_repo.py` (GitHub REST API primary via `GITHUB_TOKEN`; `gh` CLI fallback; `POST /user/repos` for create + `GET /repos/{owner}/{repo}` for idempotency probe). New `src/portfolio/porkbun_dns.py` (`get_porkbun_ns` + `update_porkbun_ns` — get-then-update idempotency, no blind retry). Extended `src/portfolio/cloudflare.py` with `ensure_zone(domain)`, `get_pages_project(name)`, `create_pages_project_with_git(name, ..., source.type=github)`, `attach_pages_custom_domain(project, hostname)` (GET-then-POST against project.domains[]), `latest_deployment_status(name)` + `poll_build(name, timeout_s=300)`. Bootstrap default platform flipped to `cf-workers`. Pipeline is idempotent at every step: each step probes existing state and prints `✓ exists, skipping` / `✓ created` / `↷ warn-skipped: <reason>` / `✗ <error>`. Honors `--dry-run` (plan + skip writes) + new `--yes` flag (auto-confirm NS update). Pre-flight detects missing CF GitHub App installation (operator-only one-time dashboard step) and surfaces with explicit dashboard link. 48 new tests across `gh_repo` (20) + `porkbun_dns` (12) + `cloudflare_v15i` (16). All HTTP stubbed via `httpx.MockTransport`; subprocess stubbed via `MagicMock`. |
| v15.J | ✅ | **Docs sync wrap** — closes v15.G-J. Marked v15.G/H/I/J as ✅ in prd; added `docs/shipping-history.md § v15.G-J addendum`. Architecture.md + AI_AGENTS.md + decisions/README.md were already updated in v15.G's doc-plan commit (`ad8739d`). 4 obsolete `test_new_deploy_dispatch.py` tests removed (the cf-pages-shells-to-v3c and cf-workers-shells-to-wrangler tests verify behavior intentionally changed in v15.I); 2 replacement tests added that verify both platforms route through `_deploy_cf_unified()`. Doc-only; suite stays at v15.I's final count + the dispatch-test delta. |
| v15.S | ✅ | **Translate output quality — 4 sub-fixes** triggered by operator's `disclosur.dev` real-world port-to-Astro run 2026-05-20. The v15.M port verb (`lamill project translate`) succeeded and validator passed, but the operator hit three different runtime failures in the resulting site: (a) Vite couldn't resolve `@import "tailwindcss"` from `src/styles/globals.css` — Claude faithfully ported the v4 Tailwind import but didn't add `tailwindcss` / `@tailwindcss/vite` to `package.json`; (b) Astro dev server emitted `Unsupported file type` warnings on three `*.astro.tmp.<pid>.<hex>` files in `src/pages/dashboard/` — Claude's atomic-write artifacts that didn't get cleaned up; (c) `pnpm install` blocked the `esbuild` + `sharp` build scripts despite the parent `sites/pnpm-workspace.yaml` listing them in `onlyBuiltDependencies` — pnpm v11's interactive `approve-builds` flow had silently written a local stub `pnpm-workspace.yaml` with `allowBuilds: set this to true or false` placeholders that overrode the parent. Per `feedback_fix_pipeline_not_siblings`, all four fixes land in `src/portfolio/stack_translate.py`, never in the sibling. **Fix 1 — validator dep-import consistency.** New `_detect_tailwind_usage(src_dir)` scans `src/**/*.css|scss|sass|pcss` for `@import "tailwindcss"` (v4) and `@tailwind <base\|components\|utilities>` (v3); `validate_translation` rejects when either pattern fires without matching `tailwindcss` in deps (and additionally requires `@tailwindcss/vite` for v4). Catches both bootstrap (`translate_to_astro`) and port (`port_to_astro`) — both call the same validator. **Fix 2 — tmp-file sweep.** New `sweep_tmp_artifacts(project_dir)` regex-matches `\.tmp\.\d+\.[0-9a-f]+$` and unlinks under project root, skipping `node_modules`, `genai`, `.git`, `dist`, `.astro`. Wired into both `translate_to_astro` and `port_to_astro` after `run_claude` returns (cleans up on failure too). **Fix 3 — translation prompt CSS toolchain section.** Both `_build_translation_prompt` and `_build_port_prompt` now have explicit instructions to port `tailwindcss` / `@tailwindcss/vite` / `tailwind-merge` / `clsx` / `class-variance-authority` / `postcss` / `autoprefixer` / `sass`-family deps from `genai/package.json` to target + wire the matching Vite plugin into `astro.config.mjs`. Port prompt's old `"Do NOT touch package.json"` constraint relaxed to `"you MAY (and often must)"` for CSS toolchain additions. **Fix 4 — pre-seed pnpm-workspace.yaml.** New `write_pnpm_workspace_yaml(project_dir)` writes `onlyBuiltDependencies: [esbuild, sharp]` to `<project>/pnpm-workspace.yaml` so pnpm never enters the interactive flow. Idempotent — preserves operator-customized files; only overwrites pnpm's placeholder stub (detected by `"set this to true or false"` substring). Called from both translation paths after the tmp-sweep. 13 new tests in `tests/test_v15s_translate_quality.py` (5 validator + 3 sweep + 2 prompt + 3 pnpm-workspace). Suite 2492 → 2505. |
| v15.R | ✅ | **Operator pain removal — DNS auto-cleanup + per-step dashboard URLs + Porkbun pre-check.** Triggered by operator's `agesdk.dev` real-world session 2026-05-20 where every CF write step required a dashboard click + the DNS conflict at Workers attach forced manual deletion of 4 records. v15.R bundles 4 automations: (1) **Auto-purge conflicting DNS** — new `cloudflare.purge_conflicting_root_records(zone_id, domain)` lists `/zones/{id}/dns_records` and DELETEs A/AAAA/CNAME records on root + `*.domain` + `www.domain` (the patterns CF's "Connect a domain" auto-populates as parking placeholders). Inserted as Step 5.5 between project detect (Step 5) and custom domain attach (Step 6) when `cf_surface == "workers"`. Token's existing DNS:Edit zone-scope is sufficient. (2) **Step 6 explicit dashboard URL on 403** — surfaces the exact `https://dash.cloudflare.com/{cf_account}/workers/services/view/{slug}/production/domains` URL + numbered steps (+ Add → Custom Domain → enter domain → Save) when PUT /workers/domains 403s. (3) **Step 3 explicit dashboard URL on zone 403** — surfaces "+ Add → Connect a domain → enter domain → Free plan" steps. (4) **Step 5 explicit dashboard URL on project 403** — Workers & Pages → + Add → Workers → Connect to Git with each numbered substep (authorize GitHub App, select repo, project name=slug, prod branch=main, build command=pnpm run build, output=dist). (5) **Step 0 Porkbun per-domain access pre-check** — when registrar=porkbun, calls `get_porkbun_ns` and catches `API_ACCESS_DISABLED`; surfaces porkbun.com/account/domains URL with toggle instructions, exits 2 cleanly instead of failing mid-pipeline at Step 4. New `cloudflare.DnsRecord` dataclass + `list_dns_records` + `delete_dns_record` helpers. 4 new tests on the DNS helpers (list / delete / purge happy + skip-clean-zone). Suite 2488 → 2492. |
| v15.Q | ✅ | **GET-then-PUT idempotency on Workers custom domain attach.** v15.P's `attach_workers_custom_domain` did a blind PUT. Operator's real-world testing 2026-05-20 showed PUT 403ing for tokens with `Workers Scripts:Edit` despite that being the documented permission. Pre-existing mappings (cricketfansite, voltloop) likely added via dashboard (no API write needed). v15.Q has the helper do `GET /workers/domains` first; if the (hostname, service) pair is already in the list → skip PUT → return False ("already attached"). Lets operators attach custom domains via dashboard, then re-run `lamill new deploy` to verify state without the 403. Matches v15.I's `attach_pages_custom_domain` GET-then-POST pattern. 1 new test covering the skip-PUT-when-attached path. |
| v15.P | ✅ | **Workers Services API support — Pages-vs-Workers auto-dispatch in deploy pipeline.** Operator's `agesdk.dev` real-world deploy 2026-05-20 succeeded at Steps 0-4 but failed at Step 5 with `POST /pages/projects/agesdk → 403 Authentication error`. Diagnosis: CF unified Workers & Pages in 2025 but the APIs are still separate. CF's dashboard "+ Add → Pages → Connect to Git" creates a **Workers Service** (not a Pages Project) — operator's entire fleet (10 sites: agesdk, homeloop, airsucks, cricketfansite, voltloop, kwizicle, donready, isitholiday, lamillio, newiniot) is on the Workers Services API surface. v15.I's Pages-API-only pipeline was wrong for this fleet. v15.P adds dual-surface routing: Step 5 probes Pages first via `get_pages_project`, then Workers via new `cloudflare.get_workers_service(name)` (GET `/accounts/{id}/workers/services/{name}`). When Workers detected, `cf_surface = "workers"` carries through Step 6+. Step 6 dispatches: Pages uses `attach_pages_custom_domain` (existing); Workers uses new `attach_workers_custom_domain(service, hostname, zone_id)` via `PUT /accounts/{id}/workers/domains`. Step 7 skips for Workers (Workers Builds API is dashboard-only as of Jan 2026 per CF docs; surface the dashboard URL for build watching). Step 8 unchanged. Workers Services *create* still requires CF dashboard (no public API for git-integrated create — explicitly documented as an open feature request `cloudflare/workers-sdk#12058`); pipeline surfaces this as an actionable error if neither Pages nor Workers detected + create attempt fails. 4 new tests on the helpers (get/attach happy paths + 403 + 404). |
| v15.O | ✅ | **Env-first CF token lookup hotfix.** Operator's v15.N retry 2026-05-20 still failed with Pages:403 / Account:403 despite the token clearly having the required permissions in CF's dashboard. Diagnosis: two CF token storage locations had diverged — `portfolio.env` `CF_API_TOKEN` had the NEW token with Pages:Edit (set via `lamill settings apikeys set`), but `cloudflare._read_token()` was reading the LEGACY file at `~/.config/portfolio/cloudflare/token` (the OLD token without Pages:Edit, leftover from CHECK_057's pre-apikeys cache-purge setup). v15.O makes `_read_token()` env-first: try `apikeys.get_key("CF_API_TOKEN")` first, fall back to the legacy file for backward compat. Updated error message points operators at `lamill settings apikeys set CF_API_TOKEN` (canonical since v15.I) instead of the file. Test fixtures stub `apikeys.get_key` to control env-vs-file priority; added 2 new tests (env wins / file fallback). |
| v15.N | ✅ | **Pre-flight CF token scope probe.** Operator's `agesdk.dev` real-world deploy 2026-05-20 failed at step 3 (CF zone create) with HTTP 403: "Requires permission com.cloudflare.api.account.zone.create". The pipeline had already created the GH repo + pushed origin/main by then — partial state. v15.N adds a read-only scope probe at Step 0 that catches under-scoped tokens BEFORE any GitHub state is mutated. New `cloudflare.probe_token_scopes(account_id)` runs three GETs (`/user/tokens/verify` · `/accounts/{id}/pages/projects?per_page=1` · `/zones?per_page=1` · `/accounts/{id}`) and returns a `TokenScopeReport` with a `missing` list of operator-actionable permission names. Read-side failure implies Edit-side failure too (CF's Edit ⊇ Read hierarchy). `_deploy_cf_unified` Step 0 surfaces missing scopes with the dashboard URL + "edit token → add permissions → save" instructions, then exits 2. 4 new tests on the probe (all-ok / Pages-403 / invalid-token / Zone-403). |
| v15.M | ✅ | **Decoupled translation — `lamill project translate <domain>` verb** (operator-triggered, separate from bootstrap). `lamill new bootstrap <domain> --git-url <url>` for non-Astro sources now defers translation by default — scaffolds blank Astro+Vite at root via existing `ASTRO_FILES` template, leaves `genai/` untouched as untranslated reference, writes `.lamill-translation-pending` marker file with source-stack signals. Bootstrap completes in seconds. New `lamill project translate <domain>` verb runs the Claude-driven port from `genai/` into the existing scaffold via `port_to_astro()` (smaller-delta prompt than v15.H from-scratch translation). Default budget $5.00, timeout 30min — both configurable via `--budget` / `--timeout` flags. Marker file consumed on success; preserved on failure for retry. New `--translate-now` flag on `new bootstrap` preserves the v15.H synchronous behavior for operators who want it (or tests that mock Claude). v15.H "no `wrangler.jsonc`" validator check removed — bootstrap legitimately writes one via CF safety fixes. 9 new tests on `test_v15m_decoupled_translation.py` (deferred path produces marker · `--translate-now` invokes synchronous · Astro source still direct-copies · `project translate` exit codes for missing project / missing genai / missing marker / port failure / validator failure / happy path consumes marker). Triggered by operator's 2026-05-20 test session: agesdk.dev's TanStack→Astro translation kept timing out at 5min even with $5 budget — Claude can't write much under tight time pressure. Decoupling separates the slow operation from the critical bootstrap path; operator can background it (`lamill project translate agesdk.dev &`). |
| v15.L | ✅ | **Hotfix — translation needs Write + Bash tools.** Operator's v15.K retry on `agesdk.dev` succeeded past the budget cap but Claude couldn't actually CREATE the Astro+Vite scaffolding because `run_claude()` restricted to the Tier-2-fixer toolset (`Read Edit Glob Grep` — no Write, no Bash). v15.L extends `run_claude()` with an `allowed_tools=` parameter (default keeps existing behavior for every Tier-2 fixer; backward-compatible). v15.H's `translate_to_astro()` now passes `"Read Write Edit Glob Grep Bash"` so Claude can create new files at project root + `mkdir src/pages/`. No new tests — existing v15.H tests mock `run_claude` so they don't exercise the toolset; a real-Claude integration test would have caught this but isn't part of the default suite. |
| v15.T | ✅ | **File-activity progress feed for `project translate`** — triggered by operator friction 2026-06-08: `lamill project translate mspproof.com` sat on a silent prompt for 1m24s because the port is one fully-buffered `claude` subprocess (`run_claude` → `subprocess.run(capture_output=True)` — nothing reaches the terminal until it exits). Presentation-only fix in `cli.py`; `port_to_astro` / `run_claude` untouched (the shared subprocess primitive the Tier-2 fixers also use stays byte-identical). A daemon thread polls three output buckets (`src/pages/`, `src/components/`, `public/`) for files modified at/after the run start (skipping the `.tmp` atomic-write artifacts `sweep_tmp_artifacts` later cleans, so the tally doesn't flicker) and drives a `rich` `console.status` spinner: `⠋ Porting mspproof.com… 1m24s · 7 files written · pages 3 · components 4 · public 0`. Teardown via a `threading.Event` + `join(timeout=2.0)` in a `finally`, so a failed/raised port still tears the thread down. Spinner gated on `console.is_terminal` (degrades to a no-op `nullcontext` on piped/CI output — the port runs identically). Success line folds in the final tally: `✓ Port complete. 23 files written in 6m12s · Cost: $1.20`. No real percentage bar (no known total) and no live cost (spend is only known post-exit; that needs the streaming `--output-format stream-json` path — deferred). New helpers `_fmt_elapsed` / `_count_recent_files` / `_port_progress_counts` / `_watch_port_progress` + `_PORT_PROGRESS_BUCKETS` in `cli.py`. ~75 lines, one file, no new dependency (`rich` + `threading` already in). |
| v15.K | ✅ | **Resilience pass — rollback + budget + dead-code cleanup** (bundled Option A per 2026-05-20 plan). 5 sub-items: (a) **Transactional rollback** — `bootstrap()` wraps the body in try/except after `project_dir.mkdir`; on any exception, removes project_dir via `_rollback_project_dir(project_dir)` and re-raises. Pre-existing dirs detected at pre-flight (raise BootstrapError "already exists") fire BEFORE the dir-tracker flips so they don't trigger rollback. (b) **PermissionError handling** — `_rollback_project_dir` catches PermissionError (Docker-owned files under `genai/node_modules/`), retries with `ignore_errors=True`, warns operator with Docker-cleanup-inside-container hint. (c) **Translation budget bump** — `_DEFAULT_BUDGET_USD` raised from $0.50 → $2.00 after operator's `agesdk.dev` hit `error_max_budget_usd` at $0.524. (d) **`--budget USD` flag** on `new bootstrap` — flows through `bootstrap(translation_budget_usd=...)` → `translate_to_astro(budget_usd=...)`. Default 0.0 = module default. (e) **Dead-code removal** — deleted `_deploy_cf_pages_v3c()` + `_deploy_cf_workers()` from `cli.py`; deleted `deploy_cf_workers_via_shell()` + 4 obsolete `test_cf_workers_*` tests from `test_new_deploy_dispatch.py`. Bootstrap.py default platform comment refreshed to point at v15.I + ADR-0012. 8 new rollback tests + apikeys test updated for GITHUB_TOKEN + bootstrap test fixtures bumped to include `astro` dep (keeps existing `--from-genai` tests exercising direct-copy path post-v15.H). |

*Tier-level design notes (locked target shape, migration map, fold
approach for v15.E, flag wiring, CLI symmetry restoration, locked
→ as-shipped deltas, resolved open questions, parked items) migrated
to `docs/shipping-history.md § v15 — deploy verification` 2026-05-20
as part of the v15 tier wrap — same pattern as v10 + v11 + v12 + v14.*

### v16 — GSC fleet-level intelligence ✅ *(new 2026-05-19; absorbs v13.A; renumbered 2026-05-20, was v15; reshaped 2026-05-20 — dropped original v16.B/C/E single-property reinvention per `§ 2 Non-goals` audit; relabeled original v16.D→v16.B + v16.F→v16.C; kickoff inserted 2026-05-20 — bumped foundation/check/rollup to v16.B/C/D; **tier complete 2026-05-20**)*

GSC web UI handles single-property dim views (queries / pages /
devices / trend) well — operator can browse `search.google.com/
search-console` per site. What it does *not* do is aggregate across
multiple properties, and what `lamill` does well is per-URL
conformance enforcement. v16 leans into both: a URL Inspection
binary check (`project check` fires fail when URLs aren't indexed)
and a fleet-level rollup that the GSC UI can't produce.

The 2026-05-19 design originally proposed full single-property
rebuilds (top queries / top pages / device split / weekly trend
/ derived opportunities) as `project seo` section flags. The
2026-05-20 audit dropped those as UI-reinvention per the project's
non-goals — same family as the dropped GA4 Data API consumers.

#### Phases

| # | Status | Feature |
|---|---|---|
| v16.A | ✅ | **Kickoff planning.** Locked five decisions 2026-05-20: (a) v16.C URL Inspection check inspects **sitemap URLs ranked by GSC impressions desc** (alphabetical fallback for zero-imp URLs) — works for new sites + prioritizes URLs that actually matter. (b) v16.D fleet-aggregated views surface via a **single `fleet seo --detail` flag** rather than compositional section flags — coherent unit, fewer flags. (c) Cache TTL stays **24h default** — matches existing `hosting_cache`/`seo_cache` conventions; GSC's own 2-3 day publishing lag dominates anyway. (d) v16.C binary check is **indexing-only** (`crawl_state != submitted_indexed`); mobile-usability data renders but doesn't fail the check (one assertion per CHECK_NNN). (e) Formally adopted the kickoff-phase convention — bumped existing v16.A/B/C → v16.B/C/D. See `#### Design notes` for the locked decisions; this matches the v14.A / v15.A kickoff precedent. |
| v16.B | ✅ | Foundation — `gsc.query_with_dims(service, site_url, *, dimensions, row_limit)` dimension-aware searchAnalytics wrapper. Reuses `query_totals`' OAuth + retry plumbing; supports any combination of GSC dimensions (query, page, device, country, date). Per-domain cache lives in the existing `gsc_detail_cache.py` (v13.B) — no new cache module needed; v16.C/D layer their data into new sections of the same per-domain JSON file. 7 new tests on `query_with_dims`. |
| v16.C | ✅ | URL Inspection API wrapper + binary check. `CHECK_147 url-indexed` (deploy/warn) — fetches top-N pages ranked by GSC impressions (sitemap fallback for zero-imp sites), runs `urlInspection.index:inspect` per URL via the existing `gsc_recrawl.inspect_one_url`, fires `fail` when any URL is in a non-indexed `coverageState`. Indexed states: `"Submitted and indexed"` + `"Indexed, not submitted in sitemap"` (matches GSC's actual API response text, not the v13.B-era enum-token assumption — that mismatch was the v13.B bug logged 2026-05-20). Cache-aware: reads cached inspections when fresh (24h TTL), refetches via API otherwise. Mobile-usability data renders alongside but doesn't trigger fail — surgical check posture per v16.A. GSC layer errors (auth, property lookup, network) warn-skip rather than fail-grade. 11 new tests. |
| v16.D | ✅ | Fleet-level GSC rollup. New `src/portfolio/gsc_rollup.py` — read-only fleet aggregation over the per-domain caches: `domain_coverage_stats()`, `domain_queries()`/`pages()`, `page_2_opp_count()`, `fleet_aggregated_top_queries()`, `fleet_aggregated_top_pages()`, `fleet_page_2_opportunities()`. `fleet dashboard` gains 3 columns (Cov % · Crawl-err · P2-opp) that read from the per-domain cache and render `—` when absent. `fleet seo --detail` flag appends three fleet-aggregated sections below the per-site table (🔎 Top queries, 📄 Top pages, 💡 Page-2 opportunities) — sections render "(empty)" when no domains have cached GSC data yet. **Trimmed from the locked design**: the `W/w impressions Δ` dashboard column was dropped — needs comparing across multi-day snapshots, deferred until snapshot history exists. Cache-population step (filling `v16b_queries`/`v16b_pages` per-domain sections) is a follow-up hook on `project seo` — gsc_rollup ships the read side. 15 new tests on the aggregation helpers. |

*Tier-level design notes (problem statement, goals, non-goals,
locked → as-shipped deltas, resolved open questions, user journey
scenarios, effort tally, approval, kickoff-gate convention)
migrated to `docs/shipping-history.md § v16 — GSC fleet-level
intelligence` 2026-05-20 as part of the v16 tier wrap — same
pattern as v10 + v11 + v12 + v14 + v15.*

<!-- BEGIN v16-design-notes-purged
**Problem statement.** Two operator-facing gaps `lamill` should close,
both one or two GSC API calls away:

1. **Per-URL coverage as a binary conformance fail.** Today's
   `project check <domain>` doesn't know whether Google has actually
   *indexed* the URLs the site submits via sitemap. A submitted-but-
   `crawled_not_indexed` URL is a silent ranking failure — invisible
   to every other check. The URL Inspection API exposes the verdict
   per URL; v16 turns that into a binary CHECK_NNN that fires `fail`
   when any inspected URL is non-`submitted_indexed`.
2. **Fleet-aggregated signals the GSC UI cannot produce.** GSC's web
   UI is one-property-at-a-time. Operator running 20+ sites cannot
   ask "across all my properties, what's the total page-2 opportunity
   count? which queries appear on the most sites? what's the w/w
   impressions delta fleet-wide?" v16 builds that rollup on top of
   per-property snapshots.

**Goals.**

- One shared per-project GSC cache at `data/gsc/<domain>/<UTC-today>.json`
  so per-URL coverage + fleet rollup read from the same persisted
  snapshots without re-burning GSC quota.
- `--refresh` re-fetches the underlying GSC calls (mirrors
  `fleet seo --refresh` / `fleet hosting --refresh` posture).
- Default no-flag `project seo` output unchanged from v13.B —
  backwards-compatible for any existing scripts.
- Heavy reuse of existing OAuth + retry plumbing in `gsc.py` — no
  new auth surfaces.

**Non-goals.**

- Cross-project aggregation outside the explicit fleet rollup (e.g.
  ad-hoc "compare these 3 sites" — not in scope; `fleet dashboard`
  + `fleet seo --detail` are the aggregation surfaces).
- Persistent trend storage beyond the 24h cache + the existing
  `data/gsc/<date>.json` snapshots (long-horizon analytics is a
  different tier).
- GSC property-management ops (already covered by `settings gsc
  auth` / `settings gsc status` in v7.A).
- Writing back to GSC (URL Inspection is read-only; we never POST
  reindex requests from this command — that's an `apply` write
  surface and would need an ADR).
- Multi-property sites — when `data/portfolio.json` lists multiple
  GSC properties for one domain (apex + `sc-domain:` form), v16
  aggregates the same way `fleet seo` does today.
- **Single-property dim views (top queries / top pages / device
  split / weekly trend / derived opportunities for one site) — the
  GSC web UI already does this well; per-property reinvention
  violates `§ 2 Non-goals`.** The originally-planned
  `--queries` / `--pages` / `--devices` / `--trend` / `--opportunities`
  / `--full` section flags (2026-05-19 design) were dropped in the
  2026-05-20 audit — same family as the dropped GA4 Data API
  consumers.

**User journey scenarios.**

```text
# Default — unchanged from v13.B (per-project GSC diagnostics block)
$ lamill project seo lamillrentals.com
<sitemaps · coverage · hints diagnostics block, as shipped in v13.B>

# v16.C — per-URL index conformance fires as a binary check
$ lamill project check airsucks.com
…
 ✗ url-indexed (CHECK_NNN)
     7 submitted URLs · 5 indexed · 2 non-indexed:
       · /pricing       crawled_not_indexed
       · /docs/old      not_found_404
     Hint: re-publish or remove from sitemap; re-submit if intentional.

# v16.D — fleet rollup columns on the dashboard
$ lamill fleet dashboard
Domain                Status  …  Cov %   Crawl-err  W/w Δimp   P2-opp
airsucks.com           ✓      …  92%       0        +18         3
homeloom.app           ✓      …  88%       1        -22         5
lamillrentals.com      ⚠      …  78%       4        +6          2
…

# v16.D — fleet-aggregated top queries / page-2 opportunities
$ lamill fleet seo --detail
🔎 Top queries (fleet-aggregated, 28d)
 Query                            Sites  Imp     Pos avg
 rv rental washington               2     312    8.6
 motorhome hire seattle             3     201   13.4
 …

💡 Page-2 opportunities (fleet-summed, ≥50 imp · pos 11-20)
 Site                  Query                      Imp  Pos
 lamillrentals.com     motorhome hire seattle      89  12.1
 lamillrentals.com     rv hire bellevue            54  14.8
 …

# Re-fetch underlying GSC calls (bypasses 24h cache)
$ lamill fleet seo --detail --refresh
```

**Open questions.**

| # | Question | Resolution |
|---|---|---|
| 16.A | URL Inspection cap — how to bound the per-day quota burn? | **Top N pages from the sitemap, ranked by GSC impressions desc** with alphabetical fallback (default top 10). A 100-page site at one inspect call each would chew the daily quota; capping at top-N keeps it bounded. Ranking by impressions surfaces the most-trafficked URLs first. |
| 16.B | Per-project GSC cache TTL? | **24h default**, configurable via `is_stale(max_age_hours=N)` like `hosting_cache`. GSC search data has a 2-3 day publishing lag anyway; 24h matches the daily-run cadence. |
| 16.C | Cache directory shape — `data/gsc/<domain>/<date>.json` (per-domain subdir) vs flat `data/gsc/<domain>-<date>.json`? | **Per-domain subdir.** Matches how `data/seo/` would scale if we ever wanted per-domain history. Cleaner `ls` output. Already adopted in v13.B's `gsc_detail_cache.py`. |
| 16.D | Fleet-aggregated views — single `--detail` flag or compositional `--queries`/`--pages`/`--opportunities` flags on `fleet seo`? | **Single `--detail` flag.** Renders all three fleet-aggregated sections (top queries / top pages / page-2 opportunities) below the existing per-site table. Coherent unit; simpler flag surface. Can decompose into section flags later if section-by-section iteration becomes valuable. |
| 16.E | v16.C binary check failure semantics — fail on indexing only, or also on mobile usability? | **Indexing only** (`crawl_state != submitted_indexed`). Mobile-usability data renders in the URL Inspection output but doesn't trigger conformance failure. Keeps the CHECK_NNN surgical (one assertion per check). Mobile-friendliness could become a separate CHECK_NNN later. |

**Effort estimate.** ~4.5-6.5h total across 4 sub-phases:

| Phase | Scope | Effort |
|---|---|---|
| v16.A | Kickoff planning (✅ shipped 2026-05-20) | ~0.5h |
| v16.B | `gsc.py` dim-aware queries + per-project cache module | ~2h |
| v16.C | URL Inspection wrapper + binary CHECK_NNN | ~1-2h |
| v16.D | Fleet rollup columns + `fleet seo --detail` | ~1-2h |

Real GSC API quirks (paging behavior on filtered queries, rate-limit
edges, URL Inspection quota math) surface only on first run against
the operator's actual properties.

**Approval.** Shape C (compositional section flags) + v16 tier
assignment approved 2026-05-19. Reshape approved 2026-05-20 per
`§ 2 Non-goals` audit.

**Kickoff gate.** Now adopted as the explicit `v16.A` phase (above) — 2026-05-20 locked the five decisions captured there. For consistency, v16+ (post-kickoff-convention) all carry the explicit `vN.A — kickoff planning` row; v15 also adopted it 2026-05-20. v13/v14 absorbed it as a one-line tier-preamble note since their letter slots were already assigned at shipping.
END v16-design-notes-purged -->


### v17 — *(reserved — SEO check expansion, dropped 2026-05-21 per `§ 2 Non-goals` audit; moved to operator's separate SEO pipeline project — every proposed check has authoritative implementations elsewhere (Lighthouse / Yoast / Screaming Frog / GSC). Per-check scoring + adjacent "consume Lighthouse CI output via `fleet check` reader" posture (similar to v16.D's GSC consumption) captured in `docs/for-seo-check-improvements.md`; resurface if portfolio gains a pre-deploy framing that earns the 4-5 unique gates back.)*

### v18 — GA4 property automation + static conformance *(new 2026-05-19; renumbered 2026-05-20, was v17; scope shrunk 2026-05-20 — Data API consumers v18.C-F dropped per `§ 2 Non-goals`; re-scoped 2026-05-21 — markup injection moved to operator's SEO pipeline project; portfolio retains lifecycle property-creation + static checks per the bootstrap-orchestration pattern)*

GA4 property creation is **lifecycle** — same shape as the CF zone /
GitHub repo / Porkbun NS creation that `new bootstrap` already
orchestrates. v18 adds GA4 Admin API automation to bootstrap so
operators don't visit the GA console for every new domain. The
returned measurement ID (`G-XXXXXX`) lands in each site's
`lamill.toml [analytics] ga4_id` field — that's the boundary
where the SEO pipeline picks up to do markup injection (which is
content-shaping, not lifecycle, and belongs there).

Three pieces sit in portfolio:

  1. **Static conformance checks** (CHECK_080 broad detector stays;
     new CHECK_148 ID-well-formed + CHECK_149 script-src-google for
     GA4-specific rigor).
  2. **GA4 Admin API client + OAuth flow** at `~/lamill/ga4/`
     (mirrors GSC's pattern but new location per
     `[[feedback_no_hidden_config]]`).
  3. **Bootstrap integration** writing `G-XXXXXX` to per-site
     `lamill.toml [analytics] ga4_id`.

Three pieces explicitly do NOT sit in portfolio (SEO pipeline owns
them per the 2026-05-21 v17 scope call):

  - Markup injection (`Analytics.astro` partial / Layout wiring /
    inline `<script>` blocks).
  - `inject-ga4` Tier-2-fixer remediation for existing sites.
  - GA4 Data API reads (already dropped — § 2 Non-goals).

#### Phases

| # | Status | Feature |
|---|---|---|
| v18.A | ✅ | **Kickoff planning.** Locked seven decisions 2026-05-21: (a) property creation in portfolio, markup injection in SEO pipeline. (b) measurement-ID handoff via per-site `lamill.toml [analytics] ga4_id` (Option A in `docs/for-seo-check-improvements.md` open question). (c) Bootstrap default = auto-create GA4 property when GA4 OAuth configured; `--skip-ga4` opt-out for dark sites (`csinorcal.church` etc.). (d) OAuth credential location = `~/lamill/ga4/{credentials.json,token.json}` — DO NOT copy GSC's `~/.config/portfolio/gsc/` location (existing GSC location predates `feedback_no_hidden_config` and is itself due for migration). (e) Static check rigor: CHECK_080 stays broad (any analytics provider), new CHECK_148 (`ga4-id-well-formed`) + CHECK_149 (`ga4-script-src-google`) for GA4-specific rigor — both fire only when CHECK_080 detected GA4. (f) Five existing GA4-wired sites (`keralavotemap`, `lamillrentals`, `washcalc`, `homeloom`, `calcengine`) left alone — CHECK_080 already says they pass; operator backfills `lamill.toml [analytics]` manually if/when a single source of truth is wanted. (g) Phase order strict numerical: B (static checks · independent) → C (OAuth + Admin API · standalone) → D (schema + bootstrap integration · depends on C) → E (docs wrap). |
| v18.B | ✅ | **Static GA4 conformance checks.** New `CHECK_148 ga4-id-well-formed` (regex-validates `G-[A-Z0-9]{6,12}` extracted from rendered HTML — catches lowercase-leaked IDs, missing IDs in GA4-wired pages). New `CHECK_149 ga4-script-src-google` (verifies a `<script src="https://www.googletagmanager.com/gtag/js…">` loader is present alongside the inline `gtag()` calls — catches the common "inline-only without loader" breakage). Both fire only when CHECK_080's GA4-specific markers (`gtag(` / `googletagmanager.com`) are found; skip cleanly on Plausible / CF Analytics / Umami-only sites per the atomic-check posture from v16.A. Manual-fix hints registered in `cli.py` `_MANUAL_HINTS`. 13 new tests in `tests/test_v18b_ga4_static_checks.py` (well-formed pass · skip-no-GA4 · malformed-fail · no-ID-extractable-fail · skip-not-web · loader-present pass · inline-only fail · typo'd-CDN fail · skip-not-web · both-quoting-styles · registry-discoverable). Suite 2515 → 2528. |
| v18.C | ✅ | **GA4 OAuth + Admin API client.** New `src/portfolio/ga4_admin.py` (httpx-direct client matching the v15.I `gh_repo.py` / `cloudflare.py` pattern, not `googleapiclient.discovery.build`). Public surface: `create_property(account_id, display_name, *, time_zone, currency_code)` → `"123456789"`; `create_web_stream(property_id, default_uri, *, display_name)` → `(stream_id, "G-XXXXXX")`; `authenticate(force)` returns `Credentials`; `has_token()` cheap probe. OAuth scope `analytics.edit`. Credentials + token at `~/lamill/ga4/{credentials.json,token.json}` (chmod 600 on token) per `feedback_no_hidden_config` — deliberately new location, not `~/.config/portfolio/`. Typed errors: `MissingCredentialsError` (no `credentials.json` — surfaces actionable GCP-Console setup steps) + `GA4AdminError` (non-200 API response — carries HTTP status + truncated body). New `settings_ga4_app` typer group registered as `lamill settings ga4`; `lamill settings ga4 auth [--force]` mirrors the GSC auth command shape (open browser → consent → token cached → success line with cache path). 13 new tests in `tests/test_v18c_ga4_admin.py` (create_property happy + 403 + bad-shape + custom-timezone/currency · create_web_stream happy + custom-display-name + 404 + missing-measurement-id · has_token absent/present · authenticate raises missing-creds · CLI registered · CLI actionable on missing-creds). All HTTP via `httpx.MockTransport`. Suite 2528 → 2541. |
| v18.D | ✅ | **Schema + bootstrap integration.** New `AnalyticsBlock` dataclass in `lamill_toml.py` (`ga4_id: str \| None = None`) + parser (`_parse_analytics` validates `G-[A-Z0-9]{6,12}` shape when present; rejects non-string IDs / malformed shapes) + serializer (omits `[analytics]` block entirely when `ga4_id is None`, keeping round-trip determinism + minimal files). New `_maybe_create_ga4_property(domain, *, skip_ga4)` helper in `bootstrap.py` — returns `(measurement_id, status_message)` tuple with five terminal states: `created` (happy path) / `skipped:--skip-ga4` / `skipped:GA4 OAuth not configured` / `skipped:GA4_ACCOUNT_ID not set` / `failed:<truncated error>`. All failure modes are soft — bootstrap continues without GA4 wired. New `BootstrapResult.ga4_status` + `.ga4_measurement_id` fields surface the outcome to the CLI; new `--skip-ga4` flag on `new bootstrap` short-circuits for dark sites (csinorcal.church etc.). New `GA4_ACCOUNT_ID` row in `apikeys.KNOWN_KEYS` (the parent-account ID for property creation; set once via `lamill settings apikeys set GA4_ACCOUNT_ID <id>`); surfaces as "not-testable when set / missing otherwise" on `apikeys list` (matches the HG-username and CF_ACCOUNT_ID pattern). CLI render block in `_render_bootstrap_summary` prints `✓ GA4 property created · measurement ID G-... written to lamill.toml [analytics]` on success, `↷ GA4 property creation <skip-reason>` on skips, `✗ GA4 property creation failed (continuing) · <error>` on Admin API failures. 14 new tests in `tests/test_v18d_ga4_bootstrap.py` (schema parse + missing-means-none + malformed-rejection + non-string-rejection + round-trip + omit-when-none · helper 5 terminal states · 3 end-to-end bootstrap integrations). Two existing tests updated for the new `KNOWN_KEYS` entry + `SimpleNamespace` stub fields. Suite 2541 → 2555. |
| v18.E | ✅ | **Docs sync wrap.** Marked v18.A-D ✅ (commits 95a5e5f / 909a63b / 62016e1 / 3041a6a). Added `ga4_admin.py` to `docs/architecture.md` § 3 source-tree listing AND § 12 module map (with public surface + credential location). Added `[analytics]` block to § 4 Schemas `sites/<domain>/lamill.toml` example + defaults notes. Added `ga4 {auth}` row to § Projected CLI surface settings subgroup. Suite stays at 2555 / 1 skip (doc-only). |

#### Design notes

**Why "auto-create on bootstrap" not "explicit `--ga4` flag."** Operator's
stated goal is "automatic" GA4 setup. Bootstrap is the moment of
greatest context (operator just registered the domain, about to ship
it). Adding a step that calls Admin API parallels the existing CF
zone create / GH repo create steps — same lifecycle pattern. The
escape valve (`--skip-ga4`) covers the rare exception (dark sites
like `csinorcal.church`). Default-on is the right call for the
common case.

**Why split portfolio (lifecycle) vs SEO pipeline (markup).** The
2026-05-21 v17 scope call drew the line at "portfolio does
conformance / SEO pipeline does the using of GA4." Property creation
is lifecycle-shaped (one-shot per domain at registration time, same
as registering the zone or creating the repo). Markup injection is
content-shaping (recurring concern as sites evolve, Layout components
change, etc.). The boundary is the measurement ID written to
`lamill.toml [analytics] ga4_id` — portfolio writes; SEO pipeline
reads. See `docs/for-seo-check-improvements.md` for the full fork
analysis (Option A chosen 2026-05-21).

**Why `~/lamill/ga4/` not `~/.config/portfolio/ga4/`.**
`[[feedback_no_hidden_config]]` (2026-05-19 operator rule): prefer
`~/lamill/` over `~/.lamill/` etc.; PRDs that recommend hidden paths
predate the rule. GSC's existing `~/.config/portfolio/gsc/` location
predates the rule too — v18 deliberately picks the new location for
GA4. (Side note: GSC migration to `~/lamill/gsc/` is a separate
tracked item; not blocking v18.)

**Why the five pre-wired sites are left alone.** `keralavotemap.site`
(`G-QG4CYZ7MXE`), `lamillrentals.com` (`G-41C0WXB0HR`),
`washcalc.app` (`G-HP39MQPM2M`), `homeloom.app`, and `calcengine.site`
all already have working gtag blocks in their `index.html` /
`BaseLayout.astro` markup. CHECK_080 says they pass; new CHECK_148/149
will validate their markup is well-formed (likely all four — verified
during v18.B implementation). Backfilling `lamill.toml [analytics]
ga4_id` for them is operator-discretion via a one-shot shell loop
or a future polish phase; not part of v18.

**Why the new checks are atomic (CHECK_148 + CHECK_149) instead of
one big upgraded CHECK_080.** v16.A locked the "one assertion per
CHECK_NNN" posture: atomic checks make pass/fail buckets meaningful
on the rendered report, and `project fix` can target individual
checks. Bundling three assertions into CHECK_080 would lose that
resolution.

**Scope decision (2026-05-20).** Dropped v18.C-F (GA4 Data API
foundation + per-page metrics + fleet rollup + acquisition/funnel
consumers). Rationale: same family as the non-goal on paid SEO
analytics (Ahrefs / SEMrush / Moz) — Google's GA4 UI already gives
the operator everything those phases would consume, and reading
analytics into the CLI duplicates UI rather than compressing
operator time. Property creation (v18.D) stays because it's
lifecycle, and static conformance (v18.B) stays because it's the
existing project purpose; consumption stays out.

### v19 — `lamill new trends` command *(new 2026-05-19; renumbered 2026-05-20, was v18; scope shrunk 2026-05-22 — operator narrowed to "just the command + show output"; SerpAPI integration + cluster wiring + shortlist badge + `project seo --trends` + geo/comparison views all dropped per operator's "serp etc not needed at this time")*

Google Trends gives search-interest direction (rising / flat /
declining), seasonality, related queries — signal complementary to
GSC + GA4 that informs the `new domain` brainstorm and `new validate`
decision flow. **v19 ships a standalone `lamill new trends <topic>`
command only**; no cluster integration, no shortlist binding. Operator
runs the command ad-hoc when evaluating a topic; reads the rendered
output. Anything beyond that lives in the operator's separate research
pipeline (same scope-discipline lens as v17/v18 — portfolio renders
signal that's load-bearing for its existing decision flow, but doesn't
re-implement trends.google.com's UI).

#### Phases

| # | Status | Feature |
|---|---|---|
| v19.A | ✅ | **Kickoff planning.** Locked eleven decisions 2026-05-22: (a) **Single command, no validation wiring.** Only `lamill new trends <topic>` ships; future-expansion list (v19.C-F — cluster signal / shortlist badge / `project seo --trends` / geo views / comparison views) dropped entirely per operator's "serp etc not needed at this time". (b) **`pytrends` library only** — SerpAPI's `google_trends` engine dropped; keeps SerpAPI's monthly quota free for `new validate`. (c) **No cluster-snapshot schema change** — v8.D's `research-cluster-v2` schema stays as-is; no ADR-0014 needed; open question 18.D becomes moot. (d) **Per-topic cache** at `data/gtrends/<topic-hash>.json` with 24h TTL matching `hosting_cache` / `seo_cache` convention (closes 18.A). (e) **Default timeframe 12m** — signal/noise sweet spot; `--timeframe {7d, 30d, 90d, 12m, 5y, all}` flag available (closes 18.B). (f) **Output shape** — interest-over-time sparkline-style table + related-queries blocks (top + rising); `--json` for machine-readable. (g) Open questions 18.C (interest-direction threshold), 18.E (primary topic per site), 18.F (pytrends fallback trigger) all moot — no shortlist badge, no per-site integration, pytrends is primary not fallback. (h) **Command placement** under the `new` lifecycle subgroup as a peer to `new domain` / `new validate` (matches "research-before-build" framing). (i) **pytrends boundary mocking in tests** — never hit real Google Trends in the suite. (j) **Soft failure on pytrends errors** — print the error, exit non-zero; no automatic retry / fallback since pytrends is the only path. (k) **`new pyproject.toml` dep**: `pytrends>=4.9`. |
| v19.B | ✅ | **`lamill new trends <topic>` implementation.** New `src/portfolio/gtrends.py` — `fetch_trends(topic, *, timeframe, region, refresh)` returns a `TrendsPayload` dataclass (`interest_over_time` list + `related_top` + `related_rising`). pytrends boundary inside `_fetch_from_pytrends` so tests mock `pytrends.request.TrendReq` cleanly. Per-topic cache at `data/gtrends/<topic-hash>.json` keyed by `(topic, timeframe, region)` so `--timeframe 7d` and `--timeframe 12m` don't share cache entries; 24h TTL via `is_stale()`. `TIMEFRAME_MAP` translates CLI flag values (`7d`/`30d`/`90d`/`12m`/`5y`/`all`) to pytrends strings (`now 7-d`/`today 1-m`/…). Rising-queries values normalized — pytrends emits literal `"Breakout"` for huge spikes which becomes `None` (rendered as `↑↑` instead of a number). New `@new_app.command("trends")` in `cli.py` with `--timeframe` / `--region` / `--json` / `--refresh`. Renderer: interest-over-time as a sampled 30-char bar chart (max 8-row sample to fit on a terminal screen) + direction badge (rising/flat/declining based on first-vs-last value, ±10% thresholds) + related queries (top 10 each side). Exit codes: 0 success, 2 invalid `--timeframe`, 3 pytrends fetch failure. pyproject.toml dep `pytrends>=4.9` added. 20 new tests in `tests/test_v19b_gtrends.py` — cache layer (path stability across runs · path varies by timeframe/region · staleness logic · round-trip · schema-mismatch invalidation · stale-bypass) · fetch_trends (happy path · cache hit · refresh bypass · invalid-timeframe ValueError · GTrendsError on pytrends failure · empty-related blocks · Breakout→None normalization) · CLI integration (table render · `--json` valid JSON · invalid-timeframe exit 2 · fetch-fail exit 3 · `--refresh` bypasses cache). All pytrends calls mocked at `pytrends.request.TrendReq`. Suite 2555 → 2575. |

### v20 — *(reserved — Lighthouse + CrUX, dropped 2026-05-20 per `§ 2 Non-goals` audit; re-confirms `docs/CLAUDE.md § Deferred decisions` 2026-05-09 rejection — PSI is heavy (~15-30s × N domains), CrUX returns `no-data` at portfolio scale, lab ≠ field; may revisit if traffic grows past CrUX threshold across many fleet sites)*

### v21 — *(reserved — Indexing API hook, dropped 2026-05-22 per `§ 2 Non-goals` audit; moved to operator's separate SEO pipeline project — Google's Indexing API is officially `JobPosting` / `BroadcastEvent`-only and effectiveness for general URLs is anecdotal at best. v23.B's GSC Sitemaps API wrapper is the officially-sanctioned post-deploy indexing-ping path and stays in portfolio. See `docs/for-seo-check-improvements.md` "Open question (2026-05-22) — v21 Indexing API hook" for the audit; resurface if (a) Google opens the API for general URLs OR (b) empirical effectiveness gets validated on operator's launched sites + the SEO pipeline decides not to own it.)*

### v22 — *(reserved — Gemini integration for audit-pass model diversity, skipped 2026-05-19; may revisit; renumbered 2026-05-20, was v21)*

Originally proposed as a third LLM family in v12's verify mode
(Claude primary + GPT-4o audit + Gemini cross-check) to strengthen
REVIEW_REQUIRED signal via 3-way model disagreement. Operator opted
out 2026-05-19 in favor of v23 (v21 also subsequently dropped
2026-05-22 to the SEO pipeline project). Slot reserved so re-
introduction doesn't require renumbering.

#### Phases

*None — tier reserved.*

### v23 — *(reserved — GSC Sitemaps + per-URL Indexing status, dropped 2026-05-22 per the v23.A audit; **pre-empted by v13.B + v16.C + v16.D**, not by `§ 2 Non-goals`. The GSC Sitemaps API is already wrapped in `project_seo_diagnostics.py:133-175 fetch_sitemap_details() → SitemapDetail` and rendered in `lamill project seo <domain>` as the `📋 Sitemaps` block; v16.D's `gsc_rollup.domain_coverage_stats()` already feeds `fleet dashboard`'s `Cov %` + `Crawl-err` columns from v16.C's per-URL inspections. v23.B + v23.C were going to add work that already exists. **The sitemap-SUBMIT verb that would be the genuinely-new piece is now part of v24.**)*

### v24 — GSC property auto-provisioning at deploy time *(new 2026-05-22 after the v23 audit + operator's stated 10+-sites-to-launch use-case)*

Post-deploy step that adds a new domain to Google Search Console
without any manual GSC clicks. Mirrors v18.D's GA4 lifecycle posture:
portfolio owns the one-shot property-creation action; SEO pipeline (if
it exists later) owns ongoing optimization concerns. Fits inside the
existing `lamill new deploy` orchestrator after Step 8's live probe.

Three API surfaces compose:

  - **Site Verification API** (`siteverification` OAuth scope) —
    `getToken` returns a TXT record value; `insert` verifies once
    that value lands in DNS.
  - **Search Console API** (`webmasters` write scope; bumped from
    `webmasters.readonly`) — `sites.add()` registers the verified
    domain as an `sc-domain:` property.
  - **Sitemaps API** (same `webmasters` scope) — `sitemaps.submit()`
    points GSC at the site's sitemap.xml.

The CF angle that makes this tractable: DNS TXT writes go through
the existing `cloudflare.create_dns_record()` from v15.R-era zone
work. Operator's bootstrap default is `cf-workers` with NS pointed
at CF, so the new-domain path always has CF DNS write access. No
operator-side dashboard clicks for the verification step.

#### Phases

| # | Status | Feature |
|---|---|---|
| v24.A | ✅ | **Kickoff planning.** Locked 14 decisions 2026-05-22: (a) **Placement: `new deploy` Step 9+, not `new bootstrap`.** Site must be live for sitemap submission to succeed; bootstrap only does `git init` + scaffold. (b) **Portfolio feature, not SEO feature** — one-shot lifecycle action at deploy time; parallels CF zone create + GH repo create + GA4 property create (v18.D). Same scope-discipline call as v18 — SEO pipeline owns ongoing GSC consumption; portfolio owns the property-creation lifecycle. (c) **Property type: `sc-domain:<domain>`** (DNS-only verify; captures all host variants — matches the form `gsc.list_properties()` already returns for the operator's verified properties). (d) **Three API surfaces, NOT collapsed.** Site Verification's `insert` does NOT auto-create the GSC property (separate services). Explicit `webmasters.sites.add()` required after verification. Original Option B from chat is wrong. (e) **OAuth scope bump on `gsc.py`**: `webmasters.readonly` → `webmasters` + `siteverification`. Operator re-runs `lamill settings gsc auth --force` after the bump; one-time. (f) **CF-only DNS writes for v24.** Porkbun TXT-write extension deferred — operator's bootstrap default is `cf-workers` with NS at CF, so new-domain path always has CF DNS access; the long tail of Porkbun-DNS-only sites isn't worth blocking on. (g) **No new `[gsc]` block in `lamill.toml`.** Each step probes Google's APIs for current state (TXT record present? verification done? property in `sites.list()`? sitemap in `sitemaps.list()`?) and skips on present. Source-of-truth stays on Google's side, not in the local file. (h) **Idempotency via API state probes**, matching v15.I's deploy-pipeline pattern: `✓ exists, skipping` / `✓ created` / `↷ warn-skipped: <reason>` / `✗ <error>` per step. (i) **Soft-fail on any GSC step failure.** GSC isn't a load-bearing deploy prerequisite; deploy completes with `gsc_status: failed:<msg>` on the result; CLI prints a yellow warning + dashboard URL. (j) **New `--skip-gsc` flag** on `new deploy` for dark sites / sites where the operator doesn't want GSC wiring. Parallels `--skip-ga4`. (k) **DNS propagation poll** — CF typically propagates within seconds, but the verification API will fail until Google's DNS resolver sees the TXT. Poll for up to 60s with exponential backoff (5s, 10s, 20s, 25s). Surface a wait line so operator knows what's happening. (l) **Sitemap URL convention** — submit `https://<domain>/sitemap.xml`. Pre-flight check at Step 9 entry: HEAD the URL; if 404, soft-skip the sitemap submission with a hint ("site doesn't expose /sitemap.xml; check CHECK_063"). (m) **Lazy-import error pattern** — wrap `from googleapiclient...` and `from google_auth_oauthlib...` etc. in try/except ImportError → raise typed error with `uv sync` hint. Closes the pytrends-style gap. (n) **Phase order strict numerical**: B (helpers + OAuth bump · standalone) → C (deploy pipeline integration · depends on B) → D (docs wrap). |
| v24.B | ✅ | **`gsc_admin.py` module + OAuth scope bump.** New `src/portfolio/gsc_admin.py` — httpx-direct client matching the `ga4_admin.py` / `gh_repo.py` pattern. Public surface: `get_verification_token(domain) → str` (POSTs to `siteVerification/v1/token` with `DNS_TXT` method + `INET_DOMAIN` site type); `verify_domain(domain, *, intervals, sleep) → None` (POSTs to `siteVerification/v1/webResource` with retry loop on 400 "Failed to verify"; raises `VerificationFailedError` after exhausting the 5+10+20+25=60s poll budget; injects `sleep` for tests to run instantly); `add_site(domain) → bool` (probes `sites.list()` first, returns False if `sc-domain:<domain>` already present, else PUTs `webmasters/v3/sites/{encoded-site-uri}` — URL-encodes the colon to `%3A`; returns True if newly added); `submit_sitemap(domain, sitemap_url) → bool` (same idempotency-probe-then-PUT pattern via `sites/{site}/sitemaps/{feedpath}` — URL-encodes both path components); `list_sites()` + `list_sitemaps(domain)` helpers used by the idempotency probes. Typed errors: `GSCAdminError` (non-2xx API response, carries HTTP status + truncated body; matches `CloudflareAPIError` / `GA4AdminError` shape) and `VerificationFailedError` (DNS propagation budget exhausted; operator-action hint includes the `lamill new deploy` retry command + manual-verify URL). `verify_domain` distinguishes `403 insufficient_scope` (permanent — operator needs `lamill settings gsc auth --force` re-consent) from `400 Failed to verify` (transient — retry the poll loop). OAuth scope bump in `gsc.py`: `SCOPES` changed from `["webmasters.readonly"]` to `["webmasters", "siteverification"]` — broader `webmasters` scope is a superset so all existing read paths (`gsc.list_properties`, `gsc.query_with_dims`, `gsc_recrawl.inspect_one_url`, `gsc_rollup.domain_coverage_stats`) keep working. 17 new tests in `tests/test_v24b_gsc_admin.py` via `httpx.MockTransport` — get_verification_token (happy + 403 + empty-token defensive) · verify_domain (first-attempt success + after-one-wait + budget-exhausted with actionable hint + 403-no-retry + actionable-message-in-403) · add_site (newly-added + already-exists idempotent skip + 403 on unverified) · submit_sitemap (newly-submitted + already-submitted idempotent skip + 404 on bad sitemap URL) · list_sites + list_sitemaps return shapes · gsc.SCOPES content assertion. URL-encoding verified via `request.url.raw_path` (httpx-decoded `.path` doesn't carry the encoding). Suite 2575 → 2592. |
| v24.C | ✅ | **Deploy pipeline integration + `--skip-gsc` flag.** New Step 9 GSC block in `_deploy_cf_unified` (`cli.py`) extracted into the `_deploy_step9_gsc()` helper (returns `(status, detail)` tuple — keeps the pipeline orchestrator clean and the step unit-testable in isolation). Five sub-stages: (9a) `gsc_admin.get_verification_token(domain)`; (9b) probe `cloudflare.list_dns_records` for an existing matching TXT, `create_dns_record(type="TXT", name=domain, content=token)` only if absent; (9c) `gsc_admin.verify_domain(domain)` with the 60s propagation poll; (9d) `gsc_admin.add_site(domain)` (returns False if `sc-domain:<domain>` already in GSC); (9e) HEAD-probe `https://<domain>/sitemap.xml`, then `gsc_admin.submit_sitemap()` only if reachable. New `--skip-gsc` flag wired through `new_deploy` → `_deploy_cf_unified` → `_deploy_step9_gsc`. Soft-fail semantics throughout — any GSC failure logs but doesn't abort; deploy completes with the GSC status surfaced on its own outcome line below "Deploy complete." Status values: `created` (happy path) / `already-registered` (fully-idempotent re-run) / `skipped:--skip-gsc` / `skipped:--dry-run` / `skipped:GSC OAuth not configured` (no `~/.config/portfolio/gsc/token.json`) / `skipped:OAuth scope insufficient` (token still on `webmasters.readonly` — operator runs `lamill settings gsc auth --force`) / `failed:get_token:<msg>` / `failed:dns_list:<msg>` / `failed:dns_create:<msg>` / `failed:verify:propagation_timeout` / `failed:verify:<msg>` / `failed:add_site:<msg>` / `failed:submit_sitemap:<msg>`. Lazy imports inside the helper — sites that don't use GSC don't pay the import cost. **Also added**: `cloudflare.create_dns_record()` (v15.R era only had `list_dns_records` + `delete_dns_record`; create was missing) with full ZoneInfo-shaped return; direct httpx.MockTransport tests verify wire format (POST body + path + 403 handling). 14 helper tests covering happy path + 5 skip paths + 3 soft-fail paths + sitemap-deferred branches + cloudflare integration + CLI `--skip-gsc` flag presence; 2 cloudflare.create_dns_record direct tests. Suite 2592 → 2608. |
| v24.D | ✅ | **Docs sync wrap.** v24.A-C marked ✅ in their respective ship commits (`3576af8` / `2e2e277` / `29c4002`). `docs/architecture.md` updated: (a) § 3 source-tree gets `gsc_admin.py` row + `gsc.py` comment refreshed to flag the v24.B scope bump; (b) § Integrations table's GSC row rewritten to enumerate `gsc_admin.py`'s write helpers + the `webmasters` + `siteverification` scopes (replaces the old `GOOGLE_OAUTH_*` placeholder); (c) § 12 module map gets `gsc_admin.py` row with full public surface + the v24.B SCOPES note added to `gsc.py`'s row + `gsc_recrawl.py` row expanded with `inspect_one_url`; (d) the CF-Pages/CF-Workers deploy row in § Deploy adapters table now lists Step 9 explicitly (verify TXT write → verify_domain → add_site → HEAD-probe → submit_sitemap) and adds `--skip-gsc` to the honored-flags list. Doc-only; suite stays at 2608/1 skip. |

#### Design notes

**Why `new deploy` not `new bootstrap`** — operator's framing in
chat 2026-05-22: "bootstrap setup git essentially. since this is to
be done during website setup, this is a portfolio feature, not seo
feature." Bootstrap creates the project dir + git repo; deploy
makes the site live. GSC sitemap submission requires a live URL,
so it can only happen post-deploy. v18.D's GA4 placement at
bootstrap is fine because GA4 property creation doesn't require
the site to be live; GSC does.

**Why this is portfolio-shape, not SEO-pipeline-shape** — same lens
that approved v18 (GA4 property auto-create): one-shot lifecycle
action at deploy time = portfolio. Ongoing GSC consumption (queries,
diagnostics, dashboards) = SEO pipeline (or in our case, already
shipped by v13.B + v16). v24 is purely "register the property and
point GSC at the sitemap"; everything downstream stays where it is.

**Why no `[gsc]` block in `lamill.toml`** — unlike v18.D's
`[analytics] ga4_id` (which the SEO pipeline needs to know to inject
markup), there's nothing downstream of v24 that needs the GSC
property URL recorded locally. `gsc.py:list_properties()` and
`gsc_recrawl.py:find_gsc_property()` already query Google directly
for the property→domain mapping. Source-of-truth stays on Google's
side; idempotency runs through API state probes, not local file
state.

**Why CF-only DNS writes (Porkbun deferred)** — operator's bootstrap
default platform is `cf-workers` with NS pointed at CF, so the
new-domain happy path always has CF DNS write access. Existing
sites on Porkbun-DNS (the legacy fleet) won't benefit from v24's
auto-verification — they'd have to add the TXT record manually
through Porkbun's dashboard. That's acceptable; v24's stated goal
is "10+ sites I need to bring up" which are all going through the
new bootstrap+deploy path. Porkbun TXT extension to `porkbun_dns.py`
becomes a v24.E (or its own tier) only if a concrete
Porkbun-DNS-site use-case emerges.

**OAuth one-time re-consent** — operator's existing
`~/.config/portfolio/gsc/token.json` was issued for
`webmasters.readonly` scope. v24.B bumps `SCOPES` to include
`webmasters` (write) + `siteverification`. Old token will hit
`insufficient_scope` 403s on the new operations. CLI surfaces this
cleanly the first time and tells operator to run
`lamill settings gsc auth --force` for the re-consent. One-time
friction; mechanism is already in place from v15.O.

**The `~/.config/portfolio/gsc/` location** still violates
`[[feedback_no_hidden_config]]` (preserved from pre-rule era). v24.B
does NOT migrate to `~/lamill/gsc/` — that's a separate tracked
migration with its own breakage risk (existing token gets stranded;
re-consent required regardless). Address the migration at the same
time the operator next re-consents, or as a tracked refactor.

**Note** — v24's `gsc_admin.py` joins `ga4_admin.py` as the second
Google-Admin-API client in the tree. Both follow the httpx-direct
pattern (not `googleapiclient.discovery.build`) for testability via
`httpx.MockTransport`. The pattern is now load-bearing for any
future Google Admin API integration.

**Scope: every sibling `sites/<domain>/` website project.** This
section is *not* about the `portfolio` (a.k.a. `lamill`) tool itself
— `portfolio` is a Python CLI, not a website, and is explicitly
excluded from these checks via `[git] ignore_repos = ["portfolio"]`
in `~/.config/portfolio/config.toml`. The rules below are what
`portfolio` *enforces on* the websites it manages.

`portfolio` runs these checks via `project check <domain>` (one
website) and `fleet check` (every sibling website not in
`ignore_repos`). Failures show in the `failed` list with optional fix
hints. Skipped rules don't apply (e.g. `live-site` for a CLI project
that doesn't deploy). The complete numbered catalog (~85 checks
across scaffold / git / stack / deploy / SEO / content categories)
lives under `src/portfolio/checks/`; this table summarizes the
load-bearing checks and where each landed.

| Rule | Pass condition | Lands in |
|---|---|---|
| `own-git-repo` | `git rev-parse --show-toplevel` resolves to project dir itself | v1.A |
| `has-category` (was `in-plan-md`) | domain has a category set in `portfolio.json` | v1.B (renamed in v1.D) |
| `has-prompts-md` | `docs/Prompts.md` exists | v1.B |
| `prompts-md-format` | last H2 matches `^## \d{4}-\d{2}-\d{2}` | v1.B |
| `has-makefile` | `Makefile` with `run` and `build` targets | v1.B |
| `has-ai-agents-md` | `AI_AGENTS.md` exists | v1.B |
| `has-growth-log` | `docs/growth.md` exists | v3.A |
| `platform-declared` | filesystem markers identify cloudflare/vercel/netlify, OR project is n/a | v1.B |
| `live-site` | latest check classification is `live-site` | v1.B |
| `vite-version-ok` | Vite ≥6 for React projects | v7.A |
| `has-prd-md` | `docs/prd.md` exists | v7.A |
| `has-readme` | `README.md` exists at project root | v7.A |
| `has-gitignore` | `.gitignore` exists at project root | v7.A |
| `ai-agents-md-has-building-info` | `AI_AGENTS.md` contains a `## Building info` heading | v7.A |
| `ai-agents-md-has-deployment-info` | `AI_AGENTS.md` contains a `## Deployment info` heading | v7.A |
| `cf-pages-deployable` | frozen-lockfile install OK; no stray gitlinks; no `_redirects` SPA fallback | v5.C / CHECK_050-056 |
| `domain-dir-match` | dir name matches a portfolio.json domain (or override map) | v5.A |
| `gsc-verified` | dir's eTLD is a verified GSC property | v10.E *(renumbered 2026-05-18 — was v10.B → v9.B)* |
| `has-version-stamp` | project writes `version.json` at build time | v15.C *(renumbered 2026-05-17 PM — was v13.A → v12.A → v10.A; bumped from v15.A → v15.B → v15.C 2026-05-20)* |
| `deploy-fresh` | HEAD SHA matches deployed SHA | v15.D *(renumbered 2026-05-17 PM — was v13.B → v12.B → v10.B; bumped from v15.B → v15.C → v15.D 2026-05-20)* |
| `last-build-success` | last Cloudflare/Vercel build succeeded | v15.E *(renumbered 2026-05-17 PM — was v13.C → v12.C → v10.C; bumped from v15.C → v15.D → v15.E 2026-05-20)* |
| `ai-agents-md-has-canonical-sections` | AI_AGENTS.md has all 10 canonical H2 sections | v9.A *(new 2026-05-17)* |
| `cf-edge-cache-fresh` (CHECK_057) | live origin's `/`, `/robots.txt`, `/sitemap*.xml` don't return 200 for paths absent from `dist/` (with `follow_redirects=False`) | v7.H |

The numbered check catalog (`CHECK_NNN_<slug>.py` modules) is the
authoritative source. Categories: `scaffold` (CHECK_001-019), `git`
(CHECK_020-024), `ci` (CHECK_024), `docs` (CHECK_025-027), `stack`
(CHECK_028-039), `deploy` (CHECK_040-058), `seo-assets`
(CHECK_060-064), `seo-meta` (CHECK_070-080), `content`
(CHECK_130-137), `gitignore` (CHECK_141-142). Heading-hygiene fleet
rule: CHECK_043.

### v25 — CF integration resilience *(new 2026-05-22 PM after dropaudit.co's CF-token pain pattern)*

Three improvements that share one root cause (operator-side CF
token permission gaps) and one shape (operator-action surfaced
cleanly + automation paths that don't require the missing scopes).
Bundled because all three serve the same "mistakes avoided + redo
cycles eliminated + vicarious building" value frame (operator's
2026-05-22 PM reflection): cf. v15.R's pain-removal pattern, just
applied to the next layer of CF friction.

#### Phases

| # | Status | Feature |
|---|---|---|
| v25.A | ✅ | **Kickoff planning.** Locked nine decisions 2026-05-22 PM after dropaudit.co exposed two distinct token-permission failure modes (Step 5.5 DNS:Edit 403; Step 9 Site Verification API not enabled in GCP project). (a) **HTML-file verification FIRST in Step 9** — `siteVerification.getToken(method="FILE")` + write `public/google<token>.html` + commit/push + HEAD-probe-then-verify loop. DNS TXT method preserved as fallback. The file-method path doesn't need `DNS:Edit` on the zone at all; works with any token having the `siteverification` scope (which the operator's already has). (b) **Step 3.5 zone-level DNS:Edit pre-flight probe.** After `ensure_zone` succeeds at Step 3, before Steps 5.5 / 9 attempt any DNS writes, probe whether the token can write to this specific zone. Catches the dropaudit.co pattern (zone-scoped DNS:Edit gap) at the cheapest moment + surfaces operator-action gate. (c) **`lamill settings cloudflare check-token` diagnostic verb** — comprehensive per-account + per-zone scope audit, prints what works vs what's missing, surfaces token-create dashboard URL with pre-populated permissions. (d) **GSC 403 error-body parsing in `_deploy_step9_gsc`** — distinguish `insufficient_authentication_scopes` (re-auth) from `SERVICE_DISABLED` (enable Site Verification API in GCP project; the dropaudit.co case) from `invalid_grant` (token expired). Current code lumps all three as "scope insufficient" which misled operator. Folded into v25.D's diagnostic posture. (e) **ADR-0014** documents the multi-method verification posture + zone-level probe pattern as load-bearing architectural decisions. (f) **HTML file location**: `public/google<token>.html` (Astro convention; ends up at `<domain>/google<token>.html` after build+deploy). (g) **Cleanup posture**: leave the HTML file in place; standard SEO practice (Google re-checks ownership periodically). (h) **Standalone verb naming**: `settings cloudflare check-token` joins the existing `settings cloudflare {token, status}` subgroup (rather than a new `settings cf` namespace). (i) **Phase order strict numerical**: B (zone-level probe, standalone) → C (HTML-file verification, depends on gsc_admin.py extension) → D (check-token verb + GSC error parsing) → E (docs wrap). |
| v25.B | ✅ | **Step 3.5 zone-level DNS:Edit probe.** New `cloudflare.probe_zone_write_capability(zone_id) -> ZoneWriteProbe` helper — POSTs to `/zones/{id}/dns_records` with a deliberately-invalid TTL (`2`; CF requires `1` or `60-86400`). 403 → `can_write=False`, surfaces missing-scope hint; 400 → auth passed, validation rejected the bogus payload → `can_write=True`; 401 → token globally invalid → `can_write=False` with distinct hint; 200/201 (unexpected) → cleanup-DELETE then `can_write=True`; 404 / 5xx → `CloudflareAPIError`. Wired into `_deploy_cf_unified` immediately after `ensure_zone` returns. When `can_write=False`: prints "[red]✗[/] Token cannot write DNS records on this zone" + dashboard URL + token-edit instructions + exit 8 (consistent with the v15.R sequential-code pattern; PRD's "exit 2" sketch superseded by the operational pattern). When `can_write=True`: prints "[green]✓[/] Zone DNS:Edit OK"; pipeline continues. 8 new tests via `httpx.MockTransport`. Shipped 2026-05-22 PM. |
| v25.C | ✅ | **HTML-file GSC verification.** `gsc_admin.get_verification_token(domain, *, method)` accepts `method ∈ {"FILE", "DNS_TXT"}` (default `"FILE"` per v25.A decision a). New `gsc_admin.write_verification_file(project_dir, token) -> Path` writes `<project_dir>/public/<token>` with body `google-site-verification: <token>` (Google spec); raises `GSCAdminError` if `public/` missing (structural fallback signal). New `gsc_admin.wait_for_verification_file_live(domain, token, *, intervals=...)` HEAD-polls `https://<domain>/<token>` with backoff (~180s budget; tries immediately + once per interval). `gsc_admin.verify_domain(domain, *, method)` also accepts method; URL query + site payload shape switches accordingly. `_deploy_step9_gsc` split into `_step9_file_verify` (FILE-method orchestration: get_token → write_file → git add + commit + push → wait_for_live → verify_domain) and `_step9_dns_verify` (DNS_TXT path preserved from v24.C). Orchestrator tries FILE first; on `("fallback", reason)` (no `public/` → HG static-only sites), runs DNS_TXT instead. Soft-fail semantics preserved end-to-end. 14 new tests + 13 v24.C tests migrated to pass `project_dir=tmp_path` (exercises FILE → DNS fallback path naturally). Suite 2642 passed. Shipped 2026-05-23. |
| v25.D | ✅ | **`settings cloudflare check-token` diagnostic + GSC 403 error-body parsing.** `cloudflare.diagnose_token() -> TokenDiagnostic` probes `/user/tokens/verify`, `/accounts` (per-account Pages:Edit / Workers:Edit / Settings:Read), `/zones?per_page=100` (per-zone DNS:Edit via the v25.B `probe_zone_write_capability`). Returns typed `TokenDiagnostic` + `AccountDiag` + `ZoneDiag` dataclasses with flat `missing_account_permissions` / `missing_zone_permissions` lists. New `lamill settings cloudflare check-token` CLI command renders per-account + per-zone table; on gaps prints dashboard URL + the 7 permissions lamill needs + the `lamill settings apikeys set` follow-up. (Pre-populated `?permissionGroupKeys=` URL deferred — CF's encoding isn't well-documented; manual permission list is more reliable.) `gsc_admin.classify_403(error_body) -> (cause, hint)` distinguishes three causes: `insufficient_scope` (re-consent), `service_disabled` (enable Site Verification API in GCP project — pre-populates `?project=<id>` URL when consumer metadata available; the dropaudit.co Step 9 failure mode), `invalid_grant` (token revoked). Wired into all three `_step9_*_verify` 403 branches; status now `skipped:<cause>` instead of generic `skipped:OAuth scope insufficient`. 12 new tests + 2 existing v24.C assertions updated. Suite 2654 passed. Shipped 2026-05-23. |
| v25.E | ✅ | **Docs sync wrap.** Marked v25.B/C/D ✅ in their ship commits; this phase updates `docs/architecture.md`: deploy-verb table row for cf-pages/cf-workers documents the new v25.B Step 3.5 + v25.C FILE-first/DNS-fallback Step 9 flow; module index entries updated for `cloudflare.py` (`probe_zone_write_capability`, `diagnose_token`) and `gsc_admin.py` (multi-method verification helpers + `classify_403`); `Projected CLI surface` adds `check-token` under `settings cloudflare`; `Net additions by phase` table adds v24.A-D + v25.A-E rows. Shipped 2026-05-23. |
| v25.F | ✅ | **Flip Step 9 default to DNS_TXT + Domain property (revert FILE-first).** Operator's permittruck.xyz first-real GSC run (2026-05-23 PM, after re-consenting OAuth + enabling Site Verification API in GCP) exposed a property-type / verification-method mismatch in v25.A's "FILE-first" design: FILE method only verifies URL-prefix properties (`https://<domain>/`), but the rest of the GSC pipeline (`add_site`, `submit_sitemap`) operates on Domain properties (`sc-domain:<domain>`) per v24.A decision (c). Verifying URL-prefix doesn't grant Domain ownership → sitemap-submit 403 "User does not have sufficient permission." Fix: since v25.B Step 3.5 already gates the pipeline on DNS:Edit being available, FILE-first to "avoid DNS:Edit" is no longer needed — DNS_TXT is always reachable. `get_verification_token(method=DNS_TXT)` + `verify_domain(method=DNS_TXT)` defaults flipped; `_deploy_step9_gsc` calls `_step9_dns_verify` first. FILE method preserved as documented fallback / future URL-prefix path (effectively unreachable in normal flow). New [ADR-0016](decisions/0016-gsc-verification-method-and-property-type-coupling.md) documents the verification-method ↔ property-type coupling rule. 1 test renamed + retargeted; suite 2667 passed. Shipped 2026-05-23. |

#### Design notes

**Why bundle three improvements into one tier.** They share a single
root cause (CF token permission model) and a single value frame
(operator-side dashboard pain). Splitting into v25/v26/v27 would
fragment the docs ceremony for work that's coherent as one piece.
Operator-facing the bundle ships as "CF integration got smarter"
rather than three separate fixes.

**Why HTML-file verification first (vs DNS TXT first).** The file
method:
  - Works with any token that has `siteverification` scope (the
    operator's existing token already has it).
  - Doesn't need `DNS:Edit` on the zone (the dropaudit.co failure
    mode — token has zone-scoped DNS:Edit but not for this zone).
  - Doesn't need CF dashboard interaction (no manual TXT add).
  - The file persists harmlessly; Google re-checks periodically;
    removal would un-verify. Standard SEO practice keeps it.

The DNS TXT method has fewer requirements (works for sites that
aren't deployed yet) but in practice all lamill-managed sites are
deployed at Step 9 (it runs after Step 8 live probe). So the file
method is universally applicable for the lamill use case.

**Why Step 3.5 probe attempts a write vs reads policies.** CF's
`/user/tokens/verify` returns a policies array, but the array's
shape is undocumented for machine-parsing — it includes permission
group names like "DNS Write" that don't directly map to API
operations. A real write-attempt against the specific zone is the
cleanest signal: either 200 / 400 (token can write, just our
payload was rejected) or 403 (token can't write). The probe uses a
deliberately-invalid payload to ensure a 400 on success — we never
actually modify state.

**ADR-0014 scope**. The multi-method verification posture + zone-
level pre-flight probe pattern are both load-bearing for future
CF + Google integrations (future Workers Routes work, future GA4
property creation alternatives, etc.). They're not just v25-local
implementation choices; they establish patterns the rest of the
pipeline will reach for. Hence the ADR.

**Why v25.D bundles the GSC error-body parsing** (vs a standalone
fix). v25.D's overarching goal is "operator can diagnose CF + GSC
token issues without trial-and-error mid-pipeline". The GSC 403
error-body parsing serves the same purpose — distinguishes three
distinct failures the operator might encounter, each with a
specific actionable hint. Same shape as the rest of v25.D's
diagnostic work; same module's commit; same testing posture.

### v26 — fleetwide canonical-redirect conformance *(new 2026-05-25 after homeloom.app's 307-redirect blocked Google indexation)*

Adopt apex-as-canonical with permanent (308) redirect from www as the
fleetwide standard, and ship a check that enforces it on `fleet seo` /
`project seo`. The trigger was a real operator-observed regression on
homeloom.app (Vercel-hosted, www-as-canonical with a 307 temporary
redirect from apex) — Google's URL Inspection returned `page with
redirect (NEUTRAL)` for the apex and refused to index the www variant
either. The 307 ate the canonical signal entirely; the homepage was
non-indexable until the redirect type flipped.

The same misconfiguration is structurally likely to recur as the fleet
grows: Vercel and other PaaS providers expose apex-vs-www and 307-vs-308
as separate dashboard controls, and the operator-friendly defaults
don't always match SEO-optimal ones. Without a check, each new site is
a fresh chance to land in the same hole.

#### Phases

| # | Status | Feature |
|---|---|---|
| v26.A | ✅ | **Kickoff planning.** Lock decisions before implementation: (a) **Canonical is apex** for the entire fleet — bare domain (`<domain>`) is the 200 endpoint; matches CF Pages/Workers defaults (most of fleet) + HSTS-preload requirements + cleaner share URLs. www-as-canonical is non-conformant. (b) **Required redirect type is 308 or 301** (permanent); 307 / 302 fail the check — Google holds signal-transfer indefinitely on temporary redirects. (c) **HTTP→HTTPS** is in scope of the same check (`http://<apex>/` must 308→ `https://<apex>/`); folds naturally into the redirect-chain probe. (d) **Trailing-slash policy** is OUT of scope — `<link rel="canonical">` (CHECK_072) + framework defaults handle that orthogonally; a separate check can land later if GSC flags duplicates. (e) **HSTS preload** is OUT of scope — separate concern, lower-priority, separate check. (f) **www DNS absent is PASS** — sites without a www DNS record at all (CF Pages default) satisfy the rule trivially; no www → no possibility of split-canonical. (g) **Severity ramp**: ship as `warn` for one soak cycle (lets operator audit fleet without dashboard going red overnight), promote to `fail` in v26.C after offenders are fixed. (h) **Check ID = 150** (next available; current high is CHECK_149). (i) **Category = `seo/`** (runs as part of `fleet seo` / `project seo`). (j) **No ADR required** — implementation is a checklist of network behaviors, not a load-bearing architectural decision; the convention itself goes in `docs/CLAUDE.md § Locked target shapes` (light, not ADR-weight). |
| v26.B | ✅ | **Ship `CHECK_150_apex_canonical_redirect.py` at `warn` severity.** Probe sequence per domain: (1) `HEAD https://<apex>/` — must be 200 (else `fail`: "apex isn't the canonical endpoint"). (2) `HEAD https://www.<apex>/` — must be 308/301 → `https://<apex>/` (else `fail`: "www is a second canonical" OR "redirect is temporary — 308 needed"); DNS NXDOMAIN on www is `pass` (no www = no split). (3) `HEAD http://<apex>/` — must be 308/301 → `https://<apex>/` (else `fail`: "HTTP→HTTPS not permanent"). Each step ends with one `✓ ✗ ↷` marker (per global output discipline). Severity = `warn` for the soak cycle. ~3 HEAD requests × ~22 domains ≈ 5s under existing probe budget. Reuses the `requests`-session pattern from `seo/_live.py`. Add `tests/test_check_150_apex_canonical_redirect.py` covering: apex-200 + www-308 (pass), apex-307 (fail), apex-200 + www-307 (fail — temp redirect), apex-200 + www-200 (fail — split canonical), apex-200 + www-NXDOMAIN (pass — no www), HTTP-302 (fail), `requests` exception (warn: "could not reach domain"), archived sites (skipped — same posture as CHECK_042). |
| v26.C | ✅ | **`fix_tier_1` dispatch + Cloudflare fixer.** Add `fix_tier_1: FixerSpec` to `check_150_apex_canonical_redirect.py` (mirrors v6 fixer pattern; check-fix pairing). Dispatcher reads `lamill.toml [deploy].platform` and routes to per-platform helpers. **First helper: CF Pages + CF Workers** — toggles `always_use_https` setting via the existing `cloudflare.py` client (`PATCH /zones/{zone_id}/settings/always_use_https`). Covers 7 of 19 offenders (6 cf-pages + 1 cf-workers). Dry-run by default; `--apply` commits (matches CHECK_057 fixer posture). Returns `FixResult(status="fixed", summary="always_use_https → on")` on success; `error` with the specific 4xx/5xx body on API failure. Verification: re-runs the http-probe portion of `run()` after the toggle to confirm `http=200` → `http=308`. |
| v26.D | ✅ | **Vercel fixer.** New `vercel.py` module (parallel to `cloudflare.py`) wrapping the Vercel REST API. New `VERCEL_API_TOKEN` slot in `settings apikeys` with the same atomic-write + connectivity-probe pattern. Per-site fix: locate the project ID by domain (`GET /v9/projects?search=<domain>`); set apex as primary (`POST /v10/projects/{id}/domains/<apex>`); configure www→apex 308 redirect (`PATCH /v9/projects/{id}/domains/www.<apex>` with `redirect=<apex>` + `redirectStatusCode=308`). Covers 11 of 20 remaining offenders post-v26.C (homeloom.app, keralavotemap.site, linkedcsi.live, washcalc.app, civictools.app, lamill.io, iotbastion.com, whizgraphs.com, calcengine.site — plus Bucket E broken sites iotnews.today + lamillrentals.com once their underlying issues are resolved). Dry-run default; verification re-probes apex + www after the changes. |
| v26.E | ✗ dropped *(dropped 2026-11-25 (operator) — would only help streamsgalaxy.com)* | **HostGator fixer.** Reuses existing v11.N UAPI integration to push an `.htaccess` patch (force-HTTPS + 301 www→apex block) to the project's public_html. Covers 1 of 20 remaining offenders (streamsgalaxy.com). Pattern preserves for the 4 no-local-repo HG-shaped sites (maslist.com, veezp.com, yesuinnu.com, carrepairsite.com) if their fleet entries get wired up later. Dry-run default; verification re-probes apex + www + http after the upload. |
| v26.F | ✅ *(closed 2026-11-25 — CHECK_150 already `error` since v26.G; invariant locked in `docs/CLAUDE.md § 🔒 Apex-canonical`; residual www gaps tracked by v46.E/F + BUG-087)* | **Fleetwide audit + promote to `fail` + lock invariant.** Once v26.C/D/E ship: re-run the fleetwide CHECK_150 probe (already exists as `_classify` in the check module — can wrap as a one-off bulk runner). Expect the count to drop from `29 fail / 6 pass` toward fleet-clean. For any remaining offenders (Bucket E broken sites, no-local-repo entries): log per-site in `docs/bugs.md` with platform + reason. Once the fleet is clean (or every remaining offender has a justified exemption logged), promote CHECK_150 from `warn` to `fail` (one-line `SEVERITY` change). Update `docs/CLAUDE.md § Locked target shapes` with the apex-canonical + 308-permanent invariant + cross-link to CHECK_150 so future bootstraps inherit it. **2026-06-13: CHECK_150 severity promoted `warn`→`error`** (operator call after canonicalization bit the fleet hard; note `run()` already returned `fail` status — severity is catalog-display metadata, so this aligns the declared severity). The fleetwide bulk audit + the `docs/CLAUDE.md` lock-write remain open. |
| v26.G | ✅ | **Host-consistency triad (markup / sitemap / GSC).** 2026-06-13. CHECK_150 is network-only; these add the *consistency* layer that catches the donready coverage-break class — redirect correct, but canonical / sitemap / GSC pointing at a non-apex host: **CHECK_158 canonical-host-is-apex** (every live page's `<link rel="canonical">` host == apex), **CHECK_159 sitemap-host-is-apex** (every sitemap `<loc>` uses apex), **CHECK_160 gsc-sitemap-host-is-apex** (the GSC-registered property + sitemaps use apex — read offline from the cached `data/gsc/<domain>/` detail, no auth in the check). All `error` severity, all in lamill's catalog (reuse `_live.py` + `gsc_detail_cache`; **no rankmill split** — lamill already owns per-page canonical via CHECK_072/092). Born-compliant: the `project translate` prompt now mandates `site: "https://<apex>"` + `@astrojs/sitemap`, and the `AI_AGENTS.md` template documents the apex-only rule. Apex is the ONLY canonical host — **no `www` option** (operator-locked 2026-06-13). 20 new tests; full suite green (3318, the lone red is the pre-existing CHECK_143 drift bug). |

#### Design notes

**Why apex as canonical (vs www).** Three reasons aligned with the
existing fleet shape and SEO best practices:

  1. **Matches the existing fleet default.** CF Pages and CF Workers
     serve the apex natively without configuration; most of the
     ~22-site fleet already lands at the apex (`<domain>`) as the
     200 endpoint. Standardizing on apex is "lock in what's already
     true for ~all sites" rather than a fleetwide migration.
  2. **HSTS preload requires apex.** Future preload-list submission
     (not in scope of v26, but on the longer roadmap) needs the
     apex as the primary domain; a www-canonical site can't
     meaningfully preload.
  3. **Single canonical = single signal pool.** Either choice avoids
     split-rank, but apex consolidates onto the shorter / cleaner /
     more-shareable URL; given equal SEO weight (Google treats apex
     vs www identically for ranking), the marketing axis breaks the
     tie.

**Why 308 specifically (vs 301).** Both 301 and 308 are permanent
redirects; Google treats them identically for SEO signal transfer.
The check accepts BOTH as pass. 308 is the modern HTTP/1.1 standard
and the default Vercel/CF emit when configured for "permanent
redirect"; 301 is older but still universally supported. Refusing
either would be incorrect; refusing 307/302 is the actual gate.

**Why scope-narrow (no HSTS / trailing-slash / canonical-tag check).**
v26 covers ONE network-behavior axis (redirect-chain status codes +
targets). Folding in HSTS preload status or trailing-slash policy
would conflate concerns and make the check ID overloaded — separate
checks at different IDs are cleaner to audit, fix, and report on
independently. Each gets its own future tier if/when needed.

**Why warn-then-fail (not fail from day one).** Per the global
`feedback_quick_idempotent_default_over_blocking_waits.md` posture +
the v25 dropaudit.co lesson: a new failing check that flips the
fleet dashboard red overnight is operator-hostile, even when the
finding is legitimate. The warn cycle gives the operator one soak
window to audit, plan fixes per affected domain, and ship them
calmly. Promoting to `fail` once the fleet is clean is a one-line
change and locks in the invariant.

**Out-of-scope today, possible later:**
  - Trailing-slash conformance check (when GSC starts flagging
    duplicates across the fleet — currently none observed).
  - HSTS preload conformance + `hstspreload.org` submission helper.
  - `<link rel="canonical">` validation that the tag's `href`
    matches the apex (CHECK_072 only asserts the tag exists; it
    doesn't validate the target URL shape).
  - Bootstrap-time intervention: have `new deploy` set Vercel's
    Primary Domain to apex automatically (only relevant if/when
    the fleet starts bootstrapping more Vercel-hosted sites; most
    are CF, where the default is already correct).

**Why fix lives in v26 (not a separate v27 tier).** The fixer is the
mirror-image of the check — same canonical-redirect axis, just the
write-side. Splitting detect and remediate across tiers fragments the
abstraction; whoever picks up the work would have to cross-reference
two tiers' docs to understand the full pipeline. The v6 catalog's
established pattern is `check_NNN_*.py` declares `fix_tier_1` at
module level; v26 inherits that pattern without ceremony.

**Why dispatch on `[deploy].platform` (vs probe + infer).** lamill
already owns the canonical platform record via `lamill.toml`. Probing
HTTP headers (`server: Vercel`) is heuristic — the 2026-05-25 audit
proved how easily a single pattern (307 apex→www) maps to multiple
platforms with similar defaults. Reading the declared platform is
one TOML load per fix; cheaper than probe-and-classify.

The TOML itself can drift (calcengine.site's declared platform was
stale 2026-05-26 — declared `netlify` while Vercel was serving;
corrected via `lamill settings deploy set`). `CHECK_143 deploy-drift`
catches this class of inconsistency by comparing the declared
platform to a fingerprint of the live response; running it before
v26.D/E fix sweeps surfaces stale TOMLs before they mis-route a
fixer.

**Why ship per-platform fixers in distinct phases (v26.C/D/E split).**
Each platform's API surface is non-trivial enough that mixing two in
one phase muddies testing + commit shape. CF was the easy win (existing
`cloudflare.py` + token; ~one API call); Vercel needs a new module +
token slot + the `settings apikeys` extension. Bundling them would
force the simpler half to wait on the harder half's design decisions.
Each phase ships independent value: v26.C covered 8/19 (CF Pages +
Workers); v26.D covers 11/20 (Vercel, after calcengine.site
re-classification); v26.E covers 1/20 (HostGator). v26.F is the gate.
(Netlify was originally scoped into v26.E based on calcengine.site's
TOML declaration; the fleet actually has zero Netlify sites, so the
Netlify branch is out of scope — keeps v26.E to the one HG site.)

**Why `--apply` (not auto-apply) by default.** Mirrors lamill's
existing `project fix` posture (CHECK_012, CHECK_057, etc.). Operator
runs `lamill project fix <domain> --apply --yes` once they're ready;
default dry-run prints the diff without committing. Matches the
global `feedback_quick_idempotent_default_over_blocking_waits.md`
posture — re-running a dry-run costs nothing; an accidental write
is unrecoverable.

**Why Bucket E (broken sites) ships separately from v26.F.** Bucket E
domains (apex=500, TLS broken, CONNREFUSED) need site-level liveness
fixes that have nothing to do with the redirect chain. v26.F doesn't
wait on them; the operator can log exemptions in `docs/bugs.md`
("`iotnews.today` — apex 500, site offline; v26 doesn't apply until
the site is live again") and the promote-to-fail proceeds without
those domains.

### v27 — per-site todo + stack tracking in `lamill.toml` *(new 2026-05-28; scope expanded 2026-05-29 to absorb `[stack]` alongside `[[todo]]` — one durability pass for both additive tables; v27.A shipped 2026-05-29 — decisions locked + ADR-0017 + `[[todo]]` and `[stack]` shapes in `docs/CLAUDE.md § Locked target shapes`; v27.B shipped 2026-05-29 — both tables first-class in `lamill_toml.py`, drdebug pilot round-trips cleanly; v27.C shipped 2026-05-29 — 27 sites backfilled via `stack_classifier`, 5 flagged for operator review, 3 lack `lamill.toml`; v27.D shipped 2026-05-29 — `project todos` + `fleet todos` read views in new `todos.py` module, 12 tests; v27.E shipped 2026-05-29 — stack-aware checks (CHECK_035/036/037) read `[stack]` first + new `CHECK_151 stack-drift`, 26 tests; v27.F shipped 2026-05-29 — `fleet focus` surfaces each site's top open `high` todo as a `📝` signal (rank 1, below every live signal; `lamill.toml`-only, honors focus's never-blocks-on-a-live-fetch contract), 12 tests; v27.G/H/I shipped 2026-05-30 — surgical upsert helper (`lamill_toml_edit.py`) + `project todos --add/--done/--reopen` write verbs (preserve `[content]`/comments per ADR-0018) + `new bootstrap` auto-writes `[stack]` & seeds the 4-item starter set, 24 tests; v27.J shipped 2026-05-31 — `set_deploy` updates existing files via a generic `set_table` upsert (the deploy-migration + hosting paths were already new-file-only/safe), 5 tests)*

Two additive optional tables for each site's `lamill.toml`:

1. **`[[todo]]`** — canonical per-site work tracker, piloted in
   `drdebug.dev` (3 done + 5 open).
2. **`[stack]`** — explicit frontend-stack declaration (`astro` /
   `vite-react` / `tanstack` / `nextjs` / `sveltekit` / `wordpress` /
   `static` / `none`). Today this is re-inferred in FOUR places —
   `checks/stack/__init__.py` heuristics, `bootstrap.detect_stack_from_pkg`,
   `stack_translate.detect_stack`, and `hosting.py` (WP via the HostGator
   cPanel WordPress Manager API) — with no single source of truth and
   inconsistent vocabularies (`vite` vs `vite-react`, no `wordpress`
   constant outside hosting). HostGator-WP sites have no local markers at
   all; declaration is the only durable way to model them.

Same gating problem applies to both: the loader already tolerates unknown
tables (no `ParseError`, CHECK_059 stays green), but `write()` →
`to_dict()` emits only `schema/deploy/hosting/backend/analytics/notes`
and `tomli_w` drops comments, so any write path (`settings deploy set`,
hosting set, `new bootstrap`) silently erases the table on round-trip.
**Durability before rollout** is therefore the gating requirement, and
shipping both schemas in one writer pass is the cheapest path: same code
change, same ADR, same risk surface.

Fleet baseline (classifier ran 2026-05-29 across 37 sibling dirs):
**14 astro** (agesdk, boxchive, calcengine, dailyring, disclosur,
donready, drdebug, dropaudit, dunam, earnlog, lamillrentals, marginready,
permittruck, vijocherian) · **11 vite-react** (civictools,
cricketfansite, csinorcal, homeloom, isitholiday, keralavotemap,
kwizicle, lamill.io, levents, voltloop, washcalc) · **1 tanstack**
(airsucks) · **9 wordpress-or-static / no-local-repo** (hybridautopart,
streamsgalaxy, iotnews, iotbastion, linkedcsi, thoralox, whizgraphs,
hostkit, harmonia) · **2 sibling-tools / artifacts** (`rankmill`,
`node_modules`). One anomaly: `lamillrentals.com` carries BOTH
`astro.config.mjs` and `vite.config.ts` — likely a half-finished
migration; surfaces as `stack-drift` once v27.E lands.

Decisions locked 2026-05-28/29 (operator): schema string stays
`lamill-toml-v1` (both tables additive optional — old files parse, old
readers ignore); the writer regenerates a canonical `#` header comment
on `[[todo]]` (operator freeform comments are not preserved verbatim;
`[stack]` has no equivalent comment requirement); CLI surface scope —
**plural symmetric** `project todos` / `fleet todos` for the
collection-typed `[[todo]]`; **no operator-facing CLI** for `[stack]` —
it's a tooling-internal declaration (`new bootstrap` writes it, `v27.C`
backfills, stack-aware checks read it, `v27.E` `stack-drift` surfaces
mismatches through the existing `project check` / `fleet check`
surfaces).

#### Phases

| # | Status | Feature |
|---|---|---|
| v27.A | ✅ | **Kickoff / decisions lock — both tables.** (a) Schema stays `lamill-toml-v1`; both `[[todo]]` and `[stack]` are additive *optional* tables. (b) `[[todo]]` field schema: `status ∈ {done, open}` (required); `task` non-empty string (required); `priority ∈ {high, medium, low}` (open items only — `priority` on a `done` item is a `ParseError`). (c) `[stack]` field schema: `framework ∈ {astro, vite-react, tanstack, nextjs, sveltekit, wordpress, static, none}` required when the section is present; optional `build_tool` (e.g. `vite` under astro/tanstack). (d) CLI surface: plural symmetric `lamill project todos <d>` / `lamill fleet todos` for `[[todo]]`; **no CLI for `[stack]`** — it's tooling-internal (`new bootstrap` writes it, `v27.C` backfills, stack-aware checks read it; operator inspects via the file). (e) Writer regenerates a canonical `#` header comment above `[[todo]]`; operator freeform comments are NOT preserved verbatim through a `tomli_w` round-trip. (f) ADR-0017 captures the additive-optional schema-evolution posture — *adding an optional table doesn't bump the schema string* — so future tables inherit the rule rather than re-litigating. (g) `[[todo]]` and `[stack]` shapes locked in `docs/CLAUDE.md § Locked target shapes` so future bootstraps inherit them. **No code in this phase.** |
| v27.B | ✅ | **Both tables first-class (durability — blocks rollout).** Add `TodoItem(status, task, priority=None)` + `LamillToml.todos: list[TodoItem]`; add `StackBlock(framework, build_tool=None)` + `LamillToml.stack: StackBlock \| None`. `_parse_doc` reads `doc.get("todo", [])` and `doc.get("stack")` and validates strictly (→ `ParseError` on bad enums, missing required fields, or `priority` on a `done` item). `to_dict()` emits both when present so all four write paths round-trip them (`project_deploy.py:187` + `:719`, `hosting.py:1695`, `bootstrap.py:2082`). Writer prepends the canonical `#` header comment on `[[todo]]`. Validity rides on CHECK_059 (no new check). Tests: round-trip the drdebug pilot (todos + header comment survive); valid `[stack]` parses; bad `framework` → `ParseError`; both tables absent → fields default empty/`None`; existing v1 files without either are unaffected. |
| v27.C | ✅ | **Backfill `[stack]` fleetwide.** New `src/portfolio/stack_classifier.py` module is the single source of truth for the heuristic (used here and by v27.E's drift check). Backfill swept all sibling dirs (skip `rankmill` / `node_modules` / `tarball`) and wrote `[stack].framework` into each site's `lamill.toml` via `lamill_toml.write()`. Result 2026-05-29: **27 declared** (14 astro / 11 vite-react / 1 tanstack / 2 wordpress via known-WP operator policy: `hybridautopart.com`, `streamsgalaxy.com`); **5 flagged** with no JS or WP markers (`iotbastion.com`, `iotnews.today`, `linkedcsi.live`, `thoralox.com`, `whizgraphs.com`) — operator decides framework; **3 lack `lamill.toml`** (`harmonia`, `hostkit.app`, `levents`) — out of scope. `lamillrentals.com` resolved to `astro` via the dep tiebreaker (`astro` is in deps, `vite.config.ts` is the migration artifact); v27.E `stack-drift` will surface the lingering vite config. The 27 sibling `lamill.toml` files are locally modified (uncommitted in their sibling repos) for operator review + commit. Todos remain LAZY (drdebug stays the reference, no bulk-seed). |
| v27.D | ✅ | **Read views — todos only.** `lamill project todos <d>` (done dimmed; open grouped by priority; counts) + `lamill fleet todos [--priority --status]` (fleetwide worklist). Stack has no read CLI — drift surfaces through the v27.E `stack-drift` check on the existing `project check` / `fleet check` surfaces. Pure reads of `lamill.toml`; no live fetch. |
| v27.E | ✅ | **Stack-aware checks read declaration + add `CHECK_151 stack-drift`.** Existing stack-aware checks (`CHECK_035 vite-version-ok`, `CHECK_036 astro-version-ok`, `CHECK_037 build-dev-scripts`, …) read `[stack].framework` first and skip cleanly when it says `wordpress` / `static`; fall back to the existing config-file heuristic when no declaration is present. New `CHECK_xxx stack-drift` compares declared vs detected (same posture as `CHECK_143 deploy-drift` for platform), catching the `lamillrentals` two-config case + accidental in-flight migrations. |
| v27.F | ✅ | **`fleet focus` `📝` todo signal.** Each site's top open `high` todo becomes a focus one-liner (`headline`/`action` = the task), ranked below 🔴 down / ⚠️ but feeding the same `_add_signal` plumbing in `focus.py`. Reads `lamill.toml` only → honors focus's "never blocks on a live fetch" contract. |
| v27.G | ✅ | **`lamill.toml` upsert helper (`lamill_toml_edit.py`).** Surgical raw-text write primitives so any CLI mutation leaves the rest of the file — comments, `[content]`, table ordering — byte-identical. Foundation for the v27.H verbs (and the deferred legacy-path migration). Regenerates only the `[[todo]]` region from the parsed+mutated list (canonical header reused from `write()`); everything outside that span is untouched. ADR-0018 locks the upsert-not-rewrite write-surface posture. |
| v27.H | ✅ | **Todo write verbs.** `lamill project todos <d> --add "<task>" [--priority] [--due +14d\|ISO]` / `--done <n>` / `--reopen <n>` — mutate via the v27.G upsert helper (no `[content]` loss). `<n>` = 1-based file-order index shown as `[n]` in `project todos`. `--done` strips `priority` (invalid on done items per the locked shape). `--due` bakes a `(revisit ~<date>)` hint into the task text (text-only; no schema field). |
| v27.I | ✅ | **Closure.** `new bootstrap` auto-writes `[stack]` from the detector + seeds the approved 4-item starter set (`[content]` fill-in · SEO check ~2wk · GA4-receiving · GSC verify), idempotent (skips a task that already exists). `docs/CLAUDE.md § Locked target shapes` updated with the `[[todo]]` write-verb + upsert invariants. |
| v27.J | ✅ | **Legacy rewrite paths → upsert.** Audit found only `set_deploy` (`settings deploy set`) was a real clobber risk — it "create-or-update"s existing files and rebuilt the payload, dropping `[stack]`/`[[todo]]`/`[content]`. Now it upserts only `[deploy]` / `[hosting]` via a new generic `lamill_toml_edit.set_table` primitive (full `write()` reserved for new files). The other two suspects — the v10.C deploy-declaration migration (`_execute_write`) and `hosting`'s apply-declarations — both **skip-if-`lamill.toml`-exists** (new-file-only), so they were never a clobber risk and stay on `write()`. 5 tests. |

#### Design notes

**Backward-compatibility invariant — `lamill.toml` files without either
table must keep working everywhere (operator-stated 2026-05-29).** Both
`[[todo]]` and `[stack]` are additive optional in the truest sense: no
parser is allowed to *require* either, and no consumer (checks, deploy
pipeline, hosting, focus, `new bootstrap`, `settings deploy set`) may
fail or warn just because they're missing. A site with a bare `[deploy]`
block stays valid forever. Concretely: `_parse_doc` treats absent tables
as `todos == []` and `stack is None`; backfill (v27.C) is operator-policy,
not a parser requirement; stack-aware checks fall back to the existing
config-file heuristic when `[stack]` is absent; CHECK_059 still passes;
the new `stack-drift` check (v27.E) skips quietly when there's nothing
to compare. Every test plan in v27.B must include the "neither table
present" baseline.

**Why one durability pass for both tables (v27.B).** Same write-path
drops, same schema-evolution posture, same risk surface. Splitting the
writer change across two tiers would mean revising `to_dict()` twice +
re-testing the four write paths twice for no incremental safety. The
combined pass is one ADR, one commit, one round of test churn.

**Why durability is the gate (v27.B must precede v27.C/F).** The risk
isn't a broken deploy — the loader ignores unknown tables, so a
hand-added `[[todo]]` or `[stack]` parses fine today and CHECK_059 stays
green. The risk is silent data loss: `lamill_toml.write()` → `to_dict()`
only emits known sections and `tomli_w` can't carry comments. The four
write paths are `project_deploy.py:187` + `:719` (`settings deploy set`),
`hosting.py:1695` (hosting set), and `bootstrap.py:2082` (`new
bootstrap`). `settings deploy set` is the realistic clobber trigger
(operator adds a custom domain on a site that has todos or a declared
stack — both vanish on save).

**Why declare stack at all (vs continue inferring).** Today four places
redo the inference with inconsistent vocabularies (`vite` vs
`vite-react`, no `wordpress` constant outside hosting). HostGator-WP
sites have no local markers, so every check guesses from side channels.
A `[stack].framework` declaration is the single source of truth: faster
(one TOML read, no file-system probing), cleaner (checks skip-by-
declaration on `wordpress` / `static`), and enables a drift check.
Matches the existing `feedback_trust_operator_fleet_categorization`
posture — *operator declares, tools trust*.

**Why schema stays `lamill-toml-v1` (operator decision 2026-05-28/29).**
Two additive optional tables are still backward-compatible in both
directions: old files (without either) parse, older readers ignore both.
Bumping to v2 would force a decision on how the loader treats v1-vs-v2
files for zero correctness benefit. The reusable posture — *adding an
optional table doesn't bump the schema string* — is captured in the
v27.A ADR so future tables follow the rule rather than re-litigating.

**Why regenerate the comment vs adopt `tomlkit` (operator decision
2026-05-28).** `tomli_w` can't round-trip comments. `tomlkit` would
preserve all operator comments + formatting, but switching the writer to
it touches all four write paths + the serialization tests and risks
output-format churn across the fleet. A regenerated canonical `#` header
is deterministic, zero-dependency, and preserves the *data* losslessly;
freeform notes aren't preserved verbatim. Revisit `tomlkit` only if
comment fidelity becomes operator-felt friction.

**Why plural symmetric `todos`, no CLI for `stack` (operator decision
2026-05-29).** The `cli-naming-plural-symmetric` memory makes
`project todos` / `fleet todos` plural and mirrored across scopes. For
`[stack]`, the operator chose **no operator-facing CLI**: stack is a
tooling-internal declaration that `new bootstrap` writes, v27.C
backfills, and stack-aware checks read — drift surfaces through `project
check` / `fleet check` via the v27.E `stack-drift` check, not a
dedicated verb. Keeps the CLI surface area smaller; operator inspects
the value by reading the file when needed.

**Why `fleet focus` consumes todos (vs a standalone dashboard).** `focus`
is already the "where do I spend my scarce hours today" surface — it
ranks domains by their worst signal and prints an actionable one-liner
each. A high-priority open todo is exactly that kind of signal and slots
into the existing `_add_signal` ranking without a new surface. Reading
`lamill.toml` (a local cache) keeps focus's never-block-on-a-live-fetch
contract intact.

**Why backfill stack (v27.C) but lazy-rollout todos.** Stack is
deterministic for every existing site — the classifier runs in seconds
across the whole fleet and produces a definitive answer. Todos are
operator-authored content that doesn't apply until real work arises;
bulk-seeding empty arrays adds noise without value. Different shapes,
different rollout strategies.

**Why a `stack-drift` check (v27.E).** Catches the `lamillrentals.com`
two-config case automatically and surfaces accidental in-flight
migrations + stale declarations the moment they happen. Same posture as
`CHECK_143 deploy-drift` for the platform field — declaration is the
canonical record; the check enforces that on-disk markers stay aligned.

**Why no `--stack` write verb today (v27.G).** Stack declarations change
rarely (only on a real migration). `settings deploy set` already covers
occasional one-off edits, and a dedicated `--stack` flag is easy to add
later if the operator hits friction. The todo verbs themselves stay
deferred per the reactive-over-proactive posture.

### v28 — topic-aware TLD expansion in `new domain` *(new 2026-06-01 after a family-archive topic surfaced that the generic `.com/.app/.xyz` ladder misses the topically-perfect TLDs — `.family`, `.fm`, `.gift`, `.photos`; v28.A/B shipped 2026-06-01 — decisions locked + `THEME_MAP`/`TOPICAL_TLDS`/`topical_tlds_for` + `lookup_renewal`, 10 tests; v28.C shipped 2026-06-01 — topic→theme selection folded into the vocab call + in-place topical-column merge (`merge_topical=not tlds`), 14 tests; v28.D shipped 2026-06-01 — topical-fit recommendation (under-cap topical beats generic cheap) + premium over-cap topical shown/pickable but never auto-highlighted, 7 tests)*

`new domain`'s TLD ladder is generic (credible primaries + cheap-validation
lane). For topic-fitting projects it should also surface the *topically*
right TLDs — `.family` for a family service, `.fm` for voice/audio, `.video`,
`.gift`, `.photos`, `.church`, … — and let a topically-ideal-but-premium TLD
be a visible choice rather than a silently-skipped over-cap cell.

The plumbing is already there: Porkbun `/pricing/get` prices every TLD they
sell, RDAP gaps fall back to the existing `verify-at-registrar` cell state,
and v3.D already carries `ScoredOption.renewal` / `CellState.renewal` /
`--show-renewal` / `--max-price` + `over_max` ("shown but unselectable").
v28 is two new ideas on top: (1) **topic-aware auto-selection** of which
topical TLDs to merge into a given run's ladder, and (2) **premium / topical
fit** — over-cap topical TLDs stay visible (flagged, with renewal cost) and
can be *recommended*, not filtered out.

**Decisions locked (v28.A, operator 2026-06-01):** (a) **topic-aware
auto-select**, not a static widen — only the topical TLDs matching THIS
run's topic are merged in (keeps the grid bounded; a devtool doesn't get
`.family`). (b) **LLM-assisted matching** — the brainstorm step already
calls OpenAI with the topic, so it also picks the fitting TLDs from a
**curated allow-set** (guardrail against hallucinated/junk TLDs); no second
API call. (c) **Premium-not-hidden** — an over-`--max-price` topical TLD
renders flagged `premium · topical fit` with its renewal price and is
*pickable*, instead of being skipped. (d) **Renewal surfaced** for topical
picks (these are reg-cheap / renew-expensive: `.family` $5.66→$31.41,
`.life` $2→$29, `.fm` $88 flat). (e) Manual `--tlds` override stays the
power-user escape hatch.

#### Phases

| # | Status | Feature |
|---|---|---|
| v28.A | ✅ | **Kickoff / decisions lock.** Approach (topic-aware auto-select), matching mechanism (LLM-assisted from a curated allow-set), premium-not-hidden + renewal-surfacing rules, topical-fit scoring posture — all locked above. Curated topical-TLD set + theme map defined in v28.B. No code. |
| v28.B | ✅ | **Topical-TLD set + theme map + renewal lookup.** `THEME_MAP` (theme → TLDs) + flat `TOPICAL_TLDS` curated allow-set + `topical_tlds_for(themes)` resolver in `suggest.py` — family/memories (`.family .gift .photos .life`), voice/audio (`.fm`), video (`.video .cam`), photos (`.photos`), faith (`.church`), music (`.band .fm`); all confirmed Porkbun-priced. `availability.lookup_renewal` parallels `lookup_price` (renewal = the true keep cost). Renewal already populated per-cell (v3.D), so making it *visible* in the grid rides on v28.D's display. 10 tests. |
| v28.C | ✅ | **Topic-aware selection.** Folded into the existing v3.D vocab call (no second API call): `extract_vocab_and_themes` returns practitioner terms **+** themes (constrained to `THEME_MAP` keys via a `THEMES:` trailer; vocab parser ignores that line). `run_validation_pipeline(merge_topical=...)` merges `topical_tlds_for(themes)` into the run's `columns` in place (bounded `max_extra=4`, idempotent), so grid + pick-validation stay in sync without a return-shape change. CLI passes `merge_topical=(not tlds)` — topical TLDs only augment the **default** ladder; `--tlds` override unchanged. Heuristic `_themes_from_keywords` fallback on API failure / cached runs. 14 tests. |
| v28.D | ✅ | **Topical-fit recommendation + premium shown-not-highlighted.** `_decide_pick` gains a topical lane: an **under-cap** topical TLD (e.g. `.family` at $5) is recommended with `why = "topical fit"`, ranking above the generic cheap lane (beats a generic `.xyz`). An **over-cap** topical TLD is *never* the highlighted/auto pick (operator rule 2026-06-01 — picks it only in rare cases); it stays visible (`$N!` cell, + renewal when it differs) and manually pickable, and `filter_pickable_rows` keeps its row instead of dropping it. When only a premium topical is available, the Pick reads `— · premium topical available — pick manually`. Renewal stays visible via the existing `↑Nx` cliff marker. |
| v28.E | ☐ | **(Reactive) Tune the theme map** as more project topics surface; promote/demote topical TLDs by track record. |

#### Design notes

**Why topic-aware, not a static widen (v28.A).** Adding `.family` /
`.church` / `.fm` to the universal ladder shows them for *every* topic — a
devtool brainstorm doesn't want a `.family` column. Topic-aware selection
keeps the grid bounded and the columns relevant; it also lets the
recommendation favor a topical match only when the topic actually fits.

**Why LLM-assisted from a curated allow-set (v28.A).** Free-text topics
("weekly WhatsApp service… private family archive…") map to themes more
robustly via the LLM than via keyword heuristics, and the brainstorm step
*already* calls OpenAI with the topic — so it's near-zero extra cost. The
**curated allow-set** is the guardrail: the model may only pick from TLDs we
price-check and vouch for, so it can't surface a hallucinated or absurdly
expensive registry. Heuristic keyword match is the offline fallback.

**Why premium-not-hidden + renewal surfaced (v28.A).** The topically-perfect
TLD is often the expensive one (`.fm` $88, `.family` renews $31). Silently
filtering it by `--max-price` hides the *best* option; instead it renders
flagged `premium · topical fit` so it's a deliberate operator choice. And
because these TLDs are reg-cheap / renew-expensive, the grid must show
**renewal** (the real keep-forever cost), not just first-year registration —
the data is already on `CellState.renewal` (v3.D), v28 just makes it visible
for these picks.

**Why this reuses v3.D scaffolding (v28.B/D).** `ScoredOption.renewal`,
`CellState.renewal`, `--show-renewal`, and `--max-price` + `over_max` already
exist. v28 doesn't add a pricing path — it adds the curated set, the
topic→TLD selection, and the premium-pickable + topical-fit-scoring
behavior on top of the existing grid.

### v29 — seed `lamill.toml [content]` from the bootstrap interview *(new 2026-06-03 after the operator noticed `new bootstrap` collects ICP but writes it only to `AI_AGENTS.md`, leaving `lamill.toml [content]` an empty skeleton with a nag-todo; v29.A shipped 2026-06-03 — decisions locked (ICP-reuse-verbatim, all-fields-optional, single-paste collection); the ICP-coupling decision sits below the ADR bar → recorded as a `shipping-history.md` note when v29 lands, not an ADR; v29.B shipped 2026-06-03 — `content_block(values)` seed renderer + `ensure_content_block(values=)`, `tomli_w`-escaped ICP/list fields, empty render byte-identical to `CONTENT_SKELETON`, 12 tests; **scope widened 2026-06-03** — a real-data check on 4 fresh sites (dearreels/meetwhen/scopeguard/threadradar) showed the authored `AI_AGENTS.md` docs supply nearly every `[content]` field, not just `icp`, so decision (a) widens from "reuse icp" to "derive `[content]` from the authored docs"; this fires the v29.A ADR-upgrade trigger, so v29 now carries an ADR, not a shipping-history note; v29.C shipped 2026-06-04 — `content_derive.derive_content` (icp verbatim + 7 fields via one OpenAI call, schema-coerced, best-effort/never-raises) + ADR-0019, 12 mocked-LLM tests; v29.D shipped 2026-06-05 — wired into `_bootstrap_inner` (derive → seed block + gate the fill-in todo on blank fields, `law` excluded) + `BootstrapResult.content_seeded` + CLI summary line, 9 tests; v29.E reactivated + reshaped 2026-06-05 — operator chose the backfill be delivered as a CHECK + `fix_tier_1` (not a new CLI verb), consistent with v30; split into v29.E (offline parser + gated `set_content_block` replace) + v29.F (the `content-derivable` check/fix + first real-LLM validation over the 4 sites); **v29.E/F shipped 2026-06-05** — `content_derive` parser + `set_content_block` + CHECK_152 (+ its `fix_tier_1`), 23 new tests, the 4 sites backfilled live against a real key, **tier complete**)*

`new bootstrap` already collects ICP (and 4 other prose sections) and writes
them to `AI_AGENTS.md`, but `lamill.toml [content]` is appended as a hardcoded
all-empty `CONTENT_SKELETON` (`lamill_toml_edit.py:297`) with a "Fill in
[content]" nag-todo. ICP is authored once, stored twice, the second copy left
blank. The interview and the `[content]` block were built at different times —
the block arrived in the v27.I / 2026-05-30 migration — and were never unified.
v29 closes the seam: derive the `[content]` fields from the docs the operator
already authors at bootstrap, so a fully-answered bootstrap ships todo-free with
no extra questions.

**Decisions locked (operator, 2026-06-03; (a) widened same day):** (a) **Derive
`[content]` from the authored `AI_AGENTS.md` docs** — `icp` is the `## ICP`
answer copied verbatim (single source, no double-ask); the other fields
(`site_type`, `primary_keyword`, `secondary_keywords`, `urgency_trigger`,
`penalty`, `tone`, `law`) are derived from the operator's authored sections
(esp. `## Content strategy`, which already spells out keyword targets and tone)
via one structured LLM extraction step. *Original (a) was "reuse only icp"; the
4-site real-data check showed the docs supply almost every field.* (b) **All
`[content]` fields optional** — derivation may leave a field blank, and no API
key / a failed or empty extraction leaves all fields blank; a blank keeps the
skeleton default line and re-seeds the "Fill in [content]" todo *for the blank
fields only*, honoring the `[content]` "empty is better than wrong" rule and the
`lamill.toml` additive-optional invariant. (c) **No new interview questions** —
the bootstrap interview is unchanged; `[content]` is populated by a post-
interview derivation step over the already-collected sections. Operators still
override by editing the file.

#### Phases

| # | Status | Feature |
|---|---|---|
| v29.A | ✅ | **Kickoff / decisions lock.** Decisions locked above; the ICP-coupling carried an ADR-upgrade trigger ("upgrades to an ADR only if more `[content]` fields get sourced from `AI_AGENTS.md`"). **That trigger fired** when (a) widened the same day — v29 now sources 7 fields from the docs, a provenance posture → v29 carries an ADR (written in v29.C/D's shipping unit), not a shipping-history note. No code. |
| v29.B | ✅ | **Values-aware seed renderer.** `content_block(values)` in `lamill_toml_edit.py` fills provided fields, preserves the guidance comments (dropped per seeded field), leaves unset fields at `= ""` / `[]`. `ensure_content_block(repo, values=None)` gains the arg (append-if-absent; never merges into an existing block). ICP paragraph + `secondary_keywords` list escape via `tomli_w`. All-empty output is byte-identical to `CONTENT_SKELETON` (asserted). 12 tests (empty / partial / full / escaping / unknown-keys / idempotent-no-merge); v27 content tests + full suite green. |
| v29.C | ✅ | **Derive `[content]` from authored sections.** New `content_derive` module: `derive_content(sections, api_key=)` copies `icp` verbatim, derives the other 7 via one structured OpenAI `/v1/responses` call (reuses `suggest.py`'s model/endpoint/parser), coerces the JSON to the field schema (`secondary_keywords`→list, unknown keys dropped, empties dropped). Best-effort: no key / HTTP error / bad JSON → "return what we have" (≥ verbatim icp), never raises. **ADR-0019** (doc-derivation provenance) shipped + indexed. 12 tests with a mocked LLM (icp-verbatim, full/partial derive, failure→icp-only, fenced-JSON, comma-string coercion, unknown-keys, empty-brief-skips-LLM, renderer round-trip). |
| v29.D | ✅ | **Wire into bootstrap + todo.** `_bootstrap_inner` runs `content_derive.derive_content(operator_inputs, api_key=get_key("OPENAI_API_KEY"))` and feeds the values to both `bootstrap_starter_todos` and `ensure_content_block`. The "Fill in [content]" todo is gated on `_content_blanks` (the 7 fields minus `law`); a fully-derived block ships todo-free, a partial one names the blanks, no-key lists all. `BootstrapResult.content_seeded` + a CLI summary line (✓ seeded N fields / ↷ left empty). 9 tests (gating + 2 end-to-end with mocked LLM: derived-todo-free, no-key-icp-only); fixed the `_render_bootstrap_summary` stub. Full suite green. |
| v29.E | ✅ | **Backfill primitives (offline).** Shipped 2026-06-05. (1) `content_derive.parse_ai_agents_sections(text)` + `sections_from_repo(repo)` — the inverse of bootstrap's renderer: brief `## ` sections → the `{heading: body}` dict `derive_content` consumes, stopping each body at the next heading of any level (excludes the `### Post-deploy checklist`) and stripping the italic guidance line + `(to be filled in)` placeholder. (2) `lamill_toml_edit.set_content_block(repo, values)` + `content_field_values`/`content_is_blank` — surgical replace of an existing `[content]` region byte-preservingly (ADR-0018), **gated to overwrite only an all-blank skeleton** (returns `False` on a populated block — never clobbers authored content), appends when absent, no-ops on no-real-seeds. 13 offline tests. |
| v29.F | ✅ | **`content-derivable` check + fix + live backfill.** Shipped 2026-06-05. **CHECK_152** (content, `warn`): fires only when `[content]` is all-blank **and** `AI_AGENTS.md` supplies derivable material (non-empty Content strategy/ICP) — `pass` otherwise (honors "empty is better than wrong"), `pass` once seeded. Its `fix_tier_1` (project/fleet `fix`): parse sections → `content_derive.derive_content` → `set_content_block` → **close the now-satisfied "Fill in [content]" starter todo** (`complete_content_todo` — the seed and the nag are two halves of the same gate, so a seeded site stops surfacing in `fleet focus`; the gating field list `CONTENT_TODO_FIELDS` was consolidated into `lamill_toml_edit` and is now reused by v29.D bootstrap, removing the duplicate). Dry-run makes no LLM call, no-key → `manual`. 11 tests (mocked LLM). **Live run done**: derived + seeded all 4 sites (dearreels/meetwhen/scopeguard/threadradar) against a real `OPENAI_API_KEY` — 7/7/8/7 fields, high quality (NRI-daughter ICP, SOC2/FedRAMP `law`, fractional-CMO ICP all extracted from the authored docs) — closing the v29 mock-only validation gap; their stale fill-in todos closed (caught in operator soak via `fleet focus`). Sibling `lamill.toml`s left uncommitted for operator review. |

#### Design notes

**Why derive from the authored docs, not ask (v29, widened 2026-06-03).** A
real-data check on 4 fresh sites showed the operator's `## Content strategy` and
`## ICP` sections already contain almost every `[content]` field — dearreels'
Content strategy literally lists *"questions to ask my mother," "long distance
grandparenting"*; meetwhen's lists *"best time to meet between [city] and
[city]"*; scopeguard's spells out the OAuth-scope / SOC2 cluster and an explicit
*"speak like a security peer"* tone. So the fields don't need to be *asked* — they
can be *derived* from prose the operator already wrote. `icp` is copied verbatim
(it's a direct paraphrase target, not an inference); the other 7 come from one
LLM extraction over the sections. This makes `AI_AGENTS.md` the single authored
source and `[content]` a derived projection — zero new interview burden.

**Why an ADR now (v29.A trigger fired).** v29.A recorded the ICP-coupling as
below the ADR bar *with* an explicit upgrade trigger: "if more `[content]` fields
get sourced from `AI_AGENTS.md`." Widening (a) to derive 7 fields is exactly
that — `[content]` becomes a derived projection of the authored docs, a
provenance posture future readers will ask "why" about (why is `[content]`
LLM-derived, not authored directly? what's the source of truth on conflict?).
The ADR ships in v29.C's unit.

**Invariants honored.** Seeding goes through the surgical `lamill_toml_edit`
append (ADR-0018 upsert-not-rewrite), never a `write()` that would clobber
`[content]`/comments. The block stays additive-optional — absent or empty is
still valid everywhere, and the all-empty render must stay byte-identical to
today so CHECK_059 and the existing round-trip tests stay green.

**Main implementation subtlety (v29.B).** The ICP paragraph carries quotes,
apostrophes, and newlines → emit it as a safe TOML string (via `tomli_w`, which
escapes them inline); `secondary_keywords` emits as an array. That's the bulk of
v29.B's test surface.

**Why backfill is a check + fix, not a CLI verb (operator, 2026-06-05).** When
v29.E was picked up, the operator chose the v30 shape: a standing CHECK
(`content-derivable`) + its `fix_tier_1`, so `fleet fix` backfills the fleet with
no new command surface and dry-run-by-default validation. The known tension —
`[content]`'s "empty is better than wrong" posture vs. a check that nudges on
empty — is resolved by firing the warn *only* when the authored `AI_AGENTS.md`
actually supplies derivable material (non-empty `## Content strategy`/`## ICP`);
a thin brief stays silent, and any seeded field flips the check to `pass`. So the
nudge appears exactly where derivation would succeed, nowhere else.

**The two offline primitives (v29.E) and the gated replace.** Backfill can't reuse
`ensure_content_block` (append-if-absent — the 4 legacy sites already carry an
empty block), so v29.E adds `set_content_block(repo, values)`: a surgical replace
of the existing `[content]` region (byte-preserving the rest, ADR-0018) **gated to
overwrite only an all-blank skeleton** — it refuses to touch a block with any
populated field, so an operator-authored or partially-seeded `[content]` is never
clobbered. The `AI_AGENTS.md`-section parser is the inverse of bootstrap's
renderer (file → `operator_inputs`-shaped dict). Both are LLM-free and fully
unit-tested before the live run.

**Closing the validation gap (v29.F).** Every v29 test mocks the OpenAI call, so
real derivation quality is unproven. v29.F's first apply is a preview over the 4
empty-`[content]` sites (rich docs: dearreels' "questions to ask my mother",
scopeguard's OAuth-scope/SOC2 cluster) → operator eyeballs → apply. That run is
both the backfill and the validation.

**Docs same-commit.** prd.md phase rows, `architecture.md` (bootstrap mechanism +
the content-seed renderer + the `content_derive` step + the v29.E parser/replace +
the v29.F check/fix), and the new ADR for the doc-derivation provenance posture
(ships with v29.C).

### v30 — post-publish indexing as a check + fix *(new 2026-06-05 after evaluating IndexerHub (indexerhub.com); full investigation + plan in `docs/indexing-module-plan.md`. Operator constraint locked 2026-06-05: **no new CLI** — deliver the capability as CHECK-catalog checks + their `fix_tier_1` fixers + one `new deploy` hook, so `fleet fix` becomes the fleetwide backfill autopilot. Skip the Google Indexing API key-rotation arms race (added to § 2 Non-goals).)*

The fleet ships sites but has **zero search-engine ping on publish**: the existing
`gsc_admin.submit_sitemap` notifies Google only, and nothing notifies the IndexNow
network (Bing/Yandex/Naver/Seznam/Yep). New URLs wait for organic crawl. v30 adds
**IndexNow notification** (free, sanctioned, one POST reaches all participating
engines — Google does not participate) and **index-regression monitoring**, both
expressed through the existing conformance machinery so older sites backfill via
`fleet fix` rather than a new command. Index *status* already exists (CHECK_147
url-indexed over the GSC URL Inspection API); v30 reuses it, not reinvents it.

**Decisions locked (operator, 2026-06-05):** (a) **No new command surface** — the
capability is two new checks with `fix_tier_1` fixers + a `new deploy` Step 10
hook + a `new bootstrap` provisioning call; `project check`/`fleet check` and
`project fix`/`fleet fix` are the only entry points. (b) **The IndexNow ping lives
inside a fixer** — a remote side effect with a re-probe, following the established
`CHECK_057` (Cloudflare zone setting) and `CHECK_150` (Vercel redirect) fixer
precedent, so no new write-surface ADR is needed for the *mechanism*; an ADR
(ADR-0020) records the *posture* ("indexing notification belongs in the
conformance/fix loop"). (c) **Backfill is two-pass** — the `public/<key>.txt` key
file must be live before a ping can verify, so `indexnow-key-present` provisions
the file (pass 1: `fleet fix` → commit → deploy), then `indexnow-submitted` pings
once the key is live (pass 2: `fleet fix`); the submit check is `warn`-severity so
it never nags a site whose key isn't live yet. (d) **`[index]` is additive-
optional** — a new optional `lamill.toml` table (`indexnow_key`,
`indexnow_enabled`); absent/`enabled = false` makes every consumer pass-or-skip,
per the additive-optional invariant. (e) **Google Indexing API is skipped** — its
only purpose is circumventing a documented 200/day quota for a use Google
restricts to `JobPosting`/`BroadcastEvent`; no fleet site qualifies. Kept as a
documented non-goal, opt-in behind `[index] google_indexing = true` only if (a)
Google opens it for general URLs or (b) the operator ships a JobPosting/livestream
site.

#### Phases

| # | Status | Feature |
|---|---|---|
| v30.A | ✅ | **Kickoff / decisions lock + `[index]` table + `indexnow-key-present` check & fix.** Shipped 2026-06-05. **ADR-0020** (indexing-in-the-fix-loop posture) written + indexed. Additive-optional `[index]` table (`IndexBlock`: `indexnow_key`, `indexnow_enabled`) in `lamill_toml.py` — absent → `None`, so the minimal `schema`+`[deploy]` file + CHECK_059 stay green. `indexnow.py` provisioning helper (`generate_key` 32-hex + `public/<key>.txt` + `[index]` upsert via `lamill_toml_edit.set_table`; idempotent — re-provision writes nothing). **CHECK_153** `indexnow-key-present` (deploy, web+lamill.toml-gated, `pass` when `indexnow_enabled = false`) + its `fix_tier_1`. `fleet fix --apply` now backfills key files fleetwide. 17 tests; full suite green (3064). No new auth, no new CLI. |
| v30.B | ✅ | **Sitemap-diff + IndexNow POST client.** Shipped 2026-06-05. `indexnow.py`: `submit_urls()` httpx-direct POST to `https://api.indexnow.org/indexnow` (`{host,key,keyLocation,urlList}`, ≤10k) with a transient-vs-permanent split (429/5xx → httpx raises for backoff; non-429 4xx → `IndexNowError`). `fetch_sitemap_urls()` resolves the sitemap from the `robots.txt` `Sitemap:` line (fallback `/sitemap.xml`) and expands a `<sitemapindex>` into its children — so it dodges the v32.G `/sitemap.xml`-vs-`sitemap-index.xml` trap. Append-only per-domain `_ledger.json` under `data/index/<domain>/` (atomic) + `new_urls()` diff + `key_is_live()` pre-flight. `httpx.MockTransport` tests. |
| v30.C | ✅ | **`indexnow-submitted` check & fix (the autopilot).** Shipped 2026-06-05. **CHECK_154** `indexnow-submitted` (deploy, `warn`): fetches the live sitemap, warns when URLs aren't in the ledger; `pass` when provisioned-but-unreachable or all-submitted; n/a when IndexNow isn't enabled. Its `fix_tier_1`: dry-run lists "would submit N" (no POST), `--apply` pre-flights `key_is_live` (not-live → `manual` deferral), `submit_urls`, then `append_ledger` — ledger-gated so a re-run is `nothing-to-do`. `fleet fix --apply` pings new URLs fleetwide. 19 tests (B+C). |
| v30.D | ✅ | **`new deploy` Step 10 hook + `new bootstrap` provisioning.** Shipped 2026-06-05. `_deploy_step10_indexnow` runs after GSC Step 9 in `_deploy_cf_unified` (soft-fail, key-live pre-flight, ledger-gated — never blocks the deploy); `new bootstrap` calls `indexnow.provision` so new sites are born with `public/<key>.txt` + `[index]` that ship on first deploy. No new command. 6 tests; bootstrap suite green (112). |
| v30.E | ✅ | **`index-regression` check** *(dashboard rollup deferred)*. Shipped 2026-06-05. **CHECK_155** `index-regression` (deploy, **`warn`** — softened from the drafted `fail`: a drop can be transient/external, so it's a signal to investigate, not a hard break; no fixer — deindexing isn't operator-auto-fixable). Diffs the two most recent GSC URL-Inspection snapshots (`v16c_inspections` in `data/gsc/<domain>/`); flags a URL that was in an indexed `coverage_state` and has since left it. `pass` with <2 snapshots. 4 tests. **Deferred:** the indexed-vs-pending *dashboard columns* — presentation-only, and the underlying state is already surfaced by CHECK_147 (url-indexed) + CHECK_154 (indexnow-submitted) + this check; logged as a thin follow-up rather than blocking v30. |

#### Design notes

**Why a check + fix, not a command (operator, 2026-06-05).** The capability is
conformance-shaped: "this site should notify search engines about its live URLs,"
exactly the gap/remediate model the CHECK catalog + `fix_tier_1` already express.
Routing it through `fleet fix` gives fleetwide backfill for free (no per-site
command invocation) and inherits dry-run-by-default + `--apply` + idempotent
re-runs. This is the reactive, reuse-first path — see `for-future-projects.md`
§ "reactive > proactive" and the additive-optional invariant.

**Why the ping fits in a fixer (no new write-surface ADR).** `CHECK_057`'s fixer
calls `cloudflare.set_zone_setting` and `CHECK_150`'s calls Vercel's domain API,
both as remote side effects with a verification re-probe. An IndexNow POST is the
same shape, so ADR-0003's local-FS surfaces and ADR-0011's remote-host writes
already coexist with "fixers may call external APIs." ADR-0020 records only the
*posture* (indexing belongs in the fix loop), not a new mechanism.

**Reuse, don't duplicate.** GSC URL Inspection is already wired
(`gsc_recrawl.inspect_one_url`, consumed by CHECK_147) and the held `webmasters`
scope covers it; sitemap submission to Google already exists
(`gsc_admin.submit_sitemap`). v30 adds only the IndexNow channel + the
regression diff. The `data/index/<domain>/` store mirrors `gsc_detail_cache`
(per-domain per-date JSON, atomic writes, `fetched_at`).

**IndexNow facts that shape the design.** Google does **not** participate
(tested 2021, declined) — IndexNow reaches Bing/Yandex/Naver/Seznam/Yep, and one
POST is shared to all of them. The `<key>.txt` file at the domain root is
self-authenticating (no Bing Webmaster account needed); CF Pages serves it from
`public/` with no config. A ping gets the URL *crawled* fast, not *indexed* —
engines still decide indexing, so `indexnow-submitted` asserts "submitted," not
"indexed" (that's CHECK_147's job). No documented daily quota; `429` on
over-submission → backoff.

**Invariants honored.** `[index]` is additive-optional (loader defaults absent →
disabled; CHECK_059 + the additive-optional invariant stay green). The key-file
write and `[index]` upsert go through the surgical `lamill_toml_edit` path
(ADR-0018), never a `write()` that would clobber `[content]`/comments. The deploy
hook stays quick + idempotent (ADR-0015). URL Inspection respects the
2,000/day-per-property quota (cache-first, like CHECK_147 today).

**Non-goal added.** The Google Indexing API key-rotation arms race goes to § 2
Non-goals — circumventing a documented quota for an unsanctioned
(JobPosting/BroadcastEvent-only) use. Opt-in escape hatch only; never default-on.

**Docs same-commit.** prd.md phase rows, `architecture.md` (the `indexnow` module
+ the `data/index/` store + the two new checks + the deploy Step 10 hook), the new
checks' catalog entries, and ADR-0020 (ships with v30.A). The full investigation
lives in `docs/indexing-module-plan.md`.

### v32 — deploy-verification honesty & resilience *(new 2026-06-05 after `lamill new deploy mdburst.com --watch` reported `✓ fully live` while the apex was still a Porkbun URL-forward (302 → l.ink) on Porkbun NS — a false-green deploy. Bundles three clustered deploy false-positives into one tier: the live-probe/watch redirect-following bug + the NS-delegation-vs-registrar-API gap (incl. Porkbun URL Forwarding) + the 2026-05-31 scopeguard.xyz `1014`/pending-verification gap (this tier absorbs that bug). See `docs/bugs.md` 2026-06-05 ×2 + 2026-05-31. **Tier complete 2026-06-05** — v32.A (ADR-0022) + v32.B/C (live-probe + NS-delegation honesty) + v32.D (Porkbun URL Forwarding detect/clear) + v32.E (apex CNAME from real subdomain) + v32.F (`pending_verification` + `--repair`) + v32.G (sitemap from robots.txt). All four clustered deploy false-positives fixed + moved to `docs/bugs.md § Fixed bugs`; ~48 new tests; full suite green (3163).)*

`new deploy` can report success while the domain isn't actually serving the
deployed site. Three independent gaps let a deploy go green on a non-deployed
apex: (1) the live probe follows an off-domain 302 to a parking/forwarder host
and counts the `200` as live; (2) Step 4 trusts the registrar's stored NS value
(`getNs`) instead of the real delegation (`dig NS`), so a domain pinned to
Porkbun NS by **URL Forwarding** reads as "already cut over"; (3) the watch loop
treats any `3xx` as live and has no distinct state for CF custom-domain
`pending`/`1014`. v32 makes deploy verification *honest*: it reports the state it
can actually confirm, names the real blocker, and never paints a parked/forwarded
apex as live.

**Decisions locked (operator, 2026-06-05):** (a) **A live apex must serve the
site itself** — a 3xx whose final host's eTLD+1 differs from the domain (esp.
known parking/forwarder hosts like `l.ink`) is **not live**; report `↷ forwarded
to <host>`. Same-site redirects (apex→www, http→https) stay live. (b) **Registrar
API ≠ delegation** — "NS set at the registrar" (`getNs`) and "NS actually
delegated" (`dig NS`) are distinct states; Step 4 reports them separately and
never prints `✓ match` off the API alone. (c) **URL Forwarding is detected, and
cleared only on opt-in** — lamill reads Porkbun URL Forwarding and surfaces it as
the cutover blocker; a `--clear-forwarding` flag performs the (confirm-gated,
idempotent) registrar write, never silently. (d) **`pending`/`1014` is a named
state** — the watch loop distinguishes CF custom-domain pending-verification from
a generic timeout, with the remediation + a `--repair` re-verify path. (e) All
changes honor the ADR-0015 quick-idempotent invariant (report state, don't block).

#### Phases

| # | Status | Feature |
|---|---|---|
| v32.A | ✅ | **Kickoff / decisions lock + ADR-0022.** Shipped 2026-06-05. Decisions above locked; **ADR-0022** ("deploy verification honesty" — a live apex must serve the site; registrar-API state ≠ delegation; never false-green; the four honesty rules a–d) written + indexed in `decisions/README.md`. No code. Next: v32.B (off-domain-redirect = not-live). |
| v32.B | ✅ | **Off-domain-redirect = not-live (Bug 2).** Shipped 2026-06-05. New shared `_probe_apex_live(domain, head=)` helper classifies the followed-redirect final response via `check._classify` — `is_live` is True only for classification `live-site` (same eTLD+1). `_deploy_step8_live_probe` reports `↷ not live — forwarder/parked → <host>` instead of `✓`; `_deploy_watch_loop` sets `live_ok = apex_live` (dropped `startswith("2"/"3")`). `l.ink` added to `check.PARKED_HOST_SUFFIXES` (Porkbun URL Forwarding lands there). 8 new tests + 6 watch-loop tests updated (mocks carry `.url`). Same-site apex→www + http→https stay live; `302→l.ink` + off-domain forwarder are not-live. |
| v32.C | ✅ | **NS delegation honesty (Bug 1, Layer A).** Shipped 2026-06-05. New `_ns_delegation(domain, target)` (reads real delegation via `diagnose._dig(domain,"NS")`, normalizes trailing-dot/case, compares to target) + `_print_ns_delegation` reporter. Step 4's Porkbun **and** GoDaddy branches now print the registrar-API match *and* the real `dig NS` state as distinct lines — `✓ delegation confirmed` only when dig agrees, else `↷ NS set, awaiting delegation` (requested vs delegated shown). Propagation-aware: empty `dig` answer ⇒ `↷ not yet visible`, never a hard failure (ADR-0015). 6 tests with a stubbed `_dig`. |
| v32.D | ✅ | **Porkbun URL Forwarding detect + opt-in clear (Bug 1, Layer B — root cause).** Shipped 2026-06-05. `porkbun_dns.py`: `UrlForward` dataclass (+ `is_apex`), `get_porkbun_url_forwarding()` (`domain/getUrlForwarding/<domain>`) + `delete_porkbun_url_forward()` (`domain/deleteUrlForward/<domain>/<id>`, refuses empty id) on a shared `_post_porkbun` envelope helper. Step 4 Porkbun branch runs `_porkbun_forwarding_preflight` before the NS read: active apex forward → `↷ URL Forwarding active → pins Porkbun NS … remove at <url> or pass --clear-forwarding`. New `--clear-forwarding` flag deletes apex forwards (confirm-gated unless `--yes`, idempotent; read failures warn-not-abort). 12 tests via `httpx.MockTransport` + monkeypatch. |
| v32.E | ✅ | **Apex CNAME target from project `subdomain` (absorbs scopeguard root fix).** Shipped 2026-06-05. New `_resolve_pages_subdomain(project, slug, cf_account)` returns `(target, authoritative)`: prefers `project.subdomain`, **re-fetches** via `get_pages_project` when the just-created object doesn't carry it yet (CF assigns the suffixed `*.pages.dev` async — the create response is often empty), and only falls back to the `{slug}.pages.dev` guess as a last resort with `authoritative=False`. Step 6.5 uses it and, when guessing, prints a loud `↷ … this CNAME will 1014` warning instead of silently creating the wrong record. 5 tests (subdomain present → no refetch; empty → refetch; unreadable/error/None → flagged guess). |
| v32.F | ✅ | **`pending`/`1014` resilience + `--repair` (absorbs scopeguard resilience).** Shipped 2026-06-05. New CF helpers `get_pages_domain_status()` (GET `…/domains/{host}` → status; 404→None) + `delete_pages_custom_domain()` (DELETE; 404→False). At watch timeout, when zone+build are green but the apex still isn't serving, the loop probes the custom-domain status and returns a distinct `pending_verification` state (`✗ … stuck: pending` + a `--repair` pointer) instead of a generic `timeout` — falls back to `timeout` if the domain reads `active`. New `--repair` flag runs `_deploy_repair_custom_domain` (Step 6.6, cf-pages only): re-points the apex CNAME at the authoritative subdomain (delete-wrong + create-right) then removes + re-adds the custom domain to force re-verify, confirm-gated unless `--yes`. 9 tests. |
| v32.G | ✅ | **Sitemap URL from `robots.txt` (Bug — `@astrojs/sitemap` mismatch).** Shipped 2026-06-05. New `gsc_admin.resolve_sitemap_url(domain)` fetches the live `robots.txt` and returns its first `Sitemap:` line (case-insensitive), falling back to `https://<domain>/sitemap.xml` only when robots.txt is unreachable / 404 / has no `Sitemap:` line. Deploy Step 9 (`_deploy_step9_gsc`) now submits that resolved URL instead of the hardcoded `/sitemap.xml`. New `gsc_admin.delete_sitemap()` (idempotent, mirrors `submit_sitemap` with DELETE) clears a stale entry. Fixes the fleet-wide Astro GSC "sitemap parse errors" (`@astrojs/sitemap` emits `/sitemap-index.xml`; the SPA catch-all serves HTML for `/sitemap.xml`). 9 tests via `httpx.MockTransport`. |

#### Design notes

**Why a tier, not one-off bugfixes (operator, 2026-06-05).** Three deploy
false-positives surfaced from two real runs (mdburst.com, scopeguard.xyz) and
share one theme — *the pipeline claims more than it verified*. Layer B (Porkbun
URL Forwarding read/clear) is a net-new registrar capability, which is
feature-shaped per the version-numbering default. Bundling keeps the honesty
posture (ADR-0022) and its phases coherent rather than scattering related fixes.

**Reuse, don't reinvent.** `check.py:_classify()` (96–119) already classifies a
fetch as `forwarder`/`parked`/`for-sale` by comparing the final URL host's eTLD+1
to the domain, with `PARKED_HOST_SUFFIXES` — v32.B reuses it instead of new
redirect logic (just add `l.ink`). `diagnose._dig()` (152–163) already shells
`dig +short` — v32.C reuses it for the NS delegation check. The CF Pages project
object already carries `subdomain` — v32.E reads it instead of guessing.

**The subtle correctness point in v32.B.** The fix must NOT break legitimate
redirects: apex→www and http→https are *same-site* (same eTLD+1) and stay live.
Only a redirect whose final host is a *different registrable domain* (or a known
parking suffix) is not-live. The eTLD+1 comparison is exactly what `_classify`
already does, which is why reuse beats a hand-rolled check.

**Propagation-awareness in v32.C.** `dig NS` immediately after a cutover will lag
(registry/resolver propagation), so the check reports `requested vs delegated`
rather than failing — matching the ADR-0015 quick-idempotent posture (surface
state, let re-runs converge). A fresh deploy on a forwarded domain reads
`requested=cloudflare, delegated=porkbun + URL Forwarding active` → the operator
sees the real blocker, not a false green or a false failure.

**Invariants honored.** Every step stays idempotent and non-blocking (ADR-0015);
`--clear-forwarding` and `--repair` are explicit opt-in registrar/CF writes,
confirm-gated, following the remote-side-effect precedent (CHECK_057/150 fixers,
deploy Steps 4–9). No new always-on blocking waits (`--watch` stays the only one).

**Docs same-commit.** prd.md phase rows, `architecture.md` (Step 4 NS-honesty +
URL-forwarding preflight, Step 6.5 subdomain source, Step 8/watch redirect
classification, the `--clear-forwarding` / `--repair` flags), ADR-0022 (ships with
v32.A), and the `docs/bugs.md` Fixed-in lines (2026-06-05 ×2 + 2026-05-31) as each
phase lands.

### v33 — agent-authored site changes (`lamill project delegate <domain> "<request>"`) *(new 2026-06-05; design locked + v33.A planning 2026-06-06. Operator wants to hand a `sites/<domain>/` a slightly-complicated, multi-step instruction and have Claude implement it semi-autonomously. Reshaped 2026-06-06 from the original "one-shot host `claude -p`" into a **sandboxed, supervised, containerized** run: Claude executes **inside a fresh, disposable per-run container** (`lamill-delegate-<domain>`, built from the builder stack image; not the shared `mb1`, since the run kills its container on exit) via `docker exec` (only `sites/<domain>/` bind-mounted RW; host `~/.claude` mounted for auth — the rankmill/threadradar no-key pattern), governed by a **two-axis supervisor** (liveness = output stream flowing; progress = net diff + action novelty — catches "tokens but stuck") plus wall-clock + budget backstops; refuses on a dirty tree; verify = `make buildsh` + `project check` + Playwright-in-container visual probe; ends at an **uncommitted reviewable diff** (never auto-commits/reverts). A dedicated verb — the called-out exception to prefer-check/fix, because open-ended work has no gap to detect or green to assert. Third local-FS write surface → **ADR-0023 (Accepted 2026-06-06)**. **No `fleet delegate` for now** (operator deferred 2026-06-06); **v33.F/G/H added 2026-06-08** — a delegate ergonomics + grounding pass from the operator's `meetwhen.xyz` session: paste/pipe request input (no more shell-quoting a full prompt), a site-grounded `--append-system-prompt` with `docs/` map-on-demand, and a post-run doc trail (`Prompts.md` orchestrator-written + relevance-gated agent updates to `prd.md`/`CLAUDE.md`). **v33.F shipped 2026-06-08** (paste/pipe input + `/dev/tty` confirm); **v33.G shipped 2026-06-08** (system-prompt split via `--append-system-prompt` + `docs/` map-on-demand); **v33.I shipped 2026-06-08** (dirty-tree friction: preflight-before-paste + bootstrap gitignores `.astro/`) — reactive from the meetwhen.xyz run, with more delegate friction flagged for follow-up; **v33.J/K/L added 2026-06-08** (planned) — the delegate friction pass from continued `meetwhen.xyz` use: drop the no-value `--yes` confirm (J), a reliable paste terminator for the Ctrl-D flakiness (K), and startup visibility for the silent container-bringup wait (L, the v15.T pattern). **v33.J shipped 2026-06-08** (confirm gate removed; `--yes` now a no-op); **v33.K shipped 2026-06-08** (paste sentinel `.` + Ctrl-D fallback); **v33.L shipped 2026-06-08** (startup visibility — `on_progress` hook + CLI spinner). **Friction pass J/K/L complete.** **v33.M shipped 2026-06-08** (end-of-run output — agent summary + diff + commit command; reactive from the first real inspect-first run, where the agent's report-back was being discarded). **v33.H shipped 2026-06-08** (post-run doc trail — orchestrator-written `Prompts.md` + relevance-gated agent updates to `prd.md`/`CLAUDE.md`). **v33 tier: A–D/F/G/H/I/J/K/L/M shipped; E parked-reactive.** **v33.N shipped 2026-06-09** — fleet gitignore-hygiene backfill (`CHECK_156 astro-cache-gitignored` + fix + `CHECK_157 pnpm-lock-tracked` warn-only), the deferred existing-sites half of v33.I, triggered by the dirty-tree block recurring on meetwhen + mspproof; `fleet fix --apply` backfills the fleet. v33.E stays parked-reactive (pending real-run tuning signal). **Working order: J → K → L (friction) → H (doc trail).** **v33 tier complete 2026-06-11** — operator closed the tier after delegate proved out in real use; v33.E (supervision tuning + iterate-on-failure) dropped in favor of reactive bug-driven follow-ups.)*

lamill already drives Claude headless inside a site dir — the Tier-2 `ai_fixer`
spawns `claude -p` in `cwd=project_dir` to fix a known check, then re-runs that
check to verify (`fix_helpers.py:ai_fixer_factory`/`run_claude`). v33 points that
same engine at an **open-ended** request ("add a dark/light theme toggle") instead
of a known gap. The hard part isn't invoking Claude — it's *verifying* an
open-ended change with no `CHECK_NNN` oracle: v33's gate is build + conformance +
a rendered-output probe, and the run stops at a reviewable uncommitted diff.

**Decisions locked (operator, 2026-06-05 → reshaped + finalized 2026-06-06):**
(a) **Command = `project delegate <domain> "<request>"`** — singular action verb,
consistent with `project fix` / `translate` / `diagnose`. Single-site; no `fleet
delegate` for now. (b) **Containerized execution** — Claude runs *inside* a **fresh,
disposable per-run container** (`lamill-delegate-<domain>`, from the builder stack
image; direct `docker run`/`exec`, not the shared `mb1` — the run kills its
container on every exit) via `docker exec`, started with the instructions; **only
`sites/<domain>/` is bind-mounted RW** (not the `sites/` parent, not sibling sites,
not the `portfolio` repo). Blast radius = exactly one site dir. (c) **Auth = host `~/.claude` bind-mounted in** — the rankmill/threadradar
pattern; no API-key management, nothing added to `settings apikeys`. (d) **Bounded
+ supervised on two axes** — a host-side supervisor enforces **liveness** (output
stream flowing) *and* **progress** (net diff growth + tool-action novelty over a
rolling window). Token flow alone is not progress: stream active + ~0 net change /
repeating actions = *spinning* → killed. Hard backstops: wall-clock cap + budget
cap (inherited from `run_claude`). Every exit path (`done`/`idle`/`spinning`/
`timeout`/`budget`) clean-kills the container. (e) **Refuse on a dirty tree** —
clear cause + safe-recovery message (commit or stash); `--force` demoted to a
parenthetical. (f) **Verify = `make buildsh` + `project check` + Playwright-in-
container visual probe + Claude-as-judge** — each link catches a distinct failure;
the probe is cheap now because the run is already containerized (`Dockerfile.
playwright` exists). (g) **In-place, uncommitted; never auto-commit/auto-revert** —
the run stops at a reviewable `git diff`; the operator reviews and commits.
(h) **Dedicated verb, not a check/fix** — the called-out exception in
[[feedback_prefer_check_fix_delivery]]; the verify gate substitutes for the
conformance oracle a fixer would have. (i) **Reuses `run_claude`** — restricted
tools, budget cap, timeout, cost/duration capture from the Tier-2 path (ADR-0006).
(j) **Third local-FS write surface → ADR-0023** — beyond bootstrap (create) and
remediation (fix known gaps); safety comes from the sandbox + supervisor + verify
gate + uncommitted-review stop, not a conformance oracle.

#### Phases

| # | Status | Feature |
|---|---|---|
| v33.A | ✅ | **Kickoff / decisions lock + ADR-0023.** Design locked (a–j above); **ADR-0023** (sandboxed + supervised + verify-gated agent run as the third local-FS write surface) written + indexed. Command resolved (`project delegate`); visual-probe resolved (Playwright-in-container — cheap because containerized); execution model resolved (containerized, host `~/.claude` mounted, only site dir RW); supervision resolved (two-axis liveness+progress). No code. |
| v33.B | ✅ | **Containerized, supervised runner.** `lamill project delegate <domain> "<request>"`: refuse-on-dirty (clear cause + safe-recovery); resolve `sites/<domain>/`; bring up a fresh disposable container (builder stack image), bind-mount **only** the site dir RW + host `~/.claude`; assemble context (AI_AGENTS.md + `[stack]` + conventions via `fix_helpers`); `docker exec` Claude with the instructions; the **two-axis supervisor** (stream-liveness + progress watchdog) + wall-clock + budget bounds run host-side, streaming `✓ ✗ ↷` markers; every exit clean-kills the container and leaves the uncommitted diff (`git status`/`git diff`) with cost/duration. Verify deferred to C/D. **Live-validated 2026-06-06** end-to-end (clean throwaway site): file created, honest `✓`. Two fixes during validation: (1) claude runs as the **host user** with `HOME=/cc` + **both** `~/.claude` and `~/.claude.json` mounted (root can't use `--dangerously-skip-permissions`, and the `.json` holds auth); (2) **honesty** — stream-EOF is not success; the terminal `result` event's `is_error`/absence decides `done` vs `error` (fixes the false-green). |
| v33.C | ✅ | **Build + conformance gate (in-container).** After a clean run that changed files (container kept alive): in-container build via the site's own script (`corepack pnpm/yarn` or npm, run as the host user so output is host-owned — never host `pnpm`) + host-side `lamill project check` compared to a pre-run baseline. A build break or a pass→fail check regression ⇒ `verify-fail`; changes left uncommitted (no auto-revert). `DockerVerifier` + `backend.exec` + `run_project_checks`. **Live-validated 2026-06-06** (agent change → build OK → check no-regression → uncommitted diff). |
| v33.D | ✅ | **Visual probe + Claude-as-judge (Playwright-in-container).** Best-effort: screenshot the built `dist/` + a Claude judge (`PASS`/`FAIL`). **Operator contract (2026-06-06): the visual probe never hard-fails — any failure (no browser, serve error, judge inconclusive) → `unavailable` → the run reports `needs-review` and STOPS for the operator to eyeball + confirm; no auto-progress / no auto-iterate.** `--no-visual` skips it. Build+check path validated live; the live browser path degrades to `needs-review` by design until the operator exercises it. |
| v33.E | dropped *(2026-06-11)* | **(Reactive) Supervision tuning + bounded iterate-on-failure — DROPPED.** Was: tune the progress-window/thresholds + richer thrash detection from real runs; optionally re-invoke Claude with verify-fail context (bounded, operator-gated). **Closed by operator 2026-06-11** — delegate has proven out in real use ("worked for me a couple of times"); per the reactive-over-proactive posture, supervision tuning + iterate-on-failure stay unbuilt until a real run produces the friction that justifies them. Operator will file bugs as found. Re-open a specific piece only when a real run motivates it. (`fleet delegate` also out of scope per operator.) |
| v33.F | ✅ | **Request input ergonomics — paste / pipe, not just inline.** Triggered by the operator's 2026-06-08 `meetwhen.xyz` session: a full multi-step prompt had to be shoehorned through the shell as one quoted positional arg (the apostrophe in `visitor's` breaks `'…'`; long prompts invite quoting errors). Make `request` optional and resolve it three ways — (1) **inline arg** → unchanged (quick one-liners); (2) **no arg + interactive TTY** → print `Paste your request, then Ctrl-D:` and read `sys.stdin` to EOF; (3) **no arg + piped stdin** (`… < prompt.txt`, heredoc) → read stdin silently (free file-input; retires the need for a `--request-file` flag). Empty-after-`strip()` → abort cleanly (`no request, aborting`), mirroring an empty git commit. **Stdin-collision fix:** paste-til-EOF consumes `sys.stdin`, so the `--yes`/confirm gate's read moves to `/dev/tty` (reopen the controlling terminal — the git pattern) so pasting the prompt *and* answering the confirm both work. Touches `project_delegate`'s arg signature (`cli.py:4387`) + the confirm read only; `run_delegate` / `build_delegate_prompt` / container path unchanged — `request` still flows verbatim into `build_delegate_prompt` (`delegate.py:458`). Tests: inline still works · TTY-paste reads to EOF · piped-stdin reads silently · empty aborts · confirm reads `/dev/tty` not stdin. **Shipped 2026-06-08** — `request` Argument now optional (`[REQUEST]`); helpers `_resolve_delegate_request` / `_delegate_confirm` in `cli.py`; 13 tests (`test_delegate_v33f.py`); suite 3240 → 3253. |
| v33.G | ✅ | **Site-grounded system prompt — `--append-system-prompt` + docs map-on-demand.** Today `build_delegate_prompt` (`delegate.py:340`) folds 4 guardrail lines + a `=== SITE CONTEXT ===` block (AI_AGENTS.md + package.json + pyproject.toml, capped ~5KB via `fix_helpers.project_context`) into the single `claude -p` body. v33.G (a) **promotes** that context + guardrails to `--append-system-prompt` (the `DockerBackend.stream` cmd at `delegate.py:609`), keeping `=== REQUEST ===` as the user turn — cleaner separation, conventions weighted in the system slot; and (b) **widens grounding to the site's `docs/` as a map, not a slurp**: include AI_AGENTS.md content + a *listing* of `docs/` filenames (cheap), plus a system-prompt line instructing the agent to read the relevant docs itself via its `Read`/`Glob`/`Grep` tools (it already has them in-container). Avoids paying full-tree token/budget cost every run; scales to any `docs/` size; preserves budget for the actual work. Tests: system prompt carries guardrails + AI_AGENTS.md + `docs/` listing · request stays in the `-p` user turn · empty/absent `docs/` degrades cleanly · `--append-system-prompt` wired into the docker cmd. **Shipped 2026-06-08** — `build_delegate_prompt` split into `build_delegate_system_prompt` + `docs_listing`; backend `stream` seam gains `system_prompt`; `DockerBackend._claude_cmd` extracted + wires `--append-system-prompt`; 10 tests (`test_delegate_v33g.py`); suite 3253 → 3263. |
| v33.H | ✅ | **Post-run doc trail — `Prompts.md` (orchestrator) + `prd.md`/`CLAUDE.md` (agent, relevance-gated).** A clean delegate run should leave a trail in the site's own docs, not just a `git diff`. Two writers: (1) **`docs/Prompts.md` — orchestrator-written, deterministic.** After the verify gate passes (success only), lamill appends a dated entry in the file's documented append-only format (`## YYYY-MM-DD — delegate: <title>` / `> <request or one-line summary> · N files · $cost`). lamill owns this because it knows the exact request / date / cost / files and the parseable `## YYYY-MM-DD` H2 that `project check` reads for "last AI prompt per project" — not trusted to the agent to remember or format. Creates `Prompts.md` from the standard skeleton if absent. (2) **`docs/prd.md` / `docs/CLAUDE.md` — agent-written, relevance-gated.** A system-prompt instruction (rides on v33.G) tells the agent: if the change meaningfully alters *what the site does* → update `docs/prd.md` (behavior/features); if it alters *structure/conventions* → update `docs/CLAUDE.md`; cosmetic/copy-only → skip. Sites carry **no `architecture.md`** (confirmed across the fleet 2026-06-08 — standard site doc set is `CLAUDE.md` / `prd.md` / `growth.md` / `Prompts.md`), so the spec + conventions docs are the targets. Both updates land in the **same uncommitted reviewable diff**, reviewed + committed together — consistent with v33's never-auto-commit contract. Tests: Prompts.md entry appended in-format post-verify · skipped on verify-fail/stall · absent `Prompts.md` created · agent-routing instruction present in the system prompt · doc update surfaces in the diff. **Shipped 2026-06-08** — `append_delegate_prompt_log` (creates `Prompts.md` from skeleton if absent; deterministic `## YYYY-MM-DD — delegate` entry with summary · files · cost), wired in the CLI on a `done` run with changes (and folded into `changed_files`); `build_delegate_system_prompt` gained the relevance-gated prd/CLAUDE routing instruction (+ "don't touch Prompts.md"). 6 tests (`test_delegate_v33h.py`); suite 3277 → 3283. |
| v33.I | ✅ | **Delegate dirty-tree friction removal.** Reactive, from the operator's 2026-06-08 `meetwhen.xyz` run: the v33.B dirty-tree refusal fired *inside* `run_delegate` — i.e. **after** v33.F collected the request — so a refusal meant re-pasting the whole multi-step prompt; and the blockers were untracked generated files (`.astro/` cache, lockfile, IndexNow key) that plain `git stash` doesn't clear. Two fixes: (1) **preflight before paste** — `project delegate` now runs `preflight(domain, force=force)` (resolve site dir + clean-tree check) BEFORE `_resolve_delegate_request`, so a dirty tree (or missing site) refuses instantly with the full message and the operator never wastes a paste; the resolved `site_dir` is reused for the verify baseline (drops a redundant `resolve_site_dir`). (2) **bootstrap gitignores `.astro/`** — `bootstrap._gitignore()` now ignores Astro's generated cache, so fresh sites don't accumulate untracked junk that trips the dirty-tree precondition fleet-wide (backfill of existing sites is separate). 3 tests (`test_delegate_v33i.py`: gitignore-has-astro · dirty-refuses-before-request · preflight-strictly-before-resolve); suite 3263 → 3266. **Operator flagged more delegate friction remains beyond these two (2026-06-08) — captured for follow-up.** |
| v33.J | ✅ | **Drop the pre-run confirmation gate.** Operator-decided 2026-06-08: the `--yes` confirm adds no value for delegate. The write-surface confirm pattern (architecture.md § write-surface gates) is for surfaces that *apply* irreversible changes; delegate ends at an **uncommitted diff the operator reviews before committing**, so the prompt guards nothing — and by the time it fires, the operator has already typed the command *and* supplied a request (intent is not in doubt). Remove the confirm block from `project_delegate`; remove the now-dead `_delegate_confirm` helper + its v33.F tests; **keep `--yes`/`-y` as an accepted no-op** (operator muscle memory — removing it would error on `delegate … --yes`, the opposite of the goal). Doc: architecture.md § write-surface gates gains a delegate exemption note (safety = review-the-diff + ADR-0023's sandbox/supervisor/verify, not a pre-confirm) — **decision: a note, not a new ADR** (ADR-0023's safety model is unchanged; we're removing a redundant prompt, not a safety layer). Tests: `delegate <domain>` runs without prompting · `--yes` still parses (no-op). **Shipped 2026-06-08** — confirm gate + dead `_delegate_confirm` helper removed; `--yes` help reworded to deprecated-no-op; architecture.md § write-surface gates notes the exemption. 3 tests (`test_delegate_v33j.py`); 9 obsolete `_delegate_confirm` tests dropped from `test_delegate_v33f.py`; suite 3266 → 3260. |
| v33.K | ✅ | **Reliable paste terminator (Ctrl-D flakiness).** v33.F reads stdin to EOF, but a terminal only closes on Ctrl-D *at line start* — so a paste **without** a trailing newline needs a second Ctrl-D, which reads as "sometimes works, sometimes not." Fix: accept a **sentinel terminator** — read lines until a lone `.` on its own line, with EOF/Ctrl-D kept as a fallback. Banner becomes `Paste your request, then a line with just '.' (or Ctrl-D):`. Piped stdin (`< prompt.txt`, heredoc) is unaffected — it still reads to EOF, no sentinel needed. The sentinel line is stripped, never part of the request. Tests: lone-`.` ends input · EOF fallback still works · sentinel not folded into request · piped read unaffected · a request line that merely *contains* a dot isn't mistaken for the terminator. **Shipped 2026-06-08** — `_resolve_delegate_request` reads lines until a lone `.` (EOF fallback) on a TTY; piped stdin unchanged; banner reworded. 6 tests (`test_delegate_v33k.py`); suite 3260 → 3266. |
| v33.L | ✅ | **Startup visibility (the silent wait).** After `▸ delegate … running in sandbox…` there's a long dead gap: `backend.start()` does a `docker run` (+ a first-time `node:20-bookworm` image **pull** if uncached — a minute+), then `npm i -g @anthropic-ai/claude-code`, then `claude` boots, reads context, and plans — all before the first stream event, all silent. Apply the **v15.T pattern**: emit phase markers during `start()` (`↷ pulling image… ↷ starting container… ↷ installing claude…`) and a heartbeat/spinner until the first stream-json line (`⠋ agent starting… Ns`). Presentation-only; the supervisor/stream contract is unchanged. Tests: `start()` surfaces phase markers · heartbeat ticks until the first event · degrades on non-TTY (no spinner spam in logs). **Shipped 2026-06-08** — `run_delegate` gained an optional `on_progress(kind, detail)` hook (phase/action: starting-sandbox → agent-starting → per-tool_use → verifying); CLI drives a `rich` spinner (animates through the blocking `start()`); delegate.py stays console-free. 3 tests (`test_delegate_v33l.py`); suite 3266 → 3269. |
| v33.M | ✅ | **End-of-run output — agent summary + diff + commit command.** From the operator's first real inspect-first run (2026-06-08): a `Task 0 — inspect, report back, wait for OK` prompt correctly produced **no file changes**, but delegate discarded the agent's actual report — the *deliverable* of a report-back run — leaving only `(no file changes)`. Two fixes: (1) **surface the agent's closing summary** — `parse_stream_line` captures the `result` event's `result` text into `StreamEvent.text` → `run_delegate` → `DelegateResult.summary`; `_render_delegate_result` prints it (capped ~6KB), so inspect-first/report-back runs are actually useful. (2) **diff + commit command for runs with changes** — replaces the single `review:` line with a `diff:` command + a ready-to-paste `commit:` (`git -C sites/<d> add -A && … commit -m "delegate: <first-line snippet>"`), emitted `soft_wrap` so the long command copy-pastes intact (no rich hard-wrap mid-command); `_suggested_commit_msg` neutralizes quotes; lamill still never commits. 8 tests (`test_delegate_v33m.py`); suite 3269 → 3277. |
| v33.N | ✅ | **Fleet gitignore-hygiene backfill — the deferred half of v33.I.** v33.I fixed the bootstrap `.gitignore` *template*, but existing sites were left: they accumulate untracked `.astro/` that blocks `project delegate`'s dirty-tree gate (hit on meetwhen then mspproof 2026-06-08/09), and some carry an untracked `pnpm-lock.yaml` that passes `CHECK_031` (file-presence only) yet isn't version-controlled — a reproducibility gap behind a green check. Delivered as checks (+ one fixer) so `fleet fix` is the backfill autopilot per [[feedback_prefer_check_fix_delivery]]: (1) **`CHECK_156 astro-cache-gitignored`** (stack/warn) — for Astro sites (`[stack].framework == "astro"`, falling back to detecting `astro.config.*` when `[stack]` is absent, per the additive-optional invariant; skips non-Astro / non-web), fails when `.gitignore` lacks `.astro/`; **`fix_tier_1`** appends the `# Astro` block (idempotent). (2) **`CHECK_157 pnpm-lock-tracked`** (stack/warn) — warns when `pnpm-lock.yaml` is present but git-untracked, with an operator-action hint (`git -C sites/<d> add pnpm-lock.yaml && commit`); **no auto-fix** (staging/committing is a shared-state git op outside the file-editing fixer model). `fleet fix --apply` sweeps the `.astro/` half fleet-wide; the lockfile half stays operator-action. Tests: astro-gitignored pass/fail/skip-non-astro + `[stack]`-absent fallback + fix appends + idempotent · lockfile-tracked warn-untracked / pass-tracked / skip-absent. **Shipped 2026-06-09** — `CHECK_156` (+ `fix_tier_1`, registered fixable) + `CHECK_157` (warn-only) in `checks/stack/`, gated like `CHECK_036` (declared-stack → `astro.config.*` heuristic fallback). 11 tests (`tests/checks/test_v33n_gitignore_hygiene.py`); suite 3283 → 3294. Run `lamill fleet fix --apply` to backfill the `.astro/` half fleet-wide. |

#### Design notes

**Why a dedicated verb (the check/fix exception).** Per
[[feedback_prefer_check_fix_delivery]], capabilities default to check+fix. An
open-ended change is the explicit exception: there's no condition to detect (the
feature is absent by design until asked for) and no fixed green to assert (every
request differs). So it's a deliberate verb, and the verify gate substitutes for
the conformance oracle a fixer would have.

**The sandbox — blast radius is one site dir.** The run executes *inside* a
fresh, disposable per-run container (built from the builder's stack image, torn
down on every exit — not the shared `mb1`, whose lifecycle the operator owns),
with **only `sites/<domain>/` bind-mounted RW**.
Nothing else from the host is writable: not the `sites/` parent, not sibling
sites, not the `portfolio` repo; the builder is copied in, not mounted. An
open-ended autonomous agent gets exactly one directory to change, in an otherwise
disposable container — this is the real isolation story for the third write
surface, far stronger than "host-loose with restricted tools."

**Auth — host `~/.claude` mounted, no key management.** Reuses the
rankmill/threadradar Claude-in-Docker pattern: bind-mount the host's `~/.claude`
so the in-container `claude` is already authenticated. Nothing is added to
`settings apikeys`; there is no `ANTHROPIC_API_KEY` to manage.

**Supervision is two-axis — and `progress` is the load-bearing one.** Token flow
proves the run is *alive*, not that it's *getting anywhere* — the operator has
observed Claude burning tokens while stuck. So liveness (stream flowing) is
necessary but not sufficient. The supervisor also tracks **progress** over a
rolling window: net diff growth + tool-action novelty (fingerprint each
`tool_use` as `(tool, file, command)`; a window full of repeating fingerprints, or
edit→revert churn that nets to ~zero, is *spinning*). High token volume + low net
change + low novelty, sustained → killed. Wall-clock and budget caps sit
underneath as dumb backstops. Because the progress watchdog is what actually
catches the observed failure, it ships in the **core runner (v33.B)**, not as a
later nicety; only the window-length/threshold *tuning* defers to v33.E.

**The verification chain — each link catches a distinct failure mode.** `make
buildsh` catches "Claude broke the build." `lamill project check` catches "Claude
regressed conformance" (lockfile, scaffold, stack drift). The **visual probe**
catches the failure unique to open-ended generation: "it builds and conforms, but
the feature isn't actually there / is wrong." None of the three is redundant.

**Visual-probe mechanism (resolved in v33.A): Playwright-in-container.** The
original concern was that a headless browser would be the heaviest dependency in
the tool. That objection dissolves once the run is containerized: the browser
lives in the existing `Dockerfile.playwright` image, not the host Python package.
So v33.D ships the full rendered-output probe (serve + screenshot + Claude-as-
judge), not the lighter HTML/DOM-assertion fallback that was the alternative.

**Refuse on a dirty tree.** `delegate` reports its result as a `git diff`;
pre-existing changes would blend with the agent's and a bad run couldn't be
cleanly discarded. So it refuses on a dirty tree, naming the cause and the dirty
files and offering two safe recoveries (commit / stash) with copy-paste commands;
`--force` runs anyway but is demoted to a parenthetical ("the diff will be
muddied — not recommended").

**In-place + uncommitted + never-auto-commit/revert.** The run mutates the working
tree and stops; the operator reviews `git diff` and commits. No branch/worktree
ceremony. The "one shot" is one-shot *to a reviewable state*, not to `main`. No
mid-run steering in v33 — fire-and-forget → review diff → re-delegate with refined
instructions if wrong; interactivity becomes its own tier only if that loop
creates real friction.

**Safety + scope = a real purpose-expansion.** This moves lamill from "lifecycle +
conformance" toward "agent-orchestrated site development," which is exactly why it
carries an ADR (ADR-0023) rather than landing quietly. Safety is layered: sandbox
(one mounted dir) + supervisor (liveness + progress + wall-clock + budget) +
dirty-tree refusal + verify gate + uncommitted-review stop.

**Docs same-commit.** prd.md phase rows + design notes, ADR-0023 (ships with
v33.A), and — when v33.B lands the surface — `architecture.md § 2.1` (the third
local-FS write surface) + `docs/CLAUDE.md § Two local-FS write surfaces` (flips to
three). Until then both note the third surface as accepted-but-planned.

**v33.F — why stdin + `/dev/tty`, not a `--request-file` flag.** The trigger was
real friction: a full multi-step prompt won't pass cleanly as one shell-quoted
positional (apostrophes, length). The temptation is a `--request-file PATH` flag,
but piped-stdin already subsumes it (`delegate <domain> < prompt.txt`) *and* gives
the interactive paste path for free — one resolution rule (`inline ▸ stdin`) covers
all three input modes, so no extra flag earns its keep. The non-obvious bit is the
**stdin collision**: reading the request to EOF exhausts `sys.stdin`, so the
confirm prompt can no longer `input()` from it. Reading the confirm from `/dev/tty`
(the controlling terminal, the way git reads y/n after a piped commit) is the clean
fix — keeps the plan-then-confirm gate intact even when the request arrived via
paste/pipe. `--yes` still skips the gate entirely.

**v33.G — map-on-demand beats slurp because the agent has filesystem tools.** The
naive grounding move is to read all of `docs/` into the prompt. Rejected: the
in-container agent already holds `Read`/`Glob`/`Grep` over the whole site dir, so
it can fetch any doc it needs — pre-loading the tree pays full token cost every run
for files most changes never touch, and delegate is *budget-capped*, so context
bloat directly steals from the work budget. So v33.G gives the agent a cheap **map**
(AI_AGENTS.md content + a `docs/` filename listing) and an instruction to read what's
relevant, rather than the territory. Promoting the block to `--append-system-prompt`
is the other half — conventions belong in the system slot, the request in the user
turn.

**v33.I — preflight is a gate, so it belongs before the gathering.** The
ordering bug was subtle: v33.F made the request optional (paste/pipe), and the
dirty-tree check lived inside `run_delegate`, so the natural flow collected the
(possibly long, pasted) request *first* and only then discovered the tree was
dirty. The fix is a sequencing principle — cheap, certain refusals (docker
present, site exists, tree clean) run *before* any expensive or interactive
step (the paste, the confirm, the container). The second fix attacks the same
friction at the source: `.astro/` was never gitignored, so it accumulated as
untracked cache that tripped the clean-tree gate — a bootstrap omission, fixed
in the template (existing sites backfill separately). Both came straight from
watching a real run; the operator noted further delegate friction beyond these,
held for a follow-up pass.

**v33.J/K/L — the delegate friction pass (reactive, from real meetwhen.xyz use).**
Three pains surfaced once delegate was driven for real, and they share a theme:
the ceremony around the actual work was heavier than the work. **J (drop the
confirm)** — the write-surface confirm is a safety primitive for surfaces that
*apply* changes; delegate's output is a reviewable uncommitted diff, so the prompt
guards nothing the review doesn't already. Removing it is subtractive, not a new
feature. **K (paste terminator)** — the Ctrl-D unreliability isn't flakiness, it's
terminal line-discipline: EOF only fires at line start, so a no-trailing-newline
paste needs a second Ctrl-D. A sentinel line (`.`) makes termination deterministic
regardless; Ctrl-D stays as a fallback. **L (startup visibility)** — the silent gap
is container bringup (image pull + claude install + boot/plan); the fix is the v15.T
pattern (phase markers + heartbeat), reused not reinvented. **Deferred, not dropped:**
opt-in auto-stash for a dirty tree (#4) and prompt-replay across retries (#5) — the
operator didn't pick auto-stash, and piped stdin (`< prompt.txt`) already covers
retry-without-re-paste, so both wait for a clearer signal. These ship before v33.H
because friction-in-the-loop outranks the doc-trail nicety.

**v33.M — the deliverable isn't always a diff.** The first real inspect-first
run exposed a wrong assumption baked into delegate's output: that the *result*
of a run is its *file changes*. A `Task 0 — inspect, report back, wait for OK`
prompt produces zero file changes by design — its deliverable is the agent's
*analysis*, which delegate streamed and then discarded, leaving `(no file
changes)` and nothing to act on. Capturing the `result` event's text into
`DelegateResult.summary` and always printing it makes report-back runs
first-class. The diff/commit-command half is the smaller, asked-for part — with
one non-obvious wrinkle: a long `git … add -A && … commit -m "…"` line must emit
`soft_wrap` so rich doesn't hard-wrap a newline into the middle of a command the
operator will copy-paste. lamill still never commits — it hands over the command.

**v33.N — backfill the convention, don't just template it forward.** v33.I
fixed the bootstrap `.gitignore` template, which silently assumed new sites were
the only ones that mattered — but the fleet is mostly *pre*-v33.I sites, and the
delegate dirty-tree gate is what exposed it (twice). The durable fix is a check
the existing catalog enforces, not a one-off cleanup, so `fleet fix` keeps the
fleet converged. The `.astro/` half is a clean file-edit fixer; the
untracked-lockfile half is deliberately *not* auto-fixed — staging or committing
is a shared-state git operation, and the project's fixers only ever edit working-
tree files (a fixer that runs `git add` would leave a staged-uncommitted index
and blur the "review the diff, then commit" contract). So it warns with the exact
recovery command and lets the operator commit. Note `CHECK_031` already passed on
these sites because it tests *presence on disk*, not *git-tracking* — `CHECK_157`
closes that specific blind spot.

**v33.O — a misdiagnosis is worse than no diagnosis.** delegate's no-result
path hardcoded "agent produced no result — sandbox/auth failure," which sent
the operator chasing auth/mount/host-user bugs that were all fine. The real
cause — the 5-hour usage cap exhausted with org-level overage disabled — was
sitting in the stream (`rate_limit_event`) and on stderr the whole time, both
discarded: `DockerBackend.stream` opened `stderr=PIPE` but never read it (also
a latent deadlock — a full stderr pipe blocks the stdout loop), the process
exit code was thrown away, and the parser only knew `result`/`assistant`. The
fix is to *carry evidence, then judge from it*: parse `rate_limit_event` /
`error` / `result.api_error_status`, drain stderr on a side thread + capture
the exit code (exposed via an optional `last_run_evidence()` backend
capability so the test fakes stay untouched), and let a pure
`diagnose_no_result` rank the signals — sandbox/auth is the LAST resort, used
only when nothing else explains the silence. Two adjacent honesty gaps closed
in the same pass: the npm install ran `>/dev/null 2>&1` and its result was
unchecked (a failed install → silent no-op), now it proves `claude` is on PATH
and fails loudly with the transcript; and `--debug` persists the raw
stream-json + stderr + docker argv for post-mortem. The seam choice
(evidence on the backend, judgment in a pure function) keeps the diagnosis
unit-testable without a container.

**v33.P — honest about *starting*, not *finishing*.** v33.O made a capped run
*honest*; v33.P makes it *self-healing* — but the design hinges on one honesty
constraint the operator named: you can check quota to **start** a run, not to
**finish** one (the 5-hour cap depletes continuously and run cost is
unpredictable). So the loop never promises one-shot completion. It pre-flight-
probes the cap (a cheap **host-side** `claude -p` — the host has the auth
delegate mounts, so no doomed sandbox bringup), and on a cap hit (pre-flight OR
mid-run, read off the `rate_limit_event` v33.O already parses) it **waits out
the reset** with a live Ctrl-C-interruptible countdown and **retries** — bounded
by `--max-wait` (6h) + `--max-retries` (2). **Resume-on-cap (refined 2026-06-13,
operator):** the first cut reverted the partial before each retry, which is an
infinite no-progress loop for any task bigger than one quota window — start clean
→ burn fresh quota → cap mid-task → throw everything away → repeat. Fixed by
*never hard-discarding meaningful progress*: the partial is **kept in the tree**
so the retry resumes from accumulated work (`force` past the clean-tree
preflight; the prompt is idempotent — "make *every* route SSR + verify" just
finishes the rest), plus a recoverable backup stash (`checkpoint_partial` =
`git stash create`+`store`, tree untouched). The tree is **hard-reverted only
when the diff is empty** (no progress). All bail paths (`--no-wait`,
`--max-retries`, `--max-wait`, Ctrl-C) keep the partial too, with a continue
(re-run `--force`) / discard hint. `--no-wait` (and a **non-TTY-as-no-wait**
default — never hang CI for hours; `--wait` overrides) fails fast. The whole
loop is a pure orchestrator over an injected
`sleep`/`now`/`backend_factory`/`preflight_probe`, unit-tested without docker or
real time. Every cap message names the real fix vs the workaround: enabling
**org-level overage** removes the hard stop entirely; wait/retry is only a
workaround for the hard cap.

**v33.Q — split the work, don't just survive the cap.** Resume-on-cap lets a
big task *converge* across windows, but it still grinds the whole monolith and
loses the natural checkpoint boundaries. v33.Q makes delegate **decompose by
default**: a cheap host-side planner (`plan_subtasks` — a `claude -p` returning
a JSON array of ordered, independent, separately-verifiable, *idempotently*
phrased sub-tasks) runs first, then `run_delegate_split` runs each sub-task
through the resume-on-cap loop in turn, **accumulating in the one tree** (later
sub-tasks `force`-start from the earlier ones' work; each verify-gated against
the shared clean baseline). The chain stops at the first non-`done` sub-task,
leaving the finished work in the tree to review / re-run. The key design choice
is that the planner is *advisory and self-erasing*: it degrades to a single run
whenever it's unavailable, capped, or returns one item — so a small/atomic
request runs once (no overhead beyond one planner call) and a capped account
just falls through to the resume-on-cap wait. `--no-split` opts out to one
monolithic run. Idempotent sub-task phrasing is load-bearing: it's what lets a
fresh agent resume a partially-done sub-task (the tree is the memory) — the same
property resume-on-cap relies on, now demanded of the planner's output.

**v33.R — split *adaptively*, because the first split won't always be small
enough.** The airsucks SSR run proved the gap: the planner split "make all 7
routes SSR + sitemap" into a coarse `config` + `sitemap`, and the `config`
sub-task alone outgrew a 5-hour quota window — resume-on-cap then ground it
across multiple windows. Three reinforcing fixes, weakest assumption first: (1)
**bias the planner finer** — one sub-task per enumerated item, and *separate*
"enable the capability" from "make each item actually satisfy it + verify" (the
exact shape airsucks needed: one config step + one per route). (2) **Detect
non-convergence across windows** — the resilient loop watches working-tree
churn between caps; a resumed window that caps again with no net new diff isn't
converging (too big, or no incremental checkpoint), so it bails early with
`capped_out=True` rather than burning more 5-hour windows to learn the same
thing. (3) **Re-split on that signal** — the splitter runs sub-tasks off a
depth-bounded queue and, when one comes back `capped_out`, re-plans it into
smaller pieces in place instead of failing the chain. The design insight is
that #1 is *advisory* (the model may still under-split), so #2 makes
under-splitting *observable* and #3 makes it *self-correcting* — the planner's
fallibility is contained by a feedback loop, not trusted outright. Bounded by
`max_resplit_depth` (default 1) so it can't recurse forever; any non-quota
failure (verify-fail, real error) still stops the chain for review.

**v33.H — orchestrator owns the log, agent owns the judgment.** The split is
deliberate. `Prompts.md` is a **deterministic record** (what was asked, when, cost,
files) in a **parser-sensitive format** (`project check` reads the `## YYYY-MM-DD`
H2) — exactly the kind of thing to write mechanically from lamill, not to hope the
agent remembers and formats correctly. The `prd.md`/`CLAUDE.md` update is a
**judgment call** (is this change architecturally/behaviorally significant, and
what should the note say) with full diff context — exactly what the agent is placed
to do, gated on relevance so trivial changes don't spam docs. Both land in the one
reviewable diff, so the operator still sees and can adjust every doc write before
committing — the never-auto-commit contract is preserved. Note sites have **no
`architecture.md`** (confirmed across the fleet 2026-06-08), so the routing targets
the docs sites actually carry; introducing an `architecture.md` per site was
considered and rejected as imposing a new convention on 30+ sites for marginal gain.

### v34 — *(reserved — curated overrides layer, **DROPPED 2026-06-06** after a pre-build audit showed the durability problem is already solved by shipped work + an existing source. The triggering bug was a hand-edit to `iotnews.today` (autorenew-off + category "To be deleted") being reverted by `fleet sync`. But: (1) **`auto_renew` is now API-truth via v31** — `fleet sync --refresh` pulls GoDaddy `auto_renew`, live-validated showing iotnews/nosapta = `Off`; no overrides layer needed. (2) **`category` already has a durable home in `plan.md`** — `data.py:cleanup()` re-derives category from `plan.md`'s `### `-sections every run, so moving a domain to `### To be deleted immediately` there survives every refresh. The real defect was `plan.md`'s **false "deprecated — editing has no effect" banner**, which sent the operator to edit the generated `portfolio.json` instead; banner corrected + iotnews/nosapta moved to the deletion section (2026-06-06). A dedicated `data/overrides.json` (v34.A/B) would only duplicate durability v31 + `plan.md` already provide for the two allowlisted fields. The residual `🔴` health-view alarm on intentionally-dying domains (what v34.C addressed) is accepted as **cosmetic** — revisit only if it becomes daily-use friction; the `dark_sites`-style suppression pattern is the template if so. Original trigger: `docs/bugs.md` 2026-06-05 → now Fixed.)*

~~`data/portfolio.json` is materialized by `data.py:cleanup()`...~~ **(v34 dropped — see header. Original design preserved below for the record; not being built.)**

`data/portfolio.json` is materialized by `data.py:cleanup()` from the registrar
CSVs + classification, so any field the operator curates by hand (a deletion mark,
an autorenew-off the GoDaddy CSV hasn't caught up to) is overwritten on the next
refresh. There's no layer that carries operator intent the registrar source can't.
v34 adds a small **curated overrides layer** that `cleanup()` applies *last*, so
pinned fields survive every refresh — and teaches the health view that a
"to-be-deleted" domain going dark is expected, not a `🔴` regression.

**Decisions locked (operator, 2026-06-05):** (a) **A curated overrides file wins
over registrar-derived data** — `data/overrides.json` (hand-authored, committed),
a `{domain: {field: value}}` map applied as the final step of `cleanup()`, after
classification; an override is the source of truth for the fields it names. (b)
**Minimal overridable-field allowlist** — `category` + `auto_renew` (the two that
got reverted); widen only when a real case appears. (c) **The health view honors
"To be deleted"** — `fleet focus`/`live` demote the `🔴` dead/error alarm to an
expected "↷ to be deleted (lapses <date>)" line for those domains, mirroring the
existing `dark_sites` exclusion — intentional deaths aren't problems. (d) Overrides
are logged on apply (`✓ override applied: <domain>.<field>`), so the curation is
visible, not silent.

#### Phases

| # | Status | Feature |
|---|---|---|
| v34.A | ✗ dropped | ~~Kickoff + ADR-0024 (curated overrides win over registrar-derived data).~~ **Dropped 2026-06-06** — no ADR written; `auto_renew` durability is owned by v31 (registrar API) and `category` durability by `plan.md`, so a precedence ADR for a new overrides file has no decision left to record. |
| v34.B | ✗ dropped | ~~Overrides layer (`data/overrides.json`) in `cleanup()`.~~ **Dropped 2026-06-06** — redundant. `auto_renew` ← v31 GoDaddy API refresh (validated `Off` for iotnews/nosapta); `category` ← `plan.md` (durable, re-derived each `cleanup()`). iotnews.today + NOSAPTA.COM moved to `plan.md`'s `### To be deleted immediately` + the false "deprecated" banner corrected (the actual root cause). No new file, no code. |
| v34.C | ✗ dropped | ~~Health view honors "To be deleted".~~ **Dropped 2026-06-06** — the only genuinely-unbuilt piece (`fleet focus`/`live` would render `↷ to be deleted` instead of `🔴`), but operator accepted the residual alarm on intentionally-dying domains as **cosmetic**. Template if resurrected: the `dark_sites` suppression pattern + the `"To be deleted immediately"` category that now lives durably in `plan.md`. |

#### Design notes

**Why an overrides layer, not "just re-export the CSV" (operator, 2026-06-05).**
Re-exporting `godaddy.csv` would fix `auto_renew` once, but `category` ("to be
deleted") has no home in any registrar export, and GoDaddy-no-API means the CSV is
chronically stale anyway. A curated layer that the generator *respects* is the only
durable home for intent the registrar source can't carry — and it generalizes
beyond deletion to any future hand-curation. ADR-0024 records the precedence
(curated overrides win) so the source-of-truth order is explicit.

**Why the allowlist is tiny.** Overrides silently win over derived data, which is
powerful and dangerous — a stale override could mask a real registrar change. So
v34.B pins only `category` + `auto_renew`, the two fields that actually got
reverted; widening is a deliberate later decision, not an open door.

**Why the health-view change is in scope.** The overrides layer makes the deletion
mark durable, but a genuinely-dead domain still probes `🔴` — correct, yet noise
for an intentional death. v34.C is what actually stops iotnews/nosapta resurfacing
as "problems," reusing the `dark_sites` pattern (a category the health view treats
as expected-not-alarming).

**Relationship to thoralox.** The 2026-05-19 thoralox.com bug is the same
root-cause class (GoDaddy-no-API → stale CSV → reverted curated edits); v34's
overrides layer is also the durable home for the thoralox-style expiry/curation
drift, so that bug's display-fix can ride on this if/when picked up.

**Docs same-commit.** prd.md phase rows, `architecture.md` (the `cleanup()`
overrides step + `data/overrides.json` schema + the health-view "to be deleted"
state), ADR-0024 (ships with v34.A), and the `docs/bugs.md` Fixed-in line
(2026-06-05) when v34.B/C land.

### v31 — GoDaddy registrar API (retire the manual-CSV treadmill) *(new 2026-06-05 — the "GoDaddy has no API" premise behind every GoDaddy-staleness bug turned out to be **wrong**. GoDaddy's Management + DNS APIs are available to accounts with 1+ domains (the threshold dropped from 10 to 1; only the *Availability* search API needs 50+); the operator's **44 GoDaddy domains** (of 68 fleet) qualify outright. The prior "Not API-driven" was a deferral, not an absence. Operator flagged this as likely next-up — it has bitten repeatedly (thoralox 2026-05-19, the iotnews/nosapta revert 2026-06-05 / v34, the lamill.us + lamillrentals.com refresh friction). **v31.A/B shipped 2026-06-05** (Management API client + ADR-0021 + `fleet sync --refresh` GoDaddy pull, live-validated 34 active domains); **v31.C/D shipped 2026-06-05** — GoDaddy NS auto-push in `new deploy` Step 4 (symmetric with Porkbun, ADR-0015-idempotent) + doc/cadence cleanup; **tier complete** — GoDaddy is now fully API-driven across inventory + NS, retiring the manual-CSV staleness class for 44 of 68 fleet domains.)*

GoDaddy is 44 of 68 fleet domains, and the only way to update their expiry / status /
NS today is a hand re-exported `data/domains/godaddy.csv` — so the inventory silently
goes stale between exports (the recurring friction above). Integrating the GoDaddy
Management API makes those 44 domains auto-refresh alongside Porkbun, the same way
`fleet sync --refresh` already pulls the live Porkbun list. This retires the
staleness class at its root rather than patching each symptom.

**Decisions locked (operator, 2026-06-05):** (a) **httpx-direct client** (`godaddy.py`)
matching `gh_repo.py` / `cloudflare.py`, `sso-key KEY:SECRET` auth header, production
`api.godaddy.com`, `httpx.MockTransport` tests. (b) **Management API only** (list +
domain details + nameservers) — **not** the Availability/search API, so the 50-domain
Availability gate is irrelevant and buying-side stays Porkbun (the existing default).
(c) **Materialize to `data/domains/godaddy.csv`** in the same shape it has today, so the
downstream `cleanup()` + classification pipeline is unchanged — the CSV just stops being
hand-exported. `fleet sync --refresh` pulls GoDaddy beside Porkbun. (d) New keys
`GODADDY_API_KEY` + `GODADDY_API_SECRET` in `KNOWN_KEYS` + an `apikeys` connectivity
probe. (e) **ADR-0021** supersedes the "GoDaddy not API-driven" deferral.

#### Phases

| # | Status | Feature |
|---|---|---|
| v31.A | ✅ | **Kickoff / decisions lock + ADR-0021 + `godaddy.py` client.** Shipped 2026-06-05. **ADR-0021** (GoDaddy Management API adopted; reverses the manual-CSV deferral) written + indexed. `godaddy.py`: `list_domains()` (GET `/v1/domains`, marker-paginated) + `get_domain()` (GET `/v1/domains/{domain}` → expires/status/nameServers/renewAuto), httpx-direct + `sso-key <KEY>:<SECRET>` auth, typed `GoDaddyError` (401/403 → key hint, 429 → rate-limit), `MockTransport` tests. `GODADDY_API_KEY`/`GODADDY_API_SECRET` in `apikeys.KNOWN_KEYS` + `_probe_godaddy` connectivity tick (`GET /v1/domains?limit=1`). 9 tests; suite green. No refresh wiring yet (v31.B). |
| v31.B | ✅ | **`fleet sync --refresh` pulls GoDaddy → `godaddy.csv`.** Shipped 2026-06-05. `godaddy.fetch_inventory()` (active-only — the account carries ~30 years-old cancelled domains) + `refresh_godaddy_csv()` **merge-refresh**: updates each domain's Expiration Date / Status / Auto-renew / Nameservers from the API while **preserving** the manual export's other columns (renewal price, estimated value), adds domains new at GoDaddy, drops removed ones. `_do_godaddy_refresh()` in `cli.py` runs alongside `_do_porkbun_refresh` in `fleet sync --refresh`; soft-fail (warn, keep CSV) when keys absent. **Live-validated** against the real account: 34 active domains, and iotnews.today/nosapta.com/lamill.us correctly returned `autorenew=Off` (the staleness the manual CSV couldn't reflect). 6 tests; full suite green. |
| v31.C | ✅ | **GoDaddy registrar-NS automation in `new deploy` Step 4.** Shipped 2026-06-05. `godaddy.get_nameservers()` (GET-then-compare, sorted/lowercased) + `godaddy.set_nameservers()` (PUT `/v1/domains/{domain}` `{"nameServers": …}`, refuses empty list). Step 4 gains a `registrar == "godaddy"` branch — symmetric with the Porkbun path (GET → `ns_matches` skip-if-equal → confirm → PUT), reusing the shared `ns_matches` + exit codes 6 (read)/7 (write). **Porkbun stays the untouched default**; GoDaddy creds detected silently at Step 0 and surfaced only for GoDaddy domains; other registrars keep the manual-warn fallback. Honors the ADR-0015 idempotency invariant (probe-before-write; re-run on matching NS prints `✓ already match`). 8 tests; full suite green (3115). GoDaddy URL-forwarding read deferred to v32.D's Porkbun-forwarding shape. Needs operator validation against a real GoDaddy deploy. |
| v31.D | ✅ | **(Reactive) Doc + cadence cleanup.** Shipped 2026-06-05. `architecture.md § Provider API coverage` GoDaddy row → **API-driven** (done with v31.C) + Namecheap row reworded ("only registrar still manual after v31"). `fleet sync --refresh` help text + docstring now name GoDaddy beside Porkbun (the `_do_godaddy_refresh()` cadence already ran alongside `_do_porkbun_refresh` since v31.B — only the messaging lagged). `data.py` carried no "GoDaddy has no API" comments (the premise lived only in docs/ADR/bug-log). Historical `docs/bugs.md` entries left intact (append-only archaeology — they record what was believed at the time). **Tier complete.** |
| v31.E | ✅ | **Hotfix — GoDaddy NS update used PUT (404s); must be PATCH.** Surfaced 2026-06-09 on `iotbastion.com`'s `new deploy` Step 4: `set nameservers … HTTP 404 NOT_FOUND`. `GET /v1/domains/{domain}` succeeds (domain readable, ACTIVE) but `set_nameservers` issued `PUT /v1/domains/{domain}` — GoDaddy registers no PUT on the domain resource (updates go through **PATCH**, `nameServers` in the DomainUpdate body), so it 404'd on *every* GoDaddy domain; the v31.C write-path never actually worked. Shipped green because the v31.C test asserted `method == "PUT"` against a mock transport that accepts any verb. Fix: `c.put` → `c.patch` in `godaddy.py:set_nameservers`; test renamed + asserts PATCH (regression guard). **Needs live validation** on a real GoDaddy domain (mock confirms lamill sends PATCH, not that GoDaddy accepts it). See `docs/bugs.md` 2026-06-09. |

#### Design notes

**Why now (the premise was wrong).** Every GoDaddy-staleness bug was justified by "GoDaddy
has no API." It does — Management + DNS at the 1-domain threshold — and 44 fleet domains
qualify. High leverage: one integration retires a whole class of recurring friction across
65% of the fleet, instead of the per-symptom patches we've been writing.

**Management-only scoping.** We need *list + details + NS*, all in the Management API (1+
domains). We deliberately don't touch the Availability/search API (50-domain gate) because
buying stays on Porkbun — so the gate never applies. `sso-key` auth; the qualifying-account
quota (20k calls/mo) dwarfs ~44 detail calls per refresh.

**CSV-materialization keeps it low-risk.** GoDaddy data still lands in `data/domains/godaddy.csv`
in today's shape, so `cleanup()`, classification, `_apply_classification`, and every consumer
are unchanged — v31 only swaps *how the CSV is produced* (API vs hand-export). Same pattern as
the v15.F Porkbun refresh.

**Relationship to v34 (complementary, not redundant).** v31.B makes GoDaddy *expiry / status /
auto_renew* auto-refresh, which removes most of what v34's overrides layer was patching for
GoDaddy. But v34 still owns curated intent the registrar API can't carry — e.g. category =
"To be deleted immediately" — so the two compose: API for registrar-truth fields, overrides for
operator-curation fields (applied last in `cleanup()`).

**Docs same-commit.** prd.md phase rows, `architecture.md` (`godaddy.py` + the GoDaddy refresh
path + the Provider-API-coverage correction + the Step-4 NS automation), and ADR-0021 (ships
with v31.A).

## The [content] and [todo] blocks: what each is for

`lamill.toml` carries two human-authored blocks that look similar at a glance but do different jobs. Keeping them separate keeps the file honest.

**`[content]` is declarative configuration.** It describes what this site *is*, content-wise: who it's for, what it ranks for, what tone it speaks in, what law or pain it addresses. It is stable — fields rarely change after a site is conceived. It is authored by the human and consumed by rankmill as the source of truth for content generation and audits. lamill and rankmill both read `[content]`; only the human writes to it.

**`[todo]` is imperative work state.** It tracks what needs to happen next on this site — pending tasks, blockers, deadlines. It is volatile, edited constantly, and reflects the site's current operational status rather than its identity. It has no fixed schema.

The test: if a field still makes sense a year from now without edits, it belongs in `[content]`. If it would be stale by next week, it belongs in `[todo]`.

The boundary matters because the two blocks have different lifecycles. `[content]` wants to be edited rarely and carefully, because its values seed every piece of content rankmill produces and every audit check rankmill runs — a wrong `icp` propagates into every draft and every report. `[todo]` wants to be edited freely. Mixing them invites churn on fields that should be stable, and stagnation on fields that should move.

rankmill's own working state — what's been generated, what's been audited, when — lives in `sites/<domain>/content-draft/` (drafts), `sites/<domain>/rankmill-output/` (analysis), and `rankmill-data/` at the workspace root (fleet-wide caches and snapshots). It does not live in lamill.toml.

### v35 — code-smell + tech-debt audit pass

Operator idea (2026-06-06): a deliberate audit pass over the `portfolio` /
`lamill` codebase to surface code smells + accumulated tech debt — distinct
from feature work. Likely shape (TBD at flesh-out): inventory of long
functions / the `cli.py` monolith (already a tracked refactor), duplication,
lazy-import gaps, dead code, inconsistent error handling, test coverage
holes. Output is a prioritized debt register (→ `architecture.md § Tracked
refactors`), not a single mega-refactor. May reuse the adversarial-audit
posture from v12. **v35 CLOSED (2026-06-08):** A–D + F (cli.py split, 11,095→5,848)
+ G (dead-code) shipped; E (deploy extraction) and the remaining MEDIUM/LOW
register items dropped — see per-phase rows.

#### Phases

| # | Status | Feature |
|---|---|---|
| v35.A | ✅ | **Kickoff + audit pass — register shipped.** 2026-06-06. Four parallel sweeps (monolith structure, duplication, error/import hygiene, dead-code/coverage), all findings cross-verified against real call sites. Output = the prioritized debt register in `architecture.md § Tracked refactors § v35` (7 HIGH / 8 MEDIUM / 3 LOW + a "came back clean" section). No mega-refactor; B+ implement it phase-by-phase. H3 (four divergent stack detectors) flagged as a latent **bug**, not just debt. |
| v35.B | ✅ | **Shared HTTP layer + transient/permanent taxonomy (H4 + H7).** New `_httpapi.py` (`managed_client()` ctx + `raise_for` + `HttpApiError`/`TransientHTTPError`/`PermanentHTTPError` + canonical `RETRYABLE_STATUSES`) so the `↷`/`✗` color-code rule is enforceable fleet-wide. **ADR-0024.** Providers keep typed error classes, reparented onto the taxonomy. Migrated all five named clients — `godaddy`, `vercel`, `cloudflare` (25 sites; v32 ReadTimeout `try/except` nested in the `with`), `ga4_admin`, `gsc_admin` (managed_client also fixed an error-path client leak in the GA4/GSC `finally: pass` pattern; `verify_domain`'s poll loop keeps its explicit all-paths close by design); `serp` sources the retryable set. 26 foundation tests; full suite green (3234) after each increment. **Opportunistic remainder** (`gtrends`/`indexnow`/`porkbun_dns`) folded into v35.G. |
| v35.C | ✅ | **Stack-detector dep-primitive consolidation (H3).** Extracted shared `read_package_json` + `merged_deps` into `stack_classifier` (the canonical module); `stack_translate.detect_stack`/`validate_translation` + `bootstrap.detect_stack_from_pkg` now read deps through `merged_deps` (was copy-pasted 4×). **Finding revised:** the three detectors are *disjoint consumers* with intentionally different vocab + looseness (fleet drift-check `tanstack`/`wordpress` vs Lovable-port `tanstack-start`/`package_json_unreadable` signal vs new-bootstrap loose `react→vite`) — they don't run interchangeably, so H3 is **duplication debt, not an active correctness bug**. Full vocab unification rejected (would break each consumer's contract + tests for no operator-facing gain). 4 primitive tests; suite green (3238). |
| v35.D | ✅ | **Silent-swallow fixes (H6) + bs4 wrap.** `diagnose.probe_inventory` now records a throwing data-load on a new `InventoryLayer.errors` field (rendered as `↷`), so a broken snapshot is distinguishable from "domain absent" (was 3× bare `except: pass`). `research_gates.suggest_reductions` surfaces the cause (missing key / LLM fail) on stderr instead of a silent `[]`. Wrapped the 3 `bs4` lazy imports behind one `_bs4()` helper (typed `uv sync` hint). **Verified on read:** `decide.py` already captures the cause (`backend="skipped", error=...` — not silent) and `content_derive._call_openai` *propagates* (`raise_for_status` — not a swallow); both were H9/H10 untyped-HTTP findings, out of v35.D scope. 6 tests; suite green (3238). |
| v35.E | dropped *(2026-06-08)* | **`deploy_pipeline.py` extraction (H2) — DROPPED.** Was: extract `_deploy_cf_unified`'s inlined steps into `_deploy_stepN_*(*, ctx)` + a `DeployContext` dataclass. **Dropped by operator decision** closing out v35: the deploy pipeline is the only *outward-facing* path (real GitHub repos / CF projects / DNS / registrar NS) and the test suite is mocks, so a behavior-preserving refactor can't be safely validated without repeated real deploys — cost/risk not worth the cleanup. The pipeline **works as-is** and stays monolithic in cli.py; the `locals().get("project")` state hack + threaded-locals debt is acknowledged and accepted. Re-open only if the deploy path itself needs substantial functional change. |
| v35.F | ✅ | **`cli.py` split (H1).** Behavior-preserving extraction of the 11k-line monolith, **a verified cluster at a time** (each suite-gated; extracted modules import one-directionally + cli re-exports names so `from portfolio.cli import X` keeps working). **Increment 1:** SERP-synthesis renderers → `research_render.py` (cli.py 11095→10960). **Increment 2:** v13.B SEO-diagnostics renderer (`_render_project_seo_diagnostics` + `_coverage_glyph`/`_hint_severity_color`/`_human_age_from_iso` + `_SITEMAP_STATUS_GLYPH`) → `research_render.py` (cli.py 10960→10771). **Increment 3:** real-SerpAPI + verdict/gates/reconciliation renderers (`_render_research_v2_full`, `_render_primary_verdict_block`, `_render_reconciliation_block`, `_render_gates_block`, `_gate_marker`, `_verdict_marker` + shared leaves `_confidence_color`/`_VERDICT_COLOR`, re-exported) → `research_render.py` (cli.py 10771→10427; suite green 3240). **Increment 4 (the big one):** the entire `new domain` menu/decide/grid engine — 33 helpers/constants (`MENU_ITEMS`/`TLD_REFERENCE`/`TLD_REFERENCE_SUMMARY`, the `_menu_*` post-grid menu, `_decide_step1..6_*` + `_menu_decide`, `_render_grid`/`_render_menu`/`_render_tld_reference`/`_render_expanded_row`/`_render_decide_table`, the two orchestrators `_domain_suggest_validation`/`_domain_suggest_browse`, and the shared input parsers `parse_pick_input`/`parse_expand_input`/`parse_shortlist_input`) → new `cli_domain.py` (cli.py 10427→9019; suite green 3240). This cluster used module-level `console` 66×, so the **prerequisite** was extracting the rich `Console` singleton to a neutral `console.py` (`from .console import console`) that both cli.py and cli_domain.py depend on — breaking the would-be cli↔cli_domain cycle. The `@new_app.command("domain")` callback + topic-resolvers stay in cli.py and call the orchestrators imported from cli_domain. **Increment 5:** fleet-aggregated SEO detail renderers (`_render_fleet_seo_detail` + the `_render_top_queries_section`/`_render_top_pages_section`/`_render_page_2_opportunities_section` siblings behind `fleet seo --detail`) → `research_render.py`, converted to its console-as-param convention (cli.py 9019→8930; suite green 3240). **Increment 6:** Google Trends payload renderer (`_render_trends`, behind `new trends`) → `research_render.py`, console-as-param (cli.py 8930→8839). **Increment 7:** fleet/project check + SEO/status/GSC render cluster — 9 renderers + their 14 shared formatting leaves (`_fmt_*`, `_color_value`, `CLASSIFICATION_COLORS`/`VERDICT_COLORS`/`LIVE_CLS_COLORS`, `_CATEGORY_*`, `_MANUAL_HINTS`, `_sort_ids_by_category`, `_EMOJI_TO_RICH_COLOR`) → new `check_render.py` (23-symbol dependency closure, fully self-contained — every external dep is an import; cli.py 8839→8141; suite green 3240). **2026-06-07: operator confirmed approach A** — finish via sibling-module extraction (no `cli/` package conversion), reducing cli.py to a thin command-registration core; **deploy pipeline stays put** (v35.E territory, deferred). **Increment 8:** `new bootstrap` helper/renderer cluster — 14 helpers (operator-input collection, smart-paste, inventory/git-url/growth resolvers, preflight/summary/tree/conformance/LLM-template renderers) + 3 constants, all command-exclusive → new `bootstrap_cli.py` (cli.py 8141→7301; suite green 3240). **Increment 9:** `new validate` research-orchestration cluster (6 `_run_*`/`_prompt_for_moat`/`_update_cost_summary` passes — interpretive/audit/gates/synthesis) → new `research_cli.py` (imports renderers from research_render one-directionally; cli.py 7301→7021; suite green 3240). **Increment 10:** fleet command impl helpers (14 fns behind focus/live/domains/sync/drift/hosting — `focus`/`check_live`/`info_*`/`_fleet_hosting_impl`/refresh+watch helpers) → new `fleet_cli.py` (imports renderers from check_render; cli.py 7021→6062; suite green 3240). **Increment 11 (final):** `project fix`/`fleet fix` engine (`_run_project_fix_all`, `_list_fleet_eligible_projects` + cost/category constants) → new `fix_cli.py`; the shared repo-walk leaves (`_iterate_repos`/`_is_likely_repo`, also used by `fleet_check`) hoisted to a neutral `repo_walk.py` to break the cli↔fix_cli cycle (cli.py 6062→5848; suite green 3240). **v35.F complete (approach A):** cli.py 11,095→5,848 — now the typer command-registration core + the deploy pipeline (~1.9k lines, intentionally retained as v35.E territory). Behavior-identical throughout; bootstrap validated in real use 2026-06-07. Sibling modules: `console`/`cli_domain`/`research_render`/`check_render`/`bootstrap_cli`/`research_cli`/`fleet_cli`/`fix_cli`/`repo_walk`. Full `cli/`-package conversion explicitly NOT done (operator chose sibling-module approach). |
| v35.G | dropped *(2026-06-08)* | **(Reactive) MEDIUM/LOW cleanup — partially shipped, remainder DROPPED.** **Shipped (kept):** dead-function deletion — `fix_registry.all_fixable_check_ids` + `data.domain_to_registrar` (both 0 refs; commit `ef135b8`). **Dropped** closing out v35: `host_classify.py` consolidation (same *disjoint-consumers* shape as H3 — divergent vocab across 3 host-classifiers; unification would break each consumer's contract for no operator-facing gain), `project_hosting_render` test backfill, and lazy-import hoisting. These are acknowledged debt, not blocking; re-open individually if they cause real friction. |

### v36 — `project seo` problem-surfacing SEO diagnostic (why a site earns no traffic)

*(Renumbered v38→v36 by operator swap 2026-06-13; fleshed same day. **Re-scoped
2026-06-13** from the narrower "sitemap-warning analyzer" into a full
problem-surfacing diagnostic after the airsucks.com case showed `project seo`
green-washes a site that earns nothing — see `bugs.md` 2026-06-13. The
sitemap-honesty work below subsumes the original warning-analyzer idea; the
GSC-warning-catalog reproduction (old v36.A) is deferred as a later enrichment.
Old v36 auction/expired discovery → now v38.)*

**Scope decision (operator, 2026-06-13): project-`seo`-only.** The State grade
lives in the single-domain `project seo` path; the shared `overall_status()` /
`fleet seo` / `fleet dashboard` emoji grade is **unchanged** (the heavy per-URL
probes never run across the fleet). `project seo` renders its own State line
above the table + a Blockers section below.

Operator friction (2026-06-06, hybridautopart.com): `fleet focus` /
`project seo` surface "GSC: sitemap warnings (3)" as a bare **count** the
operator can't see or act on — because **the GSC API returns warning counts
only, never the warning text** (the detail is UI-only). Idea: when GSC reports
`warnings > 0`, lamill **independently inspects the sitemap(s)** and
reproduces the likely issues against GSC's known sitemap-warning catalog —
each mechanically checkable: URLs blocked by robots.txt, non-200 / redirect
URLs, noindex URLs (meta + `x-robots-tag`), host/protocol mismatch vs the
property, XML/date/namespace validity, empty/oversized. `project seo` shows
the **detail** (or a "no reproducible issues → likely stale (fetched Nd ago)"
verdict + the GSC UI deep-link); `fleet focus` keeps the count headline.
Belongs in portfolio (enhances existing `project seo` GSC diagnostics, not
the separate SEO pipeline). Live proof 2026-06-06: ran the analysis on
hybridautopart's 51 sitemap URLs — all 200, same host, none noindex, robots
clean → the 3 warnings are stale.

#### Phases

| # | Status | Feature |
|---|---|---|
| v36.A | ✅ | **Kickoff / decisions locked (2026-06-13).** Original narrow scope (sitemap-warning analyzer): catalog of mechanically-reproducible GSC warnings (robots-blocked / non-200 / noindex / host-protocol / XML-validity / empty-oversized), standalone module called from the project-seo path (NOT a `CHECK_NNN`), per-issue hints vs "likely stale" verdict. **Superseded in scope by the re-scope** — the sitemap-honesty subset shipped in v36.B; the full GSC-warning-catalog *reproduction* (noindex/host-mismatch/XML-validity detectors mapped to GSC's warning text) is deferred as a later enrichment of the same `seo_diagnose` module. ADR-0026 ("independent runtime analyzer") still applies if/when that reproduction lands. |
| v36.B | ✅ | **Problem-surfacing diagnostic shipped (2026-06-13).** New `seo_diagnose.py` (project-scoped; injected I/O, unit-testable without network): (1) **State** model `healthy`/`unproven`/`blocked` via pure `compute_state` — a 0-impression site with a not-indexed homepage is **blocked**, never green; young 0-traffic with nothing wrong is **unproven** (not a false 🟢). (2) **Index** surfaced from the cached `data/gsc/<domain>/<date>.json` `v16c_inspections` (`read_index_insights`) — the "Crawled – not indexed" headline that was hidden behind "no URLs inspected"; the old coverage block now falls back to these too (no more contradiction). (3) **Sitemap honesty** via `audit_sitemap` — follows robots `Sitemap:`, redirects, recurses `<sitemapindex>` (mirrors rankmill ADR-0014; reuses `gsc_recrawl._extract_locs`/`_parse_robots_sitemap_urls`), reports URL-count + submitted + reachable + thinness; fixes the false "unreachable". (4) **Render/crawlability** via `probe_render` — flags empty SSR-less shells (no `<title>`/body). (5) **Blockers** section — prioritized ⛔/⚠ list with next actions even when unfixable; never ends on 🟢 when non-empty. Wired into `project seo` (State header above the table via `render_seo_state_header`, Blockers below via `render_seo_blockers`); both renderers in `research_render.py`. 16 unit tests incl. the DoD case (young + 0 imp + not-indexed homepage + 1-URL sitemap → blocked, ≥3 blockers). |
| v36.C | ☐ *(deferred)* | **GSC-warning-catalog reproduction (the original narrow analyzer).** Map the per-URL probes already in `seo_diagnose` (non-200/redirect, noindex via meta + `x-robots-tag`, host/protocol mismatch, XML-namespace/`lastmod` validity, empty/oversized) onto GSC's UI-only sitemap-warning text, triggered on `gsc_sitemap_warnings > 0`, with the "no reproducible issues → likely stale (fetched Nd ago)" verdict + GSC deep-link. Deferred — the broader blocker surfacing landed first; pick up when the warning-count opacity resurfaces as friction. ADR-0026 applies. |
| v36.D | ✅ *(2026-10-05; audit of other readers open)* | **GSC snapshot cache: merge, never clobber (BUG-093, major).** *Shipped (1)–(3) + tests (`tests/test_v36d_gsc_cache_merge.py`); escalated by operator. Still open: the other `v16c_inspections` readers (`gsc_rollup`, `check_155`, `fleet focus` funnel, `check_render`) still read latest-only — merge-on-save stops same-day loss, not a newer-day file without the section.* *(added 2026-10-02 from the airsucks.com review.)* (1) `gsc_detail_cache.save_snapshot()` merges into the existing same-day file by default — each writer owns its own sections (`project seo` diagnostics: `property_url/sitemaps/coverage/hints`; `check_147`: `v16c_inspections`), so no caller can drop another's section. (2) `seo_diagnose._default_inspections_loader()` falls back to the newest snapshot that *has* `v16c_inspections`, with an age note (`↷ inspections from Nd ago`). (3) After a live diagnostics fetch (`--refresh` / stale cache), the State header + index Blockers are computed from that same fresh coverage data, so headline and table can't disagree. Tests: overwrite-then-read regression (the airsucks 2026-10-02 sequence), fallback-with-age, header/table agreement. Log the shared-file cache contract as a tracked refactor in `architecture.md`; audit the other `v16c_inspections` readers (`gsc_rollup`, `check_155`, `fleet focus` funnel, `check_render` last-crawl floor) for the same latest-only read. **ASK operator:** escalate ahead of the active tier, or take it in the normal post-phase bug pickup (default)? |
| v36.E | ☐ | **State + Blockers honesty pass (BUG-094, BUG-095).** *(added 2026-10-02.)* **BUG-094 — decided (Claude, 2026-10-02; operator may override):** add a 4th State `visible` (🟡 "visible — impressions but no clicks") between `unproven` and `healthy`; `healthy` requires clicks > 0 over the GSC window. Blockers banner text varies by State (`why this site earns no traffic` only when `blocked`; otherwise `what's holding traffic back`). **BUG-095 — decided:** per-`coverage_state` handling in `compute_state()` — `Page with redirect` is dropped when the URL is absent from the sitemap or its slash-variant/target is indexed, and becomes a real blocker ("sitemap lists a redirecting URL → list the final URL") only when the sitemap contains it; `Discovered – currently not indexed` gets the crawl-budget remedy (internal links from `/` + ~30-day wait) instead of "improve the page". Align with `fleet_cli._FUNNEL_STAGES`. Tests: 11-imp/0-click → `visible`; redirect-not-in-sitemap → no blocker; redirect-in-sitemap → blocker. Lands after v36.D (needs trustworthy inspection data). |

#### Design notes

**Data flow.** Trigger is `gsc_sitemap_warnings > 0` (summed per-property in
`seo_runtime.py`; per-sitemap `SitemapDetail` from
`project_seo_diagnostics.fetch_sitemap_details`). On trigger, `build_diagnostics`
resolves the property → origin (`_origin_from_property`) and calls
`sitemap_analyzer.analyze(...)`, which fetches the live sitemap(s) and runs the
catalog detectors. Output is a list of `SitemapIssue` → mapped to `Hint`s
appended to the existing diagnostics hints, OR a single "likely stale" verdict
hint when the analyzer finds nothing reproducible.

**Reuse map (no new HTTP/XML primitives).**
- `gsc_recrawl.py`: `_parse_robots_sitemap_urls`, `_extract_locs`,
  `_SITEMAP_FALLBACK_PATHS`, `_GOOGLEBOT_UA`, `fetch_sitemap_urls` (discover +
  walk).
- `_httpapi.py`: `managed_client`, `transient_network_errors`, `raise_for`,
  `RETRYABLE_STATUSES` — so the live probes obey the `↷` transient / `✗`
  permanent color taxonomy.
- `gsc.py` / `project_seo_diagnostics.py`: `property_to_domain`,
  `_origin_from_property` for the host/protocol-mismatch comparison.

**Analyzer, not a CHECK_NNN.** The check registry runs `run(repo_path)` on a
local repo dir; this analyzer runs on GSC property data + live URL probes for
one domain, invoked from the `project seo` command path. It reproduces GSC's
**UI-only warning text**, which is a different job from the repo/live
conformance checks (`CHECK_090`/`159`/`160`). No new-project-creation shaping
applies (the touch-list "a new check must also shape bootstrap" rule is for
`CHECK_*`, not runtime analyzers). The catalog overlap with those checks is
intentional and should be cross-referenced, not deduplicated.

**Render: detail vs stale verdict.** The most common real outcome (per the live
proof) is **nothing reproduces** → the 3 warnings are stale GSC state. That case
must read as a confident "✓ no reproducible issues → likely stale (last fetched
Nd ago); open GSC ↗" — not an empty render that looks like the analyzer failed.
The GSC UI deep-link is the per-sitemap Search Console URL.

**Blast radius (for v36.A review).** Enforce: nothing new. Create:
`sitemap_analyzer.py` + tests. Fix/extend: `project_seo_diagnostics.build_diagnostics`
(trigger + append), possibly one new `Hint`/verdict variant in
`research_render._render_project_seo_diagnostics`. Document: `architecture.md`
(new module + data flow), ADR if v36.A decides the posture is load-bearing.
Unchanged: `focus.py` / `fleet_cli.py` count headline, the check registry,
`seo_runtime.py` aggregation.

**Open questions for v36.A.** (a) Live-probe cost — probing every sitemap URL on
every `project seo` is heavy for large sitemaps; cap N + cache, or only probe a
sample? (b) ADR yes/no. (c) Does the "likely stale" verdict need a freshness
threshold (e.g. warn only if `last_downloaded` > Nd) or always show the age?

### v38 — domain owner-details (WHOIS / RDAP) lookup *(DRAFT — captured 2026-06-06; renumbered v37→v38 2026-06-13 when the aider backend took v37, not yet fleshed)* ***DROPPED 2026-11-25** (operator) — draft since 2026-06, no demand signal.*

Operator idea (2026-06-06): look up **owner / registrant details** for
arbitrary domains (registrant where public, registrar, creation/expiry dates,
status) — e.g. for acquisition targets, competitors, or shortlisted
candidates. Likely RDAP-first (structured, rate-friendlier) with WHOIS
fallback. Open questions: privacy-redaction handling, where it surfaces
(`new domain` decision-aid vs a standalone read verb), caching, pairing with
v38's auction/expired discovery. Relates to the deferred decision-aids idea.
**Not fleshed — protocol/CLI surface/caching/ADR TBD.**

#### Phases

| # | Status | Feature |
|---|---|---|
| v38.A | ✗ dropped *(dropped 2026-11-25 (operator))* | **Kickoff / decisions lock.** Decide protocol posture (RDAP-first, WHOIS fallback), privacy-redaction handling, where it surfaces (the `new domain` decision-aid vs a standalone read verb), caching, and pairing with v39's auction/expired discovery. Protocol/CLI surface/caching/ADR TBD. |

### v39 — `new domain`: auction + expired/dropping-domain discovery *(DRAFT — captured 2026-06-06; renumbered v36→v38→v39 2026-06-13, not yet fleshed)* ***DROPPED 2026-11-25** (operator) — draft since 2026-06, no demand signal.*

Operator idea (2026-06-06): extend `new domain` (today: brainstorm → price/
availability → shortlist → register) with an **acquisition-discovery** source
that surfaces relevant **auction / expired / dropping** domains for a topic or
keyword — beyond just "is this exact string available to register." Open
questions for flesh-out: which sources (GoDaddy Auctions API, Porkbun, drop
lists, expireddomains.net-style feeds), how to rank by topical fit + price +
age/authority, how it folds into the existing shortlist UI. **Not fleshed —
sources/CLI surface/scoring/ADR TBD.**

#### Phases

| # | Status | Feature |
|---|---|---|
| v39.A | ✗ dropped *(dropped 2026-11-25 (operator))* | **Kickoff / decisions lock.** Pick the acquisition-discovery sources (GoDaddy Auctions API / Porkbun / drop-list feeds), the ranking model (topical fit + price + age/authority), and how discovery folds into the existing `new domain` shortlist UI vs a separate surface. Sources/CLI surface/scoring/ADR TBD. |

### v40 — revisit / retire `plan.md` as the intent layer *(DRAFT — captured 2026-06-06; renumbered v39→v40 2026-06-13, not yet fleshed)* ***DROPPED 2026-11-25** (operator) — draft since 2026-06, no demand signal.*

Operator (2026-06-06): "I used `plan.md` to get started and think it has
outlived its usefulness." Reasoning established same day:

- `plan.md` historically mixed **registrar facts** (expiry, autorenew, NS)
  with **operator intent** (the `### <category>` sections: `My brand` /
  `SEO under way` / `Under build` / `Next session` / `To be deleted
  immediately`). v31's GoDaddy API + Porkbun made the **facts** live, so
  that half of `plan.md` is now redundant + a drift risk.
- The **irreducible** remainder is the **intent/category layer**: it can't
  be derived (no signal infers "My brand" vs "Next session"), and it can't
  live in `portfolio.json` (generated — `cleanup()` re-derives `category`
  *from* `plan.md` each run; hand-edits to the JSON get reverted, the v34
  bug). So intent needs a durable source; today that's `plan.md`.
- Cracks: (a) no category means "letting it lapse at expiry" — `auto_renew=off`
  encodes that intent at the registrar but `plan.md`/focus don't read it
  (the navodayansonline friction); (b) hand-maintaining markdown sections +
  decorative `(N domains)` counts at ~68 domains is friction and they drift.

Direction (operator leans **retire**): migrate the intent/category layer off
hand-edited markdown to a **structured, durable per-domain home** (candidate:
a `category`/`intent` field with a non-generated source — e.g. an overrides
store, or per-site `lamill.toml`, reconciled with live registrar facts), then
retire `plan.md`. Must preserve: `cleanup()` category derivation, focus
`IGNORE_CATEGORIES` suppression, fuzzy resolution, dashboards. Pairs with the
`auto_renew=off` → focus-mute fix (intent partly inferable from facts now).
**Not fleshed — target store/schema/migration/ADR TBD; load-bearing → ADR.**

#### Phases

| # | Status | Feature |
|---|---|---|
| v40.A | ✗ dropped *(dropped 2026-11-25 (operator))* | **Kickoff / decisions lock.** Choose the durable intent store (overrides store vs per-site `lamill.toml` `category`/`intent` field, reconciled with live registrar facts), the schema, and the migration off hand-edited `plan.md` — preserving `cleanup()` category derivation, focus `IGNORE_CATEGORIES` suppression, fuzzy resolution, and dashboards. Load-bearing → **ADR required**. |

### v37 — `project delegate` fallback backend: wrap OpenHands via a pluggable agent-adapter *(new 2026-06-13 as v40; renumbered v40→v37 to be the next tier implemented — operator's active priority; old WHOIS/auction/plan.md drafts shifted +1 to v38/v39/v40)*

Operator friction (2026-06-13): `project delegate` runs the `claude` CLI inside
the sandbox, which draws the operator's Anthropic **5-hour usage cap**; with
org-level overage disabled (operator declined overage — do not re-suggest it),
a capped run waits hours. v33.P/Q/R make that *survivable*, not *fast*. Operator
wants a **fallback off the cap**.

**Decision (2026-06-13): wrap a mature OSS coding agent (aider), don't build
one.** Considered + rejected: the Codex CLI (operator ruled out), and a
hand-built OpenAI agent loop (`openai_agent.py`) — which would reimplement the
hard parts (repo-map navigation, edit application, context compaction) that
aider already solved. Instead, delegate's backend becomes **provider/agent-
pluggable** behind the existing `DelegateBackend` Protocol seam: **aider is the
model-loop; our harness is the wrapper.** The harness already exists (v33.O–R):
the container sandbox + command firewall + two-axis supervisor + verify gate +
reviewable-diff-never-auto-commit + resume-on-cap + adaptive split — exactly the
guardrails + batch orchestration that make *any* agent safe and cap-resilient.

**Shape: Claude-primary, aider/OpenAI on-cap** (`--backend {auto,claude,aider}`,
default `auto`). On a hard Claude cap, instead of waiting, hand the **in-tree
partial** to the aider backend to continue (reuses resume-on-cap's tree-as-
memory). `--backend aider` forces it (keeps Claude quota free for interactive
work); `--backend claude` is today's wait-on-cap. aider is the weaker,
guard-railed *finisher* — best on the **bounded, split sub-tasks** v33.R already
produces (fine-splitting is what makes the fallback viable). Load-bearing →
**ADR** (provider/agent-pluggable delegate backend; extends ADR-0023).

#### Phases

| # | Status | Feature |
|---|---|---|
| v37.A | ✅ done | **Kickoff / decisions + ADR.** **Survey DONE → `docs/coding-agents-survey.md`; picked OpenHands** (operator 2026-06-13, respecting "no codex"): among OSI-permissive, headless, container-friendly options it covers the most of our six "misses" natively (real `str_replace` edit tool + JSONL events/exit-codes that mini-swe-agent lacks). Remaining to lock: the **agent-adapter interface** (install cmd · headless argv builder · output→`StreamEvent` parser · error/exit mapping — see v37.B); the fallback policy + flag (`--backend {auto,claude,oss}`, default `auto`); the guardrail division (wrapper owns sandbox/firewall/supervisor/verify/diff-review; agent owns the model-loop); **smoke-test OpenHands' exact invocation in a throwaway container** (confirm dirty-tree-not-committed + the JSON schema) before building. **ADR** extending ADR-0023. |
| v37.B | ✅ done | **`OSSAgentBackend(DelegateBackend)` + `OpenHandsAdapter`.** Build the backend **parameterized by a small agent adapter** (`install cmd · headless argv · output→StreamEvent parser · error/exit mapping`) so the wrapped agent is swappable — OpenHands first; Codex / mini-swe-agent are future adapters (see the survey's revisit triggers). Install + run the agent headless per sub-task (`openhands --headless --json -t "<subtask>"` in `/work`, `--override-with-envs`, model + `OPENAI_API_KEY` via the apikeys pathway, **don't mention git in the task** — its bash will commit); map OpenHands' JSONL events → `StreamEvent`s. Implements `start`/`stream`/`kill`/`exec`/`last_run_evidence`. **Honest error bubbling (reuses v33.O):** from OpenHands' exit codes 0/1/2 + stderr + JSON error events, surface the *real* cause via `last_run_evidence` + the `diagnose_no_result`-style ranked reason, **never a generic "no result."** Mock-tested with a fake agent process (no real API). |
| v37.C | ✅ done | **Fallback wiring + selection.** `--backend {auto,claude,oss}` (default `auto`); `oss` runs the configured adapter (OpenHands by default); `auto` = Claude-primary with an **OSS-agent hand-off on a hard cap** — fires **mid-run *and* at pre-flight** (already-capped-at-start hands off immediately, no wait — the original miss the operator caught 2026-06-14). Continues the in-tree partial (resume-on-cap's tree-as-memory). For the OSS/OpenAI path a 429 is a short backoff, not a 5h cap, so the quota-wait machinery mostly no-ops; split + verify gate unchanged. |
| v37.D | ✅ done | **Live validation.** Real OpenHands smoke-run end-to-end in the throwaway container (exit 0, edited the target file, left a dirty/uncommitted tree — confirms the v37.D contract + the JSONL schema). Auto cap-hand-off (Claude→OpenHands) validated by `tests/test_delegate_v37.py` (mid-run + pre-flight). Full real Claude→OpenHands hand-off on a live airsucks sub-task pending operator re-run with the fix. |
| v37.E | ✅ done | **Baseline-build gate (env-hardening).** Build the **pristine** tree in the sandbox *before* the agent runs (same cmd as the verify gate, `_detect_build`); if it fails, the *environment* is broken (wrong PM, missing dep, bad config) — bail with the real build error instead of letting the agent loop on a phantom (the airsucks 5-hour burn). Gated on a clean tree (`changed_files` empty) so it runs only on the first attempt — resumes/later sub-tasks aren't pristine. `--no-baseline` opt-out. New `_baseline_build`; `baseline_check` threaded through `run_delegate`/`_resilient`/`_split`. 5 tests. *(Pairs with the v37 batch's `_detect_build`→pnpm fix, the actual root cause.)* |
| v37.F | ✅ done | **Prompt upgrade.** `build_delegate_system_prompt` now states the **build contract** (the exact PM + `<pm> run build`; never switch PMs), an **anti-thrash inoculation** (*"the project was confirmed to build cleanly before you started; an unrelated error is environmental — say so, don't loop on config"*), and **injects `CLAUDE.md`** (previously a write-target only, so the agent never saw the conventions) **+ prior `docs/delegate-notes.md` learnings**. Steers the agent on top of the now-sound (v37.E) environment. Tests in `test_delegate_v33g.py`. |
| v37.G | ✅ done | **Circuit-breaker — bail when the agent is stuck on its build.** Trips on **N consecutive build failures** (the v37.H signal, no passing build between) → kills the run with status `build-stuck`. Refined from the original "one-strike + flat-diff" policy: flat-diff would've *missed* airsucks (the agent was *churning* the config, not stalled), and literal-1 false-trips on every run's normal first build hiccup — so the trip is the *stuck* point: `Bounds.build_fail_limit` (default **3**; `0` disables). The baseline gate (v37.E) already proved the env builds, so repeated failures here = the change/approach, not the environment; the result `message` (v37.H) names it. 4 tests. *(Hand-off-to-OSS on `build-stuck` left as an optional follow-up — the fast honest bail is the value.)* |
| v37.H | ✅ done | **Parse the agent's own build outcomes from its stream (observability).** Closes the hole that let airsucks burn 5h without naming the build: the agent builds inside its run to check its work, but lamill saw only opaque tool-use, never "the build failed" (the verify gate names build failures, but only after a *clean finish* — a mid-thrash cap never reaches it). `classify_build_line` scans each raw stream line for distinctive build success/failure signatures (works for claude + OpenHands). `run_delegate` surfaces failures **live** (`⚠ the agent's own build is failing ×N`) and **names them in the result** (`message`: "build failed ×N — stuck on the build; baseline passed, so it's the change not the env"). Fixes the supervisor's blind spot too (config-edit churn looked like progress — now there's a real build-failing signal, which v37.G can trip on). 6 tests. |

#### Design notes

**Why wrap, not build.** The six Claude-Code "misses" — context compaction,
mature edit/grep/read semantics, repo-map navigation, judgment/safety,
tool-error self-correction, structured events — are exactly what a from-scratch
`openai_agent.py` would have to reimplement, worse. aider already solves five of
them. The sixth, **judgment/safety**, is irreducible for *any* model, and our
**reviewable-diff-never-auto-commit** contract + container sandbox + verify gate
cover it the same way they do for Claude. So aider closes 5/6; the harness
covers the 6th the way it always has.

**Guardrail division.** *Wrapper (ours):* the container is the hard sandbox
(disposable `/work`, no host, no network exfil, no `git push`); the command
firewall; the two-axis supervisor (liveness + progress + v33.R no-progress); the
verify gate; reviewable-diff (aider runs `--no-auto-commits`). *Agent (aider):*
the model-loop — navigation, edits, compaction. "OpenAI needs more guardrails"
is satisfied by the *structural* wrapper, not by trusting the loop internals.

**Fallback, not replacement.** Default `auto` keeps Claude primary (stronger
agent, free under subscription), handing off to aider/OpenAI only on a hard cap
— pay-per-use only when blocked. The in-tree partial (resume-on-cap) is the
hand-off mechanism: the tree is the memory, so a fresh aider run continues
Claude's work. aider's multi-model support means the same backend reaches OpenAI
/ OpenRouter / local by `--model` — the gateway question collapses to config.

**Reuses v33.O–R wholesale.** The Protocol seam makes resume-on-cap, adaptive
split, the supervisor, and the verify gate provider-agnostic — they apply to
aider unchanged. v37 adds a *backend*, not new orchestration. Fine-splitting
(v33.R) is load-bearing here: a cruder agent finishes *bounded* sub-tasks, so the
split is what makes the fallback work.

**Error honesty (reuses v33.O).** OpenHands/OpenAI surface a *different* set of
failures than the `claude` CLI — auth errors, HTTP 429 rate-limits, model/API
errors, and the agent process itself crashing or exiting non-zero — and OpenAI
"needs more guardrails" applies to *diagnosis* too. So `OSSAgentBackend` reuses
v33.O's debuggability pattern: drain + retain the agent's stderr, capture its
exit code, expose them via `last_run_evidence`, and rank the evidence into an
honest reason (`diagnose_no_result`-style) — never swallow an error into a
generic "no result." A `--debug` transcript of the raw agent I/O + invocation,
same as the Claude path.

**Extensibility — wrapped agent is swappable (operator requirement,
2026-06-13).** OpenHands is the *pick*, not a hard couple. The OpenHands
specifics live behind a small **agent adapter** (`install cmd · headless argv ·
output→StreamEvent parser · error/exit mapping`); `OSSAgentBackend` is generic
over it. Swapping OpenHands for Codex / mini-swe-agent / a newer tool later = a
new adapter, not a backend rewrite. The adapter is the marked seam to "get back
to it" — revisit if the operator reverses "no codex" (→ Codex, the cleanest
technical fit per the survey), if OpenHands' weight/git-footgun bites, or a
stronger 2026 entrant appears. Full survey + the swap rationale:
`docs/coding-agents-survey.md` (cross-project reference).

**Open questions for v37.A.** (a) **OSS survey first** — pick the wrapper on
*current* evidence (aider vs plandex vs OpenHands vs Goose vs newer), not
training-cutoff memory; aider is the recommendation to *beat*, not a foregone
conclusion. (b) the agent's git behaviour — `--no-auto-commits` (leave
uncommitted, matches delegate) vs let it commit to a wip branch as a checkpoint
(could align with v33.R's checkpoint stash). (c) default model + whether to
expose `--backend-model`. (d) ADR scope.

### v41 — deploy / GSC observability (catch silent build failures + sitemap (re)submit) *(new 2026-06-14 — reactive; surfaced when an airsucks CF build failed silently for hours and no lamill check noticed)*

#### Phases

| # | Status | Feature |
|---|---|---|
| v41.A | ✅ done | **`settings gsc submit-sitemap --site <domain>` command.** Thin wrapper over `gsc_admin.submit_sitemap()` (which existed but was only reachable inside `new deploy` Step 9). Resolves the sitemap URL from the live `robots.txt` `Sitemap:` line (v32.G); idempotent by default; `--force` deletes-then-resubmits to force a GSC re-fetch after a content change (e.g. enabling prerendering); `--url` overrides. `✓/↷/✗` markers; `GSCAdminError` → exit 2. 5 tests (`tests/test_settings_gsc_submit_sitemap.py`). |
| v41.B | ✅ done | **Deploy-health check via the CF deployments API.** Rewrote `CHECK_145 deploy-fresh` to read the **CF Pages deployments API** (build status + the deployed commit) instead of `/version.json` — which was never rolled out (0/39 served it), so 144/145/146 were dead fleet-wide. The check now: `fail` if the latest CF build **failed** (the silent-build-failure case), `fail` if the deployed commit ≠ `origin/<prod-branch>` (latest pushed commit didn't ship), `pass` if current, `warn` for non-cf-pages / no-creds / unresolvable. cf-pages-only (the fleet is uniform cf-pages after the 2026-06-14/15 Worker→Pages consolidation); resolves the project name via both fleet conventions (slug + dashed-domain). New `cloudflare.latest_pages_deployment`. 11 tests; verified live (all migrated sites pass). **Follow-up:** `CHECK_144 has-version-stamp` + `CHECK_146 last-build-success` are now obsolete (version.json abandoned) — retire in the next bug-scrub alongside the 3-parser consolidation. |

#### Design notes

The trigger: airsucks.com sat with a **failing CF Worker build for hours** (dead build token → wrong worker name → source-rebundle deploy config → pnpm strict-resolution) and **no lamill check noticed** — because lamill models the *repo* (static checks) and the *live site* (SEO probes), but never the *deploy pipeline*. A failed build leaves the old deploy serving, so every live check stays green. The only build-status code is the one-shot poll inside `new deploy`/`--watch` (Pages-only). The fix is a standing *deploy-freshness* oracle: "did the latest commit actually ship?" Built on the existing version-stamp convention (don't proliferate checks), not a parallel mechanism. See also the airsucks Worker→Pages migration (2026-06-14) that consolidated the fleet onto cf-pages, removing the lone-Worker blind spot.

### v42 — `project growth <domain>`: one command for a site's content + growth *(design forming — 2026-07-14)* ***DROPPED 2026-11-25** (operator) — v53 `project code` loads the growth log + PRD state into every session.*

#### Phases

| # | Status | Feature |
|---|---|---|
| v42.A | ✗ dropped *(dropped 2026-11-25 (operator))* | **Kickoff / decisions lock.** Lock: the no-flag read view (identity block + growth log layout); the write-flag surface (`--set`/`--clear`/`--derive` → `[content]`; `--log`/`--review`/`--edit` → `docs/growth.md`); content-first phasing; the `set_field(table,key,value)` write primitive shape (must preserve the `#` guidance comments — doesn't exist yet); the append-only `docs/growth.md` schema + primitive; whether the content↔growth linkage (derive→offer growth entry; review-shipped→promote learning into `[content]`) is in v1 or deferred; and the ADR need (the `set_field` write-surface may warrant one). |
| v42.B | ✗ dropped *(dropped 2026-11-25 (operator))* | **Content half — read view + `set_field` primitive + `--set`/`--clear`.** Solves the blank-page pain: read identity (Set/Empty groups, `n/8 set`) + surgical field writes that preserve `#` comments (`lamill_toml_edit.py`). |
| v42.C | ✗ dropped *(dropped 2026-11-25 (operator))* | **`--derive` — draft blank `[content]` fields from the site's brief.** Expose `content_derive.py` (v29.D / ADR-0019) to existing sites; never clobber set fields. The "kills daunting" lever; ~47 blank sites. |
| v42.D | ✗ dropped *(dropped 2026-11-25 (operator))* | **Growth half — read view + `docs/growth.md` append-only primitive.** Dated H2 entries, active/shipped lifecycle, review dates; `--log`/`--edit`. |
| v42.E | ✗ dropped *(dropped 2026-11-25 (operator))* | **Growth KPI + linkage.** GSC baseline at `--log`, delta at `--review` (reuse `gsc_rollup.domain_queries`) + the content↔growth handoffs. |

#### Design notes

**Founding pain.** The operator has never completed a `[content]` block by hand across the fleet — the **blank-page problem** (staring at ~8 empty identity fields is daunting; hand-writing TOML is error-prone). ~47 sites sit with blank `[content]`.

**Resolution (2026-07-14).** A **single command — `project growth <domain>` — covers both** the `[content]` identity block and the growth experiment log. *Not* two sibling commands (`project content` / `project growth`); *not* a new umbrella command (`project site` / `brief` — explicitly rejected). One command, named `growth`.

**The load-bearing principle: content is a seed to growth.** The `[content]` identity block (site_type, primary_keyword, secondary_keywords, icp, urgency_trigger, penalty, tone, law) is the site's *current growth hypothesis* — what it claims to be and who it serves. The growth log (`docs/growth.md`) is the running record of testing and evolving that hypothesis. So content is **not a peer of growth** to be managed by a separate command — it is the seed / current state that growth grows from. That is why one command named `growth` subsumes both: you open a site's *growth*, and its *identity* is the root the record grows from. (Bootstrap already seeds both from one sit-down, which is the same relationship viewed at creation time.)

**Still open — do NOT treat as decided (elicit before structuring):**
- The no-flag read view — how identity and the experiment log are laid out together.
- The write-flag surface for each half.
- The `--derive` content-draft lever (reuse `content_derive.py`, v29.D / ADR-0019 — today it only runs at `new bootstrap`; exposing it to existing sites is what kills "daunting").
- The append-only growth primitive + GSC baseline/delta (reuse `gsc_rollup.domain_queries`).

(These open items are the **v42.A** decisions-lock agenda — see Phases above. Build phases B–E are provisional until v42.A locks them.)

### v44 — check-bundle aliases: `project <alias>` themed check groups, prioritized for SEO ranking *(design forming — 2026-07-15)* ***DROPPED 2026-11-25** (operator) — no demand signal.*

#### Phases

| # | Status | Feature |
|---|---|---|
| v44.A | ✗ dropped *(dropped 2026-11-25 (operator))* | **Kickoff / decisions lock.** Lock: the `tags` registry-metadata shape + how an alias resolves to "checks tagged X" (thin filter over the existing registry, `--only`-style); the `project <alias> <domain>` CLI dispatch; whether the L1/L2/L3 ranking levels are *surfaced* (a tag / grouped render order) or stay prd-only framing; whether `rank` is a stored composite or an alias-of-aliases (`crawl`+`ship`+`apex`+`discover`+`content`); and ownership of the canonical alias→tag mapping (per-check review). |
| v44.B | ✗ dropped *(dropped 2026-11-25 (operator))* | **Tags infrastructure.** Add a `tags` list to check registry metadata + the alias→tag resolver + `project <alias>` CLI dispatch. No new checks; a pure selection layer over the existing catalog. |
| v44.C | ✗ dropped *(dropped 2026-11-25 (operator))* | **Tag the core ranking bundles.** Assign `crawl` / `ship` / `apex` / `discover` across the ~90 checks (L1 + L2 essentials); ship these aliases first. |
| v44.D | ✗ dropped *(dropped 2026-11-25 (operator))* | **Remaining bundles + `rank` master.** `tech` / `social` / `index` / `content` / `repo` / `docs` tags + the `rank` composite per the v44.A decision. |

#### Design notes

**The idea.** `lamill project <alias> <domain>` runs a **curated subset** of the check catalog instead of the whole thing (`project check` = everything). Aliases are named by the *question you're asking about the site* (`crawl`, `discover`, `tech`, …), cutting across the code-level categories (`seo` / `deploy` / `stack` / `git` / `scaffold` / `content`).

**Scope (locked 2026-07-15).** Project-scope, **read-only**. **No `fleet <alias>`** variants and **no `--fix` / apply** variants for these aliases — they're a fast lens onto the existing checks, not a new mutation surface. (The underlying checks remain fixable through the existing `project fix` / `fleet fix`; the *aliases* just don't get those variants.)

**Mechanism (locked 2026-07-15).** A **`tags` list on each check** in its registry metadata (e.g. `tags = ["crawl", "apex", "discover"]`); an alias resolves to "all checks carrying that tag." A check can carry **multiple tags** (e.g. `canonical_host_is_apex` is in `apex`, `crawl`, *and* `discover`). One source of truth; aliases are thin filters over the existing registry (same shape as the current `--only` selection). No parallel catalog.

**North star: SEO rankings.** Everything is organized to optimize for ranking, so the aliases form a **priority ladder** — closest-to-ranking first — not a flat list. Read top-to-bottom as "most directly moves rankings" → "least."

- **`rank`** *(master)* — "Am I optimized to rank?" Runs the ranking-critical checks from L1 + L2 in one shot. The north-star command.

- **L1 · Gates whether you rank at all** (fail → you can't rank, period):
  - **`crawl`** — reachable + indexable; not crawled/indexed = invisible = zero ranking. `has_robots_txt`, `robots_mentions_sitemap`, `has_sitemap_xml`, `has_meta_robots`, `canonical_resolves_200`, `apex_canonical_redirect`, `url_indexed`, `index_regression`, `live_sitemap_fetches`.
  - **`ship`** — latest code actually live; failed deploy / broken URL = Google sees stale-or-nothing = ranking decays. `deploy_fresh`, `deploy_drift`, `deploy_target_uniqueness`, `cf_edge_cache_fresh`, `wrangler_*`, `vercel_config_sane`, `live_final_url_matches_domain`, `last_deploy_date`.
  - **`apex`** — single canonical host; split apex/www = ranking signal divided across duplicates. `apex_canonical_redirect`, `canonical_host_is_apex`, `sitemap_host_is_apex`, `gsc_sitemap_host_is_apex`, `canonical_resolves_200`.

- **L2 · Determines *where* you rank** (relevance + presentation):
  - **`discover`** — relevance match + SERP click-through + rich results. `has_title`, `has_meta_description`, `has_canonical`, `has_open_graph`, `has_twitter_card`, `has_json_ld`, `json_ld_org_or_website`, `no_placeholder_metadata`, `has_favicon`, `live_jsonld_parses`.
  - **`content`** — topical strength. `content_plan_json`, `content_derivable`, `no_placeholder_metadata`, `live_faq_answers_in_html`, `seo_pipeline_prompt`.
  - **`index`** — faster (re)indexing after changes. `url_indexed`, `index_regression`, `indexnow_key_present`, `indexnow_submitted`, `gsc_sitemap_host_is_apex`.

- **L3 · Sustains ranking** (technical + measurement health):
  - **`tech`** — prevents stale-site decay + render correctness. `vite_version_ok`, `astro_version_ok`, `build_dev_scripts`, `has_pnpm_lock`, `no_package_lock` / `no_bun_lockb` / `no_yarn_lock`, `stack_drift`, `has_tsconfig`, `gitignore_covers_build_output`.
  - **`social`** — amplification + measurement. `has_open_graph`, `has_twitter_card`, `has_favicon`, `has_analytics`, `ga4_id_well_formed`, `ga4_script_src_google`.

- **L0 · Off-ladder — kept, but *not* ranking levers** (honest labeling):
  - **`repo`** — `own_git_repo`, `clean_working_tree`, `on_main_branch`, `last_commit_30d`, `has_ci_workflow`, `git_remote_name_matches_domain`, `dir_matches_portfolio_entry`.
  - **`docs`** — `has_readme`, `has_ai_agents_md`, `ai_agents_*`, `has_docs_{prd,claude,prompts,growth}`, `*_sections`, `claude_md_heading_hygiene`.

**Still open — do NOT treat as decided:**
- The full per-check `tags` assignment (the example checks above are indicative, not the final mapping — every check in the catalog needs its tags reviewed).
- Whether the ladder levels (L1/L2/L3) are themselves surfaced (e.g. a tag / a grouped render order in output) or are just prd organizing framing.
- Whether `rank` is a stored composite or an alias-of-aliases (union of `crawl`+`ship`+`apex`+`discover`+`content`).

(These open items are the **v44.A** decisions-lock agenda — see Phases above. Build phases B–D are provisional until v44.A locks them.)

### v45 — manage client-owned domains (client owns only the domain; operator runs everything else) *(planned — 2026-07-15; reshaped 2026-09-08 on the first real agency client — `owner` semantics locked (`"lamill"` = own, any other string = an agency client), no-ADR decision closed, new v45.C positioning-docs phase inserted, old C/D/E pushed to D/E/F)*

#### Phases

| # | Status | Feature |
|---|---|---|
| v45.A | ☑ | **Kickoff / decisions lock.** *(shipped 2026-09-08 — all decisions locked; no ADR.)* Lock model (A) (client owns only the domain; operator runs everything else under their own accounts); **the `owner` field shape — locked 2026-09-08: field name `owner`, free-form string, `"lamill"` = the operator's own sites and any other value = an agency client; absent → `"lamill"` (self-backfills on the next `fleet sync`, since `cleanup()` rebuilds every row from source)**; **no ADR — locked 2026-09-08**: `PORTFOLIO_SCHEMA_VERSION` is written at `data.py:337` and read by *nothing*, so the v1→v2 bump is documentary; the field is additive-optional and ADR-0017 already carries that posture — record as a `shipping-history.md` note when the tier lands. Still open: **the v45.D ingress mechanism** — `domain add --client <name> <domain>` (reuses the `append_domain_row` seam) *vs.* a `data/domains/clients.csv` the sync merges as a fourth source; and the registrar-truth suppression posture. |
| v45.B | ☑ | *(shipped 2026-09-08 — `owner`/`is_client`/`normalize_owner` + schema 2; 20 tests.)* **`owner` field on the `Domain` model + `portfolio.json` schema bump (v1→v2).** `owner: str = "lamill"` on the `Domain` dataclass (`data.py:21-44`) + `owner=r.get("owner") or "lamill"` in `_domain_from_jsonable` (`data.py:263`) + `PORTFOLIO_SCHEMA_VERSION = 2` (`data.py:18`). Smaller than it reads: `_domain_to_jsonable` is `asdict()` so the field serializes with no edit, and `_domain_from_jsonable` is already all-`.get()`-with-defaults, so old `portfolio.json` files parse unchanged and new ones are readable by old code. No fixer, no check, no CLI. Tests: round-trip with and without the field; absent → `"lamill"`. Pure data-model add; no behavior change on its own. |
| v45.C | ☑ | *(shipped 2026-09-08 — `prd.md § 1/§ 4`, `AI_AGENTS.md § Summary`/`§ Raison d'être`/`§ Key files`, `docs/CLAUDE.md § Project`.)* **Docs: lamill manages the operator's own sites *and* agency-client sites.** *(new 2026-09-08 — the first real agency client.)* Positioning-only pass, no mechanism claims: the tool's stated scope has been single-owner since v1 and every purpose statement reads that way. Update `docs/prd.md § 1 Purpose` + `§ 4 Target user`, `AI_AGENTS.md § Summary` + `§ Raison d'être` (the "54 domains / 34 sibling projects / goal: 30 commercial sites" framing is all operator-owned), and `docs/CLAUDE.md § Project`. **Scope guard: this phase documents the `owner` *concept* (WHY), not the ingress *mechanism* (HOW)** — client-domain ingress isn't built until v45.D, so `architecture.md`'s mechanism sections are v45.D's to update. Documenting a capability before it ships is the drift this repo's § Spec discipline forbids. |
| v45.D | ☑ | *(shipped 2026-09-08 — `clients.csv` fourth source + `_merge_clients` + `append_client_row` + `new bootstrap --owner`; 35 tests; full suite green except pre-existing BUG-063.)* **Client-domain ingress that survives `fleet sync` — read + write.** *(renumbered 2026-09-08; was v45.C. Mechanism locked 2026-09-08: `data/domains/clients.csv` as a fourth sync source, plus `new bootstrap --owner` as its writer.)* Client domains aren't in any operator registrar CSV, so `cleanup()` (`data.py:292`) drops them — it rebuilds `portfolio.json` from the CSVs every run and carries forward only `launched`/`domain_created`. **Read half:** `_load_from_registrars()` gains `data/domains/clients.csv` (`domain,owner,category`) as a fourth source, so client rows survive by construction rather than by a second preserve-exception. Everything else stays derived — `registrar="other"`, `expires`/`domain_created` from RDAP (v45.E), `launched` from first-commit inference; **derived truth is never written back into the roster**, which is what keeps the file readable at a glance. **Write half:** `new bootstrap --owner <client>` beside the existing `--registrar` flag (`bootstrap_cli.py:280`), routed through `_resolve_inventory_inputs` — **`owner != "lamill"` appends to `clients.csv`, not to `portfolio.json`.** That routing is the point: today the inventory step calls `append_domain_row` (`bootstrap_cli.py:402`), which writes a `portfolio.json` row that the next `fleet sync` deletes — the exact bug this phase fixes, so a client bootstrap must not use that path. Interactive prompt mirrors the existing registrar prompt; default `"lamill"`. Not an ADR-0003 concern — `data/domains/` is portfolio's own turf, not a sibling project dir. |
| v45.E | ☑ | **`project seo <domain> --all` — inspect every page, not the top-N.** *(new + shipped 2026-09-08, operator-reported; 19 tests.)* `project seo` inspected only `--top 10` URLs (a deliberate URL-Inspection quota cap) and render-probed 20 of 116, so on a 116-URL site the operator could see the aggregate but not *which* pages were weak. `--all` lifts **both** caps — a half-lifted cap would report "all" while still sampling. Plumbed as `limit=None` / `top_n=None` / `render_probe_cap=None` through `fetch_sitemap_urls` → `fetch_coverage_details` → `build_diagnostics` and `gather_seo_diagnosis`; `urls[:None]` is already the whole list, so only the `len(urls) < limit` guards needed a branch. Defaults unchanged, so no existing caller shifts. **The cap is opted out of, not removed:** `_confirm_all_scope` sizes the run off the live sitemap, prints the cost (URL count, % of the `URL_INSPECTION_DAILY_QUOTA`=200/day, render-probe count) and confirms above 50 URLs (`--yes` skips); declining falls back to the capped view rather than aborting, and an unreachable sitemap proceeds uncapped with a `↷` rather than crashing. **Progress reporting is part of the phase, not polish** — a 116-URL run is one GSC round-trip plus one render fetch per URL and took >10 min silently in the first live attempt, so both loops take a `progress_callback` driven by `console.spinner_counter` (the v33.L pattern), with a `✓ inspected N URL(s) in Ns` line after each. **Cache reuse is scope-aware** (operator-reported same day): the 24h GSC-diagnostics cache was checked before `top_n`, so `--all` without `--refresh` paid for 116 render probes and then rendered a 10-URL coverage block from a snapshot built at `--top 10`. Freshness alone no longer qualifies a snapshot — an uncapped request reuses one only when it covers at least the sitemap's URL count, and never when that count is unknown. |
| v45.F | ☑ | **Registrar-truth gap handling.** *(shipped 2026-09-08; renumbered ×2 — was v45.D, then v45.E; 21 tests.)* Client domains carry `registrar="other"` and a genuinely-unknown `auto_renew` (the operator holds no credential for a client's registrar account). `fleet domains --expiring` now renders `unknown (client)` rather than a blank cell, which read as "off" or as a data bug. **Expiry is fetched, not suppressed** — the original design said mute it for lack of registrar truth, but `availability.rdap_expiry_date()` (a sibling of `rdap_creation_date` over a new shared `_rdap_event_date`) reads the RDAP `expiration` event with no credential at all. `fleet sync --refresh-rdap` fills `expires` for `owner != "lamill"` domains only — registrar truth stays authoritative for the operator's own — and **re-fetches every run** (unlike `domain_created`, expiry moves on renewal, and a stale value defeats the signal). `fleet focus` keeps the ⚠️ expiry signal at `_RANK_RED` for client domains and retargets only the action line to `→ client-owned (<name>) — ask them to renew`. **Muting was the wrong default:** a client quietly letting the domain lapse kills the site and reads as the operator's fault — it is the one failure in model (A) that most needs a warning, not the one that least does. |
| v45.G | ☑ | **`new bootstrap --owner <client>` implies `--force` + registrar `other`.** *(new + shipped 2026-10-17, operator-reported on the first real client bootstrap; 4 tests.)* A client domain is never in the operator's registrar inventory, so the owned-domains pre-flight always failed and forced a manual `--force`. Any `--owner` other than `lamill` now skips that check (prints `✓ client domain … skipping owned-domains check`). Registrar needed no change — `_resolve_inventory_inputs` already short-circuits client domains to `clients.csv`, where registrar derives to `other`; the preflight banner now drops the registered/registrar prompts (7, 8) for clients so it matches what actually gets asked. |
| v45.H | ☑ | **Optional client questions in `new bootstrap`.** *(new + shipped 2026-10-17, operator; `CLIENT_FIELDS` + `_resolve_client_details` + `_apply_client_table` + 7 `--client-*` flags; 9 tests.)* When `--owner` names a client, bootstrap asks a few extra questions — every one skippable with Enter, all skipped under `--non-interactive`, each with a matching flag. **Contact → `clients.csv`** (new optional columns `contact_name`, `contact_email`): the roster stays the one place to answer "who do I call about this site". **Business context → a new optional `[client]` table in the site's `lamill.toml`** (`business_name`, `service_area`, `wants`, `deadline`, `notes`): lives with the site, readable by `project delegate` and agents. Both are additive-optional (ADR-0017): `load_clients()` already ignores unknown CSV columns via `DictReader`, `append_client_row()` must preserve them on rewrite, a missing `[client]` table is never a warning, and `schema` stays `lamill-toml-v1`. `deadline` is free text, not a parsed date (same posture as the `[[todo]]` `--due` hint). No new CLI verb; editing later = hand-edit the CSV / TOML. |
| v45.I | ☐ | **Reporting: `owner` as a grouping/filter axis.** *(renumbered 2026-09-08 ×2, then 2026-10-17 ×2; was v45.E, then v45.F, then v45.G, then v45.H)* Surface `owner` alongside `category` in `fleet` / `info` / `dashboard` (group-by / filter-by client), and keep operator-portfolio rollups (counts, the 30-commercial-sites goal, `estimated_value`) scoped to `owner == "lamill"` so client domains don't silently inflate them. Read-only display; no new mutation surface. **Defer until a second client exists** — one client doesn't justify a reporting axis. |

#### Design notes

**Decision (2026-07-15): model (A) — client owns *only* the domain; the operator runs everything else** (Cloudflare, GSC, GA4, GitHub, build/deploy) under the operator's own accounts, at least for v1 ("until we hit reality"). The client points their domain's nameservers at the operator's Cloudflare; from there the zone lives in the operator's CF account and the entire deploy + checks stack works unchanged.

**Why this is cheap.** A full single-owner blast-radius sweep (2026-07-15) found all seven integration areas — domain model, registrar creds, Cloudflare, GSC+GA4, GitHub/deploy, fleet/reporting, config/creds — are HIGH-coupled to one owner. But that coupling splits in two: **credential/identity gaps** (registrar/CF/GSC/GA4/GitHub are each a single global account) and **data-model/display gaps** (no `owner` field; reporting groups only by `category`). Model (A) touches **only the data-model + display half** — the credential half stays exactly as-is because everything runs under the operator's accounts. So this tier is a field + an ingress path + a reporting axis, not a credentials refactor.

**Explicitly OUT of scope for v1 (model (B)).** Any client who keeps their domain/DNS on their *own* Cloudflare, or their GSC property under their *own* Google identity, or wants their repo in their *own* GitHub — that's model (B), a multi-account credential refactor across all five integrations (the only existing multi-account precedent is HostGator's `*_<ACCOUNT_ID>` suffix scheme; GitHub doesn't even support org repos today, `gh_repo.py`). Deferred until reality forces it.

**`owner` value convention (locked 2026-09-08, operator).** The field is a
free-form string, not an enum or a boolean. **`"lamill"` means the operator's
own sites; any other value names an agency client.** Absent → `"lamill"`, which
needs no migration: `cleanup()` rebuilds every row from source on each
`fleet sync`, so the dataclass default stamps the whole existing fleet on the
next run. A registry of known client names is deliberately not part of v45 —
it can earn its keep once there is a second client.

**Trigger: the first real agency client (2026-09-08).** v45 was designed
2026-07-15 as anticipatory work; it now has an operator-felt trigger. The
practical state without it: `new bootstrap` + `new deploy` already work on a
client domain today (Step 4 at `cli.py:2349` soft-skips the registrar NS push
for a registrar the operator holds no API for and prints the target NS to
forward to the client), but the domain never enters `portfolio.json`, so
`project check` / `fleet focus` / `fleet seo` / `fleet fix` are all blind to it.
That gap is v45.B + v45.D; the rest of the tier is polish.

**The load-bearing open item is the v45.D ingress mechanism** (locked in v45.A) — how a client domain enters `portfolio.json` and survives the CSV-rebuild sync. Everything else is genuinely a light add.

### v46 — apex-canonical, universally: `www` required and redirects to apex (no more absent-www) *(planned — 2026-07-16; from BUG-087)*

#### Phases

**Ordering: fix-first, enforce-last.** Capability → fixer → deploy → gated backfill (fleet goes green) → *then* flip the check. The check goes strict only once the fleet is already conformant, so no site shows a 🔴 that isn't already fixed. We don't need the red to *drive* the work — the exact work-list is already known (snapshot `data/checks/2026-07-07.json`).

| # | Status | Feature |
|---|---|---|
| v46.A | ☑ | **Kickoff / decisions lock.** *(shipped 2026-07-17 — ADR-0027 Accepted; decisions locked below.)* Lock: apex stays canonical (**not** reversed) but `www` becomes *required* + 301/308→apex, tightening the doc-only `🔒 apex-canonical` shape; the CF mechanism = **per-zone proxied `www` DNS record + a zone-level Single Redirect Rule** (Rulesets API, `http_request_dynamic_redirect`), over account-level Bulk Redirect, for per-zone idempotent `fleet fix`/`new deploy` units; redirect status **301** (CHECK_150 accepts 301\|308); **fix-first ordering** (flip the check LAST, v46.F, after backfill); **scope + exclusions** (mandate fires only where apex is a live 200; parked/archived/dark sites excluded via the existing `fleet fix` seams — no new v46 list); rollout gating (dry-run→operator go, never auto-run); **ADR-0027**. *(Deliverable = ADR-0027 + this tier; completes on operator sign-off.)* |
| v46.B | ☑ | **CF redirect-rule capability in `cloudflare.py`.** *(shipped 2026-07-17 — `www_redirect_rule`/`get`+`put_dynamic_redirect_rules`/`ensure_www_dns_record`/`ensure_www_redirect`/`ensure_www_redirects_to_apex` + `WwwProvision`; 19 tests. Live-confirmed the mechanism off `voltloop.site`: proxied `CNAME www→apex` + CF-edge 301, no `_redirects`. **Token gap found:** current `CF_API_TOKEN` 403s on the Rulesets endpoint — needs Dynamic-Redirect edit scope before v46.C/E run live.)* New `ensure_www_redirect` over a get-or-create Rulesets helper for the zone's `http_request_dynamic_redirect` ruleset (upsert `www.<apex>`→`https://<apex>` 301, preserve query); idempotent GET-then-PUT per the existing CF-fixer pattern; proxied `www` DNS via the existing `create_dns_record`. **Mirror the rule shape off a live already-conformant zone** (e.g. `voltloop.site` — one of the 11 that already redirect www→apex) rather than guessing the API shape. Unit-tested against `MockTransport`. No behavior change until a caller uses it. |
| v46.C | ☑ | **Extend the CF fixer** *(shipped 2026-07-17 — `_apply_cf_canonical` combiner: apex-live scope guard + `_apply_cf_always_use_https` (unchanged) + new `_apply_cf_www` + `_merge_fix_results`; `cloudflare.www_dns_present`/`www_redirect_present`; 403 scope-gap → actionable Dynamic-Redirect hint; 12 new tests, full suite green except 1 pre-existing unrelated CHECK_143 failure).* ~~(`_apply_cf_always_use_https` → broadened).~~ On top of the HTTPS toggle, ensure the proxied `www` record + www→apex redirect exist. **Scoped to apex-live sites** (skip when apex ≠ 200 — nothing to redirect to) and honors the existing `dark_sites`/archived filters `fleet fix` already applies. Probe-before-act; "already exists" → `nothing-to-do`; the 4 www-serves-200 second-canonical sites get converted to a redirect; verify by re-probing `www`→301. Dry-run default; `--apply` commits. Vercel branch already does www→apex 308 — unchanged. |
| v46.D | ☑ | **`new deploy` born-conformant.** *(shipped 2026-07-17 — extracted `_deploy_step_www_redirect` helper = Step 6.7 after the apex-DNS step; calls `ensure_www_redirects_to_apex` (idempotent, zone-level for Pages+Workers); soft-fails ↷ + Dynamic-Redirect scope hint on any CF error so the deploy never blocks (ADR-0015); 5 tests; 45 end-to-end deploy tests still green.)* ~~Add the www-record + redirect step to `_deploy_cf_unified`.~~ Add the www-record + redirect step to `_deploy_cf_unified`, idempotent per ADR-0015 (probe before act; catch "already exists"). New sites never enter the fleet with broken/absent `www`. |
| v46.E | ☐ *(⏸ postponed 2026-11-25 (operator) — it would change the strongest sites for a small gain. Runner built, not applied: `uv run python -m portfolio.www_backfill` (dry run default; `--apply`). Dry run 2026-11-25: 32 would-fix / 14 fine / 7 manual, but it over-counts — it checks CF config, not live behaviour (montereybayevents already 301s www and http yet was flagged). Before any re-run: act only where live `www` or `http` is actually broken)* | **Fleet backfill rollout — targeted runner, bypasses the fail-gate** (decided 2026-07-17). `fleet fix` only runs fixers on *failing* checks (`fix_cli.py:79`), but fix-first keeps CHECK_150 passing the no-www sites until v46.F — so the backfill is a dedicated one-shot that runs the CHECK_150 www fixer directly against the known apex-live-but-no-www sites, independent of check status (preserves the no-red-window). **Gated: dry-run → operator reviews diff → explicit go; never auto-run.** Targets the ~33 NXDOMAIN sites + the 4 second-canonical conversions; skips the parked outliers (`lamill.us`, `lamillrentals.com`, `virtually.co.in`) via the exclusion seam. **Prereq: the CF token needs the Dynamic-Redirect edit scope added first** (v46.B finding). |
| v46.F | ☐ *(⏸ postponed 2026-11-25 with v46.E (the flip comes after the backfill))* | **Flip `CHECK_150` (LAST).** Rule 2 `www.status is None → pass` becomes `→ fail`; rewrite the docstring lines + pass-message that bless absent-www; add tests for the new fail case + the still-passing www-308/301 case. Lands **after v46.E** so the fleet is already conformant — the flip surfaces only genuine residual gaps, not a wall of expected red. On completion: BUG-087 Open→Fixed; update `docs/CLAUDE.md § 🔒 apex-canonical` shape text + memory `project_apex_canonical_locked`. |
| v46.G | ☑ *(decided 2026-11-25 — (a) Astro static sites must 404; (b) SPA stacks n/a; (c) static `wrangler.jsonc` check + live random-path probe; (d) severity `warn` until the fleet is clean (v46 fix-first), then `error`; (e) exemptions = non-domain dirs, backups, archived, no `wrangler.jsonc`, SPA stacks)* | **Soft-404: decisions + touch-list** *(added 2026-11-25, operator — soft-404 belongs in this hosting-conformance tier)*. Probe 2026-11-25 (`/zz-no-such-page-8731`, Googlebot UA): **16 live sites return 200 for a missing page.** 14 are Astro on Cloudflare with `wrangler.jsonc` `"not_found_handling": "single-page-application"`, which serves the homepage for any unknown URL; the cause is lamill itself — `new bootstrap` writes that value for every stack (`bootstrap.py:746`), and the sites that 404 correctly (cottagefoodmap, dearreels, retouchlint, boxchive, montereybayevents) were fixed by hand to `"404-page"`. The other 2 + 2 are client-rendered vite-react SPAs (homeloom, keralavotemap on Vercel rewrites; kwizicle, voltloop on CF), where the SPA fallback is load-bearing for routing. Lock: (a) the rule — a static multi-page site (`[stack] framework` astro) must answer an unknown path with 404; (b) SPA sites are out of scope for the flip (they need prerendering + a real 404 route first — log, don't fix here); (c) the check is static (`wrangler.jsonc` value vs `[stack]`) plus a live probe; (d) severity; (e) exemptions. Touch-list: enforce (new check) · create (`new bootstrap` writes `"404-page"` for Astro, `"single-page-application"` only for SPA stacks; a `src/pages/404.astro` if missing) · fix (fixer edits `wrangler.jsonc`) · document. |
| v46.H | ☑ *(built 2026-11-25 — `checks/deploy/check_167_unknown_path_404.py` + tier-1 fixer; shared `src/portfolio/not_found.py`; 22 tests in `tests/test_v46_unknown_path_404.py`)* | **Check + fixer: CHECK_167 `unknown-path-404`.** Static: an Astro site's `wrangler.jsonc` must use `"404-page"` (and have a 404 page); live: `GET /<random>` must return 404. Fixer (tier 1): set `not_found_handling` to `"404-page"` via a JSONC-preserving edit, add `src/pages/404.astro` if absent; never touches SPA-stack sites. Operator commits + pushes per site (the deploy is the operator's, as with v50.F footer edits). |
| v46.I | ☑ *(bootstrap half built 2026-11-25 — `_wrangler_jsonc(spa=)` / `_apply_cf_safety_fixes(stack=)` write `"404-page"` + `src/pages/404.astro` for Astro, the SPA value only for SPA stacks. **Fleet rollout 2026-11-25:** dry run → operator chose to skip sites with ≥100 impressions/90d (lamill.pics, marginready, dunam, iotbastion, pqhorizon) and the client site (reimagineyourengine) → `--apply` + container build on 18 sites, committed + pushed per site; **13 verified live 404** (agesdk, bppvcoach, caringbeds, disclosur, dropaudit, meetwhen, threadradar, vijocherian, lamill.store, mcpscan, mdburst, thecherians, thoralox); 5 `.xyz` sites (dailyring, donready, permittruck, scopeguard, earnlog) not responding — fix lands when they're back. CHECK_167 stays `warn` while the 6 skipped sites remain)* | **Born-conformant + fleet rollout.** `new bootstrap` writes the stack-correct `not_found_handling` and a 404 page so new Astro sites pass CHECK_167 on day one (fixes the pipeline, per the fix-the-pipeline rule); then `fleet fix --rule CHECK_167` dry run → operator review → `--apply` across the 14 Astro sites, re-probe live after each deploy. Record a dated entry in `fleet-learnings.md` once indexing on the affected sites can be compared (soft-404 as a stuck-site cause is a *lead*: iotbastion and dunam are indexed despite it). |

#### Design notes

**Decision (2026-07-16, operator): apply apex-canonical universally *and* make `www` redirect instead of NXDOMAIN — without reversing apex-canonical.** Apex stays the sole canonical host (still the only 200, still the only `<loc>`/`<link rel=canonical>` host). What changes is that `www` must *exist and 301→apex* rather than being allowed to not exist. The universal target for all in-scope CF sites: `https://<apex>/`→200, `https://www.<apex>/`→301→apex, `http://<apex>/`→301→https. See **ADR-0027**.

**Real fleet state (snapshot `data/checks/2026-07-07.json`, 51 CF domains).** Apex: 49/51→200 (outliers `lamill.us` 404, `virtually.co.in` SSL-broken). www splits four ways: **33 NXDOMAIN** (no www record — the true "no www" set; flip red under the new rule → create www+redirect), **11 already www→apex redirect** (already conformant; stay green — and the reference for v46.B's rule shape), **4 www-serves-200** as a second canonical (`linkedcsi.live`, `maslist.com`, `streamsgalaxy.com`, `yesuinnu.com`; *already fail* CHECK_150 today → convert to redirect), **3 www-SSL-broken** (`lamill.us`, `lamillrentals.com`, `virtually.co.in` — record exists, TLS fails). So "34 apex-only" was loose: it's **33** genuinely-no-www + 3 broken-www, and 11 already do exactly the target.

**Exclusions: parked outliers are out of scope.** The three SSL-broken domains overlap the apex-broken outliers and read as parked/non-launched, not live sites — excluded from the mandate. Two self-exclude under the **apex-must-be-200 scope rule** (`lamill.us` apex-404, `virtually.co.in` apex-SSL-broken — no live apex to redirect *to*); `lamillrentals.com` (apex 200, www broken) is excluded explicitly via the existing `[fleet] dark_sites`/archived seam that `fleet fix` already honors. **v46 adds no new exclusion list** — it reuses the fixer's existing skip filters.

**Why this is real build work, not a one-line severity flip.** The current CF fixer (`_apply_cf_always_use_https`) only toggles `always_use_https` — **zero** www capability — and `cloudflare.py` has DNS create/delete + custom-domain attach but **no redirect-rule mechanism at all**. The genuinely new thing is the Rulesets-API redirect helper (v46.B); everything else composes existing seams (`create_dns_record`, the fixer dispatch, `_deploy_cf_unified`). The 11 already-conformant zones de-risk this: v46.B mirrors a live working rule instead of guessing the API shape.

**CF mechanism locked: per-zone Single Redirect Rule + proxied `www` DNS** (over account-level Bulk Redirect). Each zone becomes a self-contained idempotent unit for `fleet fix` and `new deploy` — one domain = one reasoning unit — mirroring how the Vercel fixer branch already provisions www→apex per-project. A fleet-global Bulk Redirect object is harder to reason about per-site and still needs the per-zone proxied `www` record anyway. `www` must be **proxied** so CF's edge terminates the request and the redirect rule fires (an un-proxied CNAME→apex would just serve the apex site as a second 200 — exactly the 4-site failure mode above).

**Fix-first, enforce-last (why the flip is v46.F, not bundled with the fixer).** Flipping the check the moment the fixer lands would turn ~33 sites 🔴 before they're backfilled — red that's expected, not actionable-in-the-moment. Instead the gated backfill (v46.E) brings the fleet green first; the check tightens last (v46.F) and then only ever surfaces *genuine* residual gaps. Mirrors the fix-then-enforce posture; no surprise-red window. Secondary payoff: a redirecting `www` removes the dead-www probe-noise class (BUG-085's donready.xyz pattern).

### v48 — `lamill new site`: one guided command from Lovable design + domain to a live site *(✅ complete 2026-11-07 — A–D shipped; planned 2026-11-07; operator. **Queue-jump approved 2026-11-07:** v48 is worked next, ahead of the unshipped v37 / v40 / v42 / v44 / v46.E–F / v47 phases.)*

#### Phases

| # | Status | Feature |
|---|---|---|
| v48.A | ☑ | **Kickoff / decisions lock.** *(shipped 2026-11-07 — decisions locked below under "Locked 2026-11-07 (v48.A)"; no ADR.)* Locked: step list + order; **confirm before each step** (operator); `--yes` skips step confirms and passes through to `new deploy`; resume via per-step done-probes; build via `delegate.py`'s in-container build (operator); gate contents + `--skip-gate` override; optional domain (newest Porkbun registration → prompt → error); Lovable repo self-discovered via `gh`; wait-until-live with exponential backoff by default; only `new site` changes — existing subcommands untouched; `new site` becomes the documented entry point; no ADR (no new write surface). |
| v48.B | ☑ | **"Start a new site" walkthrough in `--help`.** *(shipped 2026-11-07 — `NEW_SITE_STEPS` + `_new_site_epilog` epilog on `new_app`, root-help pointer; 2 tests.)* An epilog on `lamill new --help` listing the five-step publish flow for a Porkbun domain + Lovable design: `fleet sync --refresh` → `new bootstrap <domain> --git-url <url>` → `make buildsh` + eyeball for Lovable placeholder head → `new deploy <domain> --yes --watch` → `project check <domain>`. A one-line pointer in root `lamill --help`. Ships first so the operator has a self-serve reference immediately. One test asserts the steps render. Rewritten in v48.C to lead with `new site`. |
| v48.C | ☑ | **`lamill new site <domain> --git-url <url>` — the orchestrator.** *(shipped 2026-11-07 — `new_site.py` + `new site` command; 23 tests. Validated live: `gh` discovery against the real account, newest-Porkbun pick, in-container build of lamill.store. Build runs as root like `make buildsh` — host-user builds can't overwrite the root-owned `node_modules/` that `make buildsh` leaves. Full end-to-end on a fresh domain still needs operator validation.)* Chains the existing primitives in order: inventory pre-flight (auto `fleet sync --refresh` when the domain is unknown) → `new bootstrap` → in-container build (reuse `delegate.py` `_detect_build` / the `DockerVerifier` build path — `make buildsh` is an interactive shell and can't be driven) → `new deploy` → wait until live (exponential backoff) → `project check`. Confirms `[Y/n]` before each step (`--yes` skips); each step prints one `✓ ✗ ↷` line; a re-run resumes at the first incomplete step. **Composition only** — calls the existing step functions, no reimplementation. Updates the v48.B help epilog to lead with `new site`. |
| v48.D | ☑ | **Pre-deploy readiness gate.** *(shipped 2026-11-07 — `gate_failures` in `new_site.py` + `--skip-gate`; blocks on any local `error`-severity check failure plus CHECK_060/CHECK_081 placeholders at any severity; live-site checks (CHECK_147/150/158–161) excluded; also fixed CHECK_054 to accept the BUG-103 full-domain slug; 5 tests.)* Before the deploy step, `new site` refuses (✗, with the specific remediation) when the build fails, `project check` reports errors, or the Lovable scaffold placeholder head survives (`title "Lovable App"`, `description "Lovable Generated Project"`, `@Lovable` twitter handle — the lamill.io miss). Root-cause fix leads each hint; `--skip-gate` is the secondary "if you're sure" escape. |

*(Tier complete 2026-11-07 — design notes archived in `docs/shipping-history.md § v48`.)*

### v49 — GA4 on every site: property, tag, and live verification fleet-wide *(✅ complete 2026-11-09 — A–H shipped; v49.H added after the A–G close (operator: new sites must ship with GA4 built in); planned 2026-11-09; operator. **Queue-jump approved 2026-11-09:** v49 is worked next, ahead of the unshipped v40 / v42 / v44 / v45.I / v46.E–F / v47 phases.)*

Fleet audit 2026-11-08: GA4 is live on only 4 sites (`calcengine.site`,
`keralavotemap.site`, `lamillrentals.com`, `washcalc.app`). Six more have
the tag wired to `PUBLIC_GA_ID` / `VITE_GA_ID` but the env var is unset, so
nothing loads (`lamill.pics`, `mspproof.com`, `pqhorizon.com`,
`cottagefoodmap.com`, `mdburst.com`, `homeloom.app`). The rest have no
analytics. No `lamill.toml` has an `[analytics]` block: v18.D's
bootstrap auto-create has skipped on every site because
`~/lamill/ga4/` was never set up and `GA4_ACCOUNT_ID` is unset.

#### Phases

| # | Status | Feature |
|---|---|---|
| v49.A | ☑ | **Kickoff / decisions lock.** *(locked 2026-11-09 — ADR-0029.)* (a) **lamill owns tag injection** — reverses the v18 boundary ("markup injection belongs to the SEO pipeline"); rankmill only has a detector (`check_240`). (b) **ID is committed in site source**, not a build env var: the fixer writes the `G-…` ID into the site's code; measurement IDs are public, so this keeps the repo the source of truth and builds reproducible. Sites already reading `PUBLIC_GA_ID` / `VITE_GA_ID` get the committed ID as the value (env var may still override). (c) **No consent banner**; the privacy page gets a sentence saying GA4 is used. (d) **Queue-jump** ahead of the unshipped phases. (e) **One Google identity: `foundervijo@gmail.com`** for GA4, same as GSC. One OAuth client (GCP project `vijos-portfolio`, already used by GSC) and one GA4 account, with `GA4_ACCOUNT_ID` pointing at it. Existing GA4 accounts found 2026-11-09: LaMill Rentals 365405177 (calcengine, civictools, lamillrentals, washcalc), Lamill Web systems 123726081 (iotnews, streamsgalaxy), kwizicle 173156251, linkedcsi 389463519, veespot 173139078, lamill web dev tester1 344679696 (test). Fleet account created 2026-11-09 by foundervijo@: **LaMill Sites, account ID 415643559** (`GA4_ACCOUNT_ID`); first property `lamill.store`, measurement ID `G-JHCQC2SH9J`. Existing properties are consolidated into it through GA4's "Move property" (operator, in the dashboard); IDs and history survive the move. (f) **Command name is `ga`, not `ga4`** (operator, 2026-11-09): `lamill fleet ga`. (g) **The 9 pre-existing properties go last** (operator, 2026-11-09): sites whose source already loads a non-LaMill-Sites `G-` ID, or whose property sits in an old account, are ↷ deferred by the first `fleet ga` run; consolidating them into LaMill Sites is a final step, automated if the Admin API supports moving a property between accounts (unverified — verify in v49.E), else a dashboard checklist. (h) **Scope:** every live site with `owner = "lamill"`, excluding dark sites (`csinorcal.church`), HostGator-WP (`hybridautopart.com`, `streamsgalaxy.com`), non-live sites, and `*.bup` / `*.old` dirs. Client-owned sites wait for per-client accounts. (i) **One property per site** (display name = domain, web stream `https://<domain>`, America/Los_Angeles, USD, 14-month event + user retention, Google Signals off). Account split: LaMill Sites for own sites, one account per client; a tool gets its own account only when sold or spun off (move the property then). (j) **Privacy page:** where a privacy page exists, the fixer adds one sentence saying GA4 is used; sites without one are ↷ skipped (no page creation in v49). (k) **Checks:** CHECK_162 `ga4-id-recorded` (`lamill.toml [analytics] ga4_id` set), CHECK_163 `ga4-tag-in-source` (source loads that ID — reads layouts/components, not just `index.astro`; fixes the CHECK_080 blind spot hit on lamill.store), CHECK_164 `ga4-live-tag` (live site loads that ID). All `warn` severity so they never block the v48.D pre-deploy gate. (l) **Setup done 2026-11-09:** Admin API enabled in `vijos-portfolio`, `analytics.edit` scope added, app In production, `~/lamill/ga4/{credentials,token}.json` in place, `GA4_ACCOUNT_ID=415643559` set; Admin API verified live as foundervijo@ (sees all 7 accounts). v49.B therefore starts at property ensure. (m) `lamill.store` was hand-tagged 2026-11-09 (commit `60d1afe` in that repo) as the reference shape for the Astro fixer. |
| v49.B | ☑ | **GA4 setup unblock + idempotent property ensure.** *(shipped 2026-11-09 — `ga4_admin.stream_index` / `find_for_domain` / `ensure_property` / `set_data_retention`; new CHECK_162 `ga4-id-recorded` (warn) + tier-1 fixer: adopt a single real `G-` ID from source → reuse a LaMill Sites property → `manual` when the property lives in another account → create property + stream + 14-month retention; `new bootstrap` now find-or-creates (status `found` reuses). New `tests/conftest.py` isolates every test from the real GA4 sign-in — the first full-suite run after setup created 19 junk properties in LaMill Sites via un-stubbed `bootstrap()` tests (latent since v18.D, triggered by today's auth). 21 tests in `tests/test_v49b_ga4_ensure.py`. Fleet dry run: 39 would-fix (33 create, 3 adopt from source: keralavotemap / lamillrentals / washcalc, 3 reuse), 2 manual (calcengine, civictools — properties in LaMill Rentals, moved last), lamill.store done. Findings: keralavotemap's `G-QG4CYZ7MXE` is in no account foundervijo@ can see; `drdebug.dev` + `pqhorizon.com` lamill.toml don't parse (CHECK_059).)* Guided one-time setup (`~/lamill/ga4/credentials.json` + `lamill settings ga4 auth` + `GA4_ACCOUNT_ID`) with deep-linked console URLs. New `ensure_property(domain)`: find an existing property/web stream for the domain (Admin API list) before creating one (ADR-0015 idempotency). Backfill `lamill.toml [analytics] ga4_id` for the 4 live sites from their live IDs. Once this lands, v18.D bootstrap (and so `lamill new site`) creates GA4 for new sites with no further change. |
| v49.C | ☑ | **Tag injection as check + fix.** *(shipped 2026-11-09 — new CHECK_163 `ga4-tag-in-source` (warn) + tier-1 fixer, scanning `index.html` + all of `src/` (layouts/components, not just `index.astro`). Fixer order: recorded ID already in source → done; a different real `G-` ID → manual; `PUBLIC_GA_ID`/`VITE_GA_ID` reads → wrapped with the committed ID as default (`(import.meta.env.PUBLIC_GA_ID || "G-…")`, env var still overrides); else per stack — Astro: `src/components/Analytics.astro` (lamill.store shape) + `<Analytics />` before `</head>` in every layout/page owning one; TanStack Start/React `.tsx`: gtag `<script>` elements before `</head>`; Vite: snippet in `index.html`. Privacy page (incl. a `Privacy*` component it imports, `@/` alias aware): sentence appended after the last `<p>` when Google Analytics isn't mentioned; a page that already talks about analytics another way (dearreels: "No analytics") is left for the operator. 13 tests in `tests/test_v49c_ga4_tag.py`. Fleet plan (dry, no writes, 42 sites): 25 Astro inject, 5 `index.html`, 2 TanStack, 6 env-default (calcengine, cottagefoodmap, homeloom, lamill.pics, mdburst, mspproof), 4 already tagged; privacy sentence on calcengine + dropaudit; dearreels privacy needs a manual rewrite. Not yet build-validated on a real site — v49.E's container build gates each site.)* New check: `lamill.toml [analytics] ga4_id` set → site source loads gtag with that ID. Fixer per stack (Astro layout partial; Vite/React `index.html`), writing the committed ID; adapts the existing `PUBLIC_GA_ID` pattern on the 6 env-wired sites. Plus a privacy-page sentence where a privacy page exists. Composes with CHECK_080/148/149. |
| v49.D | ☑ | **Live verification.** *(shipped 2026-11-09 — new CHECK_164 `ga4-live-tag` (warn, report-only); `live_state()` → `live` / `mismatch` / `missing` / `unreachable` for the v49.E runner. Fetches the live homepage, then same-origin JS it references (`<script src>`, `modulepreload`, Astro island `component-url`s) and their static/dynamic imports, ≤25 fetches. Verified live 2026-11-09: lamill.store, keralavotemap, washcalc, lamillrentals, calcengine ✓ (calcengine's ID comes from its Cloudflare env var). 6 tests in `tests/test_v49d_ga4_live.py`. Also tightened CHECK_163: an env-wired GA loader that no layout or app entry reaches is `manual`, not defaulted. mdburst hit this: GA starts only inside its two tool islands, so its homepage and other pages are untracked.)* New live check: the live homepage (HTML or its JS bundles) loads gtag with the `lamill.toml` ID. Catches "committed but not deployed" and ID mismatches. |
| v49.E | ☑ | **Fleet rollout — `lamill fleet ga [--apply] [--yes]`.** *(runner built 2026-11-09 — `src/portfolio/fleet_ga.py` + `lamill fleet ga [--apply] [--yes] [--only DOMAIN]`. **Pilot 2026-11-09 ✓ live:** lamill.pics `G-FWWMK9E843` (env default), voltloop.site `G-CBVGJ3V41F` (`index.html`), airsucks.com `G-0NYEWT8YRF` (TanStack). Pilot fixes: container builds of sites with no `packageManager` pin now use pnpm 10 (`delegate.PNPM_FALLBACK_MAJOR`) — corepack's default pnpm 12 failed airsucks; build-regenerated tracked files (voltloop `public/sitemap.xml`) are restored after the build. Per site: live gate (HTTP ≥400 → ↷ not live; a transport error continues with ↷ — TLS to every `.xyz` site fails from the operator's machine, likely a local filter); CHECK_162 plan; an ID already in source or lamill.toml that sits outside LaMill Sites → ↷ deferred (g); CHECK_163 plan; a privacy page contradicting GA ("No analytics") → ✗; then on confirm: in-memory snapshot, CHECK_162/163 fixers, any touched file that already had uncommitted edits → restore + ✗, container build (`new_site.build_in_container`) with the ID required in `dist/`/`.output/`/`build/` else restore + ✗, commit only touched files + `git push`, CHECK_164 live state (↷ deploying). Admin API has no method to move a property between accounts (checked v1beta + v1alpha discovery docs 2026-11-09) — the 5 deferred sites are a dashboard checklist. 12 tests in `tests/test_v49e_fleet_ga.py`. Dry run 2026-11-09: 1 done (lamill.store), 35 planned, 5 deferred (calcengine, civictools, lamillrentals, washcalc — LaMill Rentals; keralavotemap — unseen account), 1 ✗ mdburst (GA loader only in tool islands), dearreels ✗ until its privacy page is rewritten. **Rollout 2026-11-09:** pilot + two full `--apply` runs tagged and pushed 35 sites (36 with lamill.store's hand tag); dearreels after its privacy page was rewritten to disclose GA4 (`640c443`), dropaudit's GA sentence moved into its "Information we collect" list (`28a8d70`). All verified live except the 5 `.xyz` sites (dailyring, donready, earnlog, permittruck, scopeguard — TLS to `.xyz` fails from the operator's machine; pushed, unverified). Fix during rollout: container pnpm installs pass `--config.confirm-modules-purge=false` (`d79ff4c`; a node_modules from another pnpm major aborted with `ERR_PNPM_ABORTED_REMOVE_MODULES_DIR_NO_TTY`). mdburst fixed by hand: gtag moved from `ToolLayout.astro` to the shared `Layout.astro` (`37bf008`), then `fleet ga` created `G-6GT675NQY1` (`005d8b0`) ✓ live. gtag `dataLayer` array-push bug (gtag.js ignores plain arrays) fixed on mdburst, homeloom (`96240a3` — its loader never sent config/page views) and calcengine (`93b5759`, events only). Final dry run: 41 done, 0 planned.)* One idempotent run over all in-scope sites; `fleet fix` can't (it never commits/pushes or calls the GA4 API). Per site, each step probes before acting and prints `✓ ✗ ↷`: (1) ID — `lamill.toml [analytics] ga4_id` present → skip; else reuse a LaMill Sites property whose web-stream URL is the domain; else create (property = domain, Los Angeles, USD, web stream `https://<domain>`, 14-month retention) and write the ID. (2) Tag — source already loads that ID → skip; a *different* `G-` ID → ✗ stop that site for the operator; else the v49.C fixer per stack. (3) Build in the container; dist must contain the ID, else revert that site's changes → ✗. (4) Commit only the files the run touched, then push (platform auto-deploys). (5) Live check — ✓ when live loads the ID, ↷ "deploying" otherwise; no waiting, re-run to confirm. Dry-run default; `--apply` confirms per site; `--yes` skips confirmation. Re-run on a done fleet = all ✓, no writes. Excludes dark (`csinorcal.church`), HostGator-WP, non-live, and client-owned sites (until per-client GA4 accounts exist). The steps reuse the v49.B–D checks/fixers so `project check` / new sites get the same behavior. |
| v49.F | ☑ | **Clean switch of the 5 pre-existing properties — `lamill fleet ga --switch-old`.** *(shipped 2026-11-09 — **switched:** lamillrentals.com `G-41C0WXB0HR → G-1LQY5PVQF9` (`ee56090`), washcalc.app `G-HP39MQPM2M → G-BXLM1DCYDV` (`cb1e9de`), calcengine.site `G-42PRMJLQ0R → G-XD85CBYHDL` (`0ed7d11`; Vercel `PUBLIC_GA_ID` deleted, local gitignored `.env` updated). civictools.app `G-HRTTQ9C448 → G-1VF2BKXSL2` (`e9bc01e`), keralavotemap.site `G-QG4CYZ7MXE → G-YTB73ZQEV9` (`22bbb23`), after committing their pending IndexNow blocks (`daf5d93`, `1ad6298`). 9 tests added to `tests/test_v49e_fleet_ga.py`. Fixes found on the way: container builds put a pinned `pnpm` shim on PATH (washcalc's build script calls `pnpm` itself); a post-push live mismatch is ↷ deploying, not ✗; gitignored `.env*` files carry the old ID too (build gate saw it); a re-run after a reverted switch (fleet property already created) still routes through the switch. Also seen: `vercel.find_project_by_domain` misses a project while its production deployment is BUILDING (alias list lacks the custom domain) — tracked, not fixed. `.pnpm-store/` from container builds is untracked clutter in 5 repos that don't gitignore it.)* *(operator, 2026-11-09: "do a clean switch on all 5"; amends v49.A (g) — the Admin API can't move a property between accounts, so instead of a dashboard move each site gets a fresh LaMill Sites property. Old properties keep their history, read-only in their old accounts; the new ones start at zero.)* For each site v49.E defers (calcengine, civictools, lamillrentals, washcalc — LaMill Rentals; keralavotemap — unseen account): `ensure_property(..., ignore_other_accounts=True)` find-or-creates the domain's property in LaMill Sites (reuse on re-run); `lamill.toml [analytics] ga4_id` and every old-ID occurrence in `index.html` / `src/` become the new ID; then the normal CHECK_163 fixer (env-read default for calcengine, injection for civictools, privacy sentence). Hosting env vars `PUBLIC_GA_ID` / `VITE_GA_ID` (Vercel) are deleted after the build passes and before the push, since they'd override the committed ID (calcengine). Build gate, touched-files-only commit, push and live check as v49.E. Dry run shows the switch; `--apply` confirms per site. |
| v49.G | ☑ | **Docs wrap.** *(shipped 2026-11-09 — `architecture.md` § 3 "GA4 lifecycle" (CHECK_162–164, `fleet ga`, `--switch-old`, gtag arguments gotcha), layout + module index + CLI tree, `[analytics]` schema comment supersedes the v18 note, two tracked refactors (Vercel lookup during BUILDING, `.pnpm-store/`); `AI_AGENTS.md` CLI entry; ADR-0029 amendment for the clean switch; `shipping-history.md § v49`.)* `architecture.md` (boundary reversal, new checks), `AI_AGENTS.md`, shipping history; supersede the v18 "markup belongs to SEO pipeline" note. |
| v49.H | ☑ | **New sites ship with the GA4 tag.** *(shipped 2026-11-09 — `fleet_ga.tag_new_site(base, commit=)` (CHECK_163 fixer; commits only touched files, never pushes; dirty touched file → restore + ✗); `new bootstrap` calls it before the initial commit and prints a `GA4 tag` line under the property line; `new site` runs it after bootstrap (↷/✗ never block) and reports whether the built output contains the ID; `new --help` step 2 says "GA4 property + tag". 8 tests (`tests/test_v49h_new_site_ga4.py` + 2 in `test_v48c_new_site.py`). Checked on pre-GA snapshots of airsucks.com (TanStack → `src/routes/__root.tsx`) and anglicanpath.org (Astro → `Analytics.astro` + `BaseLayout.astro`); not yet run on a real new site.)* *(operator, 2026-11-09: "if i start a new site next, will it automatically have GA4 builtin?" — it didn't: bootstrap created the property and recorded the ID, but nothing injected the tag, and `new site`'s closing `project check` only warned.)* (1) `new bootstrap` runs the CHECK_163 fixer right after writing `lamill.toml` (when a GA4 ID was created/reused), so the tag + privacy sentence land in the initial commit; outcome rendered beside the GA4 property line. (2) `new site` gains a **GA4 tag** step after bootstrap (covers sites bootstrapped earlier or with GA4 skipped): ID recorded + source loads it → ✓; else apply the CHECK_163 fixer and commit only the touched files locally (`new deploy` pushes them); no ID / manual case → ↷ with the `lamill fleet ga --only <domain> --apply` hint, never blocking. (3) After the build, `new site` checks the built output contains the ID (↷ warn if not). Live verification stays with the closing `project check` (CHECK_164). |

*(Tier complete 2026-11-09 — design notes archived in `docs/shipping-history.md § v49`.)*

### v50 — Email forwarding per site: `hello@<site>` reaches the operator via Cloudflare Email Routing *(🚧 in progress — planned 2026-11-10; operator. A–E and G–H done 2026-11-25; **v50.F fleet rollout of CHECK_166 footer links is the operator's step** — `fleet fix --rule CHECK_166` dry run → review → `--apply` → per-site commit + push.)*

Fleet audit 2026-11-10: **none of the 41 Cloudflare zones can receive mail.** They have no MX records and Email Routing is `unconfigured` everywhere. The one exception is `reimagineyourengine.com`, which has Proton MX and a zone still `pending`. So every footer / `mailto:` address on a CF site bounces, including `hello@` and `security@dropaudit.co`. Off-CF mail: `lamill.io` Zoho; `lamillrentals.com` Google Workspace; Namecheap eForward on calcengine, homeloom, civictools, keralavotemap, csinorcal, linkedcsi; HostGator's own mail on hybridautopart, streamsgalaxy, carrepairsite, iotnews, maslist; no MX on washcalc.app and caringbeds.com. CF token updated 2026-11-10: Email Routing settings, rules, catch-all and destination addresses are all readable (edit not yet exercised). Prerequisite for contact forms that actually deliver (to be planned after v50).

#### Phases

| # | Status | Feature |
|---|---|---|
| v50.A | ☑ *(marked done 2026-11-25 — decisions taken 2026-11-10; B/C/E built on them)* | **Kickoff / decisions lock.** Operator brief 2026-11-10: use the CF Email Routing API for routing, the DNS records it needs, and destination verification; preserve existing email setups; **never overwrite MX on a domain using another mail provider**; reusable across all LaMill sites, idempotent, with verification checks; **pilot `hello@cottagefoodmap.com` → `hello@lamill.io`, report before any rollout.** **Decided 2026-11-10 (operator):** **every operator-owned site gets email**, at least `hello@<site>`, so any visitor can write in and it reaches the operator; this goes against the "only where an address is published" recommendation, and was chosen as a service to users. Retroactive across the whole fleet. **Fallback destination:** `hello@lamill.io` when `lamill.toml` has no `[email] forward_to`. Sites whose MX points at another provider (e.g. lamillrentals.com, Google Workspace) are detected from DNS and left alone. To decide: (a) addresses beyond `hello` — **decided 2026-11-11:** per site in `lamill.toml [email] addresses = ["security"]` (local parts; `hello` always included); first use `security@dropaudit.co` (the only other own-domain address published in site source), live ✓; (b) **destination:** `hello@lamill.io` is for operator-owned sites (`owner = "lamill"`) only (operator, 2026-11-10); a per-site override goes in optional `lamill.toml [email] forward_to` (shape still to lock: `forward_to`, `addresses`). **Client sites: undecided** (operator, 2026-11-10), so they stay out of v50 until a separate decision; (c) where the declaration lives, an optional `lamill.toml [email]` table (additive-optional, ADR-0017) vs fleet config only; (d) catch-all on or off; (e) scope exclusions: client-owned (`owner` ≠ `"lamill"`, e.g. reimagineyourengine.com; excluded per (b)), dark sites, non-CF DNS (reported only), zones not `active`; (f) queue position; (g) ADR-0030 for the "lamill manages site email routing" boundary. |
| v50.B | ☑ | *(built 2026-11-10, uncommitted — `src/portfolio/email_routing.py`: `inspect()` read-only `EmailState` (zone, MX, apex SPF, routing settings, rules, destination), `plan()` steps vs blockers, `ensure()` writes then re-inspects; `forward_to_for()` reads optional `[email] forward_to` raw, no schema change; MX host → provider name; DoH for zones not on CF; 403 / CF code 10000 → plain-words missing-permission hint. Tests isolated from the real API in `tests/conftest.py`.)* **`email_routing.py` — idempotent CF Email Routing client + preflight** (used by the CHECK_165 check/fixer; no new CLI verb). Probe-then-act wrappers: routing status, enable (CF adds MX + SPF), required DNS records check, rules list/create, account destination addresses (list, create → CF sends the verification mail, verified state). Preflight in the BUG-104 style: token reachable, Email Routing read + edit scopes present, zone active. Every "already exists" response maps to no-change (ADR-0015). |
| v50.C | ☑ | *(built 2026-11-10, uncommitted — `checks/deploy/check_165_email_routing_ready.py` (warn) + tier-1 fixer; n/a for non-domain dirs, archived, dark, HostGator, client-owned. Real dry run 2026-11-10: cottagefoodmap.com, dropaudit.co → 3 steps planned; lamillrentals.com Google, lamill.io Zoho, calcengine.site Namecheap → left alone; reimagineyourengine.com → client n/a. Pilot command: `lamill project fix cottagefoodmap.com --rule CHECK_165 --apply`. 16 tests in `tests/test_v50c_email_routing.py`; full suite green. Not yet run against the real API for writes; the enable endpoint `POST /email/routing/dns` falls back to `/email/routing/enable` on 404/405.)* **Check + fixer: CHECK_165 `email-routing-ready`.** Per site: the zone's MX is (1) **CF Email Routing** → check rules cover the declared addresses → ✓ / fixable; (2) **another provider** (Zoho, Google, Proton, Namecheap, HostGator, …) → ✓ "managed elsewhere", **never touched**; (3) **none** → fixable. Fixer for (1) and (3): enable routing, add a rule per address → destination; an unverified destination is ↷ "click the verification email sent to X". Also flags `mailto:` addresses on the site's own domain that would bounce. |
| v50.D | ☑ | *(built 2026-11-25 — `checks/deploy/check_166_email_footer_link.py` + tier-1 fixer; build check as `FixerSpec.edits_source` + `fix_build.BuildGate` in `project fix` / `fleet fix --apply`, CHECK_163 marked too. Not built: the live-HTML confirmation; CHECK_166 reads source only. 19 tests in `tests/test_v50d_email_footer_link.py`. Real-site run pending — that's v50.F.)* **Check + fixer: CHECK_166 `email-footer-link`.** *(operator, 2026-11-10: "yes add footer link via check+fix in v50".)* The site's shared footer (every page, not just the homepage) shows a `mailto:` link to the site's contact address (`hello@<site>`, or the provider-hosted address for sites like lamillrentals.com). An existing own-domain `mailto:` in the footer counts as ✓. The fixer is per stack, like CHECK_163: find the footer component or layout used by every page (Astro layout/`Footer.astro`, TanStack/React `Footer.tsx`, Vite `index.html`) and add the link in the site's existing footer link style; no footer found → ✗ manual. **Build check (option A, operator 2026-11-10):** fixers that edit site source are marked as such; after `project fix` / `fleet fix --apply`, those sites build in the container (reusing `fleet ga`'s build gate). A failed build restores the touched files → ✗ with the cause; a passed one → ✓ "built", ready for the operator to commit. Config-only fixes skip the build. Commit and push stay with the operator (ADR-0003 unchanged). **Never publish an address that would bounce:** the fixer only adds the link once CHECK_165 is ✓ (routing on and destination verified) or the site's mail is handled by another provider. The check reads source; the live check confirms the link is deployed. Severity `warn`. |
| v50.E | ☑ *(marked done 2026-11-25 — pilot complete: routing live, rule added, inbound test ✓ 2026-11-11)* | *(pilot run 2026-11-10: `project fix cottagefoodmap.com --rule CHECK_165 --apply` → destination `hello@lamill.io` added (verification mail sent), Email Routing enabled, MX `route1-3.mx.cloudflare.net` + SPF `v=spf1 include:_spf.mx.cloudflare.net ~all` live in public DNS. The rule failed: CF code 2054 "Destination address is not verified", so the fixer now holds the rule until verification (two passes: dest + enable, then the rule after the click); the check says so. After the operator's click (2026-11-10) a second `--apply` added the rule `hello@cottagefoodmap.com → hello@lamill.io`; CHECK_165 ✓ (routing `ready`). **Inbound test ✓ 2026-11-11:** the operator's test mail to `hello@cottagefoodmap.com` arrived in the `hello@lamill.io` Zoho mailbox. **Reply-as ✓ 2026-11-11:** after a Zoho-side retry the operator can reply as `hello@cottagefoodmap.com` from the `hello@lamill.io` mailbox. Gmail headers of a reply: SPF pass (envelope `hello@lamill.io`), DMARC fail (unaligned: Zoho signs as lamill.io; the site has no DMARC record so there is no policy), yet it landed in the Inbox at two Gmail accounts. Operator accepted this as OK. `include:zohomail.com` in the site's SPF would not help (the envelope is lamill.io) — dropped. Parked: a per-site Zoho DKIM (domain added in Zoho + `zmail._domainkey` TXT) only if replies start landing in spam or bouncing at Outlook/Yahoo.)* **Pilot through check + fix (no new command).** *(operator, 2026-11-10: "no command called lamill fleet email — it should be part of fix/check"; follows the check+fix delivery rule.)* CHECK_165 and CHECK_166 register in the catalog, so `project check` / `fleet check` report them and `project fix` / `fleet fix` apply them. The CHECK_165 fixer calls the CF API directly, as CHECK_150's www-redirect fixer already does. The CHECK_166 fixer edits site source and, like every fixer, does not build, commit or push; the operator reviews, commits and pushes. **Pilot:** `lamill project check cottagefoodmap.com` → `lamill project fix cottagefoodmap.com --apply` → verify DNS (MX/SPF live), CF rule present and enabled, destination verified, footer link in the build, plus an operator-confirmed test mail to `hello@cottagefoodmap.com` → **report to the operator; stop.** |
| v50.F | 🚧 | *(CHECK_165 half done 2026-11-11: `fleet fix --rule CHECK_165 --apply --yes` → 37 sites fixed, 0 errors; re-check: 38 own CF sites `hello@` → `hello@lamill.io` ✓, 8 left alone on another provider (Namecheap ×6, Zoho, Google). CHECK_166 footer links wait on v50.D.)* **Fleet rollout** after operator OK on the pilot report: `lamill fleet fix --apply` for CHECK_165/166, then the operator commits and pushes the footer edits per site. |
| v50.G | ☑ | *(built 2026-11-25 — bootstrap templates ship a site-wide `<footer>`; `bootstrap.email_footer_for_new_site` adds the link before the initial commit; `new deploy` step 6.8 `cli._deploy_step_email_routing`. 11 tests in `tests/test_v50g_new_site_email.py`. Not yet exercised on a real new site.)* **Every new site gets email automatically, no prompt.** *(operator, 2026-11-10: "set it up for every new site automatically".)* `new bootstrap` adds the `hello@<site>` footer link (CHECK_166 fixer) in the initial commit. That's safe because the site isn't public yet. `new deploy` (and so `new site`) runs the CHECK_165 fixer as a deploy step once the CF zone is `active`: enable routing, rule `hello@<site>` → `hello@lamill.io` (or `[email] forward_to`). It's idempotent (ADR-0015); zone still pending → ↷ "re-run `new deploy` when the zone is active", never blocks. The closing `project check` reports CHECK_165/166. Client-owned new sites skip it (undecided, see v50.A). |
| v50.H | ☑ | *(done 2026-11-25 — architecture.md email lifecycle + build check + module index + CLI tree, AI_AGENTS.md, ADR-0030, `shipping-history.md § v50`; design notes archived there.)* **Docs wrap.** `architecture.md` (email lifecycle, module, CLI tree), `AI_AGENTS.md`, ADR-0030, `shipping-history.md § v50`. |

#### Design notes

- Archived to `shipping-history.md § v50` on 2026-11-25 (CF capabilities, the Zoho destination + reply-as notes, SPF merge rule). Still live:
- **Remind operator:** `reimagineyourengine.com` (client) and `reimageyourengine.com` zones are `pending` on CF.

### v51 — `project seo <site> --deep`: indexing root-cause diagnostic (why Google knows the sitemap but not the pages) *(✅ complete 2026-11-16 — A–F built, uncommitted; planned 2026-11-16; operator. **Queue-jump approved 2026-11-16:** operator started v51.A ahead of the open v50.D–H phases. Design notes archived to `shipping-history.md § v51`.)*

Trigger: on `calcengine.site`, GSC reports 81 sitemap URLs but only 1 indexed page; the calculator URLs come back "unknown to Google" even though Google has read the sitemap (operator, 2026-11-16). `project seo` (v36.B `seo_diagnose.py`) surfaces *that* a site is blocked but not *why* at per-URL depth. v51 adds a deep, read-only diagnostic that answers why, ranked by confidence. **Scope: diagnostics only** — no fixes, no monitoring, no scheduled jobs, no indexing requests (operator, 2026-11-16). CLI shape locked by operator 2026-11-16: a `--deep` flag on the existing `project seo`, not a new `seo` namespace (scope-first CLI per v7.A/v14) and not `project diagnose` (that verb is the DNS/HTTP/TLS probe).

#### Phases

| # | Status | Feature |
|---|---|---|
| v51.A | ☑ | **Kickoff / decisions lock.** *(locked 2026-11-16 — no ADR.)* (a) **`--deep` implies `--all`** — whole sitemap plus the new probes; reuses `cli._confirm_all_scope`, whose cost line gains the crawl-page and inspection counts. (b) **Quota (operator):** Google publishes **2,000 URL Inspection queries/day and 600/min per Search Console property** (developers.google.com/webmaster-tools/limits, checked 2026-11-16). `URL_INSPECTION_DAILY_QUOTA = 200` ("per token") is stale — corrected to 2000 in v51.C, which also fixes the 10× overstated `--all` cost estimate. **Same-day cache + `--fresh`:** reuse inspections from today's snapshot; `--fresh` re-inspects; throttle under 600/min; sitemap larger than the remaining budget → inspect up to the budget, mark the rest `not inspected`, next run resumes from the cache. (c) **Baselines (operator): auto + `--baseline <domain>` override.** Auto-pick from cached `v16c_inspections`: 100% indexed, same `[stack] framework` preferred (as of the 2026-11-11 snapshot: cottagefoodmap, dearreels, lamill.store, retouchlint, montereybayevents — all Astro, 10/10). Baselines are HTTP-probed only — zero inspection quota. (d) **Report:** `data/seo_deep/<domain>/<date>.json`, `schema = "seo-deep-v1"`; `--json` also prints it to stdout. (e) **Confidence tiers, no percentages:** `confirmed` (directly observed — noindex, non-200, robots block, canonical elsewhere), `likely` (≥2 corroborating signals or a clear baseline contrast), `possible` (single heuristic); within a tier, more affected URLs ranks higher. (f) **Overlap (operator): fold BUG-099 + BUG-100 into v51.E**; v36.C and v36.E stay in v36. (g) **No ADR** — read-only, no new write surface, extends an existing verb; rationale goes to `shipping-history.md § v51`. Also locked: new module **`seo_deep.py`** importing from `seo_diagnose` (which stays unchanged at 714 lines); link-graph crawl reads **raw HTML only** (Googlebot's pre-render view; no headless browser), from `/`, same-host, bounded page count; **single-site only** — no fleet verb until the operator asks. |
| v51.B | ☑ | *(built 2026-11-16, uncommitted — `src/portfolio/seo_deep.py`: `parse_robots`/`RobotsRules` (Google semantics), `probe_url` (hand-followed redirect chain, canonical kind, meta + header `noindex`, title + body chars, followable same-site links), `crawl_site` (every sitemap URL + bounded BFS from `/`, threaded) → inbound / depth / orphans / unreachable-from-home / linked-not-in-sitemap. 25 tests in `tests/test_v51b_seo_deep_crawl.py`; full suite green apart from the known CHECK_143 failure. No CLI yet — `--deep` is wired in v51.E. **Live run on calcengine.site 2026-11-16 (2.2 s):** 81 sitemap URLs (via robots `Sitemap:` → `sitemap-index.xml`), all 200, no redirects, no `noindex`, none robots-blocked, 81/81 self-canonical, no empty shells (body text 653–15,160 chars), 0 orphans, all reachable from `/` (depth 0:1 · 1:20 · 2:60), 0 linked pages missing from the sitemap. **Crawlability is ruled out as the cause** — the answer lies in v51.C's inspection fields and v51.D's baseline contrast.)* **Per-URL crawl probe + link graph.** For every sitemap URL: HTTP status, redirect chain, robots.txt allow/deny, canonical (self / other / host mismatch), `noindex` (meta + `x-robots-tag`), server-rendered content present in raw HTML (vs client-only shell), and outbound internal links. Build the site link graph from `/` → flag **orphan pages** (in sitemap, no internal inbound link) and click-depth. Reuses `seo_diagnose.audit_sitemap` / `probe_render`, `gsc_recrawl._extract_locs` / `_parse_robots_sitemap_urls`. Lives in new `seo_deep.py`; raw HTML only, bounded crawl. |
| v51.C | ☑ | *(built 2026-11-16, uncommitted — `gsc_recrawl.UrlInspection` + `inspect_one_url` capture `sitemaps` / `referring_urls` / `google_canonical` / `user_canonical` / `robots_txt_state` / `crawled_as` / `http_status`; `URL_INSPECTION_DAILY_QUOTA` 200 → 2000 (+ `URL_INSPECTION_PER_MINUTE_QUOTA = 600`); `seo_deep.sweep_inspections` + `open_gsc`; records in a new `deep_inspections` section of `data/gsc/<domain>/<date>.json` (own section because CHECK_147 rewrites `v16c_inspections` wholesale). 18 tests in `tests/test_v51c_seo_deep_sweep.py`; full suite green apart from the known CHECK_143 failure. **Live sweep on calcengine.site 2026-11-16:** 81/81 inspected, 0 errors, 81 of 2,000 daily calls. **80 `URL is unknown to Google`, 1 indexed (`/`, last crawled 2026-10-26).** No URL — not even the indexed homepage — has a `sitemap` reference. **Corrected in v51.E (2026-11-16):** that field is also empty on the indexed homepage of fully indexed cottagefoodmap.com, so an all-empty `sitemap` field is an API artifact, not evidence; v51.E counts it only when it is populated for some URLs. 80/80 unknown pages have no referring URLs, no crawl, `robotsTxtState` unspecified (never fetched). The homepage's referrers are `/calculators`, `https://www.calcengine.site/` and `http://calcengine.site/` — so Google has seen `/calculators` link to `/`, yet reports `/calculators` itself as unknown. Leads for v51.D/E, not conclusions.)* **Full URL Inspection sweep.** Inspect every sitemap URL within the v51.A budget (same-day cache, `--fresh`, <600/min, partial + resume); record coverage state, last crawl, Google-selected vs user canonical, referring sitemaps / referring URLs (discovery source), `robotsTxtState`, `crawledAs`. `gsc_recrawl.inspect_one_url` currently discards all but coverage/verdict/fetch/last-crawl — extend `UrlInspection` with the extra fields as optional (additive; existing callers and the `gsc-exchange-v1` payload unchanged). Correct `URL_INSPECTION_DAILY_QUOTA` 200 → 2000. Merge into the GSC snapshot cache, never clobber (v36.D / BUG-093 rule). Preflight GSC auth first (BUG-104 staged preflight). |
| v51.D | ☑ | *(built 2026-11-16, uncommitted — `seo_deep.pick_baselines` / `profile_site` / `sitemap_shape` / `gsc_sitemaps` / `text_stats` / `compare` / `categorical_notes` / `compare_with_baselines`; added signals beyond the plan: days since the GSC sitemap was last (re)submitted and last downloaded (`sitemaps.list`, not URL Inspection quota), site age. 16 tests in `tests/test_v51d_seo_deep_baselines.py`; full suite green apart from the known CHECK_143 failure. Logged **BUG-105** (site age = days since the *newest* commit). **Live on calcengine.site 2026-11-16** vs auto-picked lamillrentals.com (Astro + Vercel), cottagefoodmap.com, dearreels.com (all 10/10 indexed): worse — index rate 1% vs 100%; median internal links into a page 5 vs 8–9. Outside the baselines' range — the GSC sitemap was last (re)submitted 41 days ago (2026-10-06) vs ~150 days (2026-06-19) for all three (see the v51.E correction: not first contact), and Google last downloaded it 1 day ago. Same as baselines or better — status codes, redirects, noindex, canonicals, SSR, orphans (0), depth (median 2), near-duplicates (0); content is the strongest of the four: median 1,250 words, 4% template vs 13–23%. Site age 217 days, inside the baselines' 160–530.)* **Baseline comparison.** Auto-pick baselines (or `--baseline <domain>`); run the B probes (HTTP only, zero inspection quota; their cached inspections are reused) on them and diff structural signals against the target: internal-link density to deep pages, click-depth, sitemap shape (`lastmod`, index vs flat), SSR content size, canonical pattern, template similarity across pages (near-duplicate risk). |
| v51.E | ☑ | *(built 2026-11-16, uncommitted — `seo_deep.derive_findings` / `url_statuses` / `build_report` / `save_report`; `research_render.render_seo_deep`; `cli._run_seo_deep` + `project seo --deep [--fresh] [--baseline D] [--json] [--yes]` (replaces the standard view so URLs aren't inspected twice). BUG-099 fixed via the shared `seo_diagnose.COVERAGE_TEXT` table used by `compute_state` and `--deep`; BUG-100 fixed (`_render_project_seo_diagnostics(full=)` → "all N sitemap URLs inspected"). 23 tests in `tests/test_v51e_seo_deep_report.py`; full suite green apart from the known CHECK_143 failure. **Validation caught a false lead:** the URL Inspection `sitemap` field is empty on fully indexed cottagefoodmap.com's homepage too, so it's only evidence when mixed. **DoD run on calcengine.site 2026-11-16:** (1) LIKELY, high impact, 80 URLs — Google has read the sitemap (last downloaded 1 day ago; last resubmitted 41 days ago — not first contact, see correction below) but hasn't queued 80 URLs for crawling: all "URL is unknown to Google", never crawled, no referring pages; homepage last crawled 2026-10-26. (2) POSSIBLE, medium — median internal links into a page 5 vs 8–9 on baselines. No confirmed technical faults. **Awaiting operator validation against the GSC UI.** **Correction 2026-11-16:** GSC `lastSubmitted` is the latest resubmission, not first contact — calcengine's sitemap was *resubmitted* 2026-10-06 after its Experiment 1 pivot, and its URLs have been "unknown" since 2026-04 (`sites/calcengine.site/docs/growth.md`). The recency contrast is not evidence; v51 now labels it "last submitted" and no longer counts it, which leaves finding (1) on two signals (unknown + sitemap recently downloaded).)* **Root-cause ranking + reports.** Ranked findings (confidence + evidence per finding), per-URL indexing + discovery status table, recommended fixes prioritized by impact (described, never applied). Human-readable render in the existing `project seo` style + `--json` / `data/seo_deep/` report. Absorbs **BUG-099** (per-coverage-state wording + remedy) and **BUG-100** (`--all`/`--deep` headline says "all N inspected", not "top N"). DoD: run against `calcengine.site` explains the 81-vs-1 gap with evidence; operator validates the explanation against GSC UI. |
| v51.F | ☑ | *(done 2026-11-16 — `architecture.md` (§ Data model › `project seo --deep`, module index, layout, CLI tree, GSC-snapshot note), `AI_AGENTS.md` capabilities, `shipping-history.md § v51` with the no-ADR rationale + archived design notes; `data/seo_deep/` gitignored.)* **Docs wrap.** `architecture.md` (mechanism, module, CLI tree, data file), `AI_AGENTS.md`, `shipping-history.md § v51` (incl. the no-ADR rationale). |


### v52 — Lumos design system + an explicit per-site design file *(planned — 2026-11-20; operator. Queued after v50 — worked once v50.D–H close.)*

Operator, 2026-11-20: "use https://lumosframework.com/docs/ for future designs — make designs more explicit." Lumos (docs v1.0.4, read 2026-11-20) is a free, MIT-licensed component + styling framework **for Astro**, written in plain modern CSS (cascade layers, custom properties, `clamp()`): named design tokens (fluid `--space-*` / type, `--brand-*` colours, rem-based, no breakpoints for type/spacing), semantic class names, theme classes, typed components (Section, Grid, Button, Card, Accordion, Modal, form fields). Scaffolded with `npm create lumos@latest`; copied into the project, no account. It positions itself as an **alternative to Tailwind**, and its docs don't cover mixing the two — so this is a stack decision for new sites, not an add-on. "Explicit" (operator, 2026-11-20) = **a per-site design file**: a written spec each site carries, which agents and checks build against.

#### Phases

| # | Status | Feature |
|---|---|---|
| v52.A | ☐ | **Kickoff / decisions lock + ADR.** Lock: (a) scope — Lumos for **new** sites only; existing Tailwind sites untouched unless the operator later opts one in; (b) the design file — location (`docs/design.md` proposed), required sections (tokens: colours / type scale / spacing; theme(s); component list; page templates; do / don't), and whether `lamill.toml` points at it (additive-optional per ADR-0017); (c) how a Lovable design (React + Tailwind) maps onto Lumos tokens + components in `new site` / `project translate`; (d) pinned Lumos version and upgrade posture; (e) conformance impact — CHECK_035/036 stack baselines, `[stack] framework` value for Lumos sites, any check that assumes Tailwind. Reverses part of the Tailwind-by-default posture behind ADR-0013 → ADR required. |
| v52.B | ☐ | **`new bootstrap` scaffolds Lumos + writes the design file.** Scaffold from the pinned Lumos version (inside the builder container, pnpm — not `npm create` on the host); generate `docs/design.md` from the interview (brand colours, type, tone) with explicit token values; still born-conformant (GA4 tag, email footer once v50.G lands, SEO pack). |
| v52.C | ☐ | **Lovable → Lumos in `new site` / `project translate`.** The translation step targets Lumos components + tokens instead of Tailwind classes, and fills `docs/design.md` from the Lovable design (colours, type, spacing read from its Tailwind config). |
| v52.D | ☐ | **Check + fixer: design file present and followed.** A check that a Lumos site has `docs/design.md` with the required sections (fixer: generate it from the site's token file), plus a check that styles use tokens — no hard-coded colours / px sizes outside the token file. `n/a` for non-Lumos sites. |
| v52.E | ☐ | **Docs wrap.** `architecture.md` (stack baseline, design-file schema, checks), `AI_AGENTS.md`, ADR, `shipping-history.md § v52`, and a note in each new site's `AI_AGENTS.md` pointing agents at `docs/design.md`. |

#### Design notes

- **Unverified until v52.A:** whether Lumos coexists with Tailwind in one site (docs silent), and how its components behave with the fleet's Astro version and `@astrojs/sitemap` / SEO pack. Read the theming, layout and component reference pages (not yet read) during .A.
- **No fleet migration in this tier.** Converting an existing Tailwind site is its own decision per site.

### v53 — `lamill project code <domain>`: a live Claude session on a site, in a container, with its context loaded and a summary logged *(complete 2026-11-26 — v53.A–E; queue-jumped 2026-11-25 ahead of v50.D–H and v52. Interactive end-to-end run awaits operator.)*

Operator, 2026-11-25: "i have been working on each site by hand starting claude in each site git repo. but i want to do that via lamill CLI." What's wanted is a **live back-and-forth session** (not `project delegate`'s one-shot supervised run), started by lamill **inside a container**, that **loads the site's context** up front, **resumes the site's previous session with its history where one is available**, and **logs a summarised session to the site's `docs/Prompts.md`** afterwards. Command name **`code`** (operator, 2026-11-25). **Interface stays minimal** (operator): one command, one argument, no subcommands, no options in v53 — choices that would need a flag are decided in v53.A instead. Reuses v33.G (site-grounded system prompt + `docs/` map), v33.H (orchestrator-written `Prompts.md` entry) and delegate's container plumbing.

#### Phases

| # | Status | Feature |
|---|---|---|
| v53.A | ☑ *(locked 2026-11-25 — ADR-0031: `lamill project code <domain>`; per-site container from a prebuilt `lamill-code` image, **normal permission prompts**; same paths as the host (site at its real path, `HOME` + `~/.claude` at the host's); resume = `claude --continue`; context pack via `--append-system-prompt` + `--system-prompt-snapshot off` (SessionStart hook as fallback); one live session per site, parallel across sites; summary from the newest transcript via `claude -p` → `Prompts.md`, loud failure; never commits; operator's other uses become later phases)* | **Kickoff / decisions lock.** Lock: (a) path layout — mount the site at the **same absolute path inside the container as on the host** (not delegate's `/work`), with the same working directory, so Claude Code files the session under the same project folder (`~/.claude/projects/<encoded path>/`) whether started by lamill or by hand on the host; history and `--resume` then work across both. Delegate's `/work` mount puts every site's transcripts in one shared `-work` folder, which would make "resume this site's last session" pick another site's. (Alternative if same-path mounting is awkward: a fixed per-site `CLAUDE_CODE_PROJECT_DIR_NAME`.) (b) resume vs fresh without a flag: resume the site's most recent session when its transcript still exists (Claude Code deletes them after `cleanupPeriodDays`, default 30), else start fresh; to start fresh inside a resumed session the operator uses `/clear`. (c) fresh context on resume — a resumed conversation keeps the system prompt recorded on its first request (until compaction), so the current context pack (latest GSC / `--deep` / PRD state) is re-injected via a `SessionStart` hook (it re-runs on resume) or as the opening message; decide which. (d) the context pack — site `AI_AGENTS.md`, PRD next unshipped phases, `growth.md` open entries, latest GSC numbers + `--deep` findings, relevant `fleet-learnings.md` sections — with a size cap and a docs map for the rest. (e) parallel sessions — see design notes. (f) the summary — lamill waits for `claude` to exit, reads the session transcript and summarises it (a `SessionEnd` hook has only ~1.5 s by default); the transcript format is internal to Claude Code and may change, so the reader must fail loudly, not silently. (g) `Prompts.md` entry format (dated H2, v33.H shape). (h) never commits — prints the commit command (v33.M). (i) other ways the operator uses Claude per site today that this should cover — operator collecting them. (j) ADR or not (third use of the container sandbox; ADR-0023 covers delegate). |
| v53.B | ☑ *(built 2026-11-26 — `project_code.py`; image `lamill-code` = node:20-bookworm toolchain, host `claude` binary mounted read-only (ADR-0031 § 2 amended: npm build lagged and lacked `--system-prompt-snapshot`); smoke-tested in a real container: same-path mounts, auth, flag accepted, transcript filed in the host's per-site folder; interactive run awaits operator)* | **`lamill project code <domain>`.** Resolve the site; preflight (repo exists, Docker up, Claude auth present, warn — not block — on a dirty tree, refuse if a session for this site is already running); start the per-site container with the site + `~/.claude` mounted per (a); assemble the context pack; start interactive `claude` (resume or fresh per (b)) with the terminal handed through (`docker exec -it`). |
| v53.C | ☑ *(built 2026-11-26 — the transcript is the newest `*.jsonl` in the site's folder modified during the sitting (no session ID tracked, per ADR-0031 § 4); only records since the session started are summarised, so a resumed session logs just this sitting; summariser runs on the host from a scratch dir with `--no-session-persistence` so it never becomes the next `--continue`; ✗ on missing/unrecognised transcript or failed summary, ↷ when nothing was asked; validated on a real 25-prompt calcengine transcript)* | **Session summary → `Prompts.md`.** On exit: find the session's transcript by its recorded ID, summarise it (asked / changed / decided / open follow-ups), append a dated entry to the site's `docs/Prompts.md`, show it plus the uncommitted diff summary; `✗` in plain words if the transcript can't be found or read. Stop and remove the container. |
| v53.D | ☑ *(built 2026-11-26; operator ask — inserted mid-tier, docs wrap moved to v53.E)* | **Short site names.** `project code calcengine` → `calcengine.site` when exactly one site dir has that first label; an ambiguous name (`lamill` → lamill.io / lamill.pics / lamill.store) or an unknown one is refused with the candidates; full domains pass through. `project code` only; the resolver (`resolve_domain`) is reusable if other `project` verbs want it. |
| v53.E | ☑ *(2026-11-26; was v53.D)* | **Docs wrap.** `architecture.md` (module, CLI tree, container path layout § v53), `AI_AGENTS.md` capabilities, `shipping-history.md § v53` (design notes archived there). |

Design notes archived to `docs/shipping-history.md § v53`.

### v54 — `micros`: a category namespace for small data-driven local sites *(planned — 2026-08-18; generalized from `montereybayevents.com`; reshaped 2026-08-19 — ingestion dropped for AI generation over the delegate engine; reshaped 2026-08-22 — microtype registry restored, templates read from live pilot sites, two microtypes in scope)* *(renumbered 2026-11-25; was v47 — operator moved it after v53)*

#### Phases

| # | Status | Feature |
|---|---|---|
| v54.A | ☐ *(renumbered 2026-11-25; was v47.A)* | **Kickoff / decisions lock.** Locked so far: `micros` as a **category-scoped** namespace + the rule that earns one; the **both-directions boundary**; `microtype` as a **top-level scalar** in `lamill.toml` and as the membership predicate; three verbs (`new` / `list` / `health` — `health` to avoid colliding with `project check`); no ingestion, no generation verb, data generated via `project delegate`; the **provenance gate**; templates **read from a live pilot site**; the microtype registry as *pointers and policies*, not implementations; two microtypes in scope (`events`, `services`). Remaining: gate strictness, staleness thresholds, the services vertical + domain. Records **ADR-0028**. |
| v54.B | ☐ *(renumbered 2026-11-25; was v47.B)* | **Membership + read surfaces.** `microtype` in `lamill_toml.py` (additive-optional per ADR-0017; top-level scalar written in the preamble, since TOML binds bare keys after a table header to that table — so it needs its own byte-preserving upsert path, not `set_table`). Membership resolution, `micros list` (all micros — microtype, rows, staleness) and `micros health <domain>` (one micro, in detail). "Last generated" derives from git — the newest commit touching the site's data files — not from a stored timestamp. |
| v54.C | ☐ *(renumbered 2026-11-25; was v47.C)* | **`micros new <domain>` — read/copy/adapt from the live pilot.** Reuses the existing `--git-url` pipeline almost wholesale: `_clone_to_genai` → `_copy_from_genai` → a Claude-subprocess adaptation pass modelled on `port_to_astro`, with a *local sibling* as the source and **region rather than stack** as the thing being adapted. Runs a **pilot-health gate first** (clean tree + build passes + `project check` clean) and refuses otherwise, mirroring delegate's dirty-tree refusal. Applies the microtype's adaptation profile: substitute domain / region / keywords, strip the pilot's own data rows, `.design/`, `.wrangler/`. Writes `microtype` on the way through. |
| v54.D | ☐ *(renumbered 2026-11-25; was v47.D)* | **Delegate micros profile + provenance gate.** No new verb: `project delegate` becomes micros-aware off `microtype` — the doctrine is injected as system-prompt guardrails, and a **fourth verify link** fires for micros runs only. Every generated row must carry a source URL fetched *during the run*, with the claim locatable in the fetched text; fields that aren't locatable come back tagged unconfirmed rather than filled; an unresolvable source fails the gate. Reuses `delegate.py`'s sandbox, two-axis supervisor, resume-on-cap, adaptive split and `DelegateBackend` seam. |
| v54.E | ☐ *(renumbered 2026-11-25; was v47.E)* | **Local-services pilot site.** **Site work, not tool work** — the one phase in this tier that builds a website rather than a feature, and it is a hard prerequisite for v54.F. Built the way `montereybayevents.com` was: `new bootstrap` + `project delegate` + human editorial, until it is genuinely good. Only then is it worth generalizing from. **Blocked on operator input: the service vertical and a domain.** |
| v54.F | ☐ *(renumbered 2026-11-25; was v47.F)* | **Register the `services` microtype.** Adaptation profile pointing at the v54.E pilot + a re-verification staleness check (a business listing does not expire the way an event does — it goes stale when the phone changes or the business closes). This is the phase that proves the seam is real rather than plausible, because it is the first time the registry carries two entries. |
| v54.G | ☐ *(deferred 2026-08-19)* *(renumbered 2026-11-25; was v47.G)* | **`micros survey --kind <kind> <scope>` — supply audit.** Source discovery, generalizing the pilot's v2.A audit. **Deferred by the operator** — the first few regions get hand-audited, which is how the pilot's own dataset was assembled. Resurface if that becomes repetitive friction. |

#### Design notes

**Where this comes from.** `sites/montereybayevents.com` went from `new bootstrap` to a deployed, GSC-verified, 115-URL regional events calendar in nine phases over fifteen days (v1.A–v1.I, 2026-08-03 → 2026-08-18). Roughly 20% of that was scaffold and architecture, 30% was assembling the dataset, and **~50% was editorial judgement** — an admission audit that found three "free" listings charging $40–50, two events at the wrong venue, three phases of incident-banner maintenance, one 598→1,733-word researched page. This tier mechanizes the first two thirds and is explicit that it does not reach the last third.

**Why a category namespace and not the scope-first four.** The first design distributed the work across `new` / `project` / `fleet`, spending most of its risk on code every fleet site runs through and requiring a `--vertical` axis on `new bootstrap` that sat awkwardly against ADR-0013. Operator rejected that 2026-08-18. The category namespace collapses shared-code changes to **one namespace registration in `cli.py` and one scalar in `lamill_toml.py`**.

**The boundary runs in both directions.** Micros verbs never touch a non-micros site; micros sites remain ordinary fleet members — `fleet check`, `fleet fix`, `CHECK_150` still cover them, and `project delegate` still operates on them, which v54.D depends on.

**`microtype`, a scalar, top-level** *(operator, 2026-08-21)*.

```toml
schema = "lamill-toml-v1"
microtype = "events"

[deploy]
...
```

Named `microtype` rather than `microsite_type` because `[content].site_type` already exists in these files and two similar keys a few lines apart — one a content descriptor, one a tooling switch — is a scanning hazard. **Non-micros never carry the field**, and that is a contract, not a default: the parser returns `None` on absence and never raises; no check warns because it is missing; absence *is* the membership answer, so micros verbs decline cleanly rather than reporting a gap; `micros list` shows only sites that set it; **there is no fleetwide backfill, ever** (this is where `microtype` differs from `[stack]`, which got a v27.C backfill — `[stack]` was universal-but-undeclared, `microtype` is a genuine minority); and `schema` stays `lamill-toml-v1` per ADR-0017. Unrecognised values are rejected at *use*, not at parse, so a typo can't make the file unparseable and break `project check` for an unrelated reason.

**Data is AI-generated, not ingested and not hand-typed** *(operator, 2026-08-19)*. Feed discovery, normalize, dedupe and propose/apply are all dropped. `--pull` / `--propose` / `--apply` do not exist: the review surface is **the git diff of the CSV**, which the operator already reads before committing, and a proposals file was ceremony wrapped around a diff. Generation runs through `project delegate`, so this tier adds a profile and a gate rather than an engine.

**What the delegate work teaches, and the one thing that does not transfer.** Delegate generates *code*, where a wrong answer breaks the build — loud, mechanical, catchable, which is why its three-link gate works. Data generation inverts this: **a hallucinated event builds green, passes every check, renders correctly, and ships a wrong date to someone deciding when to show up.** The pilot proved no mechanical gate catches that — the wrongly-free listings and wrong venues were found by a human reading organiser pages. So delegate's *engine* transfers wholesale and its *oracle* does not; v54.D's provenance gate stands in, on the principle that correctness cannot be asserted but **sourcing can be, mechanically**.

Inherited specifics: **false-green is the recurring enemy** (BUG-064 — `✓ agent finished · $0.00` on a run that created nothing, because stream-EOF was read as success; the data analogue is that "the model returned 40 rows" must never be the success signal). **Baseline-gate before generating** (v37.E bailed on a broken environment after a five-hour burn; the analogue is probing sources first — the pilot hit `fire.ca.gov` 403-ing automated reads and BigSurKate answering one day and 403-ing the next, and generation will smoothly hallucinate around an unreachable source). **Liveness ≠ progress** (volume is the false signal — 200 events for a small town is a red flag, not a yield). **Never auto-commit; refuse on a dirty tree; end at a reviewable diff.** **Adaptive splitting** (v33.Q/R). **Map-not-slurp grounding** (v33.G). **Swappable backends** (ADR-0026).

**The gate does not catch a wrong source.** The pilot's v1.I page exists because aggregators were confidently carrying prior-year dates and the most findable shuttle timetable was from 2010. Price, address and time stay human-audited for anything load-bearing.

**The microtype registry, restored** *(operator, 2026-08-22)*. It was cut on 2026-08-19 as over-architecture — a `type` → template map with one entry is a dict, and designing a plugin protocol from a single example is how abstractions come out wrong. The operator then named a second, genuinely different microtype: **local services / utilities** (pressure washers and similar). That reverses the cut, and specifically because it passes the test used to justify the seam in the first place — **horizon is events-only**. A business listing has no horizon; it goes stale when the phone changes or the business closes. The types differ on more than that: a row is an occurrence vs a standing entity; the organising axis is time vs geography × service; `Event` vs `LocalBusiness`; month hubs and `/free/` vs city × service hubs and `/cost/`.

**But live-read makes the registry much lighter than the version that was cut.** Under frozen templates a microtype would have owned row schema, page templates and schema.org builders as code inside lamill. Read from a live pilot, **all three live in the pilot site and lamill never holds them.** A registry entry carries only: which pilot repo to read; an adaptation profile (substitutions + strip list); a staleness check; and a generation profile (which fields must be sourced). Two of the four are thin. The registry is one of *pointers and policies*, not implementations.

**Templates are read from a live pilot site** *(operator, 2026-08-22)*. `micros new` reads `sites/<pilot>/` at run time and copies-then-adapts, so new sites inherit the pilot's current thinking rather than a snapshot. Accepted costs, stated once: **the pilot becomes load-bearing infrastructure** and can no longer be experimented on freely, since a mid-refactor state would produce broken new sites — mitigated by the v54.C pilot-health gate. And adding a microtype now literally means *build one good site of that kind, then point `micros` at it*, which is why v54.E exists and why it is site work sitting inside a tool tier.

**Services templates will be weaker than events' for a while**, and this is unavoidable rather than a planning error: events generalizes from nine phases of real use, services from one deliberate build. v54.F is where the seam gets tested against something real instead of imagined.

**Surface.**

```
lamill micros new <domain>          read/copy/adapt from the microtype's pilot
lamill micros list                  all micros — microtype, rows, staleness
lamill micros health <domain>       one micro — staleness + the microtype's checks
lamill project delegate <domain>    generation; micros-aware via `microtype` (v54.D)
```

**Still open — do NOT treat as decided:**
- **Provenance gate strictness.** Does an unresolvable source fail the whole run, or drop the row and continue? Fail-the-run is safer; drop-and-continue is likelier to finish a 100-row generation.
- **Staleness thresholds, per microtype.** Events: how many future-dated rows, or how many days of runway, before `micros health` warns? Services: what counts as a stale listing, and is re-verification age even measurable without re-fetching?
- **The services vertical + domain** — blocks v54.E.
- **Whether the adaptation pass is a plain Claude subprocess (`port_to_astro`-style) or a full delegate run.** Delegate brings supervision, resume-on-cap and splitting; a subprocess is lighter. The pilot copy is large, which argues for delegate.

(These are the **v54.A** decisions-lock agenda. Build phases B–D are unblocked; E is blocked on operator input; G is deferred.)

### v55 — `new bootstrap` writes the full standard doc set *(complete 2026-11-28 — v55.A–C; queue-jumped ahead of the v50.F footer fix, v52 and v54. Design rationale in `shipping-history.md § v55`.)*

Operator, 2026-11-28: "when you bootstrap new project, make sure it runs project init custom skills." Found on toppet.lol: `new bootstrap` writes `AI_AGENTS.md`, `README.md`, `.gitignore`, `docs/CLAUDE.md`, `docs/prd.md`, `docs/Prompts.md`, but not the rest of the `/project-init` set (`~/.claude/commands/project-init.md`) — no `docs/architecture.md`, `docs/shipping-history.md`, `docs/bugs.md`, and `.gitignore` lacks `docs/handoff.md`. Fix the pipeline (bootstrap), not the sites.

#### Phases

| # | Status | Feature |
|---|---|---|
| v55.A | ☑ *(locked 2026-11-28 — operator)* | **Decisions lock.** (a) Slot: new tier, worked next. (b) **No `docs/decisions/`** for sites — the "sibling sites don't use ADRs" rule in `docs/CLAUDE.md § ADR workflow` stands; bootstrap creates the other missing items only. (c) **New sites only** — no check, no fixer, no fleet backfill; existing sites stay as they are. (d) No ADR (pipeline content change, no new write surface — bootstrap is ADR-0003's existing creation surface). |
| v55.B | ☑ *(built 2026-11-28 — `COMMON_FILES` gains the three docs (`_docs_architecture_md` stack-aware: layout + stack baselines filled, integrations point at `lamill.toml`; shipping-history + bugs from the /project-init templates); template `.gitignore` lists `docs/handoff.md`, and `_ensure_gitignore_entries` appends it to an imported repo's own `.gitignore`; 8 new tests; suite green bar the old CHECK_143 test)* | **Bootstrap writes the missing docs.** `new bootstrap` creates `docs/architecture.md`, `docs/shipping-history.md`, `docs/bugs.md` from the `/project-init` templates, filled with what bootstrap already knows (domain, stack, platform, interview answers) where the template asks for it, placeholders marked otherwise; adds `docs/handoff.md` to the generated `.gitignore`. Create-if-missing (never overwrites — `--from-genai` / `--git-url` repos may bring their own). Tests: a fresh bootstrap has the full set; existing files untouched. |
| v55.C | ☑ *(2026-11-28)* | **Docs wrap.** `architecture.md` (bootstrap's file list), `AI_AGENTS.md` capabilities line for `new bootstrap`, `shipping-history.md § v55`. |

## 8. Open questions

Append-only log. Questions get answered (with date) but never
deleted. Tier-specific design questions live under each `### vN`'s
`#### Design notes`; this list is for cross-cutting tool-level
questions.

- *(no open cross-cutting questions at this time — all current open
  questions are tier-scoped and live in the relevant `### vN ####
  Design notes` block.)*

## 9. References

- `docs/architecture.md` — HOW the tool is built (mechanisms, schemas,
  modules, CLI/UX, integrations, stack baselines, implementation
  plans, risks).
- `docs/shipping-history.md` — archived design rationale for shipped
  phases (append-only).
- `docs/decisions/` — ADRs for load-bearing architectural decisions
  (see `decisions/README.md` for the index).
- `docs/CLAUDE.md` — Claude-specific orientation; conventions; locked
  target shapes; deferred decisions; heading hygiene rule; ADR
  workflow.
- `AI_AGENTS.md` (repo root) — agent orientation; canonical
  versioning rule (ADR-0004); canonical-docs map.
