import boto3
import pytest
from botocore.stub import Stubber

from bootstrap import settings
from bootstrap.settings import Settings, read_parameters

PATH = "/langchain-quiz/production"


def test_secrets_come_from_parameter_store(monkeypatch: pytest.MonkeyPatch) -> None:
    paths: list[str] = []

    def fake_read_parameters(path: str) -> dict[str, str]:
        paths.append(path)
        return {"database_url": "from-the-store", "no_such_setting": "ignored"}

    monkeypatch.setattr(settings, "read_parameters", fake_read_parameters)
    monkeypatch.setenv("PARAMETER_STORE_PATH", PATH)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert Settings().database_url == "from-the-store"
    assert paths == [PATH]


def test_environment_variables_win_over_parameter_store(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        settings, "read_parameters", lambda path: {"database_url": "from-the-store"}
    )
    monkeypatch.setenv("PARAMETER_STORE_PATH", PATH)
    monkeypatch.setenv("DATABASE_URL", "from-the-environment")

    assert Settings().database_url == "from-the-environment"


def test_a_failure_to_read_parameter_store_stops_the_app(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(path: str) -> dict[str, str]:
        raise ConnectionError

    monkeypatch.setattr(settings, "read_parameters", fail)
    monkeypatch.setenv("PARAMETER_STORE_PATH", PATH)
    monkeypatch.setenv("DATABASE_URL", "from-the-environment")

    with pytest.raises(ConnectionError):
        Settings()


def test_parameter_store_is_not_read_without_a_path(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(path: str) -> dict[str, str]:
        raise AssertionError("Parameter Store was read")

    monkeypatch.setattr(settings, "read_parameters", fail)
    monkeypatch.delenv("PARAMETER_STORE_PATH", raising=False)
    monkeypatch.setenv("DATABASE_URL", "from-the-environment")

    assert Settings().database_url == "from-the-environment"


def test_read_parameters_reads_every_page(monkeypatch: pytest.MonkeyPatch) -> None:
    client = boto3.client(
        "ssm", region_name="us-east-1", aws_access_key_id="test", aws_secret_access_key="test"
    )
    monkeypatch.setattr(boto3, "client", lambda service: client)
    request = {"Path": PATH, "WithDecryption": True}
    with Stubber(client) as stubber:
        stubber.add_response(
            "get_parameters_by_path",
            {"Parameters": [{"Name": f"{PATH}/DATABASE_URL", "Value": "a"}], "NextToken": "more"},
            request,
        )
        stubber.add_response(
            "get_parameters_by_path",
            {"Parameters": [{"Name": f"{PATH}/OTEL_EXPORTER_OTLP_HEADERS", "Value": "b"}]},
            {**request, "NextToken": "more"},
        )
        assert read_parameters(PATH) == {"database_url": "a", "otel_exporter_otlp_headers": "b"}
        stubber.assert_no_pending_responses()
