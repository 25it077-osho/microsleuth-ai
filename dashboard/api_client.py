"""Central HTTP boundary for Streamlit-to-FastAPI communication."""

import os
from typing import Any

import httpx


class APIConnectionError(RuntimeError):
    pass


class MicroSleuthAPI:
    def __init__(self, base_url: str | None = None, timeout: float = 5.0):
        configured_url = base_url or os.getenv("MICROSLEUTH_API_URL", "http://127.0.0.1:8000")
        configured_url = configured_url.strip().rstrip("/")
        if "://" not in configured_url:
            configured_url = f"https://{configured_url}"
        self.base_url = configured_url
        self.timeout = timeout
        self.auth: tuple[str, str] | None = None

    def set_basic_auth(self, username: str, password: str) -> None:
        self.auth = (username, password)

    def clear_auth(self) -> None:
        self.auth = None

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        return self._request("GET", path, params=params)

    def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        return self._request("POST", path, json=json)

    def get_bytes(self, path: str) -> bytes:
        url = f"{self.base_url}{path}"
        try:
            response = httpx.get(url, auth=self.auth, timeout=self.timeout)
            response.raise_for_status()
            return response.content
        except httpx.TimeoutException as exc:
            raise APIConnectionError(f"API request timed out: {url}") from exc
        except httpx.HTTPStatusError as exc:
            raise APIConnectionError(f"API returned {exc.response.status_code}") from exc
        except httpx.RequestError as exc:
            raise APIConnectionError(f"Cannot connect to API at {self.base_url}.") from exc

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        url = f"{self.base_url}{path}"
        try:
            response = httpx.request(
                method,
                url,
                auth=self.auth,
                timeout=self.timeout,
                **kwargs,
            )
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException as exc:
            raise APIConnectionError(f"API request timed out: {url}") from exc
        except httpx.HTTPStatusError as exc:
            try:
                detail = exc.response.json().get("detail")
            except (ValueError, AttributeError):
                detail = exc.response.text
            raise APIConnectionError(f"API returned {exc.response.status_code}: {detail or exc.response.reason_phrase}") from exc
        except httpx.RequestError as exc:
            raise APIConnectionError(f"Cannot connect to API at {self.base_url}.") from exc


api = MicroSleuthAPI()
