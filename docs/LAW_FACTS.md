# Law facts

Owner: Person B. Checked Dec 12, 2026. This is research, not legal advice.

**Confirmed** = read on, or quoted in search results from, the source named. **Recheck** = from our earlier notes, not re-verified today. Confirm it with Tavily before putting it in `rules.py`.

## Heat (hero flow)

Source: https://www.chicago.gov/city/en/depts/bldgs/supp_info/chicago-heat-ordinance.html

| Fact | Status |
|---|---|
| Heat season: September 15 to June 1 | Confirmed |
| Shared heat: at least **68°F 8:30am to 10:30pm**, **66°F 10:30pm to 8:30am** (not 69) | Confirmed |
| Applies to habitable rooms, bathrooms and toilet rooms. Not hallways or closets | Confirmed |
| **Two-pipe** (one system for both central heating and cooling): same 68/66, except **64°F at all hours** from Sep 15 until the first night below 45°F or Oct 15, whichever is first, and from the first May day above 75°F until Jun 1 | Confirmed |
| **Individual furnace:** equipment must be *capable* of 68°F. The owner keeps it working. The tenant may pay the utility bill | Confirmed |
| Space heaters, ovens and water heaters do not count as supplying heat | Confirmed |
| Fines: **$500 to $1,000 per day, per violation** | Confirmed |
| Complaints: 311, and 911 for immediate danger | Confirmed |

**Section number conflict.** The city page says 14X-8-803. The [Chicago Bar Association, Sept 8, 2026](https://cbaatthebar.chicagobar.org/2026/09/08/heat-season-is-upon-us-walking-through-chicagos-heat-ordinance/) cites 14X-8-802.2.2, and search results describe 14X-8-803 as the cooling section. In the letter write "the Chicago Heat Ordinance" without a section number.

**December in a two-pipe building:** 68/66 applies. The 64°F exception is over by October 15.

## RLTO remedies for no heat: section 5-12-110(f)

Source: [Municipal Code 5-12-110](https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2639177) (read in full through Tavily), [Metropolitan Tenants Organization](https://www.tenants-rights.org/category/landlord-tenant-faq/heat-utilities-other-essential-services/), [Chicago Bar Association](https://cbaatthebar.chicagobar.org/2026/09/08/heat-season-is-upon-us-walking-through-chicagos-heat-ordinance/)

| Fact | Status |
|---|---|
| **Written notice comes first.** The clock starts there, not at the cold reading | Confirmed |
| After **24 hours**: withhold rent reflecting the reduced value. **Never the full rent** | Confirmed |
| After **72 hours**: may terminate the lease, then must move out within 30 days | Confirmed |
| May buy substitute heat and deduct it, keeping receipts | Confirmed |
| May use substitute housing and owe no rent for that period | Confirmed. The cost can also be recovered, up to the monthly rent, prorated (code text) |
| How to deliver notice: mail or deliver to the address the landlord gave for notices. If none, mail to the last known address | Confirmed (code text) |
| No withholding or termination if the **utility company** could not provide service | Confirmed (code text) |
| Not available if the tenant, family or a guest caused the problem | Confirmed |
| Owner-occupied buildings with **six or fewer units** are mostly excluded from the RLTO. The heat ordinance is a separate building rule | Confirmed (secondary source) |

If the tenant has not sent written notice, `due_at` is null and the card says "starts when you send the letter".

## Bed bugs (second flow)

Source: [Illinois Legal Aid Online](https://illinoislegalaid.org/node/187141), Municipal Code 7-28-810 and following

| Fact | Status |
|---|---|
| Tenant notifies the landlord **in writing within 5 days** of finding or suspecting them | Confirmed |
| Landlord must have the unit **inspected by a professional within 10 days** of the report. Treatment follows if bed bugs are confirmed | Confirmed. Our notes said "exterminator within 10 days", which is slightly different |
| Confirmed by the [city bed bug brochure](https://www.chicago.gov/content/dam/city/depts/cdph/food_env/NoCrops/6899_8.5x11_bedbug_eng_c_trifold_C.pdf) and [Municipal Code ch. 7-28](https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2641796) | Confirmed |
| If found, nearby units must be inspected too | Confirmed |
| Fines up to $2,000, landlord or tenant | Confirmed |
| Tenant must cooperate with inspection and treatment | Confirmed |

## Repairs: section 5-12-110(c), (d)

| Fact | Status |
|---|---|
| 14 days after written notice. The notice must **say** you intend to repair and deduct | Confirmed (code text) |
| To withhold rent instead, the notice must state the amount | Confirmed (code text) |
| Limit: the **greater** of $500 or half the monthly rent. State law outside Chicago says the *lesser*, and some guides mix them up | Confirmed (Municipal Code text in search results) |
| City summary adds: not more than one month's rent | Confirmed |

## Deposit: section 5-12-080

Source: [City RLTO summary](https://www.chicago.gov/content/dam/city/depts/doh/RLTO/RLTO%20Summary_2023_EN_FINAL.pdf)

| Fact | Status |
|---|---|
| 2026 interest rate 0.01% | Confirmed ([CAA](https://www.caapts.org/news/2026-illinois-and-chicago-security-deposit-interest-rates)) |
| Penalty for breaking the deposit rules: two times the deposit plus interest. The winning tenant also recovers court costs and reasonable attorney's fees | Confirmed |
| Balance returned within 45 days of move-out (7 days after notice if there was a fire) | Confirmed |
| Itemized list of damage within 30 days, with receipts | Confirmed ([code text, 5-12-080(d)](https://codelibrary.amlegal.com/codes/chicago/latest/chicago_il/0-0-0-2639124)) |

## Menu-only topics

| Fact | Status |
|---|---|
| Foreclosure (Keep Chicago Renting, ch. 5-14): tenant can choose **$10,600** or the new lease | Confirmed ([city page](https://chicago.gov/city/en/depts/doh/provdrs/renters/svcs/keep-chicago-renting.html), [Holland & Knight](https://hklaw.com/en/insights/publications/2024/07/little-known-chicago-rental-ordinance-amendment)) |
| Late fee cap: $10 on the first $500 of rent plus 5% of the rest ($85 on $2,000) | Confirmed (city summary) |
| Rent increase or non-renewal notice: 30 days (under 6 months), 60 (6 months to 3 years), 120 (over 3 years) | Confirmed (city summary) |
| Hot water at least 120°F | Recheck |

## Help

| Who | Contact | Status |
|---|---|---|
| Chicago 311 | 311 | Confirmed |
| Metropolitan Tenants Organization | 773-292-4988, 1pm to 5pm Monday to Friday. **Closed on demo day (Saturday)** | Confirmed |
| Law Center for Better Housing | 312-347-7600 | Recheck |
| Cook County Legal Aid for Housing and Debt | 855-956-5763 | Recheck |
