# Test the app

## Run it

```bash
git pull                      # or: git clone https://github.com/shubhamganeshpathak/heat-check-chicago.git
cd heat-check-chicago
uv sync                       # no uv? brew install uv
cp .env.example .env          # skip if you already have a .env
```

Open `.env`, add `ANTHROPIC_API_KEY` and `TAVILY_API_KEY`, and change `APP_MODE=mock` to `APP_MODE=live`. Then:

```bash
uv run uvicorn backend.app:app --reload --port 8000
```

Open http://localhost:8000. Changed `.env`? Stop the server and start it again. With no keys, leave `APP_MODE=mock`: you can check the design, but every check returns the same sample.

Use your own keys, or ask for the team key in a private message. Never commit a key.

## Try these

| Type this | Expect |
|---|---|
| It's 62 degrees at 9pm and the radiators are cold | Asks about written notice, then a violation. 62° vs 68° |
| It's freezing in here | Asks for temperature, who controls the heat, and notice |
| It's 70 degrees at 9pm, building heat | No violation, calm tone |
| I have my own furnace and it's 60 degrees | Unclear, explains the different rule |
| I found bed bugs in my bedroom | 5 day and 10 day deadlines |
| My landlord kept my deposit | Says it isn't covered yet, shows the hotline |
| The heat example in Spanish, Polish or Chinese (set the letter language) | Letter in that language, quotes in English |
| Add your own address | Your building's city violations |

## Also check

- Every quote says "Quote found in source", and its link opens a page with those words
- "I sent my letter just now" shows real dates, and the calendar file opens
- Copy, Print and Open in email all work
- The rent calculator changes when you move the slider
- It reads well on a phone-sized window and from the back of the room

## Found a bug?

Post what you typed, what you saw and a screenshot. Fix it on a branch if it's in your area, and run `uv run pytest -q` before pushing.
