# architecture.md — sites/portfolio/

**Canonical "how it's built" doc for `portfolio` / `lamill`.**

Companion to `docs/prd.md` (the WHY / WHAT / WHEN) and
`docs/shipping-history.md` (archived design rationale for shipped phases).

This document is the **single source of truth for current mechanisms,
schemas, modules, and CLI/UX conventions**. Per `prd.md § Spec
discipline`: reality + code + docs must match. If you change a
mechanism or schema in code, update the matching section here in the
same commit.

## 1. Project layout

```
sites/portfolio/
├── src/portfolio/                # Python package (hatchling-built)
│   ├── cli.py                    # typer app — entry point (portfolio.cli:app)
│   ├── project.py                # `project check` / `project fix` runner
│   ├── check.py                  # site classification
│   ├── data.py                   # multi-registrar CSV adapters + portfolio.json
│   ├── bootstrap.py              # `new bootstrap` write surface
│   ├── deploy.py                 # `new deploy` (GitHub repo + CF Pages project)
│   ├── suggest.py                # `new domain` (Power 1 — domain brainstorm)
│   ├── decide.py                 # validation-mode shortlist + decide
│   ├── availability.py           # RDAP + Porkbun availability/pricing
│   ├── cloudflare.py             # CF API client (Pages + Workers)
│   ├── gsc.py                    # GSC OAuth + queries (scope bumped in v24.B)
│   ├── gsc_recrawl.py            # GSC sitemap-resubmit flow
│   ├── gsc_admin.py              # GSC + Site Verification write client (v24.B)
│   ├── ga4_admin.py              # GA4 Admin API client + OAuth (v18.C); find-or-create (v49.B)
│   ├── fleet_ga.py               # `fleet ga` GA4 rollout runner (v49.E) + `--switch-old` (v49.F)
│   ├── email_routing.py          # CF Email Routing client for CHECK_165/166 + `new deploy` 6.8 (v50)
│   ├── gtrends.py                # Google Trends via pytrends (v19.B)
│   ├── seo_runtime.py            # live HTTP SEO probe orchestrator
│   ├── seo_cache.py              # snapshot save/load for `data/seo/`
│   ├── seo_deep.py               # v51 `project seo --deep`: crawl probe + link graph (raw HTML)
│   ├── project_code.py           # v53 `project code`: interactive per-site container session + Prompts.md summary
│   ├── serp.py                   # cluster builder for `new validate`
│   ├── serp_fetch.py             # SerpAPI client
│   ├── serp_query_cache.py       # per-query snapshot cache under `data/serp/`
│   ├── serpapi_quota.py          # SerpAPI monthly-quota counter
│   ├── research_v2.py            # `new validate` orchestrator (Phases 1-3 mechanical)
│   ├── research_gates.py         # gate classification (Gate 1/2/3)
│   ├── interpretive_pass.py      # Phase 4a — primary verdict (Claude Sonnet)
│   ├── audit_pass.py             # Phase 4b — adversarial audit (GPT-4o)
│   ├── operator_profile.py       # `[operator]` block reader (lamill.toml)
│   ├── prompt_loader.py          # load + {{var}} render of `prompts/*.md`
│   ├── canonical_sections.py     # v9.A/v9.E AI_AGENTS section schema (JSON-driven)
│   ├── templates.py              # bootstrap template source + section emitters
│   ├── fleet_repos.py            # `fleet repos` audit + naming-consistency
│   ├── dashboard.py              # `fleet dashboard` unified view
│   ├── focus.py                  # `fleet focus` priority ranker
│   ├── drift.py                  # `fleet drift` cross-source comparator
│   ├── diagnose.py               # `project diagnose <domain>` 5-layer
│   ├── menu.py                   # interactive launcher
│   ├── apikeys.py                # `settings apikeys` (KNOWN_KEYS + probes)
│   ├── fix_helpers.py            # Tier 1 fixer factories + `run_claude_text`
│   ├── fix_build.py              # build check after source-editing fixers (v50.D)
│   ├── fix_registry.py           # fixer discovery + tier dispatch
│   └── checks/                   # universal check catalog
│       ├── registry.py           # auto-discovery + run() entry
│       ├── result.py             # CheckResult dataclass
│       ├── config.py             # per-check metadata helpers
│       ├── scaffold/             # CHECK_001-019 scaffold files
│       ├── git/                  # CHECK_020-024 git hygiene
│       ├── stack/                # CHECK_025-039 pnpm/Vite/Astro baselines
│       ├── deploy/               # CHECK_040-049 deploy declarations
│       ├── seo/                  # CHECK_050-099 robots/sitemap/OG/JSON-LD/CrUX
│       └── content/              # CHECK_130-137 content-pipeline
├── data/
│   ├── portfolio.json            # canonical inventory + classifications
│   ├── domains/{godaddy,namecheap,porkbun}.csv  # per-registrar exports
│   ├── domains/clients.csv       # v45.D client roster (4th sync source)
│   ├── checks/<YYYY-MM-DD>.json  # one site-classification snapshot per run
│   ├── seo/<YYYY-MM-DD>.json     # SEO probe snapshots
│   ├── seo_deep/<domain>/<YYYY-MM-DD>.json  # v51 `project seo --deep` report (seo-deep-v1)
│   ├── gsc/<YYYY-MM-DD>.json     # GSC totals
│   ├── serp/<YYYY-MM-DD>/        # SerpAPI cache per day
│   │   ├── _quota.json           # monthly-quota counter
│   │   └── clusters/<hash>.json  # cluster analysis (research-cluster-v2.1)
│   └── hosting/<YYYY-MM-DD>.json # fleet hosting (v11.A; planned)
├── prompts/                      # first-class, edited by operator (v8.E)
│   ├── README.md
│   ├── niche_evaluation_v1.md    # primary interpretive prompt
│   └── adversarial_audit_v1.md   # audit pass prompt
├── docs/                         # canonical doc surfaces (see §Canonical docs)
├── tests/                        # pytest tests, mirrors src/portfolio layout
├── pyproject.toml                # hatchling + uv
├── Makefile                      # self-contained (does NOT delegate to builder)
└── lamill.toml                   # this repo's own deploy + [operator] decl
```

Sibling projects under `sites/<domain>/` follow a separate conventions
contract — they are managed BY this tool, not part of its package. See
§7 Stack baselines for the per-site shape.

## 2. Write surfaces

Two categories, governed by separate ADRs.

### 2.1 Local-FS writes (ADR-0003)

**Two surfaces only** into sibling `sites/<domain>/` project dirs.
Adding a third needs an explicit operator decision and a superseding
ADR.

| Surface | Purpose | Operator gate |
|---|---|---|
| `new bootstrap <domain>` | Creates a new `sites/<domain>/` project dir — `git init`, scaffolds AI_AGENTS.md / docs / Makefile / public assets / `lamill.toml`, sets up the central-builder forward | Required positional arg; no implicit-create flow |
| `project fix <domain> --apply` | Modifies an existing project dir to close conformance gaps — runs Tier 1 templated fixers, optionally Tier 2 Claude subprocess | `--apply` required (default is dry-run); `--yes` skips confirmation |

Read-only against `sites/<domain>/`: everything else — `new domain`,
`fleet *`, `project check`, `project diagnose`, `settings *`, and
`new deploy` (which reads the project dir but writes to
remote hosts, never back to the local FS). Snapshot files under
`data/` and credential rotation through `settings apikeys` are not
project-dir writes; they're tool-local state.

The two-surface constraint is *load-bearing* for trust: an operator
can run `lamill <anything>` against an unrelated repo and know it
won't be modified locally.

### 2.2 Remote-host writes (ADR-0011 — v11.N)

A separate category for writes that push bytes to an external host.
Currently one surface; future remote write surfaces inherit
ADR-0011's constraints.

| Surface | Purpose | Operator gate |
|---|---|---|
| `new deploy <domain> --apply` *(hostgator / custom only)* | Uploads `sites/<domain>/<[hosting].deploy_source>/` to `[hosting].public_html_path` on the cPanel host via UAPI. Stage-then-rename atomicity (see §3 Active deploy verb). | `--apply` required (default is dry-run); per-site allowlist via `lamill.toml` `[hosting]` block; one site per invocation |

ADR-0011 constraints, applied via code review (not the conformance
catalog): idempotent payload, dry-run default, per-site allowlist,
stage-then-rename where the platform allows it, no credentials in
the payload.

### 2.3 External API state changes (cf-pages / cf-workers / vercel deploys)

The cf-pages / cf-workers / vercel branches of `new deploy` trigger
remote-side state changes (per ADR-0012 + the v15.I unified pipeline):

- **CF zone create** via `POST /zones`
- **Registrar NS update** via `POST /domain/updateNs` (Porkbun) or
  PUT `/v1/domains/{domain}` (GoDaddy, v31.C); other registrars
  warn-instruct
- **GitHub repo create** via `POST /user/repos` (or `gh` CLI fallback)
- **CF Pages project create** via `POST /accounts/{id}/pages/projects`
  with `source.type=github` — registers the GH repo with CF; future
  pushes auto-deploy
- **CF custom-domain attach** via `POST /accounts/{id}/pages/projects/
  {name}/domains`
- **Git push** (`git push -u origin main`) for the initial commit
- **Vercel deploy** via `vercel deploy --prod` shell-out (vercel
  platform only)

None of these write to sibling `sites/<domain>/` project directories
(ADR-0003 scope) or to a cPanel host (ADR-0011 scope). They mutate
external SaaS state, which is its own audit surface — each step is
logged to stdout with the API path / state change, and each step is
idempotent (re-running detects existing state and prints
`✓ exists, skipping`).

## 3. Mechanisms

### Check catalog

Universal conformance catalog at `src/portfolio/checks/<category>/check_NNN_<slug>.py`.

- **File-per-check** (ADR-0005). Each check is its own module with a
  module-level `check(repo_path) -> CheckResult` function plus
  metadata constants (`ID`, `TITLE`, `CATEGORY`, `SEVERITY`).
- **Registry** (`checks/registry.py`) auto-discovers every
  `check_*.py` at import time. No central list to maintain.
- **`CheckResult`** dataclass (`checks/result.py`): `id`, `status`
  (`pass` / `fail` / `skip`), `title`, `category`, `severity`,
  `message`, `details` (optional dict).
- **Category taxonomy**: `scaffold`, `git`, `stack`, `deploy`, `seo`,
  `content`. Numbered ranges per category (e.g. SEO is CHECK_050+).
- **Stack checks read `[stack]` first (v27.E)**: `CHECK_035`
  (vite-version) / `CHECK_036` (astro-version) / `CHECK_037`
  (build-dev-scripts) call `checks.stack.declared_stack()` and warn-skip
  when `[stack].framework ∈ {wordpress, static, none}` — those sites
  have no JS build pipeline. When `[stack]` is absent they fall through
  to the package.json / config-file heuristic (additive-optional
  invariant). `CHECK_151` (stack-drift) compares the declaration against
  `classify_stack()` + `foreign_config_markers()` (stray framework
  config like a root `vite.config` on an astro site); mirrors
  `CHECK_143 deploy-drift`.
- **Runner**: `project.py:run_checks(repo_path, *, filters)` invokes
  the registry against one repo. `fleet check` invokes it across
  every `sites/<domain>/` not in `ignore_repos`.
- **Fleet exclusions**: `[git] ignore_repos = ["portfolio"]` in
  `~/.config/portfolio/config.toml` keeps the tool's own repo out of
  the per-site SEO/stack checks (Python CLI, not a website).

### GA4 lifecycle (v49, ADR-0029)

lamill owns GA4 end to end — property, tag, live verification. The v18
boundary ("markup injection belongs to the SEO pipeline") is superseded;
rankmill keeps only its detector (`check_240`).

- **CHECK_162 `ga4-id-recorded`** (warn) — `lamill.toml [analytics] ga4_id`
  set. Fixer: adopt a single real `G-` from source → reuse a LaMill Sites
  property whose web stream is the domain → `manual` when the property is
  in another account → create property + web stream + 14-month retention
  (`ga4_admin.ensure_property`).
- **CHECK_163 `ga4-tag-in-source`** (warn) — source (`index.html` + all of
  `src/`) loads that ID site-wide. Fixer per stack: Astro
  `src/components/Analytics.astro` + `<Analytics />` before `</head>`;
  TanStack/React `.tsx` gtag `<script>` elements; Vite `index.html`
  snippet; existing `PUBLIC_GA_ID`/`VITE_GA_ID` reads wrapped as
  `(import.meta.env.X || "G-…")`. Adds one GA sentence to an existing
  privacy page; a page that contradicts GA ("No analytics") is `manual`.
  An env loader reached only from islands (old mdburst) is `manual`.
- **CHECK_164 `ga4-live-tag`** (warn, report-only) — live homepage HTML or
  its same-origin bundles (scripts, modulepreload, Astro island URLs and
  their imports, ≤25 fetches) carry the ID. `live_state()` →
  live / mismatch / missing / unreachable.
- **`lamill fleet ga`** (`fleet_ga.py`) — the only path that commits and
  pushes: per site live gate → CHECK_162/163 plan → (apply) in-memory
  snapshot, fixers, dirty-file guard, container build with the ID required
  in the output (else restore), commit only touched files + push, CHECK_164
  (↷ deploying right after a push). `--switch-old` (v49.F): a site whose
  property sits in another account gets a fresh LaMill Sites property; the
  old ID is replaced in `lamill.toml` / `index.html` / `src/` and in
  gitignored local `.env*` (never committed); hosting env vars
  `PUBLIC_GA_ID`/`VITE_GA_ID` (Vercel) are deleted after the build passes
  and before the push. The Admin API cannot move a property between
  accounts, so switching is the only automatable path; old properties keep
  their history read-only.
- **New sites (v49.H):** `new bootstrap` runs the CHECK_163 fixer
  (`fleet_ga.tag_new_site`) before the initial commit, so the tag ships with
  the first deploy; `new site` re-runs it after bootstrap (commits touched
  files locally, `new deploy` pushes) and checks the built output has the ID.
- **gtag gotcha (fixed on mdburst, homeloom, calcengine 2026-11-09):**
  gtag.js only processes `arguments` objects in `dataLayer`; pushing a
  plain array (`dataLayer.push(["event", …])`, `push(args)`) is silently
  ignored. Hand-written helpers must push `arguments`.

### Unknown paths return 404 (v46.G–I)

Cloudflare's `wrangler.jsonc` `assets.not_found_handling` decides what an
unknown URL gets. `"single-page-application"` serves the homepage (200) —
right for a client-rendered SPA whose router needs it, a soft-404 on a static
Astro site. `new bootstrap` wrote the SPA value for every stack until
2026-11-25 (fleet probe: 14 Astro sites affected).

- **`not_found.py`** decides per stack (`wants_spa_fallback`: SPA stacks keep
  the fallback; Astro gets `"404-page"`) and edits `wrangler.jsonc` without
  disturbing comments or formatting.
- **CHECK_167 `unknown-path-404`** (warn until the fleet is clean): fail when
  an Astro site on Cloudflare has the wrong value or no 404 page; warn when
  the repo is right but a live random path still answers 200 (not deployed)
  or the site is unreachable. n/a for SPA stacks, non-CF sites, non-domain
  dirs, backups, archived.
- **Fixer** (tier 1, writes `wrangler.jsonc` + `src/pages/404.astro` if
  missing). The operator commits and pushes each site; that push is the
  deploy.
- **Born-conformant:** `_apply_cf_safety_fixes(…, stack)` writes the
  stack-correct value and a 404 page for every new site.

### Email routing (v50)

Every operator-owned site gets `hello@<site>`, forwarded by Cloudflare
Email Routing to `hello@lamill.io` (override: `lamill.toml [email]
forward_to`; extra local parts: `[email] addresses`). Client-owned, dark
and HostGator sites, and archived dirs, are n/a. Delivered through check +
fix only; there is no `fleet email` verb (ADR-0030).

**Lifecycle of a site's address:**

1. **`new bootstrap`** (v50.G) — the templates ship a site-wide `<footer>`;
   `bootstrap.email_footer_for_new_site` runs CHECK_166's edit
   (`add_footer_link`, no mail gate — the site isn't public yet) before
   the initial commit.
2. **`new deploy`** step 6.8 (v50.G, `cli._deploy_step_email_routing`) —
   probes `email_routing.inspect`; ready → no-op, another provider → left
   alone, zone not `active` → `↷` "re-run `new deploy` when the zone is
   active", otherwise runs the CHECK_165 fixer (pass 1). Any failure is a
   soft `↷`; the deploy never blocks (ADR-0015).
3. **Operator clicks** the Cloudflare verification mail (once per
   destination, account-wide).
4. **`project fix` / `fleet fix`** — CHECK_165 pass 2 adds the rule;
   CHECK_166 adds the footer link on existing sites once routing is ✓.
5. **`project check`** reports CHECK_165/166 from then on.

- **CHECK_165 `email-routing-ready`** (warn) — `email_routing.inspect()`
  classifies the domain:
  - an MX belonging to another provider (Zoho, Google, Proton, Namecheap
    eForward, own server) → ✓ "managed elsewhere", never touched;
  - routing on with status `ready`, a rule for every address, and the
    destination verified → ✓;
  - otherwise warn, with the exact steps or the blocker.

  Blockers mean no writes: zone not `active`, an apex SPF without
  `include:_spf.mx.cloudflare.net`, or a rule for the address that
  already forwards elsewhere. A zone that is `misconfigured` (CF's MX/SPF
  removed) is warned, never ✓.
- **Fixer** (tier 1, CF API, writes no files). It runs in two passes,
  because CF rejects a rule to an unverified destination (code 2054):
  - Pass 1: add the destination (CF mails a verification link) and enable
    routing (CF adds and locks MX + SPF).
  - The operator clicks the link.
  - Pass 2: add the rule.

  Re-running on a done site writes nothing. Pilot command:
  `lamill project fix <domain> --rule CHECK_165 --apply`.
- **CHECK_166 `email-footer-link`** (warn, v50.D) — reads source. The
  footer every page renders: a `*Footer*` component reached from a
  `</head>` owner / app entry within two import hops, else every
  layout / app shell holding a `<footer>`, else `index.html`. Pass when
  each has a `mailto:` on the site's own domain (a templated `mailto:`
  counts). No footer → warn, add by hand.
- **CHECK_166 fixer** (tier 1, `edits_source`) — address: an own-domain
  address the source already links (if routed), else `hello@<site>`.
  Gate: CHECK_165 ✓, or another provider handles mail *and* the source
  already names an address — otherwise `manual`, so no address that
  bounces is ever published. The link copies the footer's last literal
  link (`class` / `className` / `style`, its `<li>` / `<p>` wrapper, or
  the separator between inline links); mapped (`.map(`) links are never
  cloned; a footer with no plain link gets `<p><a href="mailto:…">`.
  Not yet covered: a live-HTML check that the link is deployed.

### Fix-tier

Each check module can co-locate two attributes:

- **`fix_tier_1`** — a callable `(repo_path) -> FixResult`. Templated
  fixer built via factories in `src/portfolio/fix_helpers.py` (atomic
  file write, idempotent, deterministic). Examples: add a missing
  `robots.txt`, append a missing canonical-section to AI_AGENTS.md.
- **`fix_tier_2`** — a callable that runs an LLM subprocess via
  `run_claude_text()` (ADR-0006). Used when the fix requires reading
  surrounding code/content and applying a context-aware edit. Restricted
  tools, capped runtime, output captured for the run summary.

**Build check for source edits (v50.D, option A).** A `FixerSpec` with
`edits_source=True` (CHECK_163, CHECK_166) edits layouts / components /
`index.html`. `project fix --apply` and `fleet fix --apply` then wrap
the site in `fix_build.BuildGate`: snapshot before the first fixer
(`fleet_ga.Snapshot`), container build after the last
(`new_site.build_in_container`), restore build side effects; a failed
build restores the touched files → ✗ with the cause, a passed one → ✓
"built — ready to commit". Config-only fixes skip the build. Commit and
push stay with the operator (ADR-0003). `tests/conftest.py` stubs the
build.

`fix_registry.py` discovers fixers by inspecting each check module
for these attributes. `project fix --tier 1` runs only Tier 1;
`--tier 2` includes Tier 2; default runs both.

### Provider walkers (v11.A — `fleet hosting`)

Pluggable per-provider walker pattern in `src/portfolio/hosting.py`.
v11.A absorbed v10.F on 2026-05-18; HostGator UAPI walker joins
Vercel + CF Pages as the third provider:

- `walk_vercel(token, only_domain=None) -> list[HostingRow]`
- `walk_cf_pages(api_token, account_id, only_domain=None) -> list[HostingRow]`
- `walk_hostgator(token, account_id, only_domain=None) -> list[HostingRow]`

The first two walkers have a build-pipeline shape — projects, deploys,
deploy history. The HG walker has a different shape — no build-deploy
concept, so `latest_deploy_status` / `latest_deploy_at` /
`last_successful_deploy_at` / `consecutive_failures` all stay None.
HG fills the typed-optional fields `disk_used_mb`, `wp_version`,
`install_path` (per resolution 11.M) which the renderer surfaces as
a compact `[disk · WP]` suffix.

Each Vercel/CF walker:
1. Paginates the provider's projects-list endpoint.
2. For each project, reads the latest deploy + walks deployment
   history (capped at `MAX_DEPLOY_LOOKBACK=10`; two-tier — stop at 10
   and mark "≥10 consecutive failures").
3. Maps each project's configured custom domains to fleet domains via
   bare-host match (strips leading `www.`).
4. Returns one `HostingRow` per matched fleet domain; unmatched
   projects drop silently (they're not in the fleet).

The HG walker:
1. Calls cPanel UAPI per account (two accounts in the fleet:
   `gator3164`, `gator4216`). cPanel host auto-derived from the
   account_id — `https://<account_id>.hostgator.com:2083` —
   authenticated as `<account_id>:<HOSTGATOR_TOKEN_<ACCOUNT_ID>>`
   via HTTP Basic per resolution 11.L. No separate
   `HOSTGATOR_HOST_*` override env var (add later if a custom-host
   case appears).
2. `DomainInfo/list_domains` enumerates addon domains;
   `Quota/get_quota_info` gets disk-used (account-level, not
   per-domain — disk_used_mb is per-account, attached to all rows
   from that account for now).
3. WP detection: `WordPressManager/list_installations` if the
   plugin is available, else fallback to `Fileman/list_files` and
   look for `wp-includes/version.php` under each addon-domain's
   document root.
4. Returns one `HostingRow` per addon domain matched to the fleet.

`run_hosting(domains)` orchestrator calls all three walker families
in parallel (`ThreadPoolExecutor`, mirrors `seo_runtime.run_seo`).
Per-account HG walks happen as two parallel tasks within the
orchestrator. Domains matched by MULTIPLE providers emit one row
per provider with `provider_conflict=True` in `notes[]` — drift
signal (e.g. an apex on CF Pages + an addon-domain entry on HG).

Provider error surfaces follow `prd.md` v11 Design notes — resolution 11.H:
- 401 (auth) → skip the affected walker (or per-account HG walker)
  entirely; footer says "<Provider> skipped: token missing/invalid."
- 5xx / rate-limit → per-row `error` field on affected domains;
  renders with `?` glyph.

### Active deploy verb (v11.M-N — `new deploy <domain>`; v15.I unification per ADR-0012; v25.B-D resilience; **idempotency invariant per ADR-0015**)

> 🔒 **Idempotency invariant — ADR-0015 (accepted 2026-05-23).**
> Every step inside `_deploy_cf_unified` MUST be idempotent. Re-running
> `lamill new deploy <domain>` on an already-deployed (or partially
> deployed) domain MUST succeed cleanly without modifying state.
> Probe-before-act is mandatory for every state-changing API call;
> "already exists" responses (HTTP 200 with flags, HTTP 409,
> provider-specific HTTP 400 + error codes like CF 8000018) MUST be
> caught as success, not raised. Default behavior is quick + idempotent;
> `--watch` is the only opt-in blocking flag. See
> `docs/decisions/0015-deploy-pipeline-must-remain-idempotent.md` for
> the full rationale and `docs/CLAUDE.md § Locked target shapes` for
> the self-check rule.


`new deploy` is a polymorphic dispatcher in `cli.py::new_deploy` —
reads `<sites/<domain>/lamill.toml>.deploy.platform` and routes to
the right deploy implementation. Branches:

| `platform` | Mechanism | Module |
|---|---|---|
| `cf-pages` / `cf-workers` (v15.I+) | **Unified git-integrated CF Pages-API pipeline** per ADR-0012. Creates GH repo via `POST /user/repos` (or `gh` CLI fallback) → creates CF zone via `POST /zones` → **v25.B Step 3.5 zone-level DNS:Edit probe** (`probe_zone_write_capability`; POST `/dns_records` with TTL=2 — 400 means auth OK, 403 means scope gap; exits 8 on gap so the rest of the pipeline can rely on DNS:Edit being available) → updates registrar NS (Porkbun via `POST /domain/updateNs`; GoDaddy via PUT `/v1/domains/{domain}` `nameServers`, v31.C; other registrars warn-instruct; **v32.C** also reports the *real* `dig NS` delegation alongside the registrar-API value — `✓ delegation confirmed` only when they agree, else `↷ NS set, awaiting delegation`, never `✓ match` off the API alone, per ADR-0022; **v32.D** preflights Porkbun URL Forwarding via `get_porkbun_url_forwarding` — an active *apex* forward pins the domain to Porkbun NS and silently no-ops the cutover, surfaced as the blocker and cleared via `delete_porkbun_url_forward` only on opt-in `--clear-forwarding`) → creates CF Pages project with `source.type=github` git source via `POST /accounts/{id}/pages/projects` → **v25.7 explicit first-build trigger** (`trigger_pages_deployment`; CF API doesn't auto-deploy on project create) → attaches custom domain via `POST /accounts/{id}/pages/projects/{name}/domains` → **v25.6.5 ensures DNS CNAME** (`create_dns_record` for `CNAME @ → <project subdomain>` proxied; CF API doesn't auto-create what the dashboard wizard does. **v32.E**: the target comes from `_resolve_pages_subdomain` — `project.subdomain`, re-fetched via `get_pages_project` when the create response hasn't assigned it yet, never a silent `{slug}.pages.dev` guess; CF appends a random suffix on global collision (`scopeguard-abu.pages.dev`) so a guess is a permanent `1014`, and an unreadable subdomain is flagged loudly, not used) → polls build status via `GET /accounts/{id}/pages/projects/{name}/deployments?per_page=1` (`latest_stage.status`) → **v24.C / v25.C / v25.F Step 9 GSC auto-register (DNS_TXT default, FILE fallback)**: DNS_TXT path — create TXT via `cloudflare.create_dns_record` → `verify_domain(method="DNS_TXT")` with 60s propagation poll → verifies the Domain property (`sc-domain:<domain>`) per ADR-0016. FILE path preserved as fallback (verifies URL-prefix property `https://<domain>/` only; unreachable in normal flow since Step 3.5 guarantees DNS:Edit). After verify: `add_site` + HEAD-probe the sitemap + `submit_sitemap` (soft-defer if 404). **v32.G**: the sitemap URL comes from `gsc_admin.resolve_sitemap_url` (the live `robots.txt` `Sitemap:` line, e.g. `/sitemap-index.xml` for `@astrojs/sitemap`), never an assumed `/sitemap.xml` (which the SPA catch-all serves as HTML → GSC parse error); `gsc_admin.delete_sitemap` clears a stale entry. GSC 403 disambiguated via `gsc_admin.classify_403` into `insufficient_scope` / `service_disabled` / `invalid_grant`. Idempotent at every step; honors `--dry-run`, `--yes`, `--skip-gsc`, `--skip-dns-purge`, `--watch`, `--clear-forwarding` (v32.D), `--repair` (v32.F — Step 6.6, cf-pages: re-point apex CNAME at the real subdomain + remove/re-add custom domain to re-verify). **v32.F watch resilience:** at timeout the `--watch` loop probes `get_pages_domain_status` and returns a distinct `pending_verification` (not generic `timeout`) when zone+build are green but the custom domain never verified — the 1014 wrong-CNAME case — pointing at `--repair`. **No `wrangler deploy` call.** **v32.B honesty (ADR-0022):** the Step 8 live probe + `--watch` live check go through `_probe_apex_live`, which classifies the followed-redirect final response via `check._classify` — "live" requires classification `live-site` (same eTLD+1); a `3xx` that lands on a parking/forwarder host (e.g. Porkbun URL Forwarding → `l.ink`, now in `PARKED_HOST_SUFFIXES`) is **not live** despite the chain ending `200`. Same-site apex→www / http→https stay live. | `cli.py::_deploy_cf_unified` + `cli.py::_step9_dns_verify` (primary) + `_step9_file_verify` (fallback) + `_deploy_step9_gsc` + `_deploy_step8_live_probe` + `_deploy_watch_loop` + `cloudflare.py` (`probe_zone_write_capability`, `diagnose_token`, `trigger_pages_deployment`, `get_zone`, `get_pages_domain_status`, `delete_pages_custom_domain` — v32.F) + `cli._probe_apex_live`/`_ns_delegation`/`_resolve_pages_subdomain`/`_porkbun_forwarding_preflight`/`_deploy_repair_custom_domain` (v32) + `gh_repo.py` + `porkbun_dns.py` + `gsc_admin.py` (`write_verification_file`, `wait_for_verification_file_live`, `classify_403`) |
| `vercel` | Shells out to `vercel deploy --prod` | `deploy.py::deploy_vercel_via_shell` |
| `hostgator` / `custom` | cPanel UAPI uploader with stage-then-rename atomicity (ADR-0011) | `cli.py::_deploy_hostgator_v11n` + `hosting.py::deploy_hg_files` |
| `netlify` / `github-pages` | Not yet implemented — exits with a clear "track in a future v11.X" message | — |
| `none` | Rejects with a `settings deploy set` hint | — |
| (missing `lamill.toml`) | Assumes `cf-workers` (v15.I bootstrap default; was `cf-pages` pre-v15.I) with a notice — backward-compat with pre-v10.A repos | — |

**v15.I changed the CF deploy story** (ADR-0012). The v11.M era had
two separate CF branches (`cf-pages` → first-time-setup orchestrator;
`cf-workers` → `pnpm run deploy` wrangler one-shot). The split was a
mismatch with the operator's actual fleet, which is uniformly
git-integrated. The new unified pipeline serves both platform values
via the same CF Pages-API endpoints (CF unified Workers & Pages
under one API surface in 2024-2026). No `wrangler` call appears in
the deploy code path anymore — pure REST + git push.

The vercel branch still shells out to `vercel deploy --prod` for
its CLI's hash-and-upload pipeline; this stays per-platform because
replicating Vercel's file-hashing logic against raw HTTP is a
maintenance trap. The shell helpers take a `runner=` injection seam
so tests don't fork real subprocesses.

The HostGator / custom branch is the only one that adds a new
remote-host write surface (ADR-0011). It runs through three layers:

1. **CLI shim** (`cli.py::_deploy_hostgator_v11n`) — reads token via
   `apikeys.get_key("HOSTGATOR_TOKEN_<account>")`, cpanel_user via
   `apikeys.hg_user_for_account()`, latest `HostingRow` for the
   domain via `hosting_cache.latest_snapshot()` (refuses to deploy
   without a snapshot — hints to `fleet hosting --refresh`).
2. **Orchestrator** (`hosting.py::deploy_hg_files`) — single-row by
   design (ADR-0011 per-site allowlist). Walks
   `sites/<domain>/<deploy_source>/` for the payload (where
   `deploy_source` defaults to `"dist/"`, configurable in
   `[hosting]`). Coordinates the stage-then-rename dance.
3. **UAPI helpers** (`hosting.py::_hg_upload_file`, `_hg_mkdir`,
   `_hg_rename`, `_hg_delete_dir`) — wrap the corresponding cPanel
   Fileman endpoints. `upload_file` is a multipart POST; the others
   are GET via the existing `_call_hg_uapi`.

Stage-then-rename atomicity (per resolution 11.T):

```
1. mkdir <public_html_path>.next/
2. upload every file from sites/<domain>/<deploy_source>/
   (lazy mkdir of subdirs as needed)
3. rename current → .prev/       (benign-failure on first-time deploy)
4. swap .next/  → current        ← the load-bearing rename
5. delete .prev/                 (best-effort, non-fatal)
```

Brief downtime window between renames 3 and 4 — acceptable for
static sites (WP excluded per resolution 11.R). On step-4 failure,
the orchestrator renames `.prev/` back to current so prod stays up.

`HgDeployRow.action` vocabulary mirrors `HgApplyRow` from v11.J:
`would_deploy` / `deployed` / `skipped_wp` / `skipped_no_source` /
`skipped_no_path` / `failed`. WP-skip fires when the snapshot row's
`wp_version` field is set — uploading a static `dist/` over a
WordPress install would clobber it.

`new deploy <hg-domain>` defaults to dry-run for the hostgator /
custom branches (prints file count + bytes + target path).
`--apply` is required to actually push. Other branches keep their
existing flag semantics (cf-pages has its own per-step interactive
confirms; cf-workers + vercel apply immediately).

### Research module (v8.E–v8.J + v12.A–G — tier complete 2026-05-19)

Three-stage pipeline added to `new validate`:

1. **Phase 4a — Primary interpretive pass** (`interpretive_pass.py`).
   Renders `prompts/niche_evaluation_v1.md` with operator-profile +
   mechanical-gates payload, calls `run_claude_text()` (Claude CLI
   subprocess, not the Anthropic SDK — avoids a second API-key
   surface, rides the operator's existing Claude subscription quota).
   Parses markdown response into `ParsedVerdict`. Cost on cluster
   snapshot at `primary_pass_meta.cost_usd` (typically ~$0.04).

2. **Phase 4b — Adversarial audit pass** (`audit_pass.py`). Renders
   `prompts/adversarial_audit_v1.md`. Calls OpenAI Responses API
   (`POST /v1/responses`; gpt-4o default; override via
   `--audit-model`). Strict-different-model invariant:
   `--audit-model X` matching the primary's `model_id` is rejected
   loudly (exit 2) with the correlated-blind-spot rationale. Parses
   into `ParsedAudit` (different schema than primary —
   agreement_level / confidence / specific_concerns /
   counter_verdict / audit_self_check). Cost computed from token
   usage × per-model pricing table (gpt-4o / gpt-4o-mini /
   gpt-4-turbo / gpt-4.1; dated aliases prefix-match the base
   model). Cost on snapshot at `audit_pass_meta.cost_usd` (typically
   ~$0.012).

3. **Phase 4c — Reconciliation** (`reconciliation.py`, no LLM call).
   Pure-logic reconciliation per `agreement_level`:
   - `full` → primary verdict; confidence preserved verbatim (no
     min-aggregation — audit confirming a primary's LOW-confidence
     call doesn't make the underlying data stronger)
   - `partial` → primary verdict; confidence downgraded one notch
     (HIGH→MEDIUM, MEDIUM→LOW, LOW→LOW saturates); caveats from
     `audit.specific_concerns`
   - `disagree` → `REVIEW_REQUIRED` (first-class verdict alongside
     GO / NICHE-DOWN / NO-GO; confidence LOW); caveats surfaced; no
     auto-resolution per the human-tiebreaker principle.

Both prompts live at repo-root `prompts/` (first-class, alongside
`tests/` and `docs/`). Versioned `<purpose>_v<N>.md`. Snapshots
record `prompt_version`; mismatch with the current `_vN.md` is
"stale verdict — re-render via `--invalidate interpretive`."

The audit pass is **opt-in** behind `--verify`. Default mode is
primary-only (cost ~$0.04/run); verify mode adds the audit pass
(~$0.012 at gpt-4o pricing → total ~$0.05/run). Operator-profile
flag `verify_by_default` (in `sites/portfolio/lamill.toml
[operator]`) flips the default to verify-always;
`--no-verify` overrides per-run.

Granular cache invalidation via `--invalidate {interpretive, audit,
all}` skips the per-pass cache short-circuit while keeping the
SerpAPI cluster cache (different from `--no-cache`, which bypasses
that cache entirely). Lets the operator re-tune prompts against
the same SERP data without re-burning SerpAPI quota.

Render-footer summary shows total LLM cost (and per-pass breakdown
when both passes contributed) from the snapshot's `costs` block
(v12.F).

ADR-0011 governs remote-host writes (v11.N's UAPI uploader);
v12's audit pass is a read-only LLM call against an external API
and does NOT touch any write surface — no ADR was needed for v12.

### Prompt loader

`src/portfolio/prompt_loader.py` provides:

- `load_prompt(name) -> str` — reads `prompts/<name>.md`.
- `render_prompt(template, **vars) -> str` — custom `{{var}}` regex
  substitution. Stdlib only; no Jinja2 dep; no curly-brace collision
  with code-block examples in prompts.
- **Substitution validator** raises on any `{{placeholder}}` left
  unfilled in the rendered prompt — fails before any LLM call.

Loader-level invariant: every prompt sent to an LLM is captured
verbatim in the snapshot (rendered text + prompt version + model id),
so old caches can be re-rendered with their original prompt for
audit/comparison.

### Snapshot lifecycle

All snapshots are JSON files under `data/<layer>/<YYYY-MM-DD>.json`,
written atomically (tmpfile + rename). Each layer has its own cache
helper module (`seo_cache.py`, `hosting_cache.py` planned). Pattern:

- `save_snapshot(rows, *, scope) -> Path`
- `latest_snapshot() -> Path | None`
- `load_snapshot(path) -> dict`
- `rows_from_snapshot(path) -> list[Row]`
- `is_stale(path, max_age_hours=24) -> bool`

Snapshots are **git-tracked** (ADR-0009 territory; same convention
as v8.D — see `docs/shipping-history.md` v8.D §8.E for the retention
rationale). Disk isn't a constraint at personal scale; the trend
analysis benefit is real.

## 4. Schemas

### Config schemas

#### `portfolio.env`

Lives in repo root, gitignored. KNOWN_KEYS (enforced by
`settings apikeys`):

- `OPENAI_API_KEY` — `new domain`, `audit_pass`
- `PORKBUN_API_KEY`, `PORKBUN_SECRET_API_KEY` — availability +
  registration
- `CF_API_TOKEN`, `CF_ACCOUNT_ID` — Pages + Workers walker
- `CRUX_API_KEY` — `seo_runtime` field-data probe
- `SERPAPI_KEY` — `new validate` real SERP fetch
- `GOOGLE_OAUTH_*` — GSC integration
- `VERCEL_TOKEN` — v11.A `fleet hosting` (planned)
- `ANTHROPIC_API_KEY` — reserved; current implementation uses the
  Claude CLI subprocess, so this is only required if the operator
  switches the primary pass to direct-API mode.

`settings apikeys list` shows name + set/not-set + per-provider
connectivity tick (✓ / ✗ / dim). `set` is strict — only KNOWN_KEYS
unless `--force`.

#### `sites/<domain>/lamill.toml` (v10.A — planned)

```toml
schema = "lamill-toml-v1"

[deploy]
# REQUIRED — one of:
#   cf-pages | vercel | netlify | cf-workers | hostgator
#   github-pages | custom | none
platform = "cf-pages"

# OPTIONAL
account = "vik@personal"             # disambiguate multi-account setups
production_branch = "main"
auto_deploy = true                   # default: true for git-native platforms,
                                     # false for hostgator/custom
custom_domains = ["example.com"]

[hosting]
# Required when platform ∈ {hostgator, custom}. Optional otherwise.
cpanel_user = "vikt"
cpanel_url = "https://gator4045.hostgator.com:2083"
ftp_host = "ftp.example.com"
ftp_user = "vikt@example.com"
ftp_port = 21
public_html_path = "/home/vikt/public_html/example.com/"

[analytics]
# v18.D — written by `new bootstrap` when GA4 auto-create succeeds;
# v49.B — also by the CHECK_162 fixer (adopt from source / reuse /
# create in the LaMill Sites account). `ga4_id` is the measurement ID
# (`G-[A-Z0-9]{6,12}`). Since v49 (ADR-0029) lamill also owns the
# gtag block: CHECK_163 checks + injects it in site source with this
# ID committed, CHECK_164 checks the live site loads it. (Supersedes
# the v18 note that markup injection belonged to the SEO pipeline.)
ga4_id = "G-HP39MQPM2M"

[notes]
text = """
Free-form prose for transition states, deploy quirks, etc.
"""

[operator]
# Filled only on sites/portfolio/lamill.toml (the tool's own repo).
# Other sites omit this section.
expertise = ["SEO and programmatic content", "Python CLI tooling"]
workflow_preference = "builder"      # builder | writer | mixed
motivation_cadence  = "weekly"       # weekly | monthly | quarterly
verify_by_default = false            # v12 — flips `new validate --verify` default
```

**Defaults applied if section absent:**
- `[deploy]` required.
- `[hosting]` optional; required if `platform ∈ {hostgator, custom}`.
- `[analytics]` optional; bootstrap omits the block when GA4 auto-create
  is skipped (`--skip-ga4`, OAuth not configured, or Admin API failure).
- `[notes]`, `[operator]` optional.
- Operator-profile defaults when section/file is missing:
  `expertise=[]`, `workflow_preference="mixed"`,
  `motivation_cadence="monthly"`, `verify_by_default=false`.

Schema versioning: tolerant-on-read / strict-on-write (per `prd.md`
v10 Design notes — resolution 10.E). Tool reads v1 with fallback
defaults; never writes v1 once schema bumps.

**Backend section (v10 expansion, 2026-05-17):** scope extended
to include a `[backend]` block for non-JS-rendering server stacks
(DB + server framework + backend-hosting target). Schema details
land when the first such site exercises the slot.

#### Platform enum (v10.A)

| Value | Canonical config in repo | Notes |
|---|---|---|
| `cf-pages` | `wrangler.toml` / `wrangler.jsonc` | Cloudflare Pages |
| `cf-workers` | `wrangler.jsonc` | Cloudflare Workers (server mode) |
| `vercel` | `vercel.json` (optional) | Vercel auto-deploy from Git |
| `netlify` | `netlify.toml` | Netlify auto-deploy |
| `github-pages` | (none — GH-side config) | Static via repo settings |
| `hostgator` | (none) | Shared hosting; requires `[hosting]` |
| `custom` | (none) | VPS / dedicated / unusual; requires `[hosting]` |
| `none` | (none) | CLI / library / scratch project (not deployed) |

#### `~/.config/portfolio/config.toml`

Tool-local config. Currently holds `[git] ignore_repos` (list of repo
names excluded from `fleet check`).

### Snapshot schemas

#### `data/seo/<YYYY-MM-DD>.json`

Per-fleet-domain SEO probe results: live HTTP probe (robots, sitemap,
OG, JSON-LD, favicon, response shape), GSC totals (28-day window),
CrUX field-data (LCP/INP/CLS where available).

#### `data/checks/<YYYY-MM-DD>.json`

Site-classification snapshot: domain → category mapping
(`live-site` / `forwarder` / `parked` / `archived` / ...). Drives
the `--scope` filter on every fleet command.

#### `data/gsc/<YYYY-MM-DD>.json`

Google Search Console totals + per-domain query/page slices.
Authoritative ranking source where it has data (Google's actual
search corpus).

#### `data/serp/<YYYY-MM-DD>/clusters/<cluster-hash>.json`

Research-cluster snapshot. Cumulative shape across v8.D (cluster +
gates), v8.I (primary pass), v12.E (audit + reconciliation), v12.F
(costs). All fields are additive — old readers ignore unknown keys,
new readers tolerate missing keys (snapshots pre-dating a phase
don't carry that phase's fields).

```json
{
  "topic":              "<operator-supplied topic>",
  "cluster_queries":    ["..."],
  "per_query_results":  [ /* SerpAPI raw — top-10 organic + features */ ],
  "from_cache":         false,
  "fetched_at":         "2026-05-19T07:02:23+00:00",

  /* v8.D Phase 2 — mechanical gates + verdict */
  "gates": {
    "gate_1_market":  { "status": "PASS" /* ... */ },
    "gate_2_serp":    { /* ... */ },
    "gate_3_moat":    { /* ... */ }
  },
  "operator_fit":             { /* ... */ },
  "verdict":                  "GO",       /* mechanical verdict */
  "suggested_reductions":     [],
  "moat_required":            false,
  "moat_provided":            null,

  /* v8.I — primary interpretive pass (Claude CLI) */
  "primary_verdict": {
    "verdict":               "NICHE-DOWN",
    "confidence":            "MEDIUM",
    "reasoning":             "...",
    "moat_required":         true,
    "moat_prompt":           "...",
    "reductions":            ["..."],
    "operator_fit_warnings": ["..."],
    "blind_spot_self_report":"..."
  },
  "primary_pass_meta": {
    "prompt_version":  "v1",            /* matches niche_evaluation_v1.md */
    "model_id":        "claude-cli",
    "rendered_prompt": "<full text sent>",
    "cost_usd":        0.0423,
    "duration_s":      5.2
  },

  /* v12.E — adversarial audit pass (OpenAI; optional, --verify-gated) */
  "audit": {
    "agreement_level":           "partial",        /* full | partial | disagree */
    "confidence":                "MEDIUM",         /* audit's own confidence */
    "specific_concerns":         ["..."],
    "counter_verdict_token":     "",               /* only on disagree */
    "counter_verdict_reasoning": "",
    "audit_self_check":          "..."
  },
  "audit_pass_meta": {
    "prompt_version":  "v1",            /* matches adversarial_audit_v1.md */
    "model_id":        "gpt-4o",
    "rendered_prompt": "<full text sent>",
    "cost_usd":        0.0120,
    "duration_s":      8.4
  },

  /* v12.D + v12.E — reconciliation (computed; no LLM call) */
  "reconciliation": {
    "final_verdict":    "NICHE-DOWN",   /* GO | NICHE-DOWN | NO-GO | REVIEW_REQUIRED */
    "final_confidence": "LOW",
    "caveats":          ["..."]         /* populated on partial + disagree */
  },

  /* v12.F — rolled-up LLM cost ledger */
  "costs": {
    "primary_usd": 0.0423,
    "audit_usd":   0.0120,
    "total_usd":   0.0543,
    "currency":    "USD"
  }
}
```

**Forward / backward compat.** The schema has no embedded `"schema":
"vN.X"` field; consumers tolerate the additive evolution by checking
`field in payload` before reading. Snapshots from before any phase
shipped simply lack that phase's keys; the renderer skips the
corresponding section.

**Audit-failure semantics.** When `--verify` is set but the audit
pass throws `AuditPassError` (network error / parse failure /
unexpected response shape), the wiring logs a yellow warning and
returns without populating `audit` / `audit_pass_meta` /
`reconciliation`. Primary verdict + `primary_pass_meta` + (partial)
`costs` are still valid signal — the operator gets the primary's
read; only the second opinion is missing.

#### `data/hosting/<YYYY-MM-DD>.json` (v11.A — planned)

```json
{
  "schema": "hosting-v1",
  "fetched_at": "2026-05-15T...",
  "providers_walked": ["vercel", "cloudflare-pages"],
  "scope": "live-site",
  "rows": [
    {
      "domain": "calcengine.site",
      "provider": "vercel",
      "project_slug": "calcengine-site",
      "project_id": "prj_abc123",
      "latest_deploy_status": "READY",
      "latest_deploy_at": "2026-05-15T09:44:00+00:00",
      "last_successful_deploy_at": "2026-05-15T09:44:00+00:00",
      "consecutive_failures": 0,
      "provider_conflict": false,
      "error": null,
      "notes": []
    }
  ]
}
```

Status glyph is **derived at render time**, not stored on disk
(cheaper to update rendering than migrate snapshots). Rules:

| Glyph | Condition |
|---|---|
| `✓` | `latest_deploy_status == "READY"` AND `latest_deploy_at` within `RECENT_DAYS` (30) |
| `⚠` | `latest_deploy_status == "ERROR"` AND `last_successful_deploy_at` non-null AND within 30d |
| `✗` | `latest_deploy_status == "ERROR"` AND no successful deploy in last 30d (or never) |
| `💤` | `latest_deploy_at` older than `STALE_DAYS` (90), regardless of status |
| `—` | `provider is None` |
| `?` | walker `error` populated (token, rate-limit, 5xx) |

`BUILDING` and `CANCELED` render as `⏳` / `⊘` with the deploy
timestamp; skipped from rollup counts.

### Data model

#### `project seo --all` (v45.E)

`project seo` samples by default — `--top 10` URL Inspections and a
20-URL render probe (`seo_diagnose._RENDER_PROBE_CAP`) — because each
inspected URL is one GSC round-trip against a daily quota
(`project_seo_diagnostics.URL_INSPECTION_DAILY_QUOTA` = 200) and each
render probe is one HTTP fetch. `--all` lifts **both** caps together; a
half-lifted cap would report "all" while still sampling.

The no-cap value is `None`, threaded through
`gsc_recrawl.fetch_sitemap_urls(limit=None)` →
`fetch_coverage_details(top_n=None)` → `build_diagnostics(top_n=None)`
and `seo_diagnose.gather_seo_diagnosis(render_probe_cap=None)`. Python's
`urls[:None]` is already the whole list, so only the `len(urls) < limit`
guards needed a branch. Every default is unchanged, so no existing
caller shifts behavior.

**The cap is opted out of, not removed.** `cli._confirm_all_scope`
sizes the run off the live sitemap before any probe runs, prints the
cost (URL count, share of the daily quota, render-probe count), and
confirms above `_ALL_CONFIRM_THRESHOLD` (50); `--yes` skips the prompt.
Declining returns `None` and the caller falls back to the capped view
rather than aborting — a declined confirm still renders something
useful. An unreachable or empty sitemap proceeds uncapped behind a `↷`
rather than raising: sizing is advisory.

**Cache reuse is scope-aware.** The 24h `gsc_detail_cache` snapshot was
originally qualified on freshness alone, which let `--all` reuse a
snapshot built at `--top 10` — the run paid for a full render probe and
then rendered ten coverage rows. An uncapped request now reuses a
snapshot only when `len(coverage) >= expected_urls`, and never when
`expected_urls` is 0 (sizing failed, so coverage can't be proven).
Capped requests are unaffected.

**Progress is load-bearing here.** A 116-URL run is ~116 GSC round-trips
plus ~116 render fetches and exceeded 10 minutes silently on the first
live attempt. Both loops take a `progress_callback(done, total, item)`,
driven from the CLI by `console.spinner_counter` (the v33.L hook
pattern) with a `✓ inspected N URL(s) in Ns` line after each. Capped
runs skip the spinner — ten calls don't need one.

#### `project seo --deep` (v51)

Indexing root-cause diagnostic, read-only (no fixes, indexing requests,
sitemap submits or monitoring). `cli._run_seo_deep` runs five steps, one
`✓ / ↷ / ✗` line each (stderr under `--json`, so stdout stays JSON):

1. **Preflight** — `seo_deep.open_gsc` (BUG-104 `gsc_preflight`); failure →
   `✗ Preflight: Google Search Console — <cause + fix>`, exit 1.
2. **Crawl** — `crawl_site`: every sitemap URL + bounded BFS from `/`, raw
   HTML only (Googlebot's pre-render view).
3. **Inspect** — sized first (URLs, calls left after today's cache, share
   of the 2,000/day property quota); confirms above
   `_ALL_CONFIRM_THRESHOLD` (50) unless `--yes`; declining skips
   inspection and says so in the report. `sweep_inspections` (same-day
   cache, `--fresh`, budget, 429 stop, 550/min).
4. **Baselines** — `compare_with_baselines` (auto-pick or `--baseline`,
   HTTP-only, zero inspection quota).
5. **Report** — `build_report` → `derive_findings` + `url_statuses`;
   `data/seo_deep/<domain>/<UTC-date>.json` (`schema = "seo-deep-v1"`,
   atomic write); `--json` prints it, otherwise `render_seo_deep`.

`--deep` *replaces* the standard view rather than stacking on it: the
standard view's `--all` path would inspect every URL a second time.

**Findings.** Each rule reads observed data and emits nothing when its
input is missing. Tiers: `confirmed` (a fetched page or an API field says
so — robots/noindex/non-200/empty-shell/redirect/canonical/orphans, GSC
sitemap missing/mismatched/erroring, Google-vs-declared canonical),
`likely` (≥2 independent signals or a baseline contrast), `possible` (one
signal). Ranked tier → URLs affected → impact; the Fixes list re-sorts the
same findings by impact. **The URL Inspection `sitemap` field is not
evidence on its own**: it is empty even on indexed URLs of fully indexed
sc-domain properties (cottagefoodmap.com, verified 2026-11-16), so it
counts only when some URLs carry it and the unknown ones don't.

**Per-URL status** — `UrlStatus.discovery` = `indexed` / `crawled` (has a
last-crawl time) / `known` / `unknown` / `not-inspected`, plus coverage
meaning (`seo_diagnose.coverage_text`), referring-URL count, Google vs
declared canonical, HTTP, redirects, canonical kind, noindex, robots,
click depth, inbound links, words. The human view lists non-indexed URLs
(≤200); the JSON has all.

**Shared wording (BUG-099).** `seo_diagnose.COVERAGE_TEXT` maps every
coverage token to (meaning, next action); `compute_state` Blockers and the
`--deep` report both read it. v36.E (BUG-095) extends this table rather
than adding a second one.

#### `Domain`

Per-row entry in `data/portfolio.json`. Fields: `name`,
`registrar` (godaddy/namecheap/porkbun/**other**), `category`,
`expires`, `status`, `value`, plus optional `launched`,
`gsc_property`, `notes`. Cross-source drift detected by `fleet drift`.

**`owner` (v45.B).** Who holds the *domain*. `"lamill"`
(`data.OWNER_SELF`) = one of the operator's own sites; any other string
names an agency client who owns only the domain while the operator runs
code, deploy, hosting, CF, GSC, GA4 and GitHub under their own accounts.
`Domain.is_client` is the derived predicate.

Backward-compatible in both directions, so `PORTFOLIO_SCHEMA_VERSION`
1→2 is documentary rather than a migration: `_domain_to_jsonable` is
`asdict()` (the field serializes with no call-site change) and
`_domain_from_jsonable` funnels the raw value through
`data.normalize_owner()`, which maps `None`, blank, whitespace-only and
any non-string to `OWNER_SELF` and **never raises** — a missing `owner`
must never fail or crash a CLI (operator rule, 2026-09-08). Every read
path uses that helper rather than touching `r["owner"]`. Nothing reads
`schema_version` today.

**Sources → `owner` (v45.D).** Rows from the three registrar CSVs are
self-owned by dataclass default. Client rows come from
`data/domains/clients.csv` (below) and carry the client's name.

#### Registrar-truth gaps on client domains (v45.F)

The operator holds no registrar credential for a client's account, so two
fields have no registrar source: `auto_renew` (genuinely unknown —
rendered `unknown (client)` in `fleet domains --expiring`, since a blank
cell reads as "off") and `expires`.

**Expiry is fetched, not suppressed.** `availability.rdap_expiry_date()`
reads the RDAP `expiration` event via the shared `_rdap_event_date()`
helper that also backs `rdap_creation_date()` — no credential needed.
`fleet sync --refresh-rdap` fills `expires` for `owner != OWNER_SELF`
domains only, leaving registrar truth authoritative for the operator's
own, and **re-fetches on every run**: unlike `domain_created`, expiry
moves on renewal, and a stale value defeats the signal.

`fleet focus` keeps the ⚠️ expiry signal at `_RANK_RED` for client
domains and changes only the action line
(`→ client-owned (<name>) — ask them to renew`), via the new
`domain_owners=` argument to `build_focus_list`. Callers that omit it
are unchanged. Suppressing the signal would blind the highest-
consequence failure in model (A): a client letting the domain lapse
kills the site, and the operator carries the blame.

#### `data/domains/clients.csv` — the fourth sync source (v45.D)

Operator-authored roster of client-owned domains. Columns:
`domain,owner,category,contact_name,contact_email` — `domain` (alias
`name`) required, the rest optional. The contact columns are v45.H;
`append_client_row()` preserves any extra column the operator adds by
hand, and the reader ignores columns it doesn't know.

**`lamill.toml [client]` (v45.H).** The client's business context —
`business_name`, `service_area`, `wants`, `deadline` (free text), `notes`
— lives in the site's own `lamill.toml`, written once by `new bootstrap
--owner <client>` via `lamill_toml_edit.set_table` (byte-preserving,
ADR-0018). Additive-optional (ADR-0017): the parser ignores the table,
nothing warns on its absence, and there is no consumer yet beyond agents
reading the file.

**Why a source and not a preserve-exception.** `cleanup()` rebuilds
`portfolio.json` from its sources on every `fleet sync` and carries
forward only `launched`/`domain_created`, so any row without a backing
source is deleted on the next run. Client domains appear in no registrar
export, so they are made a source — `_load_from_registrars()` reads the
roster after the three CSVs and `_merge_clients()` folds it in. A roster
entry matching an existing registrar row (the operator registered the
domain on the client's behalf) does **not** override registrar truth: it
contributes `owner`, plus `category` when the registrar row has none.

**Roster holds declarations only; everything else stays derived** —
`registrar` = `REGISTRAR_OTHER` (no operator credential covers a
client's registrar account), `expires`/`domain_created` from RDAP,
`launched` from first-commit inference. Derived truth is never written
back, which is what keeps the file readable at a glance.
`_apply_classification` skips any domain whose `category` a source
already supplied.

The reader is best-effort by design: an absent, unreadable, or malformed
file yields `[]` rather than an exception.

**Writer:** `data.append_client_row()` — atomic, idempotent, creates the
file with its header when absent, and returns `"skipped"` for a
self-owned or blank domain. Driven by `new bootstrap --owner "<client>"`
(`bootstrap_cli._resolve_inventory_inputs` → action `append-client`),
which short-circuits *before* the registrar prompts — a client's
registrar isn't the operator's to record. Since v45.G a client `--owner`
also implies `--force`, skipping the owned-domains pre-flight (a client
domain is never in the registrar inventory). That path deliberately does
not reuse `append_domain_row()`, which writes into `portfolio.json` and
would be rebuilt away on the next sync.

#### `CheckResult` (`checks/result.py`)

```python
@dataclass
class CheckResult:
    id: str               # CHECK_NNN
    status: str           # pass | fail | skip
    title: str
    category: str         # scaffold | git | stack | deploy | seo | content
    severity: str         # error | warn | info
    message: str
    details: dict = field(default_factory=dict)
```

#### `LamillToml` (v10.A — `src/portfolio/lamill_toml.py`)

Dataclasses (parser + dataclass shape shipped with v10.A's first
slice; `write()` + `infer_from_existing_configs()` arrive in
subsequent slices):

```python
@dataclass
class DeployBlock:
    platform: str
    account: str | None = None
    production_branch: str = "main"
    auto_deploy: bool | None = None  # None → effective default by platform
    custom_domains: list[str] = field(default_factory=list)

    def effective_auto_deploy(self) -> bool: ...
        # True for cf-pages / vercel / netlify / github-pages;
        # False for the rest. Explicit value in the file wins.

@dataclass
class HostingBlock:
    cpanel_user: str | None = None
    cpanel_url: str | None = None
    ftp_host: str | None = None
    ftp_user: str | None = None
    ftp_port: int | None = None
    public_html_path: str | None = None
    # v11.N — local path inside the project dir to upload from.
    # Default `dist/` matches CF-Pages / Vite convention. Raw-PHP
    # operators set `"."`; serializer omits when default for
    # round-trip determinism.
    deploy_source: str = "dist/"

@dataclass
class BackendBlock:
    db: str = "none"          # postgres | sqlite | duckdb | redis | none
    framework: str = "none"   # go-fiber | fastapi | express |
                              # node-bare | rust-axum | none
    hosting: str = "none"     # fly.io | managed-provider | none

@dataclass
class LamillToml:
    deploy: DeployBlock
    schema: str = "lamill-toml-v1"
    hosting: HostingBlock | None = None
    backend: BackendBlock | None = None
    notes: str | None = None
```

Module API:

```python
class ParseError(Exception): ...

def load(repo_path: Path) -> LamillToml | None: ...
def write(repo_path: Path, payload: LamillToml) -> None: ...
def infer_from_existing_configs(repo_path: Path) -> DeployBlock | None: ...
def detect_platform_signals(repo_path: Path) -> dict[str, bool]: ...
```

`load()` returns `None` if `<repo_path>/lamill.toml` doesn't exist;
raises `ParseError` on TOML syntax errors, missing required fields
(`[deploy]`, `platform`), invalid enum values (`platform` not in
`PLATFORM_VALUES`; backend fields not in their enum tuples), wrong
types (`auto_deploy` non-bool, `custom_domains` non-list, etc.), or
missing `[hosting]` when `platform ∈ {hostgator, custom}`. The
`[operator]` section is silently ignored — owned by
`operator_profile.py`.

`write()` is atomic (tmpfile + `shutil.move`); `production_branch`
is always written, other None/empty fields are omitted; `[hosting]`
/ `[backend]` / `[notes]` blocks only appear when the corresponding
`LamillToml` field is non-None. Round-trip determinism: `write →
load → write` produces byte-identical output.

`infer_from_existing_configs()` returns a `DeployBlock | None` from
filesystem markers. Detection rules:

| Marker | Inferred platform |
|---|---|
| `wrangler.jsonc` or `wrangler.toml` with `pages_build_output_dir` | `cf-pages` |
| `wrangler.jsonc` or `wrangler.toml` without `pages_build_output_dir` | `cf-workers` |
| `vercel.json` present | `vercel` |
| `netlify.toml` present | `netlify` |

Returns `None` when zero markers match OR when multiple platforms
conflict (the drift case — e.g. `wrangler.jsonc + vercel.json`
co-existing). `detect_platform_signals()` returns the underlying
per-platform presence dict so the migration command (later v10.A
slice) can differentiate "no signals" (manual entry required) from
"multiple signals" (manual review required).

Format: TOML via stdlib `tomllib`. Round-trip write via `tomli-w`
(small dep, no transitive deps). **No comment preservation on
round-trip** — accepted; operator edits go through `$EDITOR`, which
doesn't pass through the writer.

#### `HostingRow` (v11.A — `src/portfolio/hosting.py`)

```python
@dataclass
class HostingRow:
    """One domain's deploy state across Vercel + CF Pages + HostGator."""
    domain: str
    provider: str | None              # "vercel" | "cloudflare-pages" | "hostgator" | None
    project_slug: str | None
    project_id: str | None
    latest_deploy_status: str | None  # READY | ERROR | BUILDING | CANCELED | None for HG
    latest_deploy_at: str | None      # ISO 8601 UTC (None for HG — no build pipeline)
    last_successful_deploy_at: str | None
    consecutive_failures: int = 0
    provider_conflict: bool = False
    error: str | None = None
    notes: list[str] = field(default_factory=list)
    # HG-specific optional fields (None for non-HG rows). Typed
    # explicitly rather than nested in an `extra: dict` blob per
    # resolution 11.M — matches every other dataclass in the codebase.
    hg_account_id: str | None = None   # "gator3164" / "gator4216"
    disk_used_mb: int | None = None
    wp_version: str | None = None      # `None` if not a WordPress install
    install_path: str | None = None    # absolute path on cPanel host
```

#### `HgDeployRow` (v11.N — `src/portfolio/hosting.py`)

```python
@dataclass
class HgDeployRow:
    """One row of the `new deploy <hg-domain>` report (single-row
    per invocation — ADR-0011's per-site allowlist)."""
    domain: str
    hg_account_id: str
    public_html_path: str | None = None
    deploy_source: str | None = None
    # Verb describing the deploy's intent / outcome:
    #   would_deploy / deployed     — dry-run vs apply, happy path
    #   skipped_wp                  — wp_version set on snapshot row
    #   skipped_no_source           — sites/<domain>/<deploy_source>/
    #                                 missing or empty
    #   skipped_no_path             — lamill.toml missing
    #                                 [hosting].public_html_path
    #   failed                      — UAPI call failed mid-flight
    action: str = ""
    file_count: int = 0
    total_bytes: int = 0
    error: str | None = None
    notes: str | None = None
```

#### `ParsedVerdict` / `ParsedAudit` / reconciliation result

Defined in `interpretive_pass.py` and `audit_pass.py`. Field shape
mirrors the markdown prompt headers (`verdict`, `confidence`,
`reasoning`, `moat_required`, `moat_prompt`, `reductions`,
`operator_fit_warnings`, `blind_spot_self_report` on the primary;
`agreement_level`, `confidence`, `specific_concerns`,
`counter_verdict`, `audit_self_check` on the audit). Parser splits
on `### <header>` boundaries; required sections raise on missing,
optional sections default empty.

## 5. CLI / UX design

### Scope-first verb model (post-v7.A)

Four top-level namespaces:

```
lamill
├── project    # ops on one project
├── fleet      # cross-portfolio ops
├── new        # create work (suggest / bootstrap / deploy / research)
└── settings   # config + debug (catalog / gsc / apikeys)
```

Daily-ops users see the first three. "Everything else" lives under
`settings`. See `docs/CLAUDE.md § v7.A` for the full rename map and
phased rollout — three slices under `v7.A`: additive paths, then
deprecation aliases, then cleanup.

### Standard flags

| Flag | Semantics |
|---|---|
| `--json` | Emit machine-readable JSON instead of the rich table |
| `--refresh` | Force re-fetch / re-walk, overwrite snapshot |
| `--only <X>` | Single-domain probe (bypasses snapshot) |
| `--scope wip\|all\|live-site\|forwarder` | Scope filter on fleet commands |
| `--apply` | Required for write surfaces — default is dry-run |
| `--yes` | Skip interactive confirmations |
| `--non-interactive` | Refuse prompts; fail if a required field is missing |

### Output conventions

- Rich tables with emoji status (✓ / ⚠ / ✗ / 💤 / — / ⏳ / ⊘ / ?).
- Color via `rich` (`[green]ok[/]`, `[yellow]warn[/]`, `[red]fail[/]`).
- Footer rollup counts after every fleet table.
- Snapshot path printed: `Snapshot: data/<layer>/<YYYY-MM-DD>.json`.
- Cache-age note when reading from cache:
  `Reading data/<layer>/<date>.json (Xh old · use --refresh to re-fetch)`.
- **Long opaque-subprocess progress feed (v15.T).** When a verb blocks
  on a single fully-buffered `claude` subprocess (`run_claude` →
  `subprocess.run(capture_output=True)` — nothing reaches the terminal
  until it exits), wrap the call in a `rich` `console.status` spinner
  driven by a daemon thread that polls the output dirs for files modified
  since the run start and reports a live tally:
  `⠋ Porting mspproof.com… 1m24s · 7 files written · pages 3 · components 4 · public 0`.
  Presentation-only (the subprocess primitive stays untouched); gated on
  `console.is_terminal` so piped/CI output degrades to a `nullcontext`
  no-op; thread torn down via a `threading.Event` + `join` in a `finally`.
  First applied to `project translate` (the v15.M port verb), whose
  spend/duration are still only known post-exit — a live cost readout
  would need the streaming `--output-format stream-json` path (deferred).

### Write-surface confirmation gates

Both write surfaces follow the same pattern:

1. Run a dry-run pass that prints a summary of every planned write.
2. Wait for explicit confirmation (`--yes` to skip).
3. Execute writes atomically (per-file tmpfile + rename).

`new deploy` follows a similar pattern for GitHub repo + CF Pages
project creation (not a project-dir write, but irreversible).

**`project delegate` is exempt (v33.J).** It mutates a working tree, but
its output is an *uncommitted diff the operator reviews before committing*
— so a pre-run confirmation guards nothing the review doesn't. Its safety is
the sandbox + supervisor + verify gate + uncommitted-review stop (ADR-0023),
not a prompt. It therefore runs without confirming; `--yes`/`-y` is kept as
an accepted no-op for compatibility.

### Projected CLI surface (current + planned)

Full command tree at the end of v14, with shipped nodes marked ✅
and planned nodes labeled with the phase that introduces them.
**v14.B (2026-05-20) was the most recent CLI restructure** — renamed
several verbs and deleted the `fleet info` subgroup; supersedes the
v7.A locked target shape in `docs/CLAUDE.md`.

```
lamill
├── project                                          # ops on one project
│   ├── check <name>                                 ✅ v7.A
│   ├── fix <name>                                   ✅ v6.D
│   ├── seo <name>                                   ✅ v7.A (+ v13.B GSC diagnostics; v51 `--deep [--fresh] [--baseline D] [--json]`)
│   ├── code <name>                                  ✅ v53 — live Claude session in a per-site container; short names (`calcengine`) when unambiguous
│   ├── todos <name>                                 ✅ v27.D — read [[todo]] table
│   ├── diagnose <name>                              ✅ v7.F
│   ├── version <name>                               ⏳ v15.B — read local
│   │                                                          version.json
│   └── deploy-status <name>                         ⏳ v15.C — HEAD vs deployed
│                                                              SHA (or fold into
│                                                              `diagnose`?)
│
├── fleet                                            # cross-portfolio ops
│   ├── focus                                        ✅ v7.D
│   ├── todos [--priority] [--status]                ✅ v27.D — fleetwide worklist
│   ├── domains [--summary [--verbose]]              ✅ v5.G; flag-overload v14.B
│   │           [--expiring N]                                 (was `fleet info
│   │                                                          summary/expiring`)
│   ├── seo                                          ✅ v5.D
│   ├── hosting [--refresh] [--only DOMAIN]          ✅ v11.A — unified 4-provider
│   │           [--provider {vercel|cf-pages|                  walker (Vercel + CF
│   │                       cf-workers|hostgator}]             Pages + Workers + HG)
│   │           [--apply-declarations [--dry-run]]
│   ├── check                                        ✅ v5.B
│   ├── fix                                          ✅ v6.G
│   ├── drift                                        ✅ v6.A
│   ├── ga [--apply] [--yes] [--only DOMAIN]         ✅ v49.E — GA4 rollout:
│   │      [--switch-old]                                     ensure property → tag
│   │                                                         → build gate → commit
│   │                                                         + push → live check;
│   │                                                         --switch-old v49.F
│   ├── repos [--add-deploy-declarations]            ✅ v7.E (flag in v10.C)
│   ├── dashboard                                    ✅ v7.B
│   └── sync [--refresh-rdap]                        ✅ v7.A; renamed v14.B
│                                                                (was `fleet info
│                                                                cleanup`)
│
├── new                                              # create work
│   ├── validate <topic> [--verify] [...]            ✅ v8.D; renamed v14.B
│   │                                                              (was `new research`)
│   ├── domain <topic>                               ✅ v2.A; renamed v14.B
│   │                                                              (was `new suggest`)
│   ├── trends <topic>                               ✅ v19.B
│   │           [-t {7d|30d|90d|12m|5y|all}]                    (Google Trends via
│   │           [-r REGION] [--json] [--refresh]                 pytrends; 24h cache)
│   ├── bootstrap                                    ✅ v3.A
│   │                                                              (writes lamill.toml
│   │                                                              in v10.C; hello@
│   │                                                              footer link v50.G)
│   └── deploy <name>                                ✅ v3.C → v11.M polymorphic
│                                                              (reads lamill.toml,
│                                                              dispatches CF Pages /
│                                                              Workers / Vercel /
│                                                              HostGator; step 6.8
│                                                              email routing v50.G)
│
└── settings                                         # setup / debug
    ├── catalog {list, describe, run}                ✅ v7.A
    ├── gsc {auth, recrawl, status, submit-sitemap}  ✅ v7.A (recrawl post-v7.A; submit-sitemap v41.A)
    ├── ga4 {auth}                                   ✅ v18.C
    ├── apikeys {list, set, delete}                  ✅ v7.A
    ├── operator {show}                              ✅ v8.D
    ├── cloudflare {token, status, check-token}      ✅ v7.H, check-token v25.D
    ├── serpapi-quota {show, sync}                   ✅ v8.D
    └── deploy                                       ✅ v10.B; renamed v14.B
        ├── set <name> <platform>                                  (was `settings
        ├── show <name>                                            project set-deploy
        └── set-launched <name> <date>                             / show-deploy /
                                                                   set-launched`)
```

#### Net additions by phase (recent + planned)

| Phase | New CLI surface |
|---|---|
| v10.B | Original `settings project {set-deploy, show-deploy, set-launched}` — all renamed in v14.B (see above). |
| v10.C | `fleet repos --add-deploy-declarations` flag · `new bootstrap` writes `lamill.toml` (no surface change) |
| v10.D-E | None (validation + drift detection — uses existing CLIs) |
| v11.A | `fleet hosting` — unified Vercel + CF Pages + Workers + HostGator walker (absorbed v10.F + v10.G). |
| v11.M | `new deploy <domain>` becomes polymorphic — reads `lamill.toml [deploy].platform`, dispatches CF Pages (v3.C) / CF Workers / Vercel / HostGator. |
| v12.B-G | `new validate --verify` / `--no-verify` / `--audit-model <id>` / `--invalidate {none, interpretive, audit, all}` flags (no new node) |
| v13.B | `project seo <domain>` gains the GSC-diagnostics default block (sitemaps + coverage + hints). |
| **v14.B** | **Hard-cutover CLI rename — see tree above. No new functionality; reshape only.** |
| v15.B | `project hosting <domain>` (new verb) + drop `fleet hosting --only` flag (hard cutover, matches v14.B precedent). Restores `project X ↔ fleet X` symmetry. |
| v15.C | `has-version-stamp` conformance check (no new verb; build artifact convention). |
| v15.D | `deploy-fresh` conformance check + 📋 Freshness section in `project hosting <domain>`. |
| v15.E | `Last build` column on `fleet hosting` + 🔧 Build section on `project hosting <domain>` (folds into existing `_fleet_hosting_impl` walker — no new platform-API infra). |
| v15.F | `fleet sync --refresh` (live Porkbun pull) + `--watch` (filesystem watcher) flags (no new node). |
| v15.G | Kickoff doc-only (extends v15 tier with G-J; locks decisions captured in ADR-0012 + ADR-0013). |
| v15.H | Bootstrap stack normalization (no new CLI verb — internal `bootstrap.py` translation hook on `--git-url` path; ADR-0013). |
| v15.I | **`new deploy <domain>` end-to-end automation (no `wrangler deploy`; git-integrated CF Pages-API; ADR-0012).** Unified `_deploy_cf_unified()` orchestrator replaces `_deploy_cf_pages_v3c` + `_deploy_cf_workers`. New `--yes` flag on `new deploy` for auto-confirming NS updates. Bootstrap default platform flips `cf-pages` → `cf-workers`. |
| v15.J | Docs-sync wrap (no CLI surface change). |
| v16.C | URL Inspection API wrapper + binary check_NNN (`project check` fails when URL not indexed). |
| v16.D | Fleet-level GSC rollup — new `fleet dashboard` columns (Coverage % / Crawl errors / W/w imp Δ / Page-2 opp count) + `fleet seo --detail` mode for fleet-aggregated top queries / top pages. |
| v18.B | `new bootstrap --ga4 G-XXXXXX` flag · `project fix` gains `inject-ga4` remediation. |
| v19.B | `lamill trends <topic>` (standalone test invocation; later composes into `new validate`). |
| v24.A-D | `new deploy` Step 9 GSC auto-register (verify + add property + submit sitemap) · `--skip-gsc` flag · `gsc_admin.py` httpx-direct client · OAuth scope bump (operator runs `lamill settings gsc auth --force` once). |
| v25.A | Kickoff doc-only — locks 9 decisions (ADR-0014: multi-method GSC verification + per-zone DNS:Edit probe). |
| v25.B | `new deploy` Step 3.5 zone-level DNS:Edit pre-flight probe (catches dropaudit.co failure pattern at cheapest moment). |
| v25.C | `new deploy` Step 9 multi-method GSC verification (FILE first via `public/google<token>.html` commit+push+poll; DNS_TXT fallback for projects without `public/`). FILE method requires no `DNS:Edit` — sidesteps the entire token-scope failure mode. |
| v25.D | `lamill settings cloudflare check-token` — comprehensive per-account + per-zone diagnostic with operator-facing fix block. GSC 403 error-body parsing — Step 9 hint text now distinguishes `insufficient_scope` / `service_disabled` (with GCP project URL) / `invalid_grant`. |
| v25.E | Docs sync wrap (this row + module index + deploy verb table). |
| v36.B | `project seo <domain>` becomes a problem-surfacing diagnostic (project-scoped — `fleet seo`/dashboard grade unchanged). New `seo_diagnose.py`: `compute_state` (State = healthy/unproven/**blocked**; a 0-impression site with a not-indexed homepage is never green), `read_index_insights` (surfaces the cached `v16c_inspections` "Crawled – not indexed" headline), `audit_sitemap` (robots→redirect→recurse `<sitemapindex>`, honest count/submitted/reachable/thinness; kills the false "unreachable"), `probe_render` (flags SSR-less empty shells). Renders a State line above the table + a prioritized **Blockers** section below (`render_seo_state_header`/`render_seo_blockers` in `research_render.py`). Heavy per-URL probes run only in this single-domain path. |
| v50.C–G | No new verb (ADR-0030). CHECK_165 `email-routing-ready` + CHECK_166 `email-footer-link` reach the operator through `project check/fix` and `fleet check/fix`; `project fix` / `fleet fix --apply` gain the container build check after source-editing fixers (v50.D); `new bootstrap` adds the `hello@` footer link and `new deploy` gains step 6.8 email routing (v50.G). |

#### Open CLI design questions

Resolve before the relevant phase ships.

1. **v15.C deploy-status placement.** Standalone `project
   deploy-status <name>` vs fold the HEAD-vs-deployed check into
   the existing `project diagnose <name>` 5-layer probe. The
   diagnose path is closer to the existing UX shape; standalone
   adds a discoverable verb. Defer until v15.C starts.

### `--verify` semantics (v12)

`lamill new validate <topic>`:
- Default → primary only (Phase 4a). Cost ~$0.01-0.02/run.
- `--verify` → primary + audit + reconciliation (Phases 4a-c). Cost ~$0.05-0.10/run.
- `--no-verify` → primary only, even if `verify_by_default=true`.
- `--model <id>` → override primary; default `claude-sonnet-4-7`.
- `--audit-model <id>` → override audit; default `gpt-4o`.
  Same-model rejected with the correlated-blind-spot rationale.
- `--no-cache=interpretive` → re-run Phase 4a on cached SERP data.
- `--no-cache=audit` → re-run Phase 4b only.

## 6. External integrations

| Provider | Used for | Auth | Quirks |
|---|---|---|---|
| **OpenAI** | `new domain` brainstorm; `audit_pass` (v12) | `OPENAI_API_KEY` (Bearer) | 429 with `Retry-After` |
| **Anthropic (Claude CLI subprocess)** | `interpretive_pass` primary (v8); Tier 2 fixers (v6.E) | Operator's existing Claude subscription via local CLI | Different I/O shape from direct API; cost model per local subscription, not per-token |
| **Anthropic API** | Reserved — direct-API switch path for primary pass | `ANTHROPIC_API_KEY` (header `x-api-key` + `anthropic-version`) | Per-provider rate-limit dialect; not currently exercised |
| **Cloudflare — fleet walker** | v11.A `fleet hosting` walker — `/accounts/{id}/pages/projects`, `/workers/scripts`, `/workers/domains` | `CF_API_TOKEN` + `CF_ACCOUNT_ID` | Pagination on Pages projects list |
| **Cloudflare — zones** | v11/v15.I — `resolve_zone_id` (existing) · `ensure_zone` (v15.I; `POST /zones` for create) | `CF_API_TOKEN` + `CF_ACCOUNT_ID` | Zone create returns `name_servers` array for operator to set at registrar |
| **Cloudflare — Pages-API (v15.I unified deploy)** | `new deploy` for `platform ∈ {cf-pages, cf-workers}` per ADR-0012 — `POST /accounts/{id}/pages/projects` with `source.type=github` for git-integrated create · `GET /accounts/{id}/pages/projects/{name}` idempotency probe · `POST /accounts/{id}/pages/projects/{name}/domains` custom-domain attach (GET-then-POST, no documented idempotency) · `GET /accounts/{id}/pages/projects/{name}/deployments?per_page=1` for build poll (`latest_stage.status` ∈ {success, idle, active, failure, canceled}) | `CF_API_TOKEN` + `CF_ACCOUNT_ID` | **CF GitHub App** must be installed once per CF account at `https://dash.cloudflare.com/?to=/:account/workers-and-pages/create/connect-to-git` (one-time dashboard step; not API-automatable). Pipeline detects + surfaces clear error when missing. |
| **Vercel** | v11.A `fleet hosting` walker; v26.D domain/redirect config API (`vercel.py` — `find_project_by_domain` / `get_project_domain` / `add_domain_to_project` / `update_domain_redirect` / `verify_token`); `new deploy` Vercel path (v11.M) shells out to the `vercel` CLI (`vercel deploy --prod`) — **not** a REST deploy | `VERCEL_TOKEN` (Bearer) | Personal token sees only personal account; multi-team out of scope (`prd.md` v11 Design notes — 11.A). Deploy is CLI-dependent + low-coverage — see *Provider API coverage* below |
| **CrUX (Chrome UX Report)** | `seo_runtime` field data | `CRUX_API_KEY` | `no-data` for personal-portfolio-scale origins (expected; not a bug) |
| **SerpAPI** | `new validate` real SERP fetch | `SERPAPI_KEY` | Monthly quota tracked in `data/serp/_quota.json` |
| **Google Search Console** | `gsc.py` ranking + impressions; URL Inspection (v16.C); `gsc_admin.py` (v24.B) write client — `sites.add` / `sitemaps.submit` / Site Verification API (`getToken` + `webResource.insert`) for `new deploy` Step 9 GSC auto-registration | OAuth — scopes `webmasters` (write; bumped from `webmasters.readonly` in v24.B) + `siteverification` (added in v24.B) | 28-day rolling window for analytics; URL Inspection 2000/day quota; Site Verification API + sites.add require the v24.B scope bump (operator re-runs `lamill settings gsc auth --force` once) |
| **GitHub REST API** | v15.I — `POST /user/repos` repo create (primary path; Bearer auth via `GITHUB_TOKEN`); `GET /repos/{owner}/{repo}` idempotency probe; `gh` CLI fallback when `GITHUB_TOKEN` missing | `GITHUB_TOKEN` (Bearer; `Accept: application/vnd.github+json` + `X-GitHub-Api-Version`) | Personal-account repos via `/user/repos`; org repos via `/orgs/{org}/repos` (not currently exercised) |
| **Porkbun — availability** | `new domain` brainstorm — domain check + price | `PORKBUN_API_KEY` + `PORKBUN_SECRET_API_KEY` | `/domain/checkAvailability` returns 404 — uses `/pricing/get` + RDAP fallback instead |
| **Porkbun — registrar inventory** | v15.F — `fleet sync --refresh` — `POST /domain/listAll` | Same | Returns up to 1000 domains per page; pagination via `start` |
| **Porkbun — DNS (v15.I)** | `new deploy` — `POST /domain/getNs/{domain}` + `POST /domain/updateNs/{domain}` for NS read + push per ADR-0012's registrar-NS-automation step | Same | Idempotency NOT documented for `updateNs`; pipeline does GET-then-update-if-mismatch |
| **RDAP** | Availability fallback | Anonymous | Authoritative WHOIS replacement |

### Provider API coverage

How completely each provider's lifecycle is driven by API vs. CLI/manual
steps. Assessed 2026-05-30 while scoping cross-tool automation.

| Provider | Config / management | Deploy / write action | Verdict |
|---|---|---|---|
| **Cloudflare** | REST API (`cloudflare.py` — zones, DNS CRUD, token scope probe) | REST API end-to-end — Pages project create-with-git, custom-domain attach, trigger deployment, poll build status; **no CLI dependency** | **Fully API-driven** |
| **Vercel** | REST API (`vercel.py` — project/domain lookup, add-domain, redirect config) | `vercel` **CLI** subprocess (`vercel deploy --prod`, v11.M); relies on Vercel git-integration auto-build, not REST deployments API | **Partial** — API config, CLI deploy |
| **Porkbun** | REST API (NS read) | REST API (NS push — `getNs` / `updateNs`) | **API-driven** (registrar role) |
| **GoDaddy** | Management API (`godaddy.py` — list/detail, inventory refresh → `godaddy.csv`, NS read) | REST API (NS push — `get_nameservers` / `set_nameservers` via PUT `/v1/domains/{domain}`; `new deploy` step 4, symmetric with Porkbun) | **API-driven** (registrar role; v31) |
| **Namecheap** | — | Manual | **Not API-driven** (deferred; only registrar still manual after v31 brought GoDaddy onto the API) |

**Deferred — full-API Vercel deploy path.** The Vercel deploy is
CLI-driven (`vercel deploy --prod`), not REST like the Cloudflare path.
A fully-API Vercel deploy (drive the Vercel deployments API + build
status directly, drop the CLI binary dependency) is **not being built or
tested now** — Vercel is low-usage across the fleet, so the effort isn't
justified. The CLI path works for the rare Vercel deploy. We may add the
REST deploy path in the future when the need arises (more Vercel sites,
or a CI context where the `vercel` CLI binary isn't available).
**GoDaddy registrar-NS automation shipped in v31.C** (44 of 68 fleet
domains — not a minority); Namecheap stays manual-warn until it earns
the integration.

### Rate-limit handling

Each provider has its own dialect. Pattern (per the v12 audit-pass
design — rate-limit risk; see §10 below):

- **OpenAI**: `429` with `Retry-After` header → exponential backoff to a cap.
- **Anthropic API**: `429` with lowercase `retry-after` + their own
  rate-limit-tokens header → same pattern, different header names.
- **Cloudflare / Vercel**: 5xx + retry-after; sliding-window quotas.

The HTTP wrappers ride `httpx`. No central rate-limit abstraction yet
— each module handles its own. Per the v12 audit-pass design (§10
below — Research module risks), an `LLMClient` protocol is a
candidate refactor if a third LLM provider lands.

### Sitemap & GSC handling — learned

Hard-won notes on reading sitemaps + Google Search Console. Most of
this was paid for in real debugging (2026-06-15).

- **Sitemap XML namespace is opaque; tolerate variants.** The spec
  mandates `http://www.sitemaps.org/schemas/sitemap/0.9`, but
  generators vary — **TanStack Start emits the `https://` scheme**,
  which is a *different* XML namespace (exact-string compare, not
  URL-equivalence). Google parses both fine. lamill's parsers use the
  **`{*}` wildcard** namespace (matches http/https/none); never pin to
  the literal `{http://…}` or strict parsing reports 0 URLs on a
  healthy sitemap. (Drop bare-name fallbacks when using `{*}` — they
  double-count no-namespace docs.)
- **Sitemap *path* also varies by generator.** `@astrojs/sitemap`
  emits `/sitemap-index.xml`; TanStack Start emits `/sitemap.xml`.
  Resolve the real URL from the live `robots.txt` `Sitemap:` line
  (`gsc_admin.resolve_sitemap_url`, v32.G), never assume a path — an
  assumed `/sitemap.xml` on an Astro site hits the SPA catch-all and
  GSC reports a parse error.
- **GSC's own count is the source of truth for "did Google read it."**
  `gsc_admin.list_sitemaps(domain)` returns `contents:[{type,
  submitted, indexed}]` + `errors`/`warnings`/`isPending`/
  `lastDownloaded`. `submitted` = URLs Google parsed; `indexed` = how
  many it indexed (0 is normal for a young site — not a sitemap fault).
  When lamill's local parser and GSC disagree, GSC is right and the
  local parser is suspect.
- **Three duplicate sitemap parsers exist** (`_live.py`,
  `gsc_recrawl.py`, `indexnow.py` regex) — a DRY violation that let the
  same namespace bug live in two of them. Tracked for consolidation
  (see `docs/bugs.md` 2026-06-15, next bug-scrub).
- **`submit-sitemap` is idempotent; `--force` forces a re-fetch.**
  `lamill settings gsc submit-sitemap --site <d>` skips if already
  submitted (Google re-fetches on its own schedule); `--force`
  deletes-then-resubmits to make Google re-crawl after a content
  change (v41.A).

## 7. Stack baselines

### Portfolio itself

- **Python ≥3.11**, managed by [`uv`](https://docs.astral.sh/uv/).
- **typer** (CLI), **rich** (tables/output), **httpx** (HTTP),
  **tldextract** (domain parsing), **google-api-python-client** (GSC),
  **tomli-w** (planned, v10.A — for `lamill.toml` writer).
- Source layout: `src/portfolio/` (hatchling-packaged). Entry point:
  `portfolio.cli:app`.
- **Self-contained build** — does **NOT** use the central builder at
  `~/work/projects/builder/`. The central builder is geared toward
  web app stacks (React / Tauri / Expo); portfolio is a Python CLI
  with its own `Makefile` using `uv` directly.
- `portfolio` is excluded from `fleet check` by default
  (`[git] ignore_repos = ["portfolio"]`) — SEO/stack checks would all
  skip anyway and create noise.

### Sibling `sites/*` projects (per ADR-0008)

- **pnpm-only**. `package-lock.json` / `bun.lockb` / `yarn.lock` are
  conformance failures (CF Pages bun-detection trap was hit on
  Vite 5).
- **Vite ≥6**, **Astro ≥5** for web stacks.
- **Makefile forwards to parent** — every `sites/*` Makefile
  delegates to `~/work/projects/builder/`'s `Makefile` via
  `$(MAKE) -C ..` (CHECK_012). Build logic is centralized.
- Standard scaffolding required: `AI_AGENTS.md` (10 canonical
  sections per v9.A/v9.E), `README.md`, `.gitignore`, `docs/prd.md`,
  `docs/Prompts.md` (dated H2 entries), `Makefile` with `run`+`build`
  targets, `lamill.toml` declaring deploy target (v10.A).
- **Doc set written by `new bootstrap` (v55)** — the operator's
  `/project-init` structure (`~/.claude/commands/project-init.md`) minus
  `docs/decisions/` (sites don't use ADRs): `AI_AGENTS.md`, `README.md`,
  `.gitignore` (ignores `docs/handoff.md`), `docs/CLAUDE.md`, `docs/prd.md`,
  `docs/Prompts.md`, `docs/growth.md`, `docs/architecture.md` (layout +
  stack baselines filled per stack), `docs/shipping-history.md`,
  `docs/bugs.md`. All via `bootstrap.COMMON_FILES`, create-if-missing on
  imported repos; `_ensure_gitignore_entries` appends `docs/handoff.md` to an
  imported `.gitignore`. New sites only — existing sites are not backfilled
  (v55.A).

## 8. Module index

| Module | Purpose | Notable public API |
|---|---|---|
| `cli.py` | `typer` app — top-level commands + namespace wiring | `app` (entry point) |
| `project.py` | `project check` / `project fix` runner | `run_checks`, `apply_fixes` |
| `check.py` | Site classification (live-site / forwarder / parked / archived) | `classify_domain` |
| `data.py` | Multi-registrar CSV adapters + `portfolio.json` IO. **v45.B/D**: `owner` on `Domain` (+ `is_client`), `normalize_owner()` (never raises; blank/missing → `OWNER_SELF`), and the `clients.csv` fourth source (`_load_clients` / `_merge_clients` / `append_client_row`) | `load_inventory`, `rebuild_portfolio_json`, `normalize_owner`, `append_client_row`, `OWNER_SELF` |
| `bootstrap.py` | `new bootstrap <domain>` write surface. v55.B: `COMMON_FILES` covers the `/project-init` doc set (`_docs_architecture_md` / `_docs_shipping_history_md` / `_docs_bugs_md`); `_ensure_gitignore_entries` (`GITIGNORE_REQUIRED`) | `bootstrap_domain`, `_ensure_gitignore_entries` |
| `bootstrap.py` (v29.D) | After collecting the AI_AGENTS sections, calls `content_derive.derive_content(operator_inputs, api_key=)` and seeds `lamill.toml [content]` from the result (ADR-0019). The "Fill in [content]" starter todo is gated on `_content_blanks` (the 7 content fields minus optional `law`); a fully-derived block ships todo-free. `BootstrapResult.content_seeded` carries the seeded field names for the CLI summary. | `_bootstrap_inner`, `bootstrap_starter_todos` |
| `deploy.py` | `new deploy` (GitHub repo + CF Pages project) | `deploy_domain` |
| `suggest.py` | `new domain <topic>` Power 1 brainstorm | `suggest_domains` |
| `decide.py` | Validation-mode shortlist + decide | `mark_shortlist`, `decide_from_shortlist` |
| `availability.py` | RDAP + Porkbun availability + pricing | `check_availability` |
| `_httpapi.py` (v35.B) | Shared httpx lifecycle + transient/permanent error taxonomy for all provider clients (H4+H7 of the v35 register; ADR-0024). `managed_client(client, factory)` retires the per-module close-only-if-owned dance; `HttpApiError` ⊃ {`TransientHTTPError`, `PermanentHTTPError`} + `RETRYABLE_STATUSES` make the `↷`/`✗` color-code enforceable fleet-wide. Providers keep typed error classes, reparented onto the taxonomy. Adopted (v35.B): `godaddy`, `vercel`, `cloudflare`, `ga4_admin`, `gsc_admin`, `serp` (retryable set); opportunistic remainder (`gtrends`/`indexnow`/`porkbun_dns`) tracked under v35.G. | `managed_client`, `raise_for`, `status_is_transient`, `classify_status`, `transient_network_errors`, `HttpApiError`/`TransientHTTPError`/`PermanentHTTPError` |
| `cloudflare.py` | CF API client (Pages, Workers, DNS) — extended in v15.N (`probe_token_scopes` Read-side scope probe), v15.R (`purge_conflicting_root_records` DNS auto-cleanup), **v25.B `probe_zone_write_capability`** (per-zone DNS:Edit pre-flight via deliberately-invalid TTL=2 POST), **v25.D `diagnose_token`** (comprehensive token diagnostic — accounts × Pages/Workers/Settings, zones × DNS:Edit; powers `settings cloudflare check-token` CLI). | `walk_pages_projects`, `dns_lookup`, `probe_token_scopes`, `probe_zone_write_capability` → `ZoneWriteProbe`, `diagnose_token` → `TokenDiagnostic` |
| `godaddy.py` | v31.A | GoDaddy Management API client (httpx-direct, `sso-key <KEY>:<SECRET>` auth vs `api.godaddy.com`). `list_domains()` (GET `/v1/domains`, marker-paginated) + `get_domain()` (GET `/v1/domains/{domain}` → expires/status/nameServers/renewAuto); typed `GoDaddyError` (401/403 key hint, 429 rate-limit). Management API only (1+ domain threshold) — buying stays on Porkbun. `apikeys` gains `GODADDY_API_KEY`/`GODADDY_API_SECRET` + `_probe_godaddy`. **v31.B**: `fetch_inventory()` (active-only; the account carries years of cancelled domains) + `refresh_godaddy_csv()` merge-refresh (updates expiry/status/auto-renew/NS, preserves manual-only columns, adds/drops domains); `cli._do_godaddy_refresh()` runs in `fleet sync --refresh` beside `_do_porkbun_refresh`. **v31.C**: `get_nameservers()` (reuses `get_domain`, sorted/lowercased) + `set_nameservers()` (PUT `/v1/domains/{domain}` `{"nameServers": …}`, refuses empty list) power `new deploy` Step 4's GoDaddy NS branch — GET-then-compare (reuses `porkbun_dns.ns_matches`) → confirm → PUT, idempotent per ADR-0015. See ADR-0021 |
| `gsc.py` | GSC OAuth + queries + sync. **v24.B scope bump**: `SCOPES` changed from `["webmasters.readonly"]` to `["webmasters", "siteverification"]` so `gsc_admin.py`'s write helpers can use the same cached OAuth token; operator runs `lamill settings gsc auth --force` once to re-consent. **BUG-104:** tokens are written atomically (`write_token_atomic`, also used by `ga4_admin`); an unreadable token raises `MissingCredentialsError` with the re-auth command (`load_token`); `authenticate(interactive=False)` never opens a browser. | `gsc_auth`, `gsc_status`, `authenticate`, `query_with_dims`, `list_properties`, `write_token_atomic`, `load_token` |
| `gsc_recrawl.py` | Sitemap resubmit flow + per-URL inspection (powers v16.C `CHECK_147 url-indexed`). **v51.C:** `UrlInspection` gained optional `sitemaps`, `referring_urls`, `google_canonical`, `user_canonical`, `robots_txt_state`, `crawled_as` (fields the API always returned) + `http_status` on API errors (429 = quota); `pick_property` (sc-domain first) split out of `find_gsc_property`. `gsc-exchange-v1` payload unchanged. | `recrawl_property`, `inspect_one_url`, `pick_property` |
| `gsc_admin.py` (v24.B / v25.C / v25.D) | GSC + Site Verification API **write** client. httpx-direct (matches `ga4_admin.py` / `gh_repo.py`; not `googleapiclient.discovery.build`). Reuses `gsc.authenticate()` token — no separate credential file. Used by `new deploy` Step 9 (v24.C / v25.C) to register `sc-domain:<domain>` properties + submit sitemaps without dashboard clicks. **v25.C multi-method verification**: `get_verification_token(method=...)` + `verify_domain(method=...)` accept `method ∈ {"FILE", "DNS_TXT"}` (default FILE per ADR-0014); `write_verification_file(project_dir, token)` writes Google's HTML proof to `public/<token>`; `wait_for_verification_file_live(domain, token)` HEAD-polls (~180s budget). **v25.D `classify_403(error_body)`** parses Google's 403 JSON details to distinguish `insufficient_scope` (re-consent) vs `service_disabled` (enable API in GCP; surfaces consumer-project URL when available) vs `invalid_grant` (re-auth) vs `unknown`. Idempotent at every level (`list_sites` + `list_sitemaps` probes skip re-adding existing entries). Typed errors: `GSCAdminError` (non-2xx) + `VerificationFailedError` (propagation budget exhausted; method-aware hint text). | `get_verification_token`, `write_verification_file`, `wait_for_verification_file_live`, `verify_domain`, `add_site`, `submit_sitemap`, `list_sites`, `list_sitemaps`, `classify_403` |
| `email_routing.py` (v50.B) | Cloudflare Email Routing client: `hello@<site>` forwards to `hello@lamill.io` (or `lamill.toml [email] forward_to`). `inspect()` is a read-only snapshot (zone, MX, apex SPF, routing settings + status, rules, destination); `plan()` returns steps vs blockers; `ensure()` writes, then re-reads. Never touches a zone whose MX belongs to another provider, an SPF record lacking CF's include, or an existing rule that forwards elsewhere. CF rejects rules to an unverified destination (code 2054), so the rule is added on a second pass after the operator's click. Used by CHECK_165 (check + fix), CHECK_166's mail gate and `new deploy` step 6.8 (v50.G); no CLI verb. Tests are isolated from the real API by `tests/conftest.py`. | `inspect`, `plan`, `ensure`, `forward_to_for`, `public_mx`, `EmailState`, `EmailRoutingError` |
| `ga4_admin.py` (v18.C) | GA4 Admin API client + OAuth (`analytics.edit` scope). httpx-direct (no `googleapiclient.discovery.build`). Used by `new bootstrap` and the CHECK_162 fixer to provision per-site GA4 properties + web data streams; measurement ID lands in `lamill.toml [analytics] ga4_id`. **v49.B find-or-create:** `stream_index()` lists every property/web stream in every account the token can see; `ensure_property(domain, account_id)` reuses a fleet-account match, reports `elsewhere` (property lives in another account → move it, never duplicate), `ambiguous`, `would-create` (dry run), or creates property + stream; **v49.F** `ignore_other_accounts=True` creates a fleet property even when another account has one (clean switch); `set_data_retention()` probes then sets 14-month event + user retention (ADR-0015 idempotency). Credentials at `~/lamill/ga4/{credentials.json,token.json}` (chmod 600); account = `GA4_ACCOUNT_ID` (LaMill Sites, ADR-0029). Tests are isolated from the real sign-in by `tests/conftest.py`. | `create_property`, `create_web_stream`, `stream_index`, `find_for_domain`, `ensure_property`, `set_data_retention`, `normalize_host`, `authenticate`, `has_token` |
| `fleet_ga.py` (v49.E–F) | `lamill fleet ga` GA4 rollout runner: per-site live gate → CHECK_162/163 plans → in-memory `Snapshot` → fixers → dirty-file guard → container build gate (`built_output_has`) → `commit_and_push` (touched files only) → CHECK_164 live state. `--switch-old` → `_switch`: fresh LaMill Sites property (`ensure_property(..., ignore_other_accounts=True)`), old ID replaced in source + gitignored `.env*`, Vercel `PUBLIC_GA_ID`/`VITE_GA_ID` deleted pre-push (`vercel.delete_env_keys`). | `run`, `run_site`, `in_scope_sites`, `Snapshot`, `commit_and_push`, `built_output_has` |
| `gtrends.py` (v19.B + 2026-05-22 PM mitigations) | Google Trends via `pytrends` — topic-specific only (`fetch_trends(topic, ...)` returns `TrendsPayload` with interest-over-time + related queries). Per-topic cache at `data/gtrends/<topic-hash>.json` keyed by (topic, timeframe, region); schema `gtrends-v1`; 24h TTL. `_make_pytrends_client()` boundary handles UA rotation (5 modern browser UAs) + lazy `ImportError` → typed `GTrendsError` with `uv sync` hint. **429 mitigations** (2026-05-22 PM): `GTrendsRateLimitError` subclass detected via `"429"` / `"Too Many Requests"` in pytrends error string; `fetch_trends` falls back to ANY cached payload via `load_any_cached` (renderer surfaces yellow stale-warning header). **No-topic latest-trends surface withdrawn 2026-05-22 PM** — all three approaches 404'd (pytrends `trending_searches` / `today_searches` / public RSS feed). See `docs/bugs.md` 2026-05-22 PM entry for the iteration log. L4 SerpAPI fallback NOT shipped — pinned. | `fetch_trends`, `load_cached`, `load_any_cached`, `save_cached`, `payload_age_hours`, `TrendsPayload`, `GTrendsError`, `GTrendsRateLimitError` |
| `seo_runtime.py` | Live HTTP SEO probe orchestrator. **BUG-104 preflight** (never fail silently): `gsc_preflight()` stages internet → Search Console API reachable → login → list sites, raising `GscPreflightError` in plain words; `preflight_or_exit()` runs it before any work in `fleet seo` / `fleet focus --refresh` / `fleet dashboard --refresh`; `report_gsc_problems()` prints ✗ for per-domain GSC failures and blocks saving a snapshot when auth failed. | `run_seo(domains, gsc_auth=)`, `gsc_preflight`, `preflight_or_exit`, `report_gsc_problems` |
| `www_backfill.py` (v46.E, ⏸ postponed) | One-shot runner — CHECK_150's fixer run directly (bypassing `fleet fix`'s fail-gate) across `fleet fix`'s eligible sites, `--workers` at a time; dry run by default, `--apply` to write: `uv run python -m portfolio.www_backfill`. Not applied (operator postponed 2026-11-25); before a re-run it should act only where live `www`/`http` is broken. | `run`, `eligible_sites`, `main` |
| `not_found.py` (v46.G–I) | Unknown-path handling for Cloudflare `wrangler.jsonc`: `wants_spa_fallback(stack, dir)` (SPA stacks keep `"single-page-application"`; Astro / anything with an Astro config gets `"404-page"`), JSONC-preserving `set_not_found_value`, `ensure_astro_404` (minimal noindex 404 page). Used by `new bootstrap` (born-conformant) and CHECK_167. | `wants_spa_fallback`, `set_not_found_value`, `not_found_value`, `ensure_astro_404` |
| `seo_cache.py` | Snapshot save/load for `data/seo/` | `save_snapshot`, `latest_snapshot`, `is_stale` |
| `seo_deep.py` (v51.B–E) | `project seo --deep` indexing root-cause diagnostic, read-only. v51.B: Googlebot-semantics robots.txt (`parse_robots` → `RobotsRules.check`: `googlebot` group else `*`, `*`/`$` wildcards, longest match wins, Allow wins ties; 4xx → allow all, 5xx/unreachable → disallow all); `probe_url` follows redirects by hand (every hop recorded, loop/>10 hops → `error`) and reads raw HTML for canonical kind (self/variant/other/host_mismatch/cross_site/missing/multiple), `noindex` (meta + `X-Robots-Tag`, UA-scoped values honored), title + visible body chars (SSR empty-shell), followable same-site `<a href>` links (www = apex; nofollow counted, not followed); `crawl_site` probes every sitemap URL + a bounded BFS from `/` (cap = sitemap + 100, ceiling 2000; 8 threads on one shared client) and builds the link graph — inbound links (a link through a redirect counts for its target), click depth from `/`, `orphans`, `unreachable_from_home`, `linked_not_in_sitemap`. Graph key `url_key` folds slash / www / `index.html` / fragment. Reuses `seo_diagnose._discover_pages` + `_has_title`. **v51.C** `sweep_inspections`: inspects every sitemap URL; same-day cache (today's `deep_inspections`, ok records reused unless `fresh`); budget = `URL_INSPECTION_DAILY_QUOTA` (2000/property/day) minus calls lamill recorded today (`inspections_used_today`: today's `deep_inspections` + `v16c_inspections`); past budget → `not_inspected` (resume next run); a 429/quota error stops the sweep; `_Throttle` at 550/min (< Google's 600); saves every 10 calls and in `finally`. `open_gsc` = BUG-104 `gsc_preflight` → `(service, property)`, else `GscUnavailable`. **v51.D** baseline comparison, zero URL Inspection quota: `pick_baselines` (cached inspections — today's `deep_inspections` else newest `v16c_inspections` — ≥5 inspected and all indexed; ranked same framework+platform → same framework → other, then inspected count; `--baseline` override taken as-is), `profile_site` → `SiteProfile` (crawl metrics from a `CrawlResult`, `sitemap_shape` = index/flat + `<lastmod>` share + `<loc>` hosts, `gsc_sitemaps` = `sitemaps.list` incl. `lastSubmitted`/`lastDownloaded`/submitted count, `text_stats` = 5-word-shingle template share, non-template words, near-duplicates at Jaccard ≥0.8 after template removal; `UrlProbe` gained `words` + `shingles`), `compare` → one `Contrast` per signal, `outside` = beyond the baselines' observed min–max, `worse` = outside on the bad side (no invented thresholds), `categorical_notes` (stack, sitemap form, multi-host `<loc>`, GSC sitemap ≠ live / pending / errors), `compare_with_baselines` orchestrates. Site age via `_repo_age_days` (`launched`, else `project.fetch_first_commit_date` — root commit since the BUG-105 fix). **v51.E** `derive_findings` (`Finding`: tier/impact/affected/evidence/fix/url sample), `prioritized_fixes`, `url_statuses` (`UrlStatus.discovery`), `build_report` → `DeepReport.to_json` (`seo-deep-v1`), `save_report` (atomic) to `report_path`. Renderer: `research_render.render_seo_deep`. See § Data model › `project seo --deep`. | `crawl_site`, `probe_url`, `parse_robots`, `url_key`, `CrawlResult`, `UrlProbe`, `sweep_inspections`, `open_gsc`, `SweepResult`, `pick_baselines`, `profile_site`, `compare`, `compare_with_baselines`, `Comparison`, `derive_findings`, `build_report`, `save_report` |
| `project_code.py` (v53, ADR-0031) | `project code <domain>` — the operator's live Claude session on one site. `resolve_domain` (v53.D: `calcengine` → `calcengine.site` when exactly one site dir has that first label; backups skipped; ambiguous → refused with the candidates). `preflight` (site repo, terminal, Docker, host `claude` + `~/.claude`/`~/.claude.json`, refuses beside a running `lamill-code-<d>` / `lamill-delegate-<d>`; dirty tree → `↷` only). Image `lamill-code` (inline `DOCKERFILE`: node:20-bookworm toolchain + pinned `uv` (BUG-107); built on first use and rebuilt when `DOCKERFILE` changes — its hash is the image label `lamill-code.dockerfile`); `run_args` / `exec_args` build the same-path container (see § v53). `build_context_pack` (≤20 KB: AI_AGENTS.md, open PRD phase rows, active/testing `growth.md` entries, latest `data/seo/` GSC row, latest `data/seo_deep/` findings, `fleet-learnings.md` lines naming the site + its section list, `docs/` map). v53.C: `find_transcript` → `extract_session` (records since the session started; operator prompts, Claude text, Bash commands, edited files; 60 KB cap head+tail) → `summarize` (`claude -p`, stdin, scratch cwd, `--no-session-persistence`) → `append_prompts_entry` (`## YYYY-MM-DD — code session`); `log_session` maps every failure to `✗` (`TranscriptError`); `show_diff` prints the uncommitted state + commit command. | `run_code`, `resolve_domain`, `preflight`, `build_context_pack`, `run_args`, `exec_args`, `log_session`, `extract_session`, `summarize` |
| `serp.py` | Cluster builder for `new validate` | `build_cluster` |
| `serp_fetch.py` | SerpAPI client | `fetch_serp_for_query` |
| `serp_query_cache.py` | Per-query snapshot cache under `data/serp/` | `save_query_snapshot`, `load_query_snapshot` |
| `serpapi_quota.py` | SerpAPI monthly-quota counter | `bump_quota`, `quota_remaining` |
| `research_v2.py` | `new validate` orchestrator (Phases 1-3) | `run_research(topic, *, verify)` |
| `research_gates.py` | Gate 1/2/3 mechanical classification | `run_gates(cluster)` |
| `interpretive_pass.py` | Phase 4a — primary verdict | `build_payload`, `parse_verdict`, `run_primary_pass` |
| `audit_pass.py` | Phase 4b — adversarial audit | `build_audit_payload`, `parse_audit`, `run_audit_pass` |
| `operator_profile.py` | `[operator]` block reader (lamill.toml) | `load_operator_profile` |
| `prompt_loader.py` | Load + `{{var}}` render of `prompts/*.md` | `load_prompt`, `render_prompt` |
| `canonical_sections.py` | v9.A/v9.E canonical-section schema (JSON-driven) | `load_canonical_sections`, `enforce_sections` |
| `templates.py` | Bootstrap template source + section emitters | `bootstrap_template`, `<doc>_section_<key>()` factories |
| `fleet_repos.py` | `fleet repos` audit + naming consistency | `audit_repos` |
| `dashboard.py` | `fleet dashboard` unified view | `render_dashboard` |
| `focus.py` | `fleet focus` priority ranker (🔴 down > ⚠️ expiring > 🟠/🟡 SEO > 📝 top open `high` `[[todo]]`, rank 1, `lamill.toml`-only) | `compute_focus` |
| `todos.py` (v27.D) | `project todos` / `fleet todos` read views over the `lamill.toml [[todo]]` table; pure reads, no live fetch | `build_project_todos`, `render_project_todos`, `build_fleet_todos`, `render_fleet_todos` |
| `stack_classifier.py` (v27.C/E) | Single source of truth for the per-site frontend-stack heuristic — detection + drift signals. Consumed by the v27.C backfill + the stack checks (CHECK_035/036/037/151). Pure: never reads `lamill.toml` (no circularity) | `classify_stack`, `foreign_config_markers`, `NON_JS_FRAMEWORKS` |
| `drift.py` | `fleet drift` cross-source comparator | `compute_drift` |
| `diagnose.py` | `project diagnose <domain>` 5-layer auto-investigate | `diagnose_domain` |
| `menu.py` | Interactive launcher | `launch_menu` |
| `apikeys.py` | `settings apikeys` + provider probes | `KNOWN_KEYS`, `_probe_<provider>` |
| `fix_helpers.py` | Tier 1 factories + `run_claude_text()` Claude CLI subprocess; `FixerSpec.edits_source` (v50.D) marks source-editing fixers | `run_claude_text`, `make_file_fixer`, `make_section_injector` |
| `fix_build.py` (v50.D) | Build check after source-editing fixers in `project fix` / `fleet fix --apply`: snapshot → container build → restore touched files on failure (reuses `fleet_ga.Snapshot` + `new_site.build_in_container`). Build runner injectable; stubbed in `tests/conftest.py`. | `BuildGate`, `GateOutcome`, `needs_gate`, `default_build` |
| `fix_registry.py` | Fixer discovery + tier dispatch | `discover_fixers`, `apply_fixer` |
| `checks/registry.py` | Auto-discovery of `check_*.py` modules | `iter_checks`, `run_check` |
| `checks/result.py` | `CheckResult` dataclass | `CheckResult` |
| `checks/config.py` | Per-check metadata helpers | `check_metadata` |

**Planned modules (unshipped phases):**

| Module | Phase | Purpose |
|---|---|---|
| `lamill_toml.py` | v10.A, v30.A | `LamillToml` dataclasses + `load`/`write`/`infer_from_existing_configs`; `todo_region_text` (canonical `[[todo]]` emitter, shared with the editor). NB: `write()` is a full rewrite (drops unknown tables) — for new files only (ADR-0018). **v30.A**: additive-optional `[index]` table (`IndexBlock`: `indexnow_key`/`indexnow_enabled`; absent → `None`, parsed strictly when present) |
| `indexnow.py` | v30.A/B/C | **v30.A** provisioning: `generate_key()` (32-hex), `is_provisioned`, `provision(repo)` — write `public/<key>.txt` + upsert `[index]` (ADR-0018). **v30.B** submission: `submit_urls()` (httpx POST to `api.indexnow.org`, transient 429/5xx vs permanent `IndexNowError`), `fetch_sitemap_urls()` (robots.txt `Sitemap:`-derived, expands `<sitemapindex>`), per-domain append-only `_ledger.json` (`load_ledger`/`ledger_urls`/`append_ledger`) under `data/index/<domain>/`, `new_urls()` diff, `key_is_live()` pre-flight. Key file is self-authenticating; a ping reaches Bing/Yandex/Naver/Seznam/Yep (not Google). See ADR-0020 + `docs/indexing-module-plan.md` |
| `checks/deploy/check_154_indexnow_submitted.py` | v30.C | CHECK_154 `indexnow-submitted` (deploy, `warn`): fetches the live sitemap, warns on URLs absent from the ledger. Its `fix_tier_1` (via `project fix`/`fleet fix`) submits the new URLs (`key_is_live` pre-flight → `manual` deferral when not live; `submit_urls` → `append_ledger`), ledger-gated so re-runs are `nothing-to-do`; dry-run makes no POST. `fleet fix` is the fleetwide ping autopilot |
| `checks/deploy/check_155_index_regression.py` | v30.E | CHECK_155 `index-regression` (deploy, `warn`, no fixer): diffs the two most recent GSC URL-Inspection snapshots (`v16c_inspections` in `data/gsc/<domain>/`) and warns when a URL left an indexed `coverage_state`. Monitoring only — deindexing isn't auto-fixable. `pass` with <2 snapshots |
| `checks/deploy/check_153_indexnow_key_present.py` | v30.A | CHECK_153 `indexnow-key-present` (deploy, `warn`): warns on a web project (+`lamill.toml`) without a provisioned IndexNow key; `pass` when provisioned or `[index].indexnow_enabled = false`. Its `fix_tier_1` (via `project fix`/`fleet fix`) calls `indexnow.provision`; dry-run writes nothing. `fleet fix` backfills key files fleetwide |
| `content_derive.py` | v29.C, v29.E | Derives `lamill.toml [content]` field values from a site's authored `AI_AGENTS.md` sections (ADR-0019). `derive_content(sections, api_key=)` copies `icp` verbatim from `## ICP` and derives the other 7 fields via one structured OpenAI `/v1/responses` call (reuses `suggest.py`'s model/endpoint/parser); coerces the model's JSON to the field schema. Best-effort: no key / HTTP error / bad JSON degrade to "return what we have" (≥ verbatim icp), never raises. Output feeds `lamill_toml_edit.content_block(values)`. **v29.E**: `parse_ai_agents_sections(text)` + `sections_from_repo(repo)` — the inverse of bootstrap's renderer, parsing the brief `## ` sections back into the `{heading: body}` dict (stops each body at the next heading of any level; strips the italic guidance line + `(to be filled in)` placeholder) so the backfill fixer can derive from an existing site's authored docs |
| `lamill_toml_edit.py` | v27.G/J, v29.B, v29.E | Surgical `lamill.toml` upserts (ADR-0018) — `add_todo`/`complete_todo`/`reopen_todo` regenerate only the `[[todo]]` region; `set_table` (v27.J) replaces/inserts/removes one flat top-level table (`[deploy]`/`[hosting]`, used by `set_deploy`); all leave `[content]`/comments/ordering byte-identical. Plus `due_hint` (text-only dates) + `ensure_header_comment`/`ensure_content_block` skeletons for `new bootstrap`. v29.B: `content_block(values)` renders the `[content]` skeleton with seeded field values (via `tomli_w` for correct escaping of pasted ICP prose + list fields); empty/absent fields keep their default + guidance comment, so `content_block()` is byte-identical to `CONTENT_SKELETON`. `ensure_content_block(repo, values=None)` passes seeds through (append-if-absent; never merges into an existing block). **v29.E**: `set_content_block(repo, values)` surgically REPLACES an existing `[content]` region byte-preservingly, **gated to overwrite only an all-blank skeleton** (`content_field_values`/`content_is_blank` read the current block; a populated block returns `False`, never clobbered), appends when absent — the durable backfill path. **v29.F**: `CONTENT_TODO_FIELDS` (derived from `_CONTENT_FIELDS`, `law` excluded — the single source of truth bootstrap now reuses), `content_todo_blanks(values)`, and `complete_content_todo(repo)` which marks the open "Fill in [content]" starter todo done (surgical `[[todo]]` region only) so a backfilled site stops nagging in `fleet focus` |
| `checks/content/check_152_content_derivable.py` | v29.F | CHECK_152 `content-derivable` (content, `warn`): warns when `[content]` is all-blank **and** `AI_AGENTS.md` supplies derivable material (non-empty Content strategy/ICP), `pass` otherwise — honors "empty is better than wrong", goes green once seeded. Its `fix_tier_1` (via `project fix`/`fleet fix` per the prefer-check/fix rule) parses the AI_AGENTS sections → `content_derive.derive_content` → `set_content_block` → `complete_content_todo` (closes the now-satisfied fill-in todo when no gating fields remain blank); dry-run makes no LLM call, no `OPENAI_API_KEY` → `manual`. Backfilled dearreels/meetwhen/scopeguard/threadradar 2026-06-05 |
| `hosting.py` | v11.A | `HostingRow` + `walk_vercel`/`walk_cf_pages`/`run_hosting` orchestrator |
| `hosting_cache.py` | v11.A | Snapshot save/load mirroring `seo_cache.py` |
| `reconciliation.py` | v12.E (or co-located in `research_v2.py`) | Phase 4c pure-logic reconciliation |

## 9. Active implementation plans

Commit-by-commit plans for unshipped phases. Each plan moves to
`docs/shipping-history.md` when its phase ships. Plans here are the
HOW companion to `prd.md`'s `### vN #### Design notes` (the WHY).

### v10.A — `lamill.toml` foundation ✅ (shipped 2026-05-18)

Three commits delivered the library half — schema, parser, atomic
writer, inference. Tests at `tests/test_lamill_toml.py` (70 tests).
Module API documented in §4 Schemas → `LamillToml` above.

- `4395e1d` schema + parser; `BackendBlock` + dataclasses + `load()`
- `c9d543b` atomic `write()` + round-trip determinism
- `be10787` `infer_from_existing_configs()` + `detect_platform_signals()`

When the full v10 tier wraps (after v10.G ships), the tier's
Design notes block in `prd.md` moves to `docs/shipping-history.md`
and these slices land there as per-phase entries. Per-phase notes
stay inline above for now — v10.F and v10.G are still planned, so
the tier-level design context remains load-bearing in `prd.md`.

### v10.B — operator CLI surfaces ✅ (shipped 2026-05-18)

Two slices delivered the CLI half of `lamill.toml`:

- *`settings deploy set <name> <platform>`* — interactive
  by default; hostgator/custom walks cpanel + FTP breadcrumbs.
  `--non-interactive` + flags (`--account`/`--branch`/
  `--auto-deploy`/`--no-auto-deploy`/`--domain` repeatable/
  `--cpanel-user`/.../`--public-html-path`) for scripted use. Writes
  via `lamill_toml.write()` (atomic). 17 tests at
  `tests/test_settings_project_set_deploy.py`.
- *`settings deploy show <name>`* — rich-table renderer +
  `--json` (uses `lamill_toml.to_dict()`). Shows "no deploy
  declaration" hint + `set-deploy` invocation when no
  `lamill.toml` exists. Long notes truncated. 12 tests at
  `tests/test_settings_project_show_deploy.py`.

Also moved `set-launched` (originally shipped v7.C as `project
set-launched`) into the same `settings project` namespace for
consistency. Per-project metadata stays together under settings;
the `project` namespace is reserved for project-code ops
(`check`/`fix`/`seo`/`diagnose`).

Full design notes stay in `prd.md § 6 → v10 → Design notes` until
the full v10 tier wraps (post-v10.G) and the whole tier moves to
`shipping-history.md`.

### v10.C — auto-write integration ✅ (shipped 2026-05-18)

Two slices delivered the auto-write half of `lamill.toml`:

- *`new bootstrap` writes `lamill.toml`* (commit `fd725ff`).
  After common files + CF safety fixes, bootstrap writes
  `lamill.toml` if not already present. Platform priority:
  explicit `--platform <X>` flag → `infer_from_existing_configs()`
  on what's in the dir (CF safety fixes have just written
  `wrangler.jsonc` so template-path bootstrap detects `cf-pages`
  on its own) → `cf-pages` default. `--platform hostgator|custom`
  rejects at bootstrap with a pointer to `settings project
  set-deploy` — bootstrap doesn't prompt for the `[hosting]`
  fields those platforms require. `custom_domains` set to
  `[<domain>]`. Bootstrap doesn't clobber a pre-existing
  `lamill.toml` (matters for `--from-genai` if the Lovable export
  brought one along). Detection updated to recognize modern CF
  Pages config (`assets` block) alongside legacy
  `pages_build_output_dir`.
- *`fleet repos --add-deploy-declarations`* (migration-sweep
  commit). Walks every `sites/<dir>/` (reusing
  `fleet_repos.list_site_dirs`), calls
  `detect_platform_signals()` per repo, classifies as:
  `already_declared` (lamill.toml exists), `archived`
  (TOMBSTONE.md or portfolio.json category in archived set),
  `unambiguous` (single signal — writes), `ambiguous`
  (multiple signals — refused unless `--include-ambiguous`),
  `manual` (no signals — operator follows up via `settings
  project set-deploy`). `--dry-run` is the default; `--apply`
  commits writes. `--include-ambiguous` picks via priority
  `vercel > cf-pages > cf-workers > netlify` and embeds a
  `[notes].text` warning in the generated file so the operator
  sees the conflict on next inspection. Implementation in
  `project_deploy.py:migrate_deploy_declarations()` returning a
  list of `MigrationRow` structs; renderer
  `render_migration_summary()` groups output by classification
  with footer counts.

v10.D ran this against the actual fleet on 2026-05-18 — 22 of 23
sites carry a `lamill.toml`; v10.E checks (above) now read those
declarations. Design notes stay in `prd.md` until the full v10
tier wraps (post-v10.G) and migrates to `shipping-history.md`.

### v10.D — validation phase ✅ (shipped 2026-05-18)

Real-fleet rollout. Operator-driven, not code-heavy:

- Ran `lamill fleet repos --add-deploy-declarations --dry-run`
  against the actual fleet; reviewed plan; resolved edge cases
  via `lamill settings deploy set` interactively.
- 22 of 23 fleet sites now carry a `lamill.toml`. 17 of 22
  committed in own-git-repos; 5 NO_GIT sites have the file in
  working tree pending v6.F (own-git-repo guided migration).
- See `docs/shipping-history.md § v10.D` for the per-bucket
  breakdown.

### v10.E — drift detection + `lamill.toml` conformance ✅ (shipped 2026-05-18)

Three deploy-category checks closed the v10.A-E loop:

- *`CHECK_058 has-lamill-toml`* (severity: error). Fails when
  `<repo>/lamill.toml` is missing. Skip on archived / tombstoned.
  The 5 NO_GIT sibling repos baseline-fail this until v6.F runs —
  known and accepted (see `docs/shipping-history.md § v10.D`).
- *`CHECK_059 lamill-toml-valid`* (severity: error). Round-trips
  the file through `lamill_toml.load()`; surfaces TOML syntax
  errors, missing `[deploy]`, unknown enum values, missing
  `[hosting]` when platform requires it. Warn-skip when file
  missing (CHECK_058 owns presence).
- *`CHECK_143 deploy-drift`* (severity: warn). Compares declared
  platform against best-effort classification of the latest
  `data/checks/<date>.json` row. Classification heuristic:
  WordPress generator-meta / `<title>WordPress*` /
  `/wp-(includes|content|admin)/` URL paths → `hostgator`;
  provider-suffix hostnames in `final_url` or `redirect_chain`
  (`*.vercel.app` → `vercel`, `*.pages.dev` → `cf-pages`,
  `*.netlify.app` → `netlify`, `*.workers.dev` → `cf-workers`).
  Honest about uncertainty — `warn`s when no strong signal,
  only `fail`s when declared ≠ classified-actual. Canonical
  drift case `iotnews.today` (declared=vercel, classified=
  hostgator via WP installer title) → fail. Site fingerprint
  pattern catches the WP `<title>WordPress &rsaquo; Error</title>`
  the install-incomplete server returns before any generator
  meta is emitted.

26 new tests (3 + 7 + 16). Suite at 1827 passed / 1 skipped.

The classifier is inlined in `check_143_deploy_drift.py` rather
than extracted — single call site, no current need for reuse.
If v11.A's hosting walker needs a similar cross-check, extract
then.

### v11.A — `fleet hosting` — unified 3-provider walker

~16-22h, ~14 commits. Mirrors `fleet seo` shape: read-only, cached,
refreshable, emoji table. Each commit subject is
`portfolio: v11.A — <slice>`. Scope expanded 2026-05-18 to absorb
v10.F (HG cPanel integration); HG walker is the net-new chunk
relative to the original 2-provider design.

Sequential slices, in commit order:

- *API-keys plumbing — Vercel + HG tokens.* Add `VERCEL_TOKEN`,
  `HOSTGATOR_TOKEN_GATOR3164`, `HOSTGATOR_TOKEN_GATOR4216` to
  `apikeys.KNOWN_KEYS`. `_probe_vercel()` (`GET /v2/user`, 5s
  timeout); `_probe_hostgator(token, account_id)` (cPanel UAPI
  `/execute/Variables/get_user_information`, 8s timeout — cPanel
  is slower than CF/Vercel). cPanel host auto-derived from
  account_id (per `prd.md` v11 — resolution 11.L). 3 new tests.
- *Dataclass + constants.* New `src/portfolio/hosting.py` with
  `HostingRow` dataclass (typed optional fields including
  `disk_used_mb`, `wp_version`, `install_path` per resolution
  11.M); constants `RECENT_DAYS=30`, `STALE_DAYS=90`,
  `MAX_DEPLOY_LOOKBACK=10`.
- *Vercel walker.* `walk_vercel()` — paginated projects list +
  per-project deployments. Mocked unit tests.
- *Cloudflare Pages walker.* `walk_cf_pages()` — same shape against
  the CF API.
- *HostGator walker.* `walk_hostgator(account_id)` — cPanel UAPI:
  `DomainInfo/list_domains` for addon-domain enumeration,
  `Quota/get_quota_info` for disk usage, `WordPressManager/
  list_installations` (or scan `~/public_html/*/wp-includes/`
  via UAPI `Fileman/list_files` fallback) for WP version + path.
  Two account walks (gator3164, gator4216) per fleet refresh.
- *Orchestrator + match logic.* `run_hosting()` joining all three
  walker outputs + domain-match (bare-host normalize per 11.E) +
  provider-conflict detection (two rows in snapshot per 11.F).
- *Snapshot cache.* `hosting_cache.py` mirroring `seo_cache.py`.
- *CLI shell + cache-eligibility.* `fleet hosting` Typer command +
  cache-eligibility logic + `--refresh` / `--only DOMAIN` /
  `--provider {vercel|cf-pages|hostgator}` / `--json` flags.
- *Table renderer.* `_render_hosting_table()` + status-emoji helper.
  Columns: Domain · Provider · Status · Last Success · Failures ·
  HG-extra (compact `[disk · WP]` for HG rows). Footer with rollup
  counts.
- *Walker error surfaces.* Token-missing surface + per-row 5xx /
  rate-limit rendering per resolution 11.H. HG-specific: account-
  scoped 401 skips that account but leaves the other walker
  results visible.
- *`--apply-declarations` writer.* For HG sites that have a local
  `sites/<domain>/` directory but no committed `lamill.toml`,
  write the file using v10.A's `lamill_toml.write()` —
  `platform=hostgator`, `[hosting]` filled from the walker's
  cPanel-account context. Dry-run by default per the v10.C
  migration-sweep convention. Scoped to "missing only" per
  resolution 11.N — no drift remediation.
- *Dashboard join.* `dashboard.py`: new `Hosting` column joining
  the latest `data/hosting/` snapshot.
- *Diagnose integration.* `diagnose.py`: optional "Hosting:"
  section when a hosting snapshot covers the diagnosed domain.
- *Docs update.* `docs/CLAUDE.md`, `AI_AGENTS.md`,
  `docs/Prompts.md`, prd v11.A row → ✅, v11 Design notes →
  `shipping-history.md`.

**Test strategy** (resolution 11.J): all real API calls mocked at
the `httpx`/`requests` layer (same pattern as
`tests/test_gsc_recrawl.py`). No CI calls to real Vercel /
Cloudflare / cPanel UAPI.

### v11.B — `new deploy` polymorphic dispatch + SFTP push (planned)

~14-20h. Adds the active-deploy half of v11 — `lamill new deploy
<domain>` reads `lamill.toml` and dispatches by `[deploy].platform`:

- `cf-pages` → existing v3.C `CloudflarePagesDeploy` impl.
- `vercel` → existing-equivalent (verify what was shipped in v3.C
  vs only CF; backfill if Vercel deploy verb is stub-only).
- `hostgator` / `custom` → NEW SFTP push flow.
- `none` → reject with a `lamill settings deploy set` hint.

The SFTP path is a third write surface (the first being `new
bootstrap` for fresh project dirs per ADR-0001 / ADR-0003, the
second being `project fix` for in-place remediation). ADR-0009
needed before code lands — either reverse ADR-0003's "two write
surfaces only" with the new SFTP-to-remote-host argument, or
argue external-host writes are categorically distinct from local-FS
writes.

**Design open** — gating questions in `prd.md § 6 → v11 → Open
questions (v11.B)`: verb-split shape (one polymorphic verb vs
split init/push), what gets pushed (`dist/` parity vs source vs
operator-configured), auth surface (SSH key vs cPanel password vs
UAPI file-upload), WordPress in/out, atomicity / staging strategy.

### v12.B onward — Adversarial audit response parser → docs

v12.A (audit prompt rendering) shipped 2026-05-17. The remaining
v12.B-G wedges:

- **v12.B — adversarial audit response parser** (~2-3h). Same parser
  shape as Phase 4a's `parse_verdict`: split on `### <header>`
  boundaries, strict on `agreement_level` / `confidence` /
  `specific_concerns`, permissive on `counter_verdict` /
  `audit_self_check`. Parser must be permissive about format
  variation across model styles: accept `### foo`, `**foo:**`,
  `# foo`, `## foo` as section headers; strip leading preamble.
- **v12.C — OpenAI audit-pass runner** (~3-4h). Calls the existing
  OpenAI client. Same-model rejection (`--model X --audit-model X`
  errors early with the correlated-blind-spot rationale).
- **v12.D — `--verify` flag + output rendering** (~2-3h). Three
  reconciliation branches (agree / partial / disagree) each get
  their own rendering path. REVIEW_REQUIRED is the high-signal path.
- **v12.E — Reconciliation logic** (~2-3h). Pure-logic per §3
  Mechanisms. Unit tests per branch.
- **v12.F — Polish: cost-estimate fields + `verify_by_default` +
  granular cache** (~3-4h). `--no-cache=interpretive` and
  `--no-cache=audit` for re-running individual passes on cached
  SERP data.
- **v12.G — Docs** (~1h). `docs/CLAUDE.md`, `AI_AGENTS.md`,
  `docs/Prompts.md`, prd v12 rows → ✅; "when to use --verify"
  guidance added to `lamill new validate --help`.

Total v12.B-G: ~13-18h.

### v33 — agent-authored site changes (`project delegate`)

Design locked + ADR-0023 accepted 2026-06-06 (v33.A); implementation
is v33.B onward. `lamill project delegate <domain> "<request>"` hands a
site a slightly-complicated, multi-step instruction and lets Claude
implement it semi-autonomously — **sandboxed, supervised, verify-gated,
stopping at an uncommitted diff.** This is the **third local-FS write
surface** (joins § 2.1's two when v33.B ships).

- **Execution (v33.B).** Claude runs *inside* a fresh, disposable per-run
  container (`lamill-delegate-<domain>`, from the builder stack image;
  direct `docker run`/`exec`, not the shared `mb1`) via `docker exec`,
  started with the instructions. **Only `sites/<domain>/` is bind-mounted
  RW**; host `~/.claude` is bind-mounted for auth (rankmill/threadradar
  pattern — no API-key management). Mirrors `fix_helpers.run_claude`'s
  restricted-tools / budget / timeout / cost-capture (ADR-0006), now via a
  containerized invocation rather than a host spawn. Lives in
  `src/portfolio/delegate.py` (`DockerBackend` + `run_delegate`); CLI verb
  `project delegate` in `cli.py`.
- **Baseline-build gate (v37.E).** Before the agent runs, `run_delegate`
  builds the **pristine** tree in the sandbox (same cmd as the verify gate via
  `_detect_build`). A failure means the *environment* is broken (wrong package
  manager, missing dep, bad config) — not the agent's change — so it bails with
  the real build error (`reason="baseline-build-failed"`) instead of letting
  the agent loop "fixing" a build that was never going to pass (the airsucks
  5-hour burn). Gated on a clean tree (`changed_files` empty) so it runs only
  on the first attempt; resumes (partial in tree) + later split sub-tasks skip
  it. `--no-baseline` opts out. Pairs with the `_detect_build`→pnpm default
  (the actual root cause: defaulting the no-lockfile case to npm built
  pnpm-only sites with the wrong PM, breaking the verify gate independent of
  the agent).
- **Build-outcome observability (v37.H).** The agent builds *inside* its run to
  check its work, but lamill saw only opaque tool-use — never "the build
  failed" — so a build-thrash loop could eat the whole quota window silently
  (the verify gate names build failures, but only after a *clean finish*; a
  mid-thrash cap never reaches it). `classify_build_line` scans each raw stream
  line for distinctive build success/failure signatures (works for claude's
  stream-json + OpenHands' JSONL); `run_delegate` surfaces failures **live**
  (`⚠ the agent's own build is failing ×N`) and **names them in the result**
  `message`. This also feeds the **v37.G circuit-breaker**: N consecutive build
  failures (no passing build between; `Bounds.build_fail_limit`, default 3) trip
  a `build-stuck` kill — a reliable "stuck on the build" signal that config-edit
  churn used to mask from the diff-based progress oracle.
- **Request input (v33.F, v33.K).** `request` is optional: an inline arg
  wins; otherwise it's read from stdin. On an interactive TTY the paste ends
  on a **lone `.` sentinel** (with Ctrl-D/EOF as a fallback) — v33.K, because
  Ctrl-D alone only signals EOF at line start, so a no-trailing-newline paste
  needed a second Ctrl-D ("sometimes works, sometimes not"). Piped input
  (`delegate <domain> < prompt.txt`, heredoc) reads straight to EOF — no
  sentinel. Empty after `strip()` → abort. Lets a full multi-step prompt
  arrive without surviving shell quoting, and the piped form retires the need
  for a `--request-file` flag. Helper `_resolve_delegate_request` in `cli.py`.
- **Prompt grounding (v33.G).** The agent gets a *system* prompt (via
  `--append-system-prompt`) carrying the guardrails (smallest coherent
  change · follow conventions · don't commit) + site context (AI_AGENTS.md
  + package.json) + a `docs/` **map** (filenames only) with an instruction
  to read the relevant docs itself; the operator's request is the separate
  `-p` user turn. Map-not-slurp keeps per-run token/budget cost flat
  regardless of `docs/` size — the in-container agent has Read/Glob/Grep to
  fetch what it needs. `build_delegate_system_prompt` / `docs_listing` in
  `delegate.py`; the flag is wired in `DockerBackend._claude_cmd`.
- **Supervision (v33.B core; tuning v33.E).** Host-side two-axis
  watchdog: **liveness** (output stream flowing) + **progress** (net
  diff growth + `tool_use` fingerprint novelty over a rolling window).
  Token flow ≠ progress — stream active + ~0 net change / repeating
  fingerprints = *spinning* → killed. Wall-clock + budget caps are the
  dumb backstops. Every exit path clean-kills the container.
- **Precondition.** Refuse on a dirty working tree (clear cause +
  commit/stash recovery; `--force` demoted), so the post-run diff is
  unambiguous. **(v33.I)** The CLI runs this preflight (docker present +
  site resolves + tree clean) *before* collecting the request, so a dirty
  tree refuses instantly rather than after a wasted paste; the resolved
  `site_dir` is reused for the verify baseline. Relatedly, `new bootstrap`
  now gitignores `.astro/` (Astro's generated cache) so fresh sites don't
  accumulate untracked junk that trips this gate. **(v33.N)** Existing sites
  are backfilled via the check catalog — `CHECK_156 astro-cache-gitignored`
  (+ `fix_tier_1`, so `fleet fix` sweeps the fleet) and `CHECK_157
  pnpm-lock-tracked` (warn-only; closes `CHECK_031`'s on-disk-vs-tracked
  blind spot).
- **Verify gate (v33.C/D — `DockerVerifier`).** After a clean run that
  changed files (container kept alive): in-container **build** via the
  site's own script (corepack pnpm/yarn or npm, as the host user) +
  host-side **`project check`** compared to a pre-run baseline (only
  pass→fail regressions count). A build break or check regression ⇒
  `verify-fail`. Then a **best-effort visual probe** (Playwright screenshot
  + Claude judge): per the operator contract it NEVER hard-fails — any
  failure → `unavailable` → the run reports **`needs-review`** and stops for
  the operator to eyeball + confirm (no auto-progress/iterate). `--no-verify`
  / `--no-visual` opt out. Each link catches a distinct failure
  (broke-build / regressed-conformance / builds-green-but-absent).
- **Output.** Streamed `✓ ✗ ↷` markers; ends at a reviewable `git diff`
  + screenshot. Never auto-commits, never auto-reverts. No `fleet
  delegate` for now. **(v33.M)** The end-of-run report surfaces the agent's
  closing **summary** (captured from the `result` event into
  `DelegateResult.summary`) — for an inspect-first / report-back run that's
  the whole deliverable (no file changes). When there *are* changes it prints
  a `diff:` command + a ready-to-paste `commit:` (`git -C sites/<d> add -A &&
  … commit -m "delegate: <snippet>"`, `soft_wrap`ped so the long line
  copy-pastes intact). lamill still hands over the command rather than
  committing.
- **Doc trail (v33.H).** A successful run that changed files leaves a trail in
  the site's own docs, two writers by design. **`docs/Prompts.md`** — written
  by lamill (`append_delegate_prompt_log`), a deterministic `## YYYY-MM-DD —
  delegate` entry (summary · files · cost) in the format `project check` reads
  for "last AI prompt"; created from the standard skeleton if absent. lamill
  owns it because it knows the exact request/date/cost and the parser-sensitive
  format. **`docs/prd.md` / `docs/CLAUDE.md`** — written by the *agent*, via a
  relevance-gated system-prompt instruction (behaviour→prd, structure→CLAUDE,
  cosmetic→skip; leave Prompts.md to lamill). Both land in the same reviewable
  diff. Orchestrator owns the log; agent owns the judgment.
- **Live progress (v33.L).** The sandbox bringup (`docker run` + first-run
  image pull + in-container claude install) and the wait for the first
  stream line were silent — a dead terminal for up to a minute. `run_delegate`
  now emits an `on_progress(kind, detail)` stream (`kind` ∈ {"phase",
  "action"}: starting-sandbox → agent-starting → per-`tool_use` action →
  verifying); the CLI drives a `rich` spinner whose caption tracks it. The
  spinner animates via rich's own refresh thread, so it keeps moving even
  while `backend.start()` blocks. Presentation-only — delegate.py stays
  console-free (the hook is optional); degrades to a no-op on non-TTY.
- **Debuggability (v33.O).** A silent no-result run was hardcoded as
  "sandbox/auth failure" — a misdiagnosis that hid the real cause (usually a
  rate-limit or API error). The stream parser now recognizes `rate_limit_event`
  (status / `resetsAt` / `overageStatus`), standalone `error` lines, and
  `result.api_error_status`. `DockerBackend.stream` drains **stderr** on its own
  thread (was opened-but-never-read → could deadlock; claude's real error prints
  there) and captures the process **exit code** (was discarded), exposing both
  via the optional `last_run_evidence() -> RunEvidence` backend capability.
  `diagnose_no_result` then builds the failure reason from real evidence in
  precedence order — rate-limit → api_error → exit-code+stderr → stderr →
  the sandbox/auth guess only as a last resort. `start()` no longer swallows the
  npm install output: it proves `claude` is on PATH afterward and fails loudly
  with the install transcript otherwise. `--debug` (or `LAMILL_DELEGATE_DEBUG=1`)
  tees the raw stream-json + stderr + docker argv to
  `~/lamill/delegate-debug/<domain>-<ts>.log` for post-mortem.
- **Quota self-healing (v33.P).** On the account's 5-hour usage cap, delegate no
  longer forces a manual run→rate-limited→discard→wait→retry loop.
  `run_delegate_resilient` wraps `run_delegate`: a best-effort **host-side**
  pre-flight probe (`probe_quota_host` — a tiny `claude -p` reading
  `rate_limit_event`; the host carries the auth delegate mounts, so no doomed
  sandbox bringup), then on a cap hit (pre-flight or mid-run, off the v33.O
  `rate_limit_event`) it **waits** out the reset with a live Ctrl-C-interruptible
  countdown spinner and **retries** — bounded by `--max-wait` (6h) +
  `--max-retries` (2). **Resume-on-cap (v33.P.2):** a cap never hard-discards
  the agent's work — the partial is **kept in the tree** so the retry continues
  from it (`force` past the clean-tree preflight) instead of restarting, so a
  task too big for one quota window converges across windows. A recoverable
  backup is dropped via `checkpoint_partial` (`git stash create`+`store`, tree
  left intact); the tree is **hard-reverted only when the diff is empty** (no
  progress to keep). All bail paths (`--no-wait`, `--max-retries`, `--max-wait`,
  Ctrl-C) likewise keep the partial + print a continue (re-run `--force`) /
  discard hint. Wait-by-default; `--no-wait` (and any non-TTY context, unless
  `--wait`) fails fast. The loop is a pure orchestrator over injected
  `sleep`/`now`/`backend_factory`/`preflight_probe` (docker- and clock-free
  under test). Honesty contract: quota gates *starting*, not *finishing* (the
  cap depletes continuously). Help + every cap message names the real fix —
  enabling **org-level overage** removes the hard stop; wait/retry is the
  workaround.
- **Auto-split (v33.Q — default).** A large request burns a whole quota window
  and is hard to checkpoint, so by default delegate runs a cheap **host-side
  planner** first (`plan_subtasks` — a `claude -p` that returns a JSON array of
  ordered, INDEPENDENT, separately-verifiable, idempotently-phrased sub-tasks),
  then `run_delegate_split` runs each through resume-on-cap **in sequence,
  accumulating in the one working tree** (sub-task 2+ run with `force` to start
  from the prior sub-tasks' work; each is verify-gated against the shared clean
  baseline). The chain stops on the first sub-task that doesn't finish `done`,
  leaving the completed work in the tree. The planner **degrades to a single
  run** whenever it's unavailable / capped / returns one item, so a small or
  atomic request just runs once and a capped account falls through to the
  resume-on-cap wait. `--no-split` forces one monolithic run. Pure orchestration
  over an injected `planner`/`backend_factory`/`sleep`/`now` — unit-tested
  without docker, the network, or real time.
- **Adaptive splitting (v33.R).** Three changes after the airsucks run showed a
  coarse 2-way split left one sub-task bigger than a quota window. (1) **Finer
  planner** — the prompt biases toward MORE, SMALLER sub-tasks: one per
  enumerated item (route/page/file), and *separating* "turn the capability on"
  from "make each item satisfy it + verify." (2) **Cross-window no-progress
  bail** — `run_delegate_resilient` tracks working-tree churn across cap
  windows; a *resumed* window that caps again without growing the diff means
  the sub-task isn't converging, so it bails early (`DelegateResult.capped_out =
  True`) instead of burning more 5-hour windows. (3) **Adaptive re-split** —
  `run_delegate_split` runs sub-tasks off a depth-bounded work queue; when a
  sub-task returns `capped_out` (max-retries OR no-progress), it re-plans THAT
  sub-task into smaller pieces and runs them in its place (up to
  `max_resplit_depth`, default 1), rather than failing the chain. Any *other*
  non-`done` (verify-fail, real error) still stops the chain.
- **Fallback backend (v37) — wrap OpenHands, agent swappable.** delegate's
  `claude` CLI draws the operator's Anthropic 5h cap (overage declined). v37
  adds a *second* `DelegateBackend` for when Claude is capped: instead of
  building a coding agent, we **wrap a mature OSS one** behind the Protocol
  seam. Pick (2026-06-13) = **OpenHands** — among OSI-permissive, headless,
  container-friendly, "no-codex" options it covers the most of the six
  Claude-Code "misses" natively (real `str_replace` edit tool + JSONL events +
  exit codes that mini-swe-agent lacks). **`auto`** (the default) policy =
  Claude-primary, OpenHands hand-off on a hard cap — **both mid-run and at
  pre-flight** (already-capped-at-start hands off immediately rather than waiting
  out the ~5h reset); continues the in-tree partial (resume-on-cap is the hand-off
  mechanism); `--backend {auto,claude,oss}`. Shipped in `delegate_oss.py`
  (`OSSAgentBackend` + `OpenHandsAdapter`), wired through `run_delegate_resilient`/
  `run_delegate_split`'s `fallback_backend_factory`; image from
  `b2b/ai/openhands/Dockerfile` (`uv tool install openhands`, not `pip`).
  ADR-0026. **The wrapped agent
  is swappable:** OpenHands lives behind a small **agent adapter** (install cmd ·
  headless argv · output→`StreamEvent` parser · error/exit mapping), so
  `OSSAgentBackend` is generic over it — Codex / mini-swe-agent are future
  adapters, not rewrites. Reuses v33.O–R wholesale (resume/split/supervisor/
  verify are provider-agnostic) + v33.O's honest error-bubbling for OpenHands'
  exit codes/stderr/JSON errors. The fine-splitting (v33.R) is what makes a
  cruder fallback viable (it only gets bounded sub-tasks). Decision record +
  the swap rationale: `docs/coding-agents-survey.md` (cross-project reference).

See ADR-0023 + ADR-0026 + `docs/prd.md § v33`/`§ v37` for the full rationale.

### v53 — interactive site sessions (`project code`)

`lamill project code <domain>` starts the operator's own back-and-forth Claude
session on one site — the hand-started `cd sites/x && claude` routine, run by
lamill (ADR-0031). Unlike delegate (supervised, one-shot, skip-permissions),
the operator is at the keyboard with **normal permission prompts**. One
argument, no options.

**Container path layout — the same paths as the host.** Delegate mounts the
site at `/work` with `HOME=/cc`, so every delegate run on every site files its
transcript in one `-work` folder. `project code` instead:

| Inside `lamill-code-<domain>` | From the host |
|---|---|
| `<sites>/<domain>` (also the working dir) | the site dir, read-write |
| `$HOME` = the host's home path | a tmpfs (mode 1777), so tools can write caches |
| `$HOME/.claude`, `$HOME/.claude.json` | the host's, read-write (auth, settings, transcripts) |
| `$HOME/.gitconfig` | the host's, read-only (when present) |
| `/opt/lamill-code/claude` | the host's resolved `claude` binary, read-only |
| `$HOME/.ssh` + `$SSH_AUTH_SOCK` | the host's keys/known_hosts (read-only) + agent socket, so the session can `git push` (added 2026-11-26 after the first real session's push failed) |
| `sites/portfolio` (rw), `~/.local/share/uv` + `~/.local/bin/lamill` (ro), `~/.config/portfolio` + `~/lamill` (rw), `~/Pictures` (ro) | BUG-106 (2026-11-30): the session runs `lamill` (a uv tool install, editable from the portfolio repo; `~/.local/bin` on PATH) with its credentials, and sees the operator's screenshots |
| `/etc/passwd` entry for the host uid | home set to the host's home at start (`user_home_cmd`): ssh reads `~/.ssh` from passwd, not `$HOME` — the image's uid 1000 is `node` → `/home/node` |

Claude Code files sessions under `~/.claude/projects/<cwd, non-alphanumerics →
->/`, so a container session and a hand-started host session on the same site
share one folder and one history; `claude --continue` (passed when that folder
has a transcript) resumes across both. The host binary is mounted rather than
installed in the image because npm's package lagged the native build (2.1.197 vs
2.1.332, 2026-11-26) and lacked `--system-prompt-snapshot`; one binary also
means one transcript format for the shared folder. Runs as the host uid:gid,
`--network=host`, `DISABLE_AUTOUPDATER=1`; the container is removed on exit.

**Context.** The pack goes in with `--append-system-prompt` +
`--system-prompt-snapshot off`, so a resumed conversation is sent today's pack
rather than the one recorded on its first request. Ctrl-C belongs to Claude —
lamill holds SIGINT during the session.

**Concurrency.** One live session per site: refused while
`lamill-code-<domain>` or `lamill-delegate-<domain>` is running. Different
sites run in parallel (one container each). Claude's own subagents run inside
the session's container.

**Session log (v53.C).** After exit, lamill reads the newest transcript in the
site's folder modified during the sitting, keeps only records since the
session started (a resumed session logs just this sitting), summarises them
with `claude -p` into Asked / Changed / Decided / Open, and appends `## <date> —
code session` to `docs/Prompts.md`. The summariser runs from a scratch dir with
`--no-session-persistence`, so it never becomes the site's next `--continue`.
**The transcript format is internal to Claude Code** — the reader is the piece
to re-check after upgrades; a missing/unrecognised transcript or a failed
summary prints `✗` and exits 1, and `test_real_transcript_parses_if_present`
parses the newest local transcript in the suite as an early warning.

**Write surface.** The session edits the site as a manual session does;
lamill's own write is the `Prompts.md` entry (as delegate's v33.H). Never
commits — prints the uncommitted state and the commit command.

## 10. Implementation risks

Technical risks surfaced during phase design. Each moves to
`shipping-history.md` when its phase ships.

### Research module (v8.E + v12)

**Cross-provider API setup.** Codebase was OpenAI-only pre-v8.E. The
primary-pass decision uses the Claude CLI subprocess (not the
Anthropic API), which sidesteps a second API-key surface but limits
to the operator's local Claude subscription. The `ANTHROPIC_API_KEY`
slot in `apikeys.KNOWN_KEYS` is reserved for the eventual direct-API
mode if local-subprocess constraints surface.

**Rate-limit handling differs by provider.** OpenAI uses 429 +
`Retry-After`; Anthropic uses 429 + lowercase `retry-after` + a
tokens-remaining header. Each module currently handles its own
dialect; an `LLMClient` protocol is a candidate refactor if a third
LLM provider lands.

**Cost surprise.** `--verify` is **not sticky** — every invocation
specifies it explicitly. The output banner with `--verify` says
"verify mode (Sonnet + GPT-4o, ~$0.05/run)" so cost is visible per
call. A cost ledger (v12.F polish — `estimated_cost_usd` per pass)
unblocks a future `lamill settings cost report` aggregation without
re-fetching.

**Response parsing across model styles.** Different model families
have different markdown habits — Claude consistent, GPT-4o sometimes
uses `**header:**` or wraps in fences, Gemini even less predictable.
Parser is permissive about format variation (accepts `### foo`,
`**foo:**`, `# foo`, `## foo`). Test fixtures must include real-world
malformed responses captured during dev.

**Audit failure modes.** API down, unparseable response, or
content-filter refusal — all fall back to primary-only with a
clearly-surfaced caveat. Snapshot records
`audit_pass.ran=true, audit_pass.error="..."` and
`reconciliation.ran=false`. Don't waste the primary's verdict on a
transient audit issue.

**Markdown vs JSON mode tradeoff.** Spec recommends markdown over
JSON mode. Markdown wins on schema evolution (add a section without
breaking parse) and truncation robustness (JSON truncation breaks
everything; markdown truncation loses tail content but earlier
sections still parse). Re-evaluate if parser maintenance becomes a
burden — introducing `responses.parse` JSON mode is a small refactor.

**Prompt template substitution.** Custom `{{var}}` regex (stdlib,
no Jinja2 dep, no curly-brace collision with code-block examples in
prompts). Substitution validator raises before any LLM call if any
`{{placeholder}}` remains unfilled.

### Per-site deploy declaration (v10.A)

**TOML round-trip determinism.** `tomli-w` is the writer (`tomlkit`
is heavier than its value at personal scale). No comment preservation
on round-trip — operator edits go through `$EDITOR` directly.

**Inference logic on multiple platform configs.** Migration refuses
to auto-write when `wrangler.jsonc` + `vercel.json` (or any two)
co-exist. `--include-ambiguous` lets the operator skip the manual
step at the cost of a possibly-wrong default (priority order
`vercel.json > wrangler.jsonc > netlify.toml`, with a `notes.text`
warning).

**Interactive prompt UX for hostgator.** `set-deploy hostgator`
requires cpanel + FTP breadcrumbs. Prompts are sequential with
clear-Enter-to-skip semantics; `--non-interactive` mode rejects if
any required field is missing.

### Fleet hosting (v11.A)

**Pagination + deploy-history variability.** Each provider paginates
differently; deploy history depth varies. The `MAX_DEPLOY_LOOKBACK=10`
cap with the two-tier "≥10 consecutive failures" signal preserves
the runaway-failures case while bounding API calls (~50 calls for a
25-domain fleet, well within rate limits).

**Domain ↔ project matching edge cases.** Bare-host normalize (strip
leading `www.` from both sides). `calcengine.site` matches both
`["www.calcengine.site"]` and `["calcengine.site"]`.

**Provider conflict (same domain on both).** Two rows in the
snapshot — one per provider — make the drift visible. Rollup counts
treat as a single conflict; renderer can deduplicate visually with
the conflict glyph.

**Partial-coverage rendering.** A 401 from one walker skips that
walker entirely (footer: "Vercel skipped: token missing"); a 5xx /
rate-limit becomes a per-row `error` field with `?` glyph. The other
provider's rows still render normally.

## 11. Tracked refactors

Refactors recommended during design but not yet scheduled. Carried
here so they don't get lost.

### `data/gsc/<domain>/<date>.json` — one file, several writers (BUG-093)

`project seo` diagnostics (`property_url/sitemaps/coverage/hints`) and
`check_147` (`v16c_inspections`) share one snapshot per day — and, since
v51.C, `project seo --deep` (`deep_inspections`, a `{url: record}` map
merged per URL, each record stamped `inspected_at`). v36.D made
`save_snapshot()` merge sections, which stops same-day clobbering, but
`fetched_at` is still file-level (a `check_147` write makes stale coverage
look fresh) and most readers (`gsc_rollup`, `check_155`, `fleet focus`
funnel, `check_render`) read only the newest file. Target shape: per-section
`fetched_at`, and one reader helper that finds the newest snapshot holding a
given section (`seo_diagnose.latest_inspections` is the first instance).

### Write-call tests assert against permissive mocks (GoDaddy-class blind spot)

**Surfaced 2026-06-10** by the v31.E GoDaddy bug: `set_nameservers` used
`PUT` where GoDaddy requires `PATCH` (404 on every domain), yet the test
passed because it asserted `method == "PUT"` against an httpx `MockTransport`
that accepts any verb/path. An audit of every registrar/CF/GitHub/Vercel write
call followed.

**Audit result (good).** Every write call's `(method, path)` was verified
against the providers' official API docs and is **correct** — the GoDaddy PUT
was the only live bug. (Even the scary ones check out: CF's lone `PUT
/accounts/{id}/workers/domains` is doc-correct; Vercel's v9/v10 split is
intentional.)

**Hardened (2026-06-10).** Six under-guarded tests now assert `(method, path)`,
not just the body / a 200: `cloudflare.set_zone_setting` (had **no** HTTP test —
its caller monkeypatched it out), `gh_repo._create_repo_via_token`,
`cloudflare.delete_pages_custom_domain`, `cloudflare.purge_files`,
`porkbun_list.fetch_porkbun_domains`, `porkbun_dns.update_porkbun_ns`. This
closes the *regression* door (a future verb/path typo now fails a test).

**Residual (the real fix, deferred).** A mock-transport test still can't catch
a provider *rejecting* a method — it only confirms what lamill *sends*. Only a
**real-token integration smoke test** (one live call per write endpoint, gated
on creds in CI) would have caught the original GoDaddy bug. Not scheduled —
needs a creds-gated CI lane. Minor related nit: `delete_dns_record` accepts only
HTTP 200 while the sibling Pages-delete accepts 200/204 (low risk for DNS).

### `cli.py` monolith — split into scope-first modules

**Current state.** `src/portfolio/cli.py` is **11,095 lines** as of
2026-06-06 (was 8,782 on 2026-05-21) — 5× the next-largest module
(`hosting.py` at 2,054). Nearly every phase touches it.
Grep+offset Read is the only navigation that works at this size.
See the v35 register below — this is finding H1, the largest lever.

**Proposed split.** Mirrors the existing scope-first CLI structure
(`project` / `fleet` / `new` / `settings`):

```
src/portfolio/cli/__init__.py     ← typer app registration + global flags
src/portfolio/cli/project.py      ← project {check, fix, seo, hosting, translate}
src/portfolio/cli/fleet.py        ← fleet {check, focus, live, seo, hosting, sync, dashboard, fix}
src/portfolio/cli/new.py          ← new {bootstrap, deploy, domain, validate}
src/portfolio/cli/settings.py     ← settings {catalog, gsc, apikeys, deploy}
src/portfolio/cli/domain.py       ← domain suggest + the menu loop
src/portfolio/cli/_render.py      ← shared renderers (_render_menu, _render_bootstrap_preflight, _hg_accounts_disk_summary, ...)
```

**Trigger.** Don't undertake mid-tier. Schedule for a clear gap —
after v23 wraps and before the next feature tier kicks off. v14.B's
hard-cutover CLI restructure proved this style of work is tractable;
this is a larger cousin of that pattern.

**Risk.** High (lots of cross-references inside one file; helper
functions used by multiple command groups need careful placement in
`_render.py` vs. specific modules). Test discovery needs to follow.

### Platform-name enum drift

**Current state.** Three modules with three spellings for the same
deploy-platform values:

| Module | Spelling | Origin |
|---|---|---|
| `lamill_toml.PLATFORM_VALUES` | `cf-pages` / `cf-workers` | v10.A schema |
| `hosting.PROVIDER_*` constants | `cloudflare-pages` / `cloudflare-workers` | v11.A walkers |
| `project.PLATFORM_MARKERS` | `cloudflare-pages` only (no workers row) | pre-v15 marker map |

v15.S-followup added a `_LAMILL_PLATFORM_TO_DETECT` translation map
in `project.py` (2026-05-21) to patch the cf-workers `project check`
deploy-summary bug — but that's symptom-treating. Every new deploy-
platform addition will hit the same drift.

**Proposed fix.** One canonical `src/portfolio/platforms.py` module
exposing:

  - A single `PLATFORM` enum / constants list.
  - One short-form (lamill.toml `cf-pages` style) and one long-form
    (`cloudflare-pages` style) per platform, plus the translation.
  - The marker map (file → platform), keyed off the same enum.

`lamill_toml.py`, `hosting.py`, `project.py`, `dashboard.py` all
import from `platforms.py` instead of defining their own constants.

**Trigger.** Either (a) a new deploy platform lands (`fly.io`,
`render.com`, etc.) and the drift bites again, or (b) folded into
the cli.py monolith split since `project.py` would already be
opened during that work.

**Cost.** ~2-3h careful renaming + cross-module audit + test pass.
Low risk per-file but breadth is wide.

### `vercel.find_project_by_domain` misses BUILDING projects (v49.F)

Matches on `targets.production.alias`, which during a production build
lists only the `*.vercel.app` aliases — so the custom domain lookup fails
until the deploy is READY (seen on calcengine.site 2026-11-09). Fix: also
match the project's attached domains (`/v9/projects/{id}/domains`) or
fall back to `alias`. Not hit by `fleet ga` in practice (lookup happens
before the push).

### `.pnpm-store/` left by container builds

`new_site.build_in_container` installs with the store inside the mounted
repo; sites whose `.gitignore` lacks `.pnpm-store/` (calcengine.site,
lamill.io, lamillrentals.com, voltloop.site, washcalc.app) show it
untracked. Never committed (fleet ga commits touched files only). Fix:
point `store-dir` outside `/work`, or add a scaffold check.

### `LLMClient` protocol (existing carryover)

`{call(system, user) -> str}` with `AnthropicClient` /
`OpenAIClient` / `GeminiClient` implementations — named as a
candidate refactor (see §10 Research module risks — rate-limit
handling differs by provider) but not scheduled. Trigger: a third
LLM provider lands.

### Vestigial typer defaults on de-registered command functions

**Surfaced 2026-09-19** by BUG-090. When v14 folded `info list` /
`info expiring` / `info summary` into `fleet domains`, the functions were
de-registered as typer commands but kept their `typer.Option(...)` defaults.
A de-registered function called as plain Python binds those defaults to
`OptionInfo` sentinels, not values — silently, because `OptionInfo` is
truthy, so a `if category:` guard takes the wrong branch before anything
raises. BUG-090 fixed the two in `fleet_cli.py`.

**Ten remain** (none currently bites — every call site binds its params
explicitly, which `tests/test_fleet_domains_verbose.py` now enforces):

| Function | Module |
|---|---|
| `check_git`, `check_seo`, `check_catalog`, `check_describe`, `check_run` | `cli.py` |
| `gsc_auth`, `gsc_sync`, `info_status` | `cli.py` |
| `focus`, `check_live` | `fleet_cli.py` |

**Shape of the work:** strip the `typer.Option(...)` defaults to plain Python
defaults, mirroring `info_summary` (which v14 did clean up) and the BUG-090
fix. Each is mechanical and independent. Remove the name from
`KNOWN_VESTIGIAL` in `tests/test_fleet_domains_verbose.py` as it's cleaned —
`test_vestigial_ratchet_only_shrinks` fails if a name is left listed after
cleanup, so the ratchet can only tighten.

**Why it's debt, not a bug:** the sentinels are inert while callers pass
kwargs. The hazard is a future caller adding a bare call — exactly how
BUG-090 sat dead from v14 until someone ran the documented flag combination.
The AST guard closes that path, so this register entry is cleanup, not
protection.

### v35 — code-smell + tech-debt audit register (2026-06-06)

Output of the v35.A audit pass (four parallel sweeps: monolith
structure, duplication, error/import hygiene, dead-code/coverage).
All findings cross-verified against real call sites. This is the
prioritized debt register; v35.B+ implement it. Static read —
severities assume the failure mode is reachable in normal use
(confirm H6 at runtime before fixing).

**🔴 HIGH**

| ID | Problem | Anchor | Fix |
|---|---|---|---|
| H1 | ~~`cli.py` 11,095-line god-module~~ **DONE v35.F (approach A, incr 1–11)** — cli.py 11,095→5,848 via behavior-preserving sibling-module extraction: `console`/`cli_domain`/`research_render`/`check_render`/`bootstrap_cli`/`research_cli`/`fleet_cli`/`fix_cli`/`repo_walk`. cli.py is now the typer command-registration core + the deploy pipeline (retained as v35.E territory). cli re-exports every moved name (callers + tests unchanged). Full `cli/`-package conversion deliberately not done (operator chose sibling modules). | `cli.py:1` | — |
| H2 | `_deploy_cf_unified` is a single **1,073-line** function — steps 0–7 inlined, ~15 locals threaded | `cli.py` | **DROPPED v35.E (2026-06-08).** Outward-facing path (real GitHub/CF/DNS/registrar writes) + mock-only suite ⇒ a behavior-preserving extraction can't be validated without repeated real deploys. Pipeline works as-is; debt acknowledged + accepted. Re-open only on a substantial functional change to deploy. |
| H3 | **Latent bug:** four stack detectors with copy-pasted dep-merge that can *disagree* on the same repo | `stack_classifier.py:84`, `stack_translate.py:85`, `bootstrap.py:1746`, `check_151` | Make `stack_classifier.classify_stack` the literal single source; others call it. Extract shared `_merged_deps`/`_read_pkg`. |
| H4 | httpx client boilerplate (`_client` reuse, `own_client` close-dance ×45, `_raise_for_status`) duplicated across 6 provider clients | `cloudflare.py:83`, `vercel.py:62`, `ga4_admin.py:145`, `gsc_admin.py:201`, `godaddy.py:28` | Shared `_httpapi.py`: base client / `managed_client()` ctx + parameterized `raise_for(resp, what)`. |
| H5 | Two near-identical Google OAuth flows (GA4 vs GSC), line-for-line; diverge on token path | `ga4_admin.py:70-123`, `gsc.py:44-78` | Shared `google_oauth.py` — `oauth_credentials(config_dir, scopes, *, force)` + `save_token`. |
| H6 | **Silent `except` swallows** mask operator-visible failures (load fail ≡ "absent"; missing key ≡ "no results") | `diagnose.py:292,305,319`; `research_gates.py:814,822`; `decide.py:122,182`; `content_derive.py:228` | Capture cause into a status/error field; let config errors propagate or return a typed sentinel. |
| H7 | No shared transient-vs-permanent HTTP taxonomy — 6 ad-hoc encodings across 108 `raise_for_status` sites | repo-wide | Base `TransientHTTPError`/`PermanentHTTPError` + one body-aware `classify(status, body)`. Makes the `↷`/`✗` color-code rule fleet-wide. Pairs w/ H4. |

**🟡 MEDIUM**

- ~~`new domain` menu/decide engine (~1,400 lines) embedded in cli.py despite existing `menu.py`/`decide.py` — `cli.py:2128-3586`.~~ **DONE v35.F incr 4** → extracted verbatim to `cli_domain.py` (1,485 loc; 33 helpers/constants incl. both orchestrators + the 3 input parsers). Prerequisite: rich `Console` singleton hoisted to neutral `console.py` so cli.py + cli_domain.py share it without a cycle. cli.py re-exports every name; the `@new_app.command("domain")` callback stays in cli.py.
- bootstrap/validate render+resolve helpers inline beside their modules — `cli.py:3588`, `:4774`, `:5331-6105` → `bootstrap_render.py`/`research_render.py`.
- `project fix` engine logic stranded in cli.py — `cli.py:8512`, `:8793` → `fix_helpers.py` (`fleet fix` already delegates).
- Parked/provider host classification reimplemented 3× — `check.py:17`, `check_143:76`, `diagnose.py:73` → shared `host_classify.py`.
- `bs4` lazy-imported unwrapped in 3 SEO-check paths — `checks/seo/_live.py:381`, `__init__.py:55`, `check_095:69` → wrap per `gtrends.py:130`.
- `availability.py` RDAP broad excepts collapse transient vs permanent — `:199,328,334`.
- `project_hosting_render.py` (298 loc) has no real test coverage → add `test_project_hosting_render.py`.
- Idempotent "already exists / 409 / get-then-put" handling scattered w/ provider magic values (CF `8000018`, gh 422) → documented `idempotent_create(probe, create)` helper.

**⚪ LOW / note-only**

- ~~Dead: `fix_registry.py:96 all_fixable_check_ids` (0 refs), `data.py:362 domain_to_registrar` (docs-only) → delete.~~ **DONE v35.G** — both deleted (re-confirmed 0 refs across src/ + tests/; suite green).
- Unwrapped lazy imports of core deps (httpx/rich/dotenv/tomli_w) — conformance only; hoist to top-level.
- 191 intra-package lazy imports dodging circular imports — module-graph entanglement (esp. heavy `serp.py`); track, don't churn.

**✅ Clean (no action):** no real TODO/FIXME debt markers (the "33" were `[[todo]]` feature code + `G-XXX` placeholders); dead code well-pruned (v15.K left no residue); `ns_matches`/`_dig`/`_probe_apex_live` confirmed single-source.

**Phasing (as shipped).** v35.B `_httpapi.py` + HTTP taxonomy (H4+H7) ✅ → v35.C stack-detector consolidation (H3) ✅ → v35.D silent-swallow fixes (H6) + bs4 wrap ✅ → v35.F `cli.py` sibling-module split (H1) ✅ (incr 1–11; 11,095→5,848) → v35.G dead-code deletion ✅. **v35.E (H2 deploy extraction) DROPPED** and the remaining MEDIUM/LOW register items (H5 OAuth dedup, `host_classify.py`, `project_hosting_render` tests, lazy-import hoisting, etc.) **dropped** closing out v35 (2026-06-08) — acknowledged debt, re-open individually on real friction. **v35 is closed.**

---

## See also

- `docs/prd.md` — purpose, problem statement, target user,
  versions/phases, conformance rules, open questions.
- `docs/shipping-history.md` — archived design rationale for shipped
  phases.
- `docs/decisions/` — ADRs for load-bearing architectural decisions.
- `docs/CLAUDE.md` — Claude-specific decisions and conventions.
- `AI_AGENTS.md` — agent orientation; canonical versioning rule.
- `docs/fleet-learnings.md` — cross-site SEO / growth lessons rolled up from every site's `docs/growth.md`, `project seo --deep` runs and fleet probes. **Update it whenever a reviewed result (a site's growth.md Result/Learning, a `--deep` report, a fleet probe) teaches something new, and review the whole file at least every 6 months** (next: 2027-05-21).
