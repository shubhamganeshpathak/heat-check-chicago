# Before and after

**The story:** Chicago already gives tenants strong remedies. They start with *written notice*, and calling 311 is not written notice to your landlord. A tenant who only calls 311 may get the landlord fined, but the fine goes to the city.

## Before: real numbers

Pulled Dec 12, 2026. `GET /api/impact` refreshes the first three rows live.

| Number | What it is | Source |
|---|---|---|
| **3,211** violations at **2,493** addresses | "Heat unit adequately" violations recorded since Jan 1, 2019 | [Building Violations](https://data.cityofchicago.org/d/22u3-xenr), code `CN132016` |
| **69** at **61** addresses | The same, since this heat season began Sept 15, 2026 | Same |
| **$610,300** | Fines imposed in heat cases for violations since Jan 1, 2019. **Paid to the city, not tenants** | [Ordinance Violations (Buildings)](https://data.cityofchicago.org/d/awqx-tuwv), code `132016` |
| **Fewer than 200** of **more than 9,000** addresses | Addresses with a no-heat 311 complaint where the owner was found liable and fined, Feb 2019 to Feb 2024 | [WBEZ analysis, March 2024](https://www.wbez.org/stories/more-chicagoans-lacked-heat-in-january-than-any-month-since-2019-amid-historic-cold/1867a9ae-61fb-48a7-8d3e-24cdcedce594) |
| **Nearly 1,300** | No-heat complaints in January 2024 alone | Same |
| **623,476** renter households, **$1,644** median rent | Chicago, 2025 ACS 1-year estimates | Census figures [via FedRateCalc](https://fedratecalc.com/average-rent/chicago-il/) |

## What a tenant could claim: worked examples

These are arithmetic on the median rent, **not** amounts any real person lost. Label them "example" on screen, or use the tenant's own rent.

| Situation | Without written notice | With it | Law |
|---|---|---|---|
| No heat, tenant stays elsewhere for 10 days | Pays the full $1,644 | Owes no rent for those days: **$548** (10 x $1,644 / 30) | RLTO 5-12-110(f) |
| No heat, tenant stays | Pays the full $1,644 | May withhold an amount that "reasonably reflects the reduced value" after 24 hours. **No fixed percentage exists, so we show none** | RLTO 5-12-110(f) |
| Landlord breaks the deposit rules, deposit = one month's rent | May never ask | Two times the deposit: **$3,288**, plus interest and attorney's fees | RLTO 5-12-080 |
| Building is foreclosed | Moves out with nothing | **$10,600** relocation payment, if the tenant qualifies | Code ch. 5-14 |

It really happens: in *Republic Ontario LLC v. Organ*, the tenants were awarded more than double their security deposit for violations of the ordinance, and the appellate court affirmed ([Illinois State Bar Association](https://www.isba.org/node/99289)).

## After: what we can honestly show

| | Before | After, with Heat Check |
|---|---|---|
| Is it illegal? | "I think so?" | 62°F vs 68°F, with the quote and its source |
| Written notice | None, so no clock | Dated letter ready |
| Deadlines | Unknown | 24 and 72 hours, on a clock |
| Money | Not considered | Calculated from your rent or deposit |
| Building history | Unknown | City record for your address |
| Time taken | | **Measure it:** seconds from question to letter in our own live run |

## Don't say

- "Our tool saved tenants $X." We have no users yet. Say "could claim" and "example".
- "X% of renters don't know their rights." We looked and found no reliable Chicago figure.
- A ratio that mixes WBEZ's numbers with our own query. They cover different dates and definitions.
- "2,306 heat violations are still unfixed." The city lists them as OPEN, but that status may simply be out of date.
