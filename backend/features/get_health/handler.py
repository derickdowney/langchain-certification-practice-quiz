"""Report whether the API can reach the database."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class HealthReport:
    database_ok: bool


class GetHealth:
    # Returns a report, not a Result: an unreachable database is a normal report here,
    # not a failed action.
    def __init__(self, ping_database: Callable[[], bool]) -> None:
        self._ping_database = ping_database

    def __call__(self) -> HealthReport:
        return HealthReport(database_ok=self._ping_database())
