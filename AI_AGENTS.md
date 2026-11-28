# AI_AGENTS.md — sites/portfolio/

> **Spec, roadmap, and conformance rules live in [`docs/prd.md`](docs/prd.md)** — not duplicated here. This file is for agents entering the project: what it is, how to run it, where to look.

## Summary

External snapshot for planning / orientation. Operational detail follows in later sections; canonical spec is `docs/prd.md`.

**What it is.** A Python+uv CLI (`portfolio`) that manages a personal domain portfolio plus a sibling `sites/<domain>/` workspace — and, since v45, agency-client sites alongside the operator's own. Single user (Vijo), CLI-only, no public surface. (Clients aren't users: a client owns a domain and receives a site; they never touch the CLI.)

**Why it exists.** As the number of sibling site projects grows, it stops being feasible to remember per-project state, deploy quirks, or where each one is in its lifecycle. portfolio is the single place to ask "what's the status of X?", enforce uniform conventions across all sites, manage the multi-registrar domain inventory, and (the scaling lever) turn "I have an idea" into "indexed live site" in under an hour.

**Scope today.**
  - 54 operator-owned domains across 3 registrars (GoDaddy 44, Namecheap 7, Porkbun 4), plus any agency-client domains listed in `data/domains/clients.csv`
  - 34 sibling projects under `sites/`
  - Goal: 30 commercial sites
  - Read sources: registrar CSV exports, `data/domains/clients.csv` (client roster, v45), `data/portfolio.json` (canonical), Google Search Console (28-day window), CrUX (where it has data), HTTP live-probe, git logs, project conformance scan

**Five powers.**
  1. *Status reporting* — `project check <domain>`: git pulse + Prompts.md parsing + deploy detection + live-site state + conformance grade.
  2. *Conformance enforcement* — universal check catalog (~85 rules) covering scaffolding, git hygiene, stack baselines (pnpm-only, Vite ≥6, Astro ≥5), SEO baseline (robots, sitemap, OG, JSON-LD, favicon), Cloudflare Pages deploy constraints.
  3. *Domain inventory* — multi-registrar consolidation, expiry tracking, GSC cross-reference, drift detection.
  4. *Domain acquisition* — `new domain <topic>`: OpenAI brainstorm + RDAP availability + Porkbun pricing → interactive shortlist → register.
  5. *Project bootstrap* — `new bootstrap <domain>`: scaffolds a new `sites/<domain>/` project at full conformance (Astro/Vite stack via central builder, SEO pack, deploy-target abstraction, CF Pages default). `new deploy` creates the GitHub repo + CF Pages project.

**Architecture.**
  - Two local-FS write surfaces only (ADR-0003): `new bootstrap` (creates project dirs) and `project fix` (remediates existing ones). Remote-host writes (v11.N `new deploy` for `hostgator`/`custom` via cPanel UAPI) are a separate category under ADR-0011 — same dry-run-default safety posture. Everything else is read-only.
  - Scope-first CLI namespaces (post-v7.A): `project` / `fleet` / `new` / `settings`.
  - Check catalog is file-per-check, auto-discovered.
  - Atomic env-file IO for credentials; HTTP connectivity probes built in.

**Roadmap status.** 28 of 34 phases shipped.

| | Status | Theme |
|---|---|---|
| v1 | ✅ | project status + multi-registrar inventory |
| v2 | ✅ | domain suggest (Power 1) |
| v3 | ✅ | bootstrap + deploy abstraction + interactive launcher (Power 2) |
| v4 | ✅ | validation pipeline + finalists workflow |
| v5 | ✅ | universal check catalog + check flags + GSC integration |
| v6 | ✅ | drift detection + per-stack rules + remediation (`fix`) + fleetwide `fleet fix` |
| v6.F | ⏳ | guided own-git-repo migration |
| v7.A | ✅ | CLI restructure to scope-first |
| v7.B | ⏳ | GSC trend correlation over persisted snapshots |
| v7.C | ⏳ | roll-up aggregate view |
| v7.D | ⏸ | LLM content seeding (postponed indefinitely) |
| v8 | ⏳ | deploy verification (build-time stamping + HEAD-vs-deployed + Pages/Vercel APIs) |

**Conventions enforced on siblings.** pnpm-only (other lockfiles fail conformance), Makefile forwards to central builder (`$(MAKE) -C ..`), own git repo (no parent-tracking), required scaffolding (`AI_AGENTS.md`, `README.md`, `docs/prd.md`, dated-H2 `docs/Prompts.md`, `Makefile` with `run`+`build`).

**Stack.** Python ≥3.11 / uv / typer / rich / httpx / tldextract / google-api-python-client. Self-contained build (does **not** use the central builder).

**Canonical docs.** `docs/prd.md` (spec, roadmap, conformance rules), `docs/architecture.md` (how it's built — mechanisms, schemas, modules, CLI/UX), `docs/shipping-history.md` (archived design rationale for shipped phases), `docs/decisions/` (ADRs — load-bearing architectural decisions, see ADR-0001), `docs/CLAUDE.md` (Claude-specific decisions + locked target shapes), `AI_AGENTS.md` (agent orientation — this file).

## Canonical docs

The five canonical doc surfaces in this repo, by purpose. **Spec discipline (per `docs/prd.md` § Spec discipline) requires that reality + code + all five surfaces match.** If you change a mechanism, schema, or decision, update the matching surface in the right doc — in the same commit.

| Doc / surface | Holds | Update when |
|---|---|---|
| `docs/prd.md` | WHY (purpose, problem, target user) + WHAT (goals, conformance rules) + WHEN (versions/phases, open questions) | Goals shift, a new phase is planned, an open question is resolved, conformance rules change |
| `docs/architecture.md` | HOW (project layout, mechanisms, schemas, modules, CLI/UX, integrations, stack baselines, active implementation plans, risks, tracked refactors) | A schema changes, a module is added/removed/renamed, a mechanism is altered, a new external integration lands |
| `docs/shipping-history.md` | Archived design rationale + resolved open questions for shipped phases (append-only) | A phase ships — move its design notes + resolved opens here |
| `docs/decisions/` (ADRs) | Load-bearing architectural decisions (Nygard format, see ADR-0001). Cross-cutting "why we chose X over Y" with consequences | A **new load-bearing decision** is made (write a new ADR); an existing decision is **superseded** (write a superseding ADR; mark the old one `Superseded by ADR-NNNN`) |
| `docs/CLAUDE.md` | Claude-specific orientation: decisions, locked target shapes, deferred decisions, heading hygiene rule, ADR workflow | A Claude-specific convention changes, a target shape is locked/unlocked, a decision is deferred or revisited |

Plus this file (`AI_AGENTS.md`) — general agent orientation; canonical versioning rule (per ADR-0004).

Also: `docs/fleet-learnings.md` — cross-site SEO / growth lessons rolled up from every site's `docs/growth.md`, `project seo --deep` runs and fleet probes. **Update it whenever a reviewed result (a site's growth.md Result/Learning, a `--deep` report, a fleet probe) teaches something new, and review the whole file at least every 6 months** (next: 2027-05-21). A working doc, not a sixth canonical surface.

**Rule of thumb when editing code:**
1. If the change touches a *mechanism* or *schema*, update `architecture.md` in the same commit.
2. If the change *ships a phase*, move that phase's design notes from `prd.md` → `shipping-history.md`, update the phase row's status to `✅ done`, and tick the architecture sections it affects.
3. If the change *resolves an open question*, edit the question in `prd.md` (or move it to `shipping-history.md` if shipped).
4. **If the change introduces or reverses a *load-bearing architectural decision*, write an ADR in `docs/decisions/` in the same commit** (use next sequential number; lightweight Nygard format; see `docs/decisions/README.md` for the heuristic + template). Forward commitment: ADRs are part of the shipping unit, not a backlog item.
5. Never let docs drift "to be updated later." Stale docs are a conformance failure.

## Versioning

This project uses a **two-level `vN.X` convention** for tracking work.
The convention is enforced across all `sites/*` projects (see CHECK_013).

- **`vN`** — major capability tier (SemVer-MAJOR semantics).
- **`vN.X`** — phase letter within a tier (A, B, C, ...). Each phase
  is a shippable slice.
- **`vN.A` is always the planning / decisions-lock phase.** Every tier
  opens with its `.A` phase reserved for kickoff — locking the design
  decisions, scope, schema/API shape, and any ADR — *before* any
  implementation. Build work starts at `.B`. Never put build work in
  `.A`; if a tier's first instinct is code, its planning still gets its
  own `.A` row above it. (This is why shipped tiers read `vN.A —
  Kickoff / decisions lock` throughout `docs/prd.md`.)

**Two levels only. Never `vN.X.Y`.** When follow-up work emerges inside
an existing tier, push subsequent phase letters down to make room.
Renumbered rows carry a lineage marker formatted as
`*(renumbered YYYY-MM-DD; was vN.X.Y)*`, so the history is preserved
in the row that replaced them. (Lineage markers belong only on rows
inside this repo's `docs/prd.md`; sibling projects don't introduce
them.)

This standard applies to:
- The `## 5. Phases` table in `docs/prd.md`.
- The roadmap-status table in `AI_AGENTS.md` (this file).
- Phase references in `docs/Prompts.md` and commit subjects.
- The `feature-table` skill (renders rows in this exact convention).

Don't introduce parallel schemes (no `0.1.0`, no `Sprint 3`, no
`Phase 1.A`). Don't introduce three-level identifiers under any
circumstance. The canonical statement is this section.

## Git workflow

**Work directly on `main`. No feature branches in this repo.**
*(Operator rule, 2026-09-08.)*

Commit each shippable phase straight to `main` and push. Don't create a
`vN-<slug>` branch, don't open a PR against this repo, and don't stack
work on a side branch "until the tier is done."

**Why.** This is a single-operator CLI with no reviewers and no CI gate,
so a branch buys no review and costs real friction: the 2026-09-08
session found `v46-www-apex` carrying four unrelated features at once
(v46 A–D shipped-but-blocked, v47 planning docs, a BUG-088 fix from
another session, and v45), with `docs/prd.md` holding both v45 and v47
edits — unsplittable, because a branch defers the merge until every
tier on it is finished, and v46.E was blocked on an external
credential. Committing to `main` per phase keeps each phase's diff
reviewable on its own and stops a blocked tier from holding unrelated
finished work hostage.

**What this does not change.**
- Still never `git commit` or `git push` without an explicit operator
  ask (the global never-auto-commit rule stands).
- Still one commit per shippable phase, not one per tier — and a phase's
  code, tests, and doc updates land in the *same* commit (§ Canonical
  docs).
- Work that isn't yours (an unexplained dirty file from another
  session) still gets its own commit rather than being folded in.
- `docs/handoff.md` is still never committed.

**Scope: this repo only.** Sibling `sites/<domain>/` projects set their
own git conventions; nothing here applies to them.

## Raison d'être

`portfolio` is the **inventory + standards enforcer** for the sites/ workspace. It exists because as the number of sibling projects under `sites/` grows, it stops being feasible to remember per-project state, deploy quirks, build conventions, or where each one is in its lifecycle. portfolio is the single place to:

1. Ask "what is the status of project X?" and get an answer drawn from git, project docs, plan.md, live HTTP checks, and (later) deploy verification.
2. Detect and flag deviations from sites/* conventions (own git repo, dated H2 Prompts.md, Makefile targets, Vite/uv versions, etc.).
3. Manage the multi-registrar domain inventory and (later) help acquire new domains via SEO-scored brainstorming.

**Two populations, one fleet (v45).** lamill manages the operator's own sites *and* agency-client sites, told apart by the `owner` field on each domain. `owner = "lamill"` (the default, and everything pre-v45) means the operator holds the domain; any other value names an agency client who owns **only** the domain — the operator builds, deploys, and hosts the site and runs Cloudflare, GSC, GA4, and GitHub under their own accounts. A client site is otherwise an ordinary fleet member: every check, fixer, deploy step, and SEO probe applies to it unchanged. A missing or blank `owner` always reads as `"lamill"`, so nothing can fail on its absence.

For the full purpose statement, scope decisions, version/phase plan, conformance rule catalog, and out-of-scope list, read `docs/prd.md`.

## Current capabilities (CLI)

Run from `sites/portfolio/`:

- `make run ARGS="summary"` — portfolio overview (counts, registrar breakdown, plan categories, registrar/plan drift)
- `make run ARGS="list"` — all domains with expiry, status, value
- `make run ARGS="expiring --within 90"` — domains expiring soon
- `make run ARGS="category 'My brand'"` — domains in a plan category
- `make run ARGS="wip"` — work-in-progress domains
- `make run ARGS="check --only wip"` — fetch each domain, classify, snapshot to `data/checks/YYYY-MM-DD.json`
- `make run ARGS="status"` — latest check snapshot with diff vs. previous
- `make run ARGS="gsc auth | list | sync | compare"` — Google Search Console integration
- `make run ARGS="cleanup"` — rebuild `data/portfolio.json` from registrar CSVs + plan.md (v1.D; classification migration)
- `make run ARGS="project status <name>"` — single-project status (v1.A/v1.B); fuzzy resolves against `data/portfolio.json`; `--json` for machine consumption
- `make run ARGS="domain suggest <topic>"` — multi-strategy LLM brainstorm + RDAP/Porkbun availability + price (v2.A/v2.B; Power 1)
- `lamill new bootstrap <domain>` — scaffold a sites/* project to ship-ready (v3.A; Power 2). Astro+Vite is the only supported stack (ADR-0013). `--git-url <url>` clones a Lovable-style export into `genai/` then copies up; non-Astro repos are auto-translated via Claude subprocess (v15.H). `--from-genai` (existing repo with `genai/` subdir) follows the same translation hook. Interactive prompts collect AI_AGENTS sections + domain inventory + growth hypothesis; smart-paste accepts a multi-section LLM response and auto-fills (v15.G era). Default platform = `cf-workers` (was cf-pages pre-v15.I per ADR-0012). Writes the full `/project-init` doc set except `docs/decisions/` — adds `docs/architecture.md`, `docs/shipping-history.md`, `docs/bugs.md` and a `docs/handoff.md` ignore (v55); never overwrites an imported repo's own files.
- `lamill new deploy <domain>` — git-integrated CF Pages-API pipeline (ADR-0012); creates GH repo + CF zone + CF Pages project + custom-domain attach in one idempotent flow. No `wrangler deploy`; commits to `main` auto-deploy. `--yes` auto-confirms the registrar NS update. Vercel/HostGator paths unchanged.
- `lamill new site [<domain>]` — guided publish (v48.C): domain (arg → newest Porkbun registration → prompt) → Lovable repo (`--git-url`, or auto-discovered via `gh`: `@lovable.dev/*`/`lovable-tagger` in `package.json`, excluding repos already behind a `sites/*` origin / `genai/` origin / `data/new_site.json` ledger) → `new bootstrap` → in-container build → pre-deploy gate (v48.D: local `error` checks + Lovable placeholders; `--skip-gate`) → `new deploy` → wait until live (backoff 30 s ×2, cap 10 min; 120 min first deploy / 30 min otherwise; `--timeout`, `--no-wait`) → `project check`. Confirms before each step (`--yes` skips); re-run resumes. Existing commands run unchanged as subprocesses. Module: `new_site.py`.
- `lamill fleet ga [--apply] [--yes] [--only DOMAIN] [--switch-old]` — GA4 on every in-scope site (v49, ADR-0029): ensure the LaMill Sites property (`lamill.toml [analytics] ga4_id`), inject the gtag tag in source with the ID committed (+ privacy-page sentence), container build gate, commit only touched files + push, verify live. Dry run by default; `--switch-old` replaces a property held in another GA4 account with a fresh LaMill Sites one (also deletes the Vercel env var that would override it). Checks: CHECK_162–164. Module: `fleet_ga.py`.
- **Email per site (v50, ADR-0030) — no verb; check + fix.** Every operator-owned site gets `hello@<site>` forwarded by Cloudflare Email Routing to `hello@lamill.io` (`lamill.toml [email] forward_to` / `addresses` override). CHECK_165 `email-routing-ready` (fixer: destination + enable routing, then the rule after the operator clicks the verification mail; mail on another provider is never touched) and CHECK_166 `email-footer-link` (fixer: `mailto:` in the shared footer, only once the address receives mail). Both run via `project fix` / `fleet fix`; source-editing fixers (CHECK_163/166) are followed by a container build that reverts the edits on failure (`fix_build.py`). New sites: `new bootstrap` adds the footer link, `new deploy` step 6.8 sets up routing (↷ while the zone is pending). Client-owned, dark and HostGator sites are out of scope. Module: `email_routing.py`.
- `lamill project seo <domain> --deep [--fresh] [--baseline DOMAIN] [--json] [--yes]` — indexing root-cause diagnostic (v51), read-only: GSC preflight → raw-HTML crawl of every sitemap URL + link graph (orphans, depth, inbound links) → URL Inspection of every sitemap URL (same-day cache, 2,000/day per-property budget, stops on 429) → comparison with auto-picked well-indexed fleet sites (zero inspection quota) → findings ranked `confirmed` / `likely` / `possible`, fixes ranked by impact (never applied), per-URL discovery status. Report: `data/seo_deep/<domain>/<date>.json` (`seo-deep-v1`). Module: `seo_deep.py`.
- `lamill project code <domain>` — live, interactive Claude session on one site (v53, ADR-0031): per-site container `lamill-code-<domain>` on the host's paths (site + `~/.claude` + the host `claude` binary), resumes the site's last session (host or container) with `--continue`, context pack (AI_AGENTS, open PRD phases, active growth entries, GSC + `--deep` numbers, fleet learnings) via `--append-system-prompt`, normal permission prompts, one session per site (parallel across sites). On exit: summary → dated `docs/Prompts.md` entry, uncommitted diff + commit command; never commits. Short names (`calcengine`) work when unambiguous. Module: `project_code.py`.
- `lamill new --help` — ends with a **Start a new site** walkthrough (v48.B): the five-step Porkbun-domain + Lovable-design → live sequence (`fleet sync --refresh` → `new bootstrap --git-url` → `make buildsh` + placeholder-head eyeball → `new deploy --yes --watch` → `project check`). Root `lamill --help` points at it. Steps live in `cli.NEW_SITE_STEPS`.
- `lamill new validate <topic> [--verify] [--audit-model gpt-4o] [--no-verify] [--invalidate {none,interpretive,audit,all}]` — multi-keyword SerpAPI cluster + mechanical gates (v8.D) + primary interpretive pass (Claude CLI, v8.I) + adversarial audit pass (OpenAI; v12.A-C; opt-in via `--verify`) + reconciliation surfacing `REVIEW_REQUIRED` when the two models disagree (v12.D-E). `verify_by_default = true` in `sites/portfolio/lamill.toml [operator]` flips audit-on; `--no-verify` opts out per-run (v12.F).

## Conventions this project enforces on siblings

`project status` reports each sibling's pass/fail/skip against a growing list of conformance rules. **The full rule catalog with pass conditions and which phase each lands in is in `docs/prd.md` § Conformance rules.** Headlines:

- Each `sites/<project>/` is its own git repo (no parent-tracking)
- Standard scaffolding present: `AI_AGENTS.md`, `README.md`, `.gitignore`, `docs/prd.md`, `docs/Prompts.md` (dated H2 entries), `Makefile` with `run`+`build` targets
- Project has a category set in `data/portfolio.json` (was plan.md pre-v1.D)
- Stack matches sites/* baseline (React+Vite ≥6 for web, Python+uv for CLIs, etc.)
- Deploy platform declared (wrangler.toml / vercel.json / netlify.toml) for web projects
- Cloudflare Pages deploy constraints satisfied where applicable

## Stack

- Python ≥3.11, managed by [uv](https://docs.astral.sh/uv/).
- typer (CLI), rich (tables), httpx (async HTTP for site checks), tldextract (domain parsing), google-api-python-client (GSC).
- Source layout: `src/portfolio/` (hatchling-packaged). Entry point: `portfolio.cli:app`.

## Building info

**Stack: Python ≥3.11 with uv. Does NOT use the central builder repo** (this is a deliberate exception — see `reference_builder_repo.md` in agent memory). The central multi-stack builder at `~/work/projects/builder/` is geared toward web app stacks (react / tauri / expo / etc.); portfolio is a CLI that lives in Python land with its own self-contained `Makefile` using `uv` directly.

To build / run from this dir:

```bash
cd sites/portfolio
make deps                  # uv sync (auto-installs uv if missing)
make build                 # uv build → wheel
make run ARGS="summary"    # invoke the CLI; pass args via ARGS=
make test                  # uv run pytest
make clean                 # remove .venv, dist, *.egg-info, __pycache__
```

**Do not** invoke `../Makefile`'s `make run proj=portfolio` — that target is hardcoded for pnpm/Vite projects (which is what the rest of sites/* uses through the builder) and will fail here.

## Deployment info

- **Platform**: n/a — portfolio is a CLI, not a deployable web app.
- **Live URL**: none.
- **Last deployed commit**: n/a.
- **Deploy trigger**: n/a — runs locally on the user's machine.
- **Notes**: this project's `platform-declared` conformance rule resolves to `n/a` based on its `kind = cli` (detected from `pyproject.toml`).

## Key files

- `data/domains/{godaddy,namecheap,porkbun}.csv` — per-registrar inventory exports; v1.C consolidates these into a unified `Domain` schema with `registrar` field.
- `data/domains/clients.csv` — v45.D, the fourth sync source. Operator-authored roster of agency-client domains (`domain,owner,category,contact_name,contact_email`); hand-edited, or appended by `new bootstrap --owner "<client>"`. Client domains appear in no registrar export, and `fleet sync` deletes any row not backed by a source — so the roster *is* their source. Everything else about them stays derived (registrar `other`, RDAP dates, first-commit launch inference).
- `data/portfolio.json` — canonical inventory + classifications, generated by `portfolio fleet sync` (v7.A; was `portfolio info cleanup`). Each domain has `name, registrar, category, expires, ...`. Drives `fleet domains --summary --verbose` and `project check` resolution.
- `plan.md` — DEPRECATED post-v1.D; kept for historical reference; will be deleted in a future cleanup commit.
- `data/checks/*.json` — site-check snapshots (one per run).
- `data/gsc/*.json` — GSC totals snapshots (one per run).
- `docs/prd.md` — canonical product spec, roadmap, and conformance rules.
- `src/portfolio/cli.py` — typer entry point.
- `src/portfolio/project.py` — `project status` implementation.
- `src/portfolio/check.py` — site classification logic.
- `src/portfolio/gsc.py` — Search Console integration.
- `src/portfolio/data.py` — multi-registrar CSV adapters + plan.md loader.
