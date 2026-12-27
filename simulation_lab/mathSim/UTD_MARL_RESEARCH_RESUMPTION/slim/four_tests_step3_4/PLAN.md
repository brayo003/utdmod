# Four-step test: pass rules fixed before running (26 Dec 2026)
1 Trace production: after the sender leaves, memory at its site stays > 0.1 for >= 400 steps, for every dwell position tested (dwell 400).
2 Observability: the receiver's five cells differ with vs without the trace (log10 memory gap > 0.5) at distance <= 1; report the largest distance.
3 Exploitation: same policy, same starts: with the trace it spends > 50% of steps within 1 cell of the site; without it < 20%. (>=4/5 policies)
4 Attribution: removing the trace removes >= 80% of site recovery; moving the trace moves the behaviour with it (>50% of steps at the new site). (>=4/5)
Extra check (payoff with the sender still present): reported, no pass rule.
Policies for 3 and 4 are the existing demonstration-trained ones (pi_A1..5). No new training.
