# Person C: Experience, demo and submission

You own everything the judges see: the page, the README, the video, the form. You can work on mock data from minute one, with no keys.

**Paste this into Claude Code:**

> I am Person C. Read CLAUDE.md, docs/PLAN.md, docs/PERSON_C_EXPERIENCE.md, docs/DEMO.md, backend/models.py, fixtures/report_heat.json and frontend/app.js. Create branch c-experience. Build the page against the mock API and show me it running early.

Stack: plain HTML, CSS and JavaScript in `frontend/`. No framework and no build step. `runCheck()` in `app.js` already handles the stream.

## Tasks

**1. Input (by 1:15).** One large text box, optional address and ZIP, language picker (English, Español, Polski, 中文). Two example chips: "62° at 9pm, cold radiators" and "Bed bugs in my bedroom".

**2. Live trace (by 1:25).** Show each `step` as it arrives: which agent, what it did, and the URLs in `detail`. This is how judges see Claude and Tavily really working, so make it prominent.

**3. Report (by 1:40).** In this order:
   1. **Verdict card:** large 62° next to the required 68°, headline, caveats
   2. **The clock:** 24h and 72h. With no `due_at`, say "starts when you send the letter"
   3. **Citations:** quote, source, official or nonprofit, and a "quote matched" or "not matched" mark from `verified`
   4. **Letter:** editable, with Copy and Print
   5. **311 script** and next steps
   6. **Your building:** total, open, heat-related, newest rows
   7. **Help list**, with tappable phone links

**4. States (by 1:50).** Error line with a "Show a saved run" button (`GET /api/saved`, which may return 404). A visible label when `mode` is `saved` or `mock`. Empty sections disappear. Fallback when `building` is null.

**5. Before / after panel (by 1:55).** Numbers and wording in `docs/IMPACT.md`. Live totals come from `GET /api/impact`, which works now without keys. The money view comes from `rule.money`. Keep tenant money and city fines visually separate.

**6. Menu strip (by 1:55).** Heat and bed bugs active. Repairs, deposit, rent increase, late fees, foreclosure as "coming next".

**7. README, video, form (from 2:10).** See `docs/DEMO.md`. The README needs: what it does, a screenshot, the diagram from `PLAN.md`, how to run it, which Tavily skills are used and where, and limits.

## Design notes

Chicago winter, not a generic AI page. Let the temperature gap carry the design: cold blue for the reading, warm for the legal minimum. Large type that reads from the back of a room. Works at phone width, because tenants will use a phone. Don't rely on color alone for the verdict, and keep text contrast at 4.5:1 or better. Don't use the city flag or seal in a way that looks official.

## Safety

Use `textContent`, never `innerHTML`, for anything from the API. Link only URLs that start with `https://` or `http://`. Keep the "Information and a draft, not legal advice." line visible.

## Done when

Someone who hasn't seen it can say the verdict and the next step within 10 seconds of the report appearing.
