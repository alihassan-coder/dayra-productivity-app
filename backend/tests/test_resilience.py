from starlette.requests import Request

from app.main import database_unavailable_response


async def test_database_timeout_returns_a_safe_retryable_response():
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "scheme": "http",
            "path": "/api/tasks",
            "raw_path": b"/api/tasks",
            "query_string": b"",
            "headers": [],
            "client": ("127.0.0.1", 1234),
            "server": ("test", 80),
        }
    )

    response = await database_unavailable_response(request, TimeoutError())

    assert response.status_code == 503
    assert b"temporarily unavailable" in response.body
