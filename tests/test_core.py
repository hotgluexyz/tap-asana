"""Tests standard tap features using the built-in SDK tests library."""

import json
from unittest.mock import patch

import pytest
import requests
from hotglue_singer_sdk.testing import get_standard_tap_tests

from tap_asana.tap import TapAsana

SAMPLE_CONFIG = {
    "access_token": "placeholder",
    "workspace_gid": "workspace",
    "portfolio_gid": "portfolio",
}

# _test_stream_connections makes live HTTP calls; excluded by default.
# Replace SAMPLE_CONFIG placeholders with real credentials and call it directly.
_STANDARD_TESTS = [
    t
    for t in get_standard_tap_tests(TapAsana, config=SAMPLE_CONFIG)
    if getattr(t, "__name__", "") != "_test_stream_connections"
]


@pytest.mark.parametrize("test_func", _STANDARD_TESTS)
def test_standard(test_func):
    """Run built-in SDK tap tests (CLI output and catalog discovery)."""
    test_func()


def test_sync_follows_offsets_and_keeps_status_and_task_counts(capsys):
    """The public Singer output retains nested fields used by the reverse ETL."""

    def send(session, request, **kwargs):
        from urllib.parse import parse_qs, urlparse

        url = urlparse(request.url)
        if url.path.endswith("/items"):
            offset = parse_qs(url.query).get("offset")
            body = {
                "data": [{"gid": "second" if offset else "first", "resource_type": "project"}],
                "next_page": None if offset else {"offset": "next-page"},
            }
        elif url.path.endswith("/task_counts"):
            body = {"data": {"num_tasks": 7, "num_completed_tasks": 2}}
        elif "/projects/" in url.path:
            body = {
                "data": {
                    "gid": url.path.rsplit("/", 1)[-1],
                    "name": "Onboarding",
                    "current_status_update": {"gid": "status", "status_type": "at_risk"},
                    "custom_fields": [{"gid": "amount", "number_value": 24500.75}],
                }
            }
        else:
            body = {"data": [{"gid": "user", "name": "Sandbox", "email": "user@sandbox.test"}]}
        assert request.headers["Authorization"] == "Bearer placeholder"
        response = requests.Response()
        response.status_code = 200
        response.url = request.url
        response._content = json.dumps(body).encode()
        return response

    with patch.object(requests.Session, "send", send):
        TapAsana(config=SAMPLE_CONFIG).sync_all()
    messages = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    projects = [
        m["record"] for m in messages if m["type"] == "RECORD" and m["stream"] == "projects"
    ]
    assert [p["gid"] for p in projects] == ["first", "second"]
    assert projects[1]["task_counts"] == {"num_tasks": 7, "num_completed_tasks": 2}
    assert projects[0]["current_status_update"]["status_type"] == "at_risk"
    assert projects[0]["custom_fields"][0]["number_value"] == 24500.75
