from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with (
        patch("app.main.start_consumer", new_callable=AsyncMock),
        TestClient(app) as c,
    ):
        yield c
