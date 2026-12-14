"""The Result type that handlers return.

Handlers return `Ok(value)` or `Err(error)` for outcomes they expect, such as a
validation failure or something not found. They raise exceptions only for bugs
and outages. Callers use `match` to tell the two apart.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Ok[T]:
    value: T


@dataclass(frozen=True, slots=True)
class Err[E]:
    error: E


type Result[T, E] = Ok[T] | Err[E]
