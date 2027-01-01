import pytest

from repolens.ask.ollama_client import validate_ollama_url


@pytest.mark.parametrize("url", [
    "http://169.254.169.254/latest/meta-data/",
    "http://evil.example.com:8080",
    "http://localhost@evil.example",
    "http://127.0.0.1:99999",
    "http://localhost/api/tags",
])
def test_untrusted_ollama_url_rejected(url):
    with pytest.raises(ValueError):
        validate_ollama_url(url)


@pytest.mark.parametrize("url", [
    "http://localhost:11434",
    "http://127.0.0.1:11434",
    "http://[::1]:11434",
])
def test_local_ollama_url_allowed(url):
    assert validate_ollama_url(url) == url
