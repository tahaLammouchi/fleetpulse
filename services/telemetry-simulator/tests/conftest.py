from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with (
        patch("app.main.fetch_vehicles", new_callable=AsyncMock, return_value=[]),
        TestClient(app) as c,
    ):
        yield c
