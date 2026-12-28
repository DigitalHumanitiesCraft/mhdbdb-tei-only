# AGENTS.md

Operational briefing for every agent session (Claude Code, Codex, Antigravity). This file carries the rules. **Reasons, measurements and incidents stand under the same headings in [docs/AGENTS-BELEG.md](docs/AGENTS-BELEG.md)**, which is not loaded: read its section before you change or delete a rule here. Keep this file under 24,000 bytes (Antigravity cuts the rest off) and put no `CLAUDE.md` next to it: Claude Code would load that one instead (ADR-022).

## Project in One Paragraph

MHDBDB TEI Repository: 691 TEI-encoded Middle High German texts with semantic annotations. **Frontend-only** (GitHub Pages, no backend), pre-built JSON indexes instead of runtime XML parsing. Audience: medievalists and DH researchers. It is an **active project with ongoing ingest**, so every data change must propagate through the derived layer (indexes, corpus-derived `variants.xml`) or it drifts silently. Mandatory step sequence: `docs/DATA-MODEL.md` → Data-Change-Lifecycle. Ingest: same file → Ingest procedure.

## Documentation Hub

@docs/INDEX.md is the catalog of the 15 promptotyping documents. Claude Code imports it here, any other agent opens it first. Not part of that set: `docs/AGENTS-BELEG.md`, `docs/features/` (planning docs, alive only while their issue is open) and `docs/playbooks/` (reusable session procedures).

**Data that belongs to this project but may not live in it is listed in `sources/INVENTAR-ARCHIV.md`**, each holding with its licence condition and a byte count. If a script's data is missing, look there before asking KZW.

### Language and constraints

- **Users** (`hilfe-*.html`, `impressum.html`, every page seen in the browser): German.
- **The `docs/` set** (the 15 documents): uniformly English. German stays where it is *data*: frozen corpus header wording, attestations, work titles, notes from `contributors.xml`.
- **Working notes** (`AGENTS.md`, `docs/AGENTS-BELEG.md`, `JOURNAL.md`, `journal-archive.md`, `fehlerjournal.md`): no language rule, never translate for its own sake. Commit messages and comments in `scripts/` are German by habit.
- **Red lines go to `fehlerjournal.md` in the root**, not into the JOURNAL.
- **No em-dashes (U+2014) in `.md` or in user-visible HTML, in any folder.** Use a colon, a comma, a parenthesis or a sentence of its own. If the dash is the subject (a quoted title, a bibliographic entry), put it in backticks. Only code comments are exempt. Gate: `scripts/audit/check-no-em-dash.py`, for Markdown only on lines a PR adds: existing text is never rewritten for it.
- **Real umlauts (ä ö ü ß) wherever German prose is written** (delivered pages, German in `.md`), not in `scripts/`.

## Directory Layout

```
assets/js/, assets/css/  # Main site
authority-files/     # 8 XML authority files (source of truth)
tei/                 # 691 TEI corpus files plus GSP (replaced by COR_M11, #139)
data/, api/          # Generated: indexes (.json.gz), static JSON API
sources/             # Legacy and third-party sources, not normative
schema/              # RELAX NG (mhdbdb, mhdbdb-authority) + examples
scripts/             # Python build scripts (topology: scripts/README.md)
ingest/              # Review artefacts of ingest and disambiguation runs
examples/            # Archived example review pages
includes/            # Nav/footer/Matomo, injected by build-pages.py
playground/          # Research tool (self-contained sub-app)
lemma/               # Persistent lemma pages (#42)
textreihen/          # Text-series typology subsite (#93)
testing/             # Playwright tests
docs/, publications/ # Knowledge documentation; blog posts, reports
temp/                # Scratch, gitignored, never commit
```

## Commands

```bash
npm run serve             # Dev server on :8080
npm test                  # Playwright. The VERDICT line is the result, not the console summary or exit code. NEVER `npx playwright test` from root
npm run test:changed      # specs touched since origin/main; does NOT replace npm test before a push
npm run test:quick        # three core specs as a smoke test
python scripts/build-authority-index.py   # likewise build-corpus-index.py, build-api.py
```

### Frontend work is verified in Chrome by the session itself

**Every frontend change, by the session or one of its agents, is looked at in Chrome (Claude in Chrome) by the session itself before it reports the work as done**, with the exceptions below (chsteiner, 2026-11-06). This replaces neither `npm test` nor an acceptance by KZW or Julia. Do not hand chsteiner a visual check you can do yourself.

- **Where:** locally (`http://localhost:8080/...`) before the push, the live site after merge and deploy. Report what was measured, with a screenshot where the change is visual.
- **Without Claude in Chrome, outside playbook runs:** report the work as done with the line `Chrome-Prüfung nicht möglich` in the final report and the PR body, and at the start of a line in the commit message that lands on `main`. This is no standing merge approval.
- **Catching up:** by a session with Chrome or by the acceptance. A session with Chrome that touches the frontend looks for open checks and records each one it does as a line `Chrome-Prüfung nachgeholt: <short sha of the commit with the first line>`. An acceptance that closed the ticket counts as caught up, and the next session that notices records it.
- **Both lines must reach `main`** through the squash message. Exception: a check caught up within the same PR leaves both out. Open is `git log origin/main --grep "^Chrome-Prüfung nicht möglich" --format=%h` minus the shas in `git log origin/main --grep "^Chrome-Prüfung nachgeholt:" --format=%B | grep "^Chrome-Prüfung nachgeholt:"`.
- **Playbook runs are stricter:** `docs/playbooks/BETRIEBSVERTRAG.md` rule 14 requires the check, and only the kickoff can exempt a run without Chrome.
- **Viewport width:** `resize_window` has no effect on a maximized window. Load the page into a same-origin iframe of the exact width (`border:0`) and measure inside `contentDocument`.

## Hard Constraints

- **TEI namespace** `http://www.tei-c.org/ns/1.0`, always. **UTF-8** in all files.
- **Desktop-only** (min 1200px), **IndexedDB required**.
- **Position counting**: only `<w>` elements with `@lemmaRef`; Python and JS must match exactly.
- **Data before schema**: when existing data conflicts with the schema, migrate the data, do not loosen the schema. Loosen only where the migration would be disproportionately expensive or semantically dangerous, and then with a `GAP` comment in the schema.

## Git Rules

- **Commit, push, PR and merge need no separate approval once everything required has run** (chsteiner, 2026-10-07). Required:
  - the gates and builds the change touches (for data, the full Data-Change-Lifecycle),
  - `npm test` with a green VERDICT line wherever a test can catch the change,
  - `reviewer` with no open finding that changes behaviour,
  - for the merge also a green CI and the review bot's comment read (a red bot is not a finding, see below).
- **Ask instead when** something is red, a finding stays open, the decision belongs to someone other than the human at the terminal (chsteiner, KZW, Julia, Linda, an external party), or the step cannot be undone (force push to a shared branch, deleting a branch someone else uses; `--force-with-lease` on your own `claude/*` branch after a rebase is routine). The approval holds for every session with a human at the terminal. Playbook sessions get their scope from their kickoff alone.
- **Merge as a squash** with a message of its own and no closing keyword, then fast-forward the local `main`. The message carries over every marker line from the PR body and branch commits (`Ohne Review:`, `Chrome-Prüfung` with the exception above). An issue whose acceptance is still owed stays open.
- **Concurrent sessions share the working directory**: never `git add -A` or `git add .`, always stage files by name.
- Never force push to `main`.
- **Small changes go straight to `main`**: no branch, PR, CI wait or `reviewer` round. Small is what the `description` in `.claude/agents/reviewer.md` says: a single spot that is neither code, data, a hook nor rule text (this file included) and no hard-to-reverse step. Its other two cases (a purely mechanical diff, entries in the directory tree of this file) skip only the `reviewer` round. Everything else takes branch, PR and review, in particular code, data, build scripts and anything a gate or test can catch.
- **A commit without any `reviewer` round carries a line starting with `Ohne Review: <reason>`.** Not needed: a commit that touches only the reviewer's memory, and the push after the second narrow round, which says so in its own words.
- **Evergreen issue #44: NEVER close**, no `Closes #44` or `Fixes #44`.
- **A closing keyword (`Close`, `Fix`, `Resolve`, any inflection) never stands in front of an issue number, not even negated**, neither in a commit nor in a PR body: GitHub reads no "not". Write "Bezug: #N, bleibt offen".
- **`reviewer` before the first push of every PR branch, mandatory**, except for the cases above. It runs on Opus, in autonomous runs too; `model: fable` only when chsteiner calls for it. Follow-up rounds and the handover are defined in `.claude/agents/reviewer.md`. Whoever pushes after the second narrow round without a further one says so in the commit. Never `advisor` for a diff.
  - **On a diff that fixes something, the handover asks: what has this change made true that could be false before?** A check built on the opposite may have lost its subject.
  - **If a session may not spawn agents**, ask for the review **before** pushing, not after.
- **The local review carries every PR, data PRs included. A red CI review bot is neither a finding nor proof that there is none: open its comment.** No rerun, no splitting the PR into a corpus and an index commit, no hunting for a config switch. The bot cannot execute Python: the numbers of a measurement PR are for the local round.
- **Which files a PR changes** comes from `git diff --name-only origin/main...<branch>`, or `<squash>~1 <squash>` once merged, never from `changed_files` in the API or `gh pr view --json files` (cap of 100). Whether the platform computed a diff shows only in the `<changed_files>` block of the job log. `skipped` or `cancelled` says nothing about the review.
- **If a PR's checks stay empty, read `gh pr view N --json mergeable` before waiting**: a conflicting PR runs nothing at all. `UNKNOWN` is normal for a few seconds. More: [DEVELOPMENT.md → CI: Claude Review Bot](docs/DEVELOPMENT.md#ci-claude-review-bot).
- Rebuild indexes after modifying XML in `authority-files/` or `tei/`.
- **Tests never need permission, nor does any other check worth running** (chsteiner, 2026-08-24): before a push, after a data change, as a verification at the end of a task. Tests run before every push. A green test run alone is no release: that is the first rule here.
- **Before every push, run `python scripts/audit/ci-lokal.py`** (`--ereignis push` for a direct push to `main`). It checks `HEAD`, not the working tree: commit first. A step without a class in its table is a hard error: classify it there. **`--lang` is mandatory whenever the diff triggers a long step** (the script warns), and runs with `run_in_background`. `npm test` is not included.
- **A red `Laufzeitbudget (#564)` step on a PR is not noise**: fix the slowdown, or raise the budget in `scripts/audit/runtime-budget.json` in the same PR with a reason line. For `Messung nicht moeglich` (exit 2) no budget increase helps. One restart for runner noise is allowed. On `main` and in scheduled runs the step blocks nothing and comments in #574.
- Update `docs/` when architecture changes.

### Commit Format

Brief description, blank line, `## Changes` with bullets, blank line, `Co-Authored-By: Claude <noreply@anthropic.com>`.

### Branches

`main` is production; everything else is a topic branch off it (`claude/*`, `docs/*`, `fix/*`, `feature/*`). `initial-data-wrangling` is archived.

## Self-Inflicted Overhead

- **A finding is itself a claim.** Measure before adopting it, whether from the bot, the `reviewer` or a human.
- **A statement about what a gate does is backed by running it, not by quoting its source**: create the state in question, run the gate, restore, check the restore. First check that the probe hits the place in question. For a new or changed test, and a diff that replaces a gate, the `reviewer` definition applies.
- **No claim in a comment that does not hold.** Every number is measured; what the statement does not need is deleted.
- **A number that needs a human definition of what counts does not go into a gate.** In prose it is dropped or replaced by an order of magnitude, never by "all" or "each". It stays only if an argument stands on it, with date and method.
- **From review round 3 on, wording findings are settled by shortening the comment.** What a round reports gets handled.
- **No full CI run for comment-only commits.**
- **Issue threshold:** a finding becomes a ticket only if it needs a **decision** the agent may not take, needs a **human**, or is a **work package of its own** (ingest, corpus change, more than half a day). Everything else is fixed on the spot or dropped.

## Asking, and what has to happen before you ask

- **Uncertain decisions always go to a human, but only after all serious sources (authority data, dictionaries and so on) have been checked** (@wachauer, 2026-09-10, #28). Never write an uncertain assignment into the data as if it were settled.
- **For a corpus or authority decision, look at the attestations with their context, not the headword**, and at what the existing annotation says. Then judge. What stays uncertain goes on a list for the human, not into `lexicon.xml`. A one-text lemma is almost never modern geography.
- **An absolutely unambiguous error in the data is corrected on the spot, without asking** (chsteiner, 2026-12-16), in any data, annotation, header or authority file. Unambiguous means all of: checked at every place that is changed, the old value cannot be right there, the right one is certain, and no source contradicts (for a lemma: the context of each attestation and the dictionaries). Anything else stays as it is and goes on the list for the human. The correction runs through the full Data-Change-Lifecycle and the `reviewer`.
- **A modern translation counts among the sources, and one with uncleared rights never leaves the machine** (@wachauer, #147, #743). Where a source's rights note names a New High German translation, read it before asking. If its rights are not cleared, none of its wording goes into the repository, a commit, a PR body or a comment, only our own verdicts. Details: [DATA-MODEL.md → Ingest procedure](docs/DATA-MODEL.md#ingest-procedure-taking-in-new-texts).

## Corpus scope, in one line

**Texts written before 1600** (@wachauer, 2026-09-10, #263). A text has to pass the period **and** the licence, both before Stage 0, the period first. Details: `docs/RESEARCH.md` → Corpus Scope and Rights Basis.

## Working an Issue

- **Read the comments, never only the body. Always** (chsteiner, 2026-09-06): the body is the oldest text in the ticket. `issue_read` with `method: "get_comments"`, paging through, or `gh issue view N --json title,body,comments`. The bare `gh issue view N` shows only the body.
- **Never start an `auto:blocked` or `auto:frozen` issue "anyway".**
- **A merge is not an acceptance.** Where KZW, Julia or an external reviewer still has to sign off, the issue stays open.
- **Simple acceptances go to Julia first, KZW second** (@wachauer in #378, 2026-10-09). Simple means playing through proposed test steps: UX, no deep MHDBDB expertise, not time-consuming.
  - The comment starts with `@juliahin Abnahme: <what to check>?` and mentions `@wachauer` further down. The ticket carries `wait:julia` **next to** `wait:kzw`. If it passes, Julia closes the issue.
  - Anything that needs deep expertise or much time goes to KZW alone. Exception: complex acceptances on the Wenzelsbibel (WZB) or semantic disambiguation may go to Julia too.
  - This holds as long as Julia is employed in DIA-XAI. Linda or Laura are announced as successors, not yet in force.

## Issue Labels

**Exactly one label per axis** (`auto`, `area`, `effort`), plus `wait:*` and two flags. Legend and per-person lists: body of **#44**.

- **`auto:*`** governs what a session may do: `auto:full` (just do it) | `auto:pair` (needs Chris's time or authority) | `auto:blocked` (waits for an answer from a third party) | `auto:frozen` (parked until a date in the thread: do nothing, ping nobody, no `wait:*`). A missing label turns the daily run red.
- **`area:*`**: `data` | `frontend` | `playground` | `pipeline` | `docs` | `orga`
- **`effort:*`**: `small` (an hour or less) | `medium` (half a day) | `large` (a day or more)
- **`wait:*`** (`kzw`, `julia`, `linda`, `extern`): only on `auto:blocked`, mandatory there, more than one allowed. Everyone outside the team is `wait:extern`, with the name in the ticket. Any other value breaks the daily run.
- **Flags**: `ingest` and `evergreen` (#44 only, exempt from the axes).

**Who is on turn is computed from the thread, not kept in a label:**

- **To ask a person, start a comment with `@<login> Frage:` or `@<login> Abnahme:`**, the rest of that line being the question in one sentence that ends in `?` and makes sense without the thread. An acceptance adds the live URL and test steps. Two people get one such line each. On an old thread, edit the line onto the top of our latest comment only if that comment is newer than the person's last one, otherwise post a new comment. A ticket without such a question to them stands in nobody's list: under "Frage fehlt" if they have never written there, under "Ball bei uns" if they have.
- **Their reply puts the ball with us**, and a status note does not move it back: ask anew, relabel or close. An acceptance to Julia after KZW's reply counts as our answer to it. More than 7 days turns the daily run red.

**In #44, everything between the `PERSONEN` and `MATRIX` markers is generated** (`scripts/audit/build-issue-matrix.py`, daily). The rest is hand-written and dated. **Re-label every issue a session touches, in the same session.**

## Temporal Artifacts (promptotyping convention)

- **Feature docs** (`docs/features/`) live while the issue is open. Then move the critical knowledge into the stable docs and delete them.
- **Playbooks** (`docs/playbooks/`) are reusable and stay. After each session: work in the lessons, refill the session-specific appendix, move the core knowledge into the JOURNAL. They authorize NOTHING by themselves and run only after an explicit kickoff by the user, with `BETRIEBSVERTRAG.md` copied verbatim into the prompt. Entry point: `docs/playbooks/README.md`.
- **Health checks**: procedure, check list and when one is due are in `docs/playbooks/DOKU-CHECK.md`. Scorecard → JOURNAL.md, action items above the issue threshold → issues, **no .md report in `docs/`**. Out of turn on request, and after new build scripts, changed algorithms, new authority files or TEI elements.

## Gotchas

- **Angle bracket entities** (`&lt;`, `&gt;`) in `<pc>` are correct XML, not bugs.
- **Nav and footer are build-injected**: edit `includes/` and run `scripts/build-pages.py`, never the HTML pages (gate: `--check`). The mobile menu stays inline.
- **Zotero**: use `--offline` for reproducible builds (`.zotero_cache.json` is gitignored). Its sync capitalizes German title words except articles and prepositions.

## Key Patterns

- **3-stage lemma resolution** (`assets/js/lib/lemma-resolve.js`): exact match → variants dictionary → prefix match in both directions, never unbounded substrings (#224).
- **Lemma highlighting** (`assets/js/lib/lemma-match.js`): `@lemmaRef` must contain the id as an exact whitespace-separated token, never as a substring. CONTRACTS.md §B.1.
- **MHG normalization** (`assets/js/lib/text-normalizer.js`): `â→a, ê→e, î→i, ô→o, û→u, ä→ae, ö→oe, ü→ue, ŏ→oe, ŭ→ue`, plus a/o/u + U+0364 → ae/oe/ue (#780).
- **Pre-built indexes**: versions in TEI-MODEL.md §11 (source of truth), schemas in DATA-MODEL.md.
