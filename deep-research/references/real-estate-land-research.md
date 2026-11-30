# Real-estate land research (Bangalore-style micro-markets)

Use for "where to buy land / pick the best area to buy land" requests with a spatial framing (e.g. a half-circle toward a direction like Tumkur).

## Spatial framing
- When the user frames a region as a half-circle (e.g. "half-circle toward Tumkur, Majestic as center"), translate the direction into a named corridor set (e.g. Tumkur Road / Mysore Road / Anekal / Bidadi / Hoskote / Kanakapura belts) instead of guessing per city.
- Filter strictly to land/plot records; exclude flats/villas unless the user wants them.

## Source discipline for price figures
- Prefer at least two of: 99acres, magicbricks, housing.com, nobroker, and one trade/news source (e.g. Deccan Herald, tradebrains, property-price news). Cross-check the same figure on two sources before putting it in the report.
- Portal "average property price" figures are ADVERTISED rates, not transaction prices, and can be inflated or mis-stated (e.g. magicbricks "₹41,181 per sqft" for a plot avg — clearly wrong). Never publish a single absurd number as a definitive figure; flag it as suspect and use the range from the rest of the sources instead.
- Distinguish guidance value (Kaveri Online / BMRDA) from market quote: report market range, mention guidance value only for triangulation.
- Land ₹/sqft should never be cited for flats; sort the report strictly by land/plot price.

## Appreciation verdict discipline
- Factor in infrastructure catalysts (metro lines, Phase 3 extensions, bypass roads, township approvals, yellow-line catchments), not just the current price. The verdict is "highest growth per rupee invested", not "highest current rate".
- Report both the entry band (low) and the premium band (high) so the user can relate the top-10 ordering to budget.

## Due-diligence checklist to carry in any land report
- BMRDA-approved layout order + layout number; banks refuse loans on panchayat-only layouts.
- Khata type + encumbrance certificate ≥ 30 years; title chain back to the original conversion/mother deed.
- Farm-conversion risk, zonal/plan change risk in peripheral farmbelts.
- Guidance value vs quoted market rate (cross-verify per micro-area).

## Output
- Deliver a polished single-page HTML report + a short .md in the report dir (see main SKILL.md flow for git commit/push).
- When the user asks for the report over Telegram, send the .html via a `MEDIA:` line in the final reply — Telegram renders no inline HTML; the file is the artifact.
