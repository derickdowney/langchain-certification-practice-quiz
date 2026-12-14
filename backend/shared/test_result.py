from shared.result import Err, Ok, Result


def divide(a: int, b: int) -> Result[float, str]:
    if b == 0:
        return Err("division by zero")
    return Ok(a / b)


def describe(result: Result[float, str]) -> str:
    match result:
        case Ok(value):
            return f"ok: {value}"
        case Err(error):
            return f"err: {error}"


def test_ok_holds_its_value() -> None:
    assert Ok(3).value == 3


def test_err_holds_its_error() -> None:
    assert Err("missing").error == "missing"


def test_match_on_ok() -> None:
    assert describe(divide(6, 3)) == "ok: 2.0"


def test_match_on_err() -> None:
    assert describe(divide(1, 0)) == "err: division by zero"


def test_equality_compares_contents() -> None:
    assert Ok(1) == Ok(1)
    assert Ok(1) != Ok(2)
    assert Err("a") == Err("a")
    assert Err("a") != Err("b")


def test_ok_and_err_are_never_equal() -> None:
    assert Ok("x") != Err("x")
