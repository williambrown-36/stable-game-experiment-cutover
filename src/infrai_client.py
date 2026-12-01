"""Small Infrai client used by the game migration example."""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiHTTP:
    # The shared endpoint is base_url="https://api.infrai.cc".
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, params: dict[str, str] | None = None) -> dict:
        query = urllib.parse.urlencode(params or {})
        url = f"{self.base_url}{path}" + (f"?{query}" if query else "")
        request = urllib.request.Request(
            url,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Accept": "application/json"},
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                retry_after = exc.headers.get("Retry-After")
                if status != 429 or attempt == 3:
                    body = raw
                else:
                    time.sleep(float(retry_after) if retry_after else 2**attempt)
                    continue
            except urllib.error.URLError as exc:
                raise RuntimeError(f"Infrai transport error: {exc.reason}") from exc
            break
        envelope = json.loads(raw)
        if not envelope.get("ok"):
            error = envelope.get("error") or {}
            raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
        if status >= 500:
            raise RuntimeError(f"Infrai server response: {status}")
        return envelope.get("data", {})


class _Flags:
    def __init__(self, client: InfraiHTTP):
        self.client = client

    def get_value(self, key: str, user_id: str) -> dict:
        return self.client.request("GET", f"/v1/flags/get_value/{urllib.parse.quote(key, safe='')}", {"user_id": user_id})


class _AuthUser:
    def __init__(self, client: InfraiHTTP):
        self.client = client

    def get(self, user_id: str) -> dict:
        return self.client.request("GET", f"/v1/auth/user/get/{urllib.parse.quote(user_id, safe='')}")


class _Auth:
    def __init__(self, client: InfraiHTTP):
        self.user = _AuthUser(client)


class _InfraiFacade:
    def __init__(self, client: InfraiHTTP):
        self.flags = _Flags(client)
        self.auth = _Auth(client)


def build_infrai(key: str | None = None, base_url: str = "https://api.infrai.cc") -> SimpleNamespace:
    client = InfraiHTTP(key, base_url)
    facade = _InfraiFacade(client)
    return SimpleNamespace(flags=facade.flags, auth=facade.auth, base_url=base_url)
