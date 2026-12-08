"""POST /api/public/calc-metric — anonymous funnel counter for /calculadora
(misión 37). No auth, no DB, no personal data: only a known event name."""
from fastapi.testclient import TestClient

from main import app
from routers import public


def test_counts_known_events_and_stores_nothing_personal():
    before = dict(public.calc_metric_counts)
    with TestClient(app) as c:
        for event in ("view", "calculate", "cta_play", "share"):
            r = c.post("/api/public/calc-metric", json={"event": event})
            assert r.status_code == 204
            assert r.content == b""  # nothing echoes back
    for event in ("view", "calculate", "cta_play", "share"):
        assert public.calc_metric_counts[event] == before[event] + 1


def test_unknown_event_is_rejected():
    with TestClient(app) as c:
        assert c.post("/api/public/calc-metric", json={"event": "email"}).status_code == 422
        assert c.post("/api/public/calc-metric", json={"event": "x" * 99}).status_code == 422
        assert c.post("/api/public/calc-metric", json={}).status_code == 422


def test_only_the_event_name_reaches_the_log(caplog):
    """The log line is the measurement: event name only, never amounts."""
    with caplog.at_level("INFO", logger="calc_metrics"):
        with TestClient(app) as c:
            c.post("/api/public/calc-metric", json={"event": "calculate"})
    lines = [r.getMessage() for r in caplog.records if r.name == "calc_metrics"]
    assert lines == ["calc_metric event=calculate"]
