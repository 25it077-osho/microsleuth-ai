import httpx, pytest
from integrations import clients

def test_clients_use_get(monkeypatch):
    seen = []
    def fake(url, **kw):
        seen.append(url)
        return httpx.Response(200, json={}, request=httpx.Request("GET", url))
    monkeypatch.setattr(httpx, "get", fake)
    for env in ["PROMETHEUS_URL", "JAEGER_URL", "OPENSEARCH_URL"]:
        monkeypatch.setenv(env, "http://x")
    clients.prometheus("up"); clients.jaeger("a"); clients.opensearch("error")
    assert len(seen) == 3

def test_missing_url(monkeypatch):
    monkeypatch.delenv("JAEGER_URL", raising=False)
    with pytest.raises(RuntimeError):
        clients.jaeger("a")
