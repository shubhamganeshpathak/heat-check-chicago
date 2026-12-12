# Handled

Your apartment is 62°F at 9pm. Is your landlord breaking the law?

Describe a housing problem. Handled finds the current Chicago rule, tells you where you stand, starts your legal clock, then fills in the notice and the city complaint and writes the emails to send them with. Each quote is checked against the page it came from.

Built with Claude and Tavily at the Claude Community x Tavily Build Day, Chicago, December 12, 2026.

> **Status:** works end to end for heat, bed bugs, repairs and security deposits.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and Python 3.11+.

```bash
uv sync
cp .env.example .env
uv run uvicorn backend.app:app --reload --port 8000
```

Open http://localhost:8000. Mock mode needs no keys. For live mode, add both keys to `.env` and set `APP_MODE=live`.

Test checklist: [docs/TESTING.md](docs/TESTING.md).

## Building it

Start with [docs/PLAN.md](docs/PLAN.md), then your guide: [A: Orchestrator](docs/PERSON_A_ORCHESTRATOR.md), [B: Evidence](docs/PERSON_B_EVIDENCE.md), [C: Experience](docs/PERSON_C_EXPERIENCE.md). The story and the numbers: [docs/USER_STORY.md](docs/USER_STORY.md), [docs/IMPACT.md](docs/IMPACT.md). Legal facts and sources: [docs/LAW_FACTS.md](docs/LAW_FACTS.md).

Information and drafts, not legal advice. The `tavily-sdk` skill in `.claude/skills/` comes from the [Tavily hackathon starter](https://github.com/lakshyaag-tavily/tavily-hackathon-starter) (MIT).
