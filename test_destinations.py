import httpx
import pytest

import destinations as dest


ID = "ffffffff-0000-0000-0000-123456789abc"
URL = f"https://jobs.lever.co/acme/{ID}"


@pytest.mark.parametrize("url, expected", [
    (URL + "/apply?x=1", ("lever", "acme", ID)),
    ("https://example.gupy.io/jobs/123", ("gupy", "example", "123")),
    ("https://example.wd5.myworkdayjobs.com/en-US/Careers/job/Brazil/Developer_R-12/apply",
     ("workday", "example", "R-12")),
    ("https://evil.gupy.io.example/jobs/123", None),
    ("https://u@example.gupy.io/jobs/123", None),
    ("https://example.gupy.io/jobs", None),
    ("https://jobs.lever.co/acme", None),
])
def test_identity(url, expected):
    assert dest.identify(url) == expected


def test_fetch(monkeypatch):
    def get(url, params, timeout):
        assert url == "https://api.lever.co/v0/postings/acme"
        rows = [dict(id=ID, hostedUrl=URL, text="Developer"),
                dict(id=ID, hostedUrl="https://example.com/jobs", text="Wrong")]
        return httpx.Response(200, json=rows, request=httpx.Request("GET", url))
    monkeypatch.setattr(dest.httpx, "get", get)
    rows = list(dest.fetch("acme"))
    assert [row["key"] for row in rows] == [f"lever:acme:{ID}"]


@pytest.mark.parametrize("stage", dest.MESSAGES)
def test_guidance(stage):
    result = dest.inspect_page(URL, lambda js: stage)
    assert result["stage"] == stage and result["allow_fill"] is False
    assert result["message"] == dest.MESSAGES[stage]


def test_synthetic_workday_steps(tmp_path):
    import assist
    import firefox_agent
    if assist.BROWSER != "Firefox":
        pytest.skip("Requer Firefox padrão")
    browser = firefox_agent.start(tmp_path / "profile", True)
    url = "https://example.wd5.myworkdayjobs.com/Careers/job/Brazil/Test_R-12"
    try:
        browser.get("about:blank")
        for markup, expected in [
            ("<input type=password>", "login"),
            ("<form><input></form>", "fields"),
            ("<input aria-invalid=true>", "required"),
            ("<input type=file>", "attachment"),
            ("<h1>Application submitted!</h1>", "receipt"),
            ("<h1>Application not submitted</h1>", "review"),
        ]:
            browser.execute_script("document.body.innerHTML=arguments[0]", markup)
            result = dest.inspect_page(url, lambda script: browser.execute_script(f"return ({script})()"))
            assert result["stage"] == expected
    finally:
        browser.quit()
