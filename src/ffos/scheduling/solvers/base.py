from __future__ import annotations

from typing import Protocol

from ffos.scheduling.domain import Problem, Schedule


class Solver(Protocol):
    """Anything that turns a Problem into a Schedule.

    Contract: the returned schedule must include every `problem.fixed` assignment and
    pass `ffos.scheduling.constraints.validate` with no violations.
    """

    name: str

    def solve(self, problem: Problem) -> Schedule: ...
