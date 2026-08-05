import os
import pytest
import requests


@pytest.fixture(scope="session")
def base_url() -> str:
    raw = os.environ.get("REACT_APP_BACKEND_URL")
    if not raw:
        pytest.skip("REACT_APP_BACKEND_URL is not set")
    return raw.rstrip("/")


@pytest.fixture(scope="session")
def api_url(base_url: str) -> str:
    return f"{base_url}/api"


@pytest.fixture(scope="session")
def http() -> requests.Session:
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session
