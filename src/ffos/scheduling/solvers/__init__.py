from ffos.scheduling.solvers.base import Solver
from ffos.scheduling.solvers.greedy import GreedySolver

# Register new solvers here (e.g. "local_search", "cp_sat") to expose them in the API.
SOLVERS: dict[str, type] = {
    GreedySolver.name: GreedySolver,
}


def get_solver(name: str) -> Solver:
    try:
        return SOLVERS[name]()
    except KeyError:
        raise ValueError(f"unknown solver {name!r}; available: {sorted(SOLVERS)}") from None


__all__ = ["SOLVERS", "GreedySolver", "Solver", "get_solver"]
