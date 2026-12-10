"""Run every registered solver on synthetic festivals and compare them.

    python scripts/benchmark_scheduler.py --films 150 300 --days 8
"""

from __future__ import annotations

import argparse
import time

from ffos.scheduling import SOLVERS, evaluate, get_solver, validate
from ffos.simulation.synthetic import festival_to_problem, generate_festival


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--films", type=int, nargs="+", default=[100, 200])
    p.add_argument("--days", type=int, default=8)
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args()

    header = (f"{'solver':<14}{'films':>6}{'sched/req':>12}{'coverage':>10}"
              f"{'occupancy':>11}{'violations':>12}{'ms':>8}")
    print(header)
    print("-" * len(header))
    for n in args.films:
        problem = festival_to_problem(generate_festival(n_films=n, days=args.days,
                                                        seed=args.seed))
        for name in sorted(SOLVERS):
            t0 = time.perf_counter()
            schedule = get_solver(name).solve(problem)
            ms = (time.perf_counter() - t0) * 1000
            m = evaluate(schedule, problem)
            v = validate(schedule, problem)
            print(f"{name:<14}{n:>6}"
                  f"{f'{m.screenings_scheduled}/{m.screenings_requested}':>12}"
                  f"{m.demand_coverage:>10.1%}{m.expected_occupancy:>11.1%}"
                  f"{len(v):>12}{ms:>8.0f}")


if __name__ == "__main__":
    main()
