# The plan

> **Status at 1:15pm: the app is built end to end and runs live.** Chat, follow-up questions, Tavily research, verdict, clock, letter, 311 answers, building record and the before/after panel are in `main`. Don't rebuild them. What's left:
>
> | Who | Now |
> |---|---|
> | A | Test and fix the live app, save the fallback run |
> | B | Try to break it: odd inputs, bed bugs, Spanish, bad addresses. Check every claim in `LAW_FACTS.md` marked Recheck |
> | C | The story, pitch and video: start with [USER_STORY.md](USER_STORY.md) |
>
> **1:55pm:** Morgan's Check and Progress design is now the UI, with the filled forms and emails built into its steps.
>
> The person guides describe the original build tasks and are now background reading.

**One-liner:** A Chicago renter describes a housing problem. An orchestrator picks the right specialist, pulls the current Chicago ordinance, says whether the landlord is breaking the law, starts the tenant's legal clock, and drafts the letter. Every quote is checked against its source.

**Track:** City Hall Decoded. **Judged on:** local impact (breaks ties), it works, real Claude + Tavily, demo clarity.

## How it works

```mermaid
flowchart TD
    U["Tenant: 62°F at 9pm, no heat"] --> O["Root orchestrator (Claude)<br/>picks the issue, extracts facts"]
    O --> E["Evidence (Tavily Search + Extract)<br/>current ordinance text"]
    O --> H["Help finder (Tavily Search)<br/>hotlines, warming centers"]
    O --> B["Building record<br/>City of Chicago violations data"]
    E --> R["Rules (Python)<br/>threshold and deadlines"]
    R --> S["Specialist (Claude)<br/>verdict, letter, 311 script"]
    B --> S
    S --> C["Citation check (Python)<br/>is the quote really on the page?"]
    C --> V["Verdict card, clock, letter"]
    H --> V
```

One orchestrator, one pipeline, and a specialist per issue. A specialist is a small config (queries, rule function, prompt notes), not a separate system. That is what makes the second issue take minutes.

## What we build, in order

| Priority | Item | Done when |
|---|---|---|
| 1 | **Heat**, end to end, live | 62°F at 9pm gives a verdict, clock, letter, and verified quotes |
| 2 | **Building record** by address | Real violations appear in the report |
| 3 | **Before / after panel** (`docs/IMPACT.md`) | Live city totals and the money view |
| 3 | **Saved run** fallback | One click shows the last good real run, labelled as saved |
| 4 | **Bed bugs** | Proves the orchestrator routes: same box, different specialist |
| 5 | Two-pipe buildings | September/October and May/June 64°F rule handled |
| 6 | Repairs, deposit | Only if 1 to 4 are solid at 2:00pm |
| Menu only | Rent increase, late fee, foreclosure | Shown as "coming next", not clickable |

Heat + bed bugs is the demo. If time runs short, cut from the bottom.

## Why this can win

- **Only in Chicago.** The city's own data has an exact violation for this, "HEAT UNIT ADEQUATELY". Since heat season began on September 15, 2026 the city has recorded **69 of them at 61 addresses** (queried Dec 12, 2026, dataset `22u3-xenr`, code `CN132016`). Enter your address and see your own building.
- **Citations that are actually checked.** Most teams show links. We match each quote to the fetched page.
- **The model can't get the math wrong.** Thresholds and deadlines are Python.
- **It handles conflicting sources.** The city's page calls the heat rule section 14X-8-803. A September 2026 Chicago Bar Association article cites 14X-8-802. We say so instead of picking silently.

- **It shows what silence costs.** See [IMPACT.md](IMPACT.md).

Cheap extras once everything works: letter in Spanish, Polish or Chinese (`language` is already in the contract); calendar file for the 24 and 72 hour marks.

## Clock

| Time | Everyone | Gate |
|---|---|---|
| 1:00 | Clone, `uv sync`, mock app running, keys in `.env` | Mock report shows on all three laptops |
| 1:35 | **Checkpoint 1.** Merge to `main` | A: both Claude calls work on sample sources. B: heat sources and rule work. C: full UI on mock |
| 1:50 | **Checkpoint 2.** `APP_MODE=live` | Heat runs end to end. **Save the first good run** to `fixtures/saved_run.json` |
| 2:10 | **Feature freeze** | Bed bugs works or is cut |
| 2:15 | Record the video | 2 minutes or less |
| 2:35 | README final, repo public | Link opens in a private browser window |
| 2:45 | **Submit** | Hard deadline 3:00 |

## Risks

1. **Government sites block bots: tested, and Tavily gets through.** Direct fetches of several city pages returned 403. Tavily Extract (`basic`) read all of them at 12:55pm: the heat ordinance page, Municipal Code 5-12-110, the city RLTO summary PDF, tenants-rights.org and illinoislegalaid.org. This is also a good answer to "why Tavily?"
2. **Credits missing.** One working key per service is enough for the whole team. Share it privately, not in the repo.
3. **Slow run on stage.** The live trace covers the wait. If it passes 45 seconds, press the saved-run button and say that it is a saved run.
4. **Wrong law on screen.** Only `docs/LAW_FACTS.md` numbers marked confirmed go in `rules.py`.
