# Methodology

- **Response time** = 1.5 min turnout + Manhattan distance × 1.2 road factor ÷ speed (24 km/h in peak hours 08–12 and 17–21, otherwise 35 km/h).
- **Demand:** 100 zones (1 km²), weights from three Gaussian density centres plus a base; hourly profile with late-morning and evening peaks.
- **MCLP:** choose k of 81 candidate sites (1 km grid) to maximise demand within 10 minutes. Binary MILP solved by HiGHS; greedy for comparison.
- **Erlang-C:** offered load a = λ × job time. P(wait) = [aᶜ/c! · c/(c−a)] ÷ [Σₖ₌₀^{c−1} aᵏ/k! + aᶜ/c! · c/(c−a)]. Choose the smallest c with P(wait) ≤ 10%.
- **Simulation:** Poisson arrivals by hour over 14 days; random location inside the zone; the ambulance that can arrive earliest is dispatched (free now, or soonest free). Job = response + on-scene (Gamma, mean 15) + transport (Gamma, mean 18) + handover (Normal 10 ± 2) + return. Fleet split: one per station, the rest by the demand each station serves.
