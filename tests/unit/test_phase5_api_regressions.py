import re
from pathlib import Path

from fastapi.testclient import TestClient

from repolens.ui.server import create_ui_app


def _client(tmp_path: Path):
    repo = tmp_path / "source"
    repo.mkdir()
    (repo / "service.py").write_text(
        "def process(value):\n" + "    if value: value += 1\n" * 35 + "    return value\n",
        encoding="utf-8",
    )
    app = create_ui_app(source_path=repo, out_dir=tmp_path / "index", data_dir=tmp_path / "data")
    client = TestClient(app, base_url="http://127.0.0.1:8765")
    token = re.search(r'name="repolens-csrf"\s+content="([^"]+)"', client.get("/").text)
    assert token
    pid = client.get("/api/v1/health").json()["active_project_id"]
    return client, pid, {"X-RepoLens-CSRF": token.group(1)}


def test_findings_pagination_filter_and_cache(tmp_path: Path, monkeypatch):
    import repolens.ui.server as server

    calls = []
    analyze = server.analyze_findings

    def counted(*args, **kwargs):
        calls.append(1)
        return analyze(*args, **kwargs)

    monkeypatch.setattr(server, "analyze_findings", counted)
    client, pid, headers = _client(tmp_path)
    url = f"/api/v1/projects/{pid}/learn/findings"
    full = client.get(url).json()
    assert full["findings"]
    page = client.get(url, params={"limit": 1, "offset": 0}).json()
    assert page["pagination"]["total"] == full["total_findings"]
    assert page["findings"] == full["findings"][:1]
    filtered = client.get(url, params={"q": "service.py", "scope": "production"}).json()
    assert filtered["total_findings"] == len(filtered["findings"])
    assert all(f["file"] == "service.py" for f in filtered["findings"])
    assert len(calls) == 1
    fp = full["findings"][0]["fingerprint"]
    assert client.post(f"{url}/{fp}/status", headers=headers, json={"status": "ignored"}).status_code == 200
    assert client.get(url).json()["findings"][0]["user_status"] == "ignored"
    assert len(calls) == 1
    assert client.get(url, params={"exclude_noise": False}).status_code == 200
    assert len(calls) == 2


def test_legacy_docs_redirect_and_chat_isolation(tmp_path: Path):
    client, pid, headers = _client(tmp_path)
    redirect = client.get("/docs.html?section=api", follow_redirects=False)
    assert redirect.status_code == 307
    assert redirect.headers["location"] == "/docs?section=api"
    other = client.post("/api/v1/projects/demo?sync=true", headers=headers).json()["project"]["id"]
    base = "/api/v1/projects"
    saved = client.post(f"{base}/{pid}/chats", headers=headers,
                        json={"chat_id": "shared", "title": "First", "messages": [{"question": "one"}]})
    assert saved.status_code == 200
    assert client.get(f"{base}/{other}/chats/shared").status_code == 404
    assert client.post(f"{base}/{other}/chats", headers=headers,
                       json={"chat_id": "shared", "title": "Second", "messages": []}).status_code == 200
    assert client.get(f"{base}/{pid}/chats/shared").json()["title"] == "First"
    assert client.get(f"{base}/{other}/chats/shared").json()["title"] == "Second"
