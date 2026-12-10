import pytest
from fastapi.testclient import TestClient

from ffos.core.config import Settings
from ffos.main import create_app


@pytest.fixture
def client() -> TestClient:
    app = create_app(Settings(database_url="sqlite://"))
    with TestClient(app) as c:
        yield c
