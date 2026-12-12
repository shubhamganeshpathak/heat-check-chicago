# Person B: Evidence, rules and city data

You own the truth: what the law says, what the deadlines are, and what the city has on record.

**Paste this into Claude Code:**

> I am Person B. Read CLAUDE.md, docs/PLAN.md, docs/PERSON_B_EVIDENCE.md, docs/LAW_FACTS.md, backend/models.py and .claude/skills/tavily-sdk/SKILL.md. Create branch b-evidence. Do the tasks in order, starting with the heat rule and its tests.

`city_totals()` in `city_data.py` is already written and tested.

## Tasks

**0. Sources are tested.** Tavily Extract (`basic`) returned full text for all of these on Dec 12, so start from them:

- `https://www.chicago.gov/city/en/depts/bldgs/supp_info/chicago-heat-ordinance.html`
- `https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2639177` (RLTO 5-12-110, the actual code)
- `https://www.chicago.gov/content/dam/city/depts/doh/RLTO/RLTO%20Summary_2023_EN_FINAL.pdf`
- `https://www.tenants-rights.org/category/landlord-tenant-faq/heat-utilities-other-essential-services/`
- `https://illinoislegalaid.org/node/187141` (bed bugs)

**1. `rules.evaluate()` for heat (by 1:25).** Pure Python with tests. No key needed.

| Input | Expect |
|---|---|
| 62°F, 21:00, Dec 12, shared | violation, required 68 |
| 67°F, 23:00, shared | no_violation (66 at night) |
| 67°F, 22:30 / 08:30 | check your boundary: daytime starts 8:30am, night starts 10:30pm |
| 65°F, Sep 20, two_pipe | unclear: 64 applies only until the first night below 45°F, and we don't know outdoor temperatures |
| 65°F, Dec 12, two_pipe | violation, exception is over |
| 60°F, individual | unclear: the test is whether the equipment can reach 68 |
| 62°F, heating unknown | violation, with the caveat that it assumes shared heat |
| 60°F, Jul 4 | no_violation, outside heat season |
| no temperature | unclear |

The clock: 24 and 72 hours from `notice_sent_at`. `due_at` stays null when there is no notice. If `owner_occupied_six_or_fewer` is true, return an empty clock plus a caveat.

Also fill `money` from the tenant's own numbers (see `docs/IMPACT.md`). No rent or deposit given means an empty list. Never mix `paid_to="city"` with tenant money.

**2. `gather_sources()` (by 1:35).** One config per issue: two focused queries and preferred domains.

```python
from tavily import AsyncTavilyClient
client = AsyncTavilyClient()          # reads TAVILY_API_KEY; create it after load_dotenv()

found = await client.search(
    query="Chicago Heat Ordinance minimum temperature 68 degrees landlord fines",
    search_depth="advanced", max_results=5,
    include_domains=["chicago.gov", "tenants-rights.org", "illinoislegalaid.org", "codelibrary.amlegal.com"],
)
pages = await client.extract(urls=[...top 3 to 5...], query="...", chunks_per_source=5)
```

Run the searches with `asyncio.gather`, remove duplicate URLs, then Extract the best 3 to 5. If Extract fails for a URL, use that result's `content` from Search. No more than 3 searches per check, including help. Tier: chicago.gov and amlegal are `official`; tenants-rights.org, illinoislegalaid.org and lcbh.org are `nonprofit`.

**3. `verify_citations()` (by 1:40).** Normalize whitespace, case, curly quotes, dashes and markdown symbols, then check that the quote is inside that source's text. Extract joins chunks with `[...]`, so a quote that spans a gap should fail. Reject quotes shorter than 4 words. Unknown `source_id`: drop the citation.

**4. `building_record()` (by 1:50).** City data, no key needed. Tested and working today:

```python
import httpx
params = {
    "$where": "street_number='500' AND street_direction='E' AND street_name='33RD'",
    "$order": "violation_date DESC",
    "$limit": "200",
}
async with httpx.AsyncClient(timeout=10) as http:
    rows = (await http.get("https://data.cityofchicago.org/resource/22u3-xenr.json", params=params)).json()
```

Columns: `violation_date`, `violation_status` (such as `OPEN`), `violation_description`, `violation_inspector_comments`, `violation_code`, `address` (like `500 E 33RD ST`). Parse "500 East 33rd Street, Apt 4" into number, direction and name. Accept only letters, digits and spaces in each part, because they go into a query string. Heat codes: `CN132016` (HEAT UNIT ADEQUATELY), `CN132026`. Don't match on the word "HEAT": that also catches water heaters. Say "no violations on record", never "this building is safe".

**5. `find_help()` (by 1:55).** One Tavily search for help near the ZIP. Always include 311 and the Metropolitan Tenants Organization. Show a phone number only if it is in `LAW_FACTS.md` or on the fetched page.

**6. Bed bugs (by 2:10).** Source config, plus a rule: tenant notice within 5 days, professional inspection within 10 days of the report.

## Done when

Tests cover the table above. Live sources contain the words "68°F from 8:30 a.m. to 10:30 p.m.". A made-up quote comes back `verified=False`.
