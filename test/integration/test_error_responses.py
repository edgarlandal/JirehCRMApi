import json
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from loguru import logger
from sqlalchemy.exc import IntegrityError

from app.core.database import get_async_db
from app.core.logging_config import json_formatter
from app.main import create_app

ORIGIN = "http://localhost:3000"
PRIVATE = "private@example.com"


@pytest.mark.parametrize(
    ("failure", "error"),
    [
        (RuntimeError(PRIVATE), "Internal Server Error"),
        (
            IntegrityError("INSERT", {"email": PRIVATE}, Exception(PRIVATE)),
            "Error in database",
        ),
    ],
    ids=["unexpected", "database"],
)
async def test_server_error_is_readable_by_browser_and_private(failure, error, capfd):
    app = create_app()
    app.state.limiter.reset()
    app.dependency_overrides[get_async_db] = lambda: AsyncMock(
        execute=AsyncMock(side_effect=failure)
    )
    logs = []
    sink = logger.add(logs.append, format=json_formatter, level="ERROR")
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/auth/login",
                data={"username": PRIVATE, "password": "Password123!"},
                headers={"Origin": ORIGIN},
            )
    finally:
        logger.remove(sink)
        app.state.limiter.reset()

    assert response.status_code == 500
    assert response.json().keys() == {"error", "message"}
    assert response.json()["error"] == error
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-request-id"]

    captured = capfd.readouterr()
    assert PRIVATE not in response.text + "".join(logs) + captured.out + captured.err

    entries = [json.loads(line) for line in logs]
    logged = next(e for e in entries if e["data"]["event"].startswith("error."))
    assert logged["data"]["exception_type"] == type(failure).__name__
    assert "repository.py:" in logged["data"]["location"][-1]
