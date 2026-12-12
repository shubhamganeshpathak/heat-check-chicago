# Demo, video and submission

## 90 second script

| Time | On screen | Say |
|---|---|---|
| 0:00 | Title slide or the empty page | "Over 9,000 Chicago addresses reported no heat in five years. Fewer than 200 led to a fine, and a fine goes to the city, not the tenant." |
| 0:10 | Input box | "It's December. My apartment is 62 degrees at 9pm. Is my landlord breaking the law?" |
| 0:18 | Live trace | "The orchestrator sees a heat problem. Tavily is reading the current Chicago ordinance, and we're checking the city's violation records for this building." |
| 0:33 | Verdict card | "Yes. Chicago requires 68 until 10:30pm. Python made that call, not the model." |
| 0:42 | Citations | "Each quote is matched against the page it came from." |
| 0:50 | Filled forms and emails | "It didn't give me homework. It filled in the notice and the city complaint, found the city's address, and wrote both emails. One click, and I have the PDF." Open the PDF |
| 1:00 | Clock | "24 hours after I send it, I can withhold part of my rent. After 72, I can leave the lease." |
| 1:05 | "What it's worth to you" and the Progress tab | "Before: cold, and full rent paid. After: a dated notice, a running clock, and the amount the law lets me claim." |
| 1:15 | Type "bed bugs" | "Same box, different specialist, different law." |
| 1:25 | Menu | "A renter in Evanston lives under different rules. This one is for Chicago." |

Use a team member's own address with their OK, or leave the address out. Don't single out a stranger's building on stage.

Before going on: live check run once, saved run loaded in a second tab, phone hotspot ready, notifications off, browser zoom 125%.

**If it stalls:** "The venue Wi-Fi is slow, so here is a saved run from earlier." Never present a saved run as live.

## Likely questions

- **Why not just ask a chatbot?** It can quote a wrong section number with confidence. We check each quote against the page, and compute thresholds and deadlines in code.
- **What if the sources disagree?** They do. The city page and the Chicago Bar Association cite different section numbers for the heat rule, so the letter names the ordinance and leaves the number out.
- **Is this legal advice?** No. It is information and a draft, and it points to a tenant hotline before anyone withholds rent.

## Submission: target 2:45pm, deadline 3:00pm

- [ ] Repo is public and opens in a private window. No keys in the history: `git log -p | grep -iE "sk-ant|tvly-"` prints no real key
- [ ] Video is 2 minutes or less and its link works signed out
- [ ] Emails and LinkedIn links for all three
- [ ] Track: City Hall Decoded
- [ ] Tavily skills: list only what the code really uses. Expected: Search, and List for the help finder. Add Research only if it was built
- [ ] Description, edited to match what works:

> Heat Check Chicago tells renters whether their landlord is breaking Chicago housing law. An orchestrator built on Claude routes the problem to a specialist, Tavily pulls the current ordinance, and the app returns a verdict, the tenant's legal deadlines, and a letter ready to send. Every quote is checked against its source, and the building's own city violation history is included.
