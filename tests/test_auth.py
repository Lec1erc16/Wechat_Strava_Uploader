from src.app.auth import build_authorize_url, extract_code_from_input


def test_authorize_url_contains_scope() -> None:
    url = build_authorize_url("12345")
    assert "client_id=12345" in url
    assert "scope=activity:write,activity:read_all" in url


def test_extract_code_from_url() -> None:
    url = "http://localhost/?state=&code=abc123xyz&scope=read,activity:write"
    assert extract_code_from_input(url) == "abc123xyz"


def test_extract_code_from_raw_code() -> None:
    assert extract_code_from_input("plaincode") == "plaincode"
