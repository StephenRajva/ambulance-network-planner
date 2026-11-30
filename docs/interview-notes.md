# Interview notes

1. **Walk me through the problem.** A 10-minute promise depends on location (stations), capacity (vehicles) and timing (peak traffic). I modelled each and then checked them together in simulation.
2. **Why MILP and not just greedy?** Greedy is fast but up to 6 points worse here. With 81 sites the exact model solves in milliseconds.
3. **Why does Erlang-C say 9 but simulation says 13?** Erlang-C pools all vehicles as if any could reach any call. In reality only nearby free vehicles count, so you need extra spread.
4. **How would you cut cost?** Shift scheduling to the hourly demand curve, dynamic repositioning, and promise zones only where coverage is reliable.
5. **What would you need from real operations?** GPS-based travel times by hour, call logs, on-scene and transport times, hospital locations.
6. **Is this real data?** No. It's synthetic and seeded. The point is the method and the trade-offs.
