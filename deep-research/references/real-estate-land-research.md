# Real-estate research (Bangalore-style): land micro-markets & residential-flat screening

Use for "where to buy land / pick the best area" requests with a spatial framing (e.g. a half-circle toward a direction like Tumkur), AND for buyer-criteria flat screening (e.g. "ready-to-move 2BHK, ~1200 sq ft, within 10 km of metro, cheapest first"). For flats, filter strictly to the requested configuration; exclude plots/villas unless asked (and vice versa).

## Transit-proximity criterion: verify the network baseline FIRST

When the query includes a distance-to-transit filter ("within X km of metro"), establish which lines/stations are OPERATIONAL on the research date before screening anything — portal distances and locality labels lag line openings by months, and a station that opened weeks ago changes which cheap corridors qualify. Grade every corridor claim by build stage (operational vs trials vs under construction vs proposed); never qualify a project on an unopened line. Then verify each candidate's distance to a named operational station from ≥2 sources (portal project FAQ + a maps/distance site); when sources conflict, report the range and tell the user to confirm the walk/drive distance on site.

## Spatial framing
- When the user frames a region as a half-circle (e.g. "half-circle toward Tumkur, Majestic as center"), translate the direction into a named corridor set (e.g. Tumkur Road / Mysore Road / Anekal / Bidadi / Hoskote / Kanakapura belts) instead of guessing per city.
- Filter strictly to land/plot records; exclude flats/villas unless the user wants them.

## Approval-authority framing (reframe a literal "BDA approved" ask)
- "BDA approved" title exists ONLY inside BBMP (city) limits — which is also the most expensive core (e.g. JP Nagar / Rajajinagar layouts run multiples of peripheral rates). In every cheap peripheral corridor the equivalent government approval is a DIFFERENT authority: BMRDA (outside BBMP), DTCP, or BIAAPA (airport zone). When a user asks for "BDA approved" plots AND low price, these two goals conflict — say so up front instead of chasing literal BDA layouts.
- What actually matters for self-build + bank loan is functional equivalence, not the authority's name: correct authority sanctioned the plan for that survey number, layout is K-RERA registered, A-khata (not B-khata), DC conversion order for farm parcels, encumbrance certificate ≥ 30 yrs. BMRDA/DTCP + RERA + A-khata is bankable; panchayat-only is not (banks refuse).
- If the user insists on strict BDA title, the realistic low-price path is a BDA allotment/e-auction phase (watch reserve prices and draw dates) or an older BDA-allotted resale site — accept higher entry for zero title risk.

## Source discipline for price figures
- Prefer at least two of: 99acres, magicbricks, housing.com, nobroker, and one trade/news source (e.g. Deccan Herald, tradebrains, property-price news). Cross-check the same figure on two sources before putting it in the report.
- Portal "average property price" figures are ADVERTISED rates, not transaction prices, and can be inflated or mis-stated (e.g. magicbricks "₹41,181 per sqft" for a plot avg — clearly wrong). Never publish a single absurd number as a definitive figure; flag it as suspect and use the range from the rest of the sources instead.
- Distinguish guidance value (Kaveri Online / BMRDA) from market quote: report market range, mention guidance value only for triangulation.
- Land ₹/sqft should never be cited for flats; sort the report strictly by land/plot price.
- For flat screening, never rank on a project's advertised "starting price": it usually refers to the smallest configuration, a base price excluding charges, or a stale launch figure. Reconstruct the price for the USER's target size from live unit listings (owner vs dealer asks separately — dealer asks routinely run 1.5–2× owner asks in the same society) and cross-check on ≥2 portals before ranking. Note the reconstructed band in the report, not the headline number.

## Appreciation verdict discipline
- Factor in infrastructure catalysts (metro lines, Phase 3/4 extensions, bypass/ring roads, township approvals, yellow-line catchments), not just the current price. The verdict is "highest growth per rupee invested", not "highest current rate".
- Grade each catalyst by BUILD STAGE and never price a purchase on an unapproved line: proposed/feasibility-study → DPR-complete → state approval → centre/funding sanction → under construction → trials → open. Only "open" or a dated commissioning target is a present amenity; "DPR done" or "feasibility complete" is a long-term option (Phase-4-style lines at study stage are ~7–10 yrs from trains). Label the stage next to every catalyst claim, and treat announced-but-unfunded routes (ring roads stuck in clearance, stadium/township announcements) as upside, not as priced-in value.
- Report both the entry band (low) and the premium band (high) so the user can relate the top-10 ordering to budget.

## Due-diligence checklist to carry in any land report
- BMRDA-approved layout order + layout number; banks refuse loans on panchayat-only layouts.
- Khata type + encumbrance certificate ≥ 30 years; title chain back to the original conversion/mother deed.
- Farm-conversion risk, zonal/plan change risk in peripheral farmbelts.
- Guidance value vs quoted market rate (cross-verify per micro-area).

## Flat-specific due diligence (ready-to-move screening)
- "Ready to move" on a portal ≠ completed: demand the Occupancy Certificate (OC) before registration; no OC means GST still applies and the legal position is weak. Portal possession-status fields conflict (a completed society still tagged "under construction") — trust dated live listings over status badges.
- Check the K-RERA register (promoter name + registered completion date) for EVERY shortlisted project; "RERA not applicable/applied" flags on small builder projects are a hard due-diligence gate — surface them prominently in the report, don't bury them.
- Base-price quotes ("₹X onwards *plus other charges") hide ~₹5–8 L of add-ons (floor rise, plc/otc, corpus, parking, stamp duty + registration ~7%); always state what the quoted band excludes.
- When a qualifying-cheap candidate fails one soft criterion (e.g. correct price + metro but old construction when the user asked for "new"), list it as an explicit near-miss runner-up with the reason — don't silently drop it.
- State the check date next to every price: portal rates move quarterly and newly-opened transit corridors reprice their catchment fast.

## Output
- Deliver a polished single-page HTML report + a short .md in the report dir (see main SKILL.md flow for git commit/push).
- When the user asks for the report over Telegram, send the .html via a `MEDIA:` line in the final reply — Telegram renders no inline HTML; the file is the artifact.
