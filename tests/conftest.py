import json
import os

os.environ.setdefault("RATE_LIMIT_PER_MIN", "0")  # tests make many requests; the limiter has its own test

import pytest


class FakeLLM:
    """Stands in for an OpenAI-compatible provider."""

    def __init__(self, payload=None, raw=None, exc=None):
        self.payload, self.raw, self.exc = payload, raw, exc
        self.calls = 0

    def complete(self, system, user):
        self.calls += 1
        if self.exc:
            raise self.exc
        return self.raw if self.raw is not None else json.dumps(self.payload)


@pytest.fixture
def fake_llm():
    return FakeLLM
