"""Asana REST pagination and authenticated, bounded requests."""

from __future__ import annotations

import random
from typing import Any, ClassVar

import backoff
import requests
from hotglue_singer_sdk.authenticators import BearerTokenAuthenticator
from hotglue_singer_sdk.streams import RESTStream


class AsanaStream(RESTStream):
    """All extraction is scoped to the configured workspace or portfolio."""

    url_base = "https://app.asana.com/api/1.0"
    records_jsonpath = "$.data[*]"
    primary_keys: ClassVar[list[str]] = ["gid"]
    replication_key = None

    def request_decorator(self, func):
        def waits():
            error = yield
            delay = 1
            while True:
                response = getattr(error, "response", None)
                retry_after = response.headers.get("Retry-After") if response is not None else None
                wait = float(retry_after) if retry_after else random.uniform(delay, delay * 2)
                if wait > 120:
                    raise RuntimeError("Asana Retry-After exceeds bounded wait budget") from error
                error = yield wait
                delay *= 2

        return backoff.on_exception(
            waits,
            self.backoff_exceptions(),
            max_tries=5,
            jitter=None,
            on_backoff=lambda details: self.logger.warning(
                "Asana request retry %s after %.1fs", details["tries"], details["wait"]
            ),
        )(func)

    @property
    def authenticator(self) -> BearerTokenAuthenticator:
        return BearerTokenAuthenticator(stream=self, token=self.config["access_token"])

    def get_next_page_token(self, response: requests.Response, previous_token: Any) -> Any:
        return (response.json().get("next_page") or {}).get("offset")

    def get_url_params(self, context: dict | None, next_page_token: Any) -> dict:
        params = {"limit": 100, "opt_fields": self.fields}
        if next_page_token:
            params["offset"] = next_page_token
        return params

    def fetch_data(self, path: str, fields: str) -> dict:
        """Use the same SDK authentication and bounded retry policy for detail requests."""
        prepared = self.requests_session.prepare_request(
            requests.Request(
                "GET",
                self.url_base + path,
                headers={"Authorization": "Bearer " + self.config["access_token"]},
                params={"opt_fields": fields},
            )
        )
        response = self.request_decorator(self._request)(prepared, None)
        return response.json()["data"]
