# context-gap-skills

Two original Claude Code skills that close the two context gaps a
`CLAUDE.md` file can never fix, no matter how carefully it is tuned:

1. **The web scraping gap.** Built-in page fetching is lossy: pages are
   run through a smaller summarizing model with tight quote limits, raw
   `curl` gets blocked by anti-bot sites and cannot render JavaScript
   apps, and large pages get truncated. When you want the agent to use a
   full tutorial, spec sheet, or long discussion thread as a build spec,
   a summary is not enough.
2. **The backend integration gap.** Agents discover backend state
   through many partial calls (list tables, describe one table, probe a
   query...), each returning a fragment. Wrong assumptions surface late,
   as opaque errors, and the agent burns tokens in retry loops.

This repo packages both fixes as installable skills plus standalone,
stdlib-only scripts you can run directly:

- **`web-content-fetch`** -- a tiered page fetcher: plain request ->
  browser-profile request -> optional escalation to an external
  scraping/unblocker API (configured only via placeholder env vars
  `SCRAPER_API_URL` / `SCRAPER_API_TOKEN`; nothing is required for the
  first two tiers). Outputs the *complete* extracted page text.
- **`backend-snapshot`** -- one command that captures an entire SQLite
  database (tables, columns, foreign keys, indexes, row counts, sample
  rows) as a single Markdown or JSON context document, so the agent
  reads the whole backend state once instead of re-discovering it
  piecemeal.

## Code map

| Path | Responsibility |
| --- | --- |
| `skills/web-content-fetch/SKILL.md` | Skill definition: when to reach for the tiered fetcher and how to report which tier succeeded. |
| `skills/web-content-fetch/scripts/tiered_fetch.py` | Runnable tiered fetcher (stdlib): plain -> browser headers -> scraping API; HTML-to-text extraction. |
| `skills/backend-snapshot/SKILL.md` | Skill definition: snapshot before coding against the backend; regeneration and data-handling rules. |
| `skills/backend-snapshot/scripts/snapshot_backend.py` | Runnable SQLite introspector emitting one Markdown/JSON snapshot document. |
| `examples/make_demo_db.py` | Builds `examples/demo.sqlite` (users/documents/permissions) to try the snapshot on. |
| `install.sh` / `install.ps1` | Copy both skills into `~/.claude/skills` (override with `CLAUDE_SKILLS_DIR`). |
| `requirements.txt` | Empty on purpose -- standard library only. |

## Architecture

```mermaid
flowchart TD
    subgraph agent [Claude Code session]
        TASK["task: build from a web spec<br/>against an existing backend"]
    end
    TASK --> WF["web-content-fetch skill"]
    WF --> T1["tier 1: plain request"]
    T1 -->|blocked / error| T2["tier 2: browser-profile request"]
    T2 -->|blocked / error| T3["tier 3: scraping API<br/>(SCRAPER_API_URL + token, optional)"]
    T1 & T2 & T3 --> TEXT["full page text -> build spec"]
    TASK --> BS["backend-snapshot skill"]
    BS --> SNAP["one-shot introspection:<br/>schema + FKs + indexes + counts + samples"]
    SNAP --> DOC["single context document"]
    TEXT --> CODE["agent writes code with complete context"]
    DOC --> CODE
```

## Run it

```bash
# install the skills (Claude Code picks them up per their descriptions)
./install.sh            # or: pwsh install.ps1 on Windows

# or use the scripts standalone:
python skills/web-content-fetch/scripts/tiered_fetch.py https://example.com
python examples/make_demo_db.py
python skills/backend-snapshot/scripts/snapshot_backend.py examples/demo.sqlite
```

Optional tier-3 escalation (placeholders -- never commit real values):

```bash
export SCRAPER_API_URL="https://api.your-provider.example/unlock"
export SCRAPER_API_TOKEN="..."
```

## Upstream projects

The two gaps and the skill-based fix are inspired by real production
skill sets -- see [Bright Data's skills](https://github.com/brightdata/skills)
for scraping/unblocking at scale and
[InsForge](https://github.com/InsForge/InsForge) for a backend designed
to hand agents complete context (SDK, CLI, debug, and integrations
skills). This repo distills the same patterns into minimal,
provider-neutral, stdlib-only components. General skill format:
[Anthropic skills documentation](https://docs.anthropic.com/en/docs/claude-code/skills).
