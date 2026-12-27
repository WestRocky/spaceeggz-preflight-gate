"""5-case Pre-Flight Graduation Gate test suite."""

from __future__ import annotations

import json
import httpx
import pytest

from cli_validator import fetch_and_validate


def _make_client(responses: list[httpx.Response]) -> httpx.Client:
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        return queue.pop(0)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_01_happy_path_valid_payload() -> None:
    body = json.dumps({"decision": "ALLOW", "confidence": 0.91, "reason": "Clean input"})
    client = _make_client([httpx.Response(200, text=body)])

    code, result = fetch_and_validate("http://mock.local/v1/triage", client=client)
    assert code == 0
    assert result is not None
    assert result.decision == "ALLOW"


def test_02_rejects_malformed_json_fail_closed() -> None:
    client = _make_client([httpx.Response(200, text='{"decision": "ALLOW", "confidence": ')])

    code, result = fetch_and_validate("http://mock.local/v1/triage", client=client)
    assert code == 1
    assert result is None


def test_03_rejects_undeclared_extra_fields() -> None:
    body = json.dumps({
        "decision": "ALLOW",
        "confidence": 0.95,
        "reason": "Suspicious extra key",
        "injected_override": True,
    })
    client = _make_client([httpx.Response(200, text=body)])

    code, result = fetch_and_validate("http://mock.local/v1/triage", client=client)
    assert code == 1
    assert result is None


def test_04_retries_429_and_recovers_within_budget() -> None:
    valid_body = json.dumps({"decision": "BLOCK", "confidence": 0.99, "reason": "Injection caught"})
    client = _make_client([
        httpx.Response(429, text='{"error":"rate_limit"}'),
        httpx.Response(429, text='{"error":"rate_limit"}'),
        httpx.Response(200, text=valid_body),
    ])

    code, result = fetch_and_validate(
        "http://mock.local/v1/triage",
        client=client,
        max_retries=2,
        backoff_seconds=0.0,
    )
    assert code == 0
    assert result is not None
    assert result.decision == "BLOCK"


def test_05_fails_closed_when_429_budget_exhausted() -> None:
    client = _make_client([
        httpx.Response(429, text='{"error":"rate_limit"}'),
        httpx.Response(429, text='{"error":"rate_limit"}'),
        httpx.Response(429, text='{"error":"rate_limit"}'),
    ])

    code, result = fetch_and_validate(
        "http://mock.local/v1/triage",
        client=client,
        max_retries=2,
        backoff_seconds=0.0,
    )
    assert code == 2
    assert result is None
