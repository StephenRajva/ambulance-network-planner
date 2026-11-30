# Memo: what it takes to keep a 10-minute ambulance promise (synthetic city)

**To:** Operations lead · **From:** Stephen Raj V.A. · **Basis:** `python run_analysis.py`, 70 calls/day, 10 × 10 km service area

## Recommendation
Run **7 stations with 13 ambulances at peak** and step down to about 4–6 overnight. In simulation this reaches **90% of calls within 10 minutes** (median 6.0 min, P90 9.8 min).

## Why
1. **Stations come first.** Below 7 well-placed stations, part of the city simply can't be reached in 10 minutes in peak traffic, whatever the fleet size. 13 ambulances on 4 stations stall at 84%.
2. **Queueing theory underestimates the fleet.** Erlang-C says 9 ambulances at peak, but it ignores *where* the free vehicle is. The simulation shows 9 vehicles give 79%; the last 10 points need about 4 more vehicles.
3. **High readiness means low utilisation.** At 90% service, vehicles are busy about 21% of the time. That idle capacity is the cost of the promise, and the main lever for unit economics.

## Options to cut cost without breaking the promise
- **Shift-based fleet:** schedule to the hourly Erlang profile (`staffing_by_hour.csv`) instead of 13 vehicles around the clock.
- **Dynamic repositioning:** move idle vehicles toward uncovered zones when others are busy. Not modelled yet; this is the next build.
- **Honest promise zones:** show "10 minutes" only where coverage is reliable, and expand zone by zone as stations open.

## Risks and what to measure
Peak-traffic speed is the biggest assumption. Track real response-time distributions by zone and hour, and recalibrate weekly.
