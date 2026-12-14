from features.get_health.handler import GetHealth, HealthReport


def test_reports_database_ok_when_ping_succeeds() -> None:
    assert GetHealth(lambda: True)() == HealthReport(database_ok=True)


def test_reports_database_down_when_ping_fails() -> None:
    assert GetHealth(lambda: False)() == HealthReport(database_ok=False)
