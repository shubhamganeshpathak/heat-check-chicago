# Test Handled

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
| Repairs are not being completed | Asks what's broken. 14 days, deduct up to $500 or half the rent, 311 complaint |
| Security deposit not returned | Asks move-out date and amount. 45 days, two times penalty, demand letter. No 311 step |
| My rent went up | Says it isn't covered yet, shows the hotline |
| The heat example in Spanish, Polish or Chinese (set the letter language) | Letter in that language, quotes in English |
| Add your own address in the details form | The agent trace shows your building's city violations |

## The forms

When the chat asks who the forms are from, press **Use example details**, or type your own.

- "Download all forms (PDF)" has the filled notice, the city complaint and a records page
- "Get email with form attached" downloads a draft. Open it in Apple Mail or Outlook: address, subject, message and PDF should be there
- "Write it in my mail app" opens your mail app with the text, and downloads the PDF to attach
- Open "Read or edit the notice", change it, download again, and check your edit is in the PDF
- Press "Skip, leave blanks": the forms should show [blanks], not made-up names
- **Don't send test emails to the city's address, and don't file a test 311 request**

## Also check

- Every quote says "Quote found in source", and its link opens a page with those words
- In Progress, "I sent it" on the notice step shows real dates, and the calendar file opens
- The copy buttons work
- With a monthly rent, the answer ends with dollar amounts. City fines stay separate
- It reads well on a phone-sized window and from the back of the room

## Found a bug?

Post what you typed, what you saw and a screenshot. Fix it on a branch if it's in your area, and run `uv run pytest -q` before pushing.
