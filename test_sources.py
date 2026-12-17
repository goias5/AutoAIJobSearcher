from urllib.parse import parse_qs, urlsplit

import pytest

import sources


UUID = "12345678-1234-1234-abcd-1234567890ab"


@pytest.mark.parametrize(("url", "identity"), [
    ("https://www.linkedin.com/jobs/view/123?trk=synthetic", ("linkedin", "123")),
    ("https://br.linkedin.com/jobs/view/empresa-engenharia-123/", ("linkedin", "123")),
    ("https://br.indeed.com/viewjob?from=share&jk=0123456789ABCDEF", ("indeed", "0123456789abcdef")),
    (f"https://www.flexjobs.com/publicjobs/vaga-ficticia-{UUID}", ("flexjobs", UUID)),
    (f"https://www.flexjobs.com/gjw/exemplo/desenvolvimento/publicjobs?id={UUID}", ("flexjobs", UUID)),
    (f"https://www.remotejobs.io/jobs/vaga-ficticia-{UUID}", ("remotejobs", UUID)),
    ("https://weworkremotely.com/remote-jobs/empresa-vaga-ficticia", ("weworkremotely", "empresa-vaga-ficticia")),
])
def test_recognizes_individual_ad_formats(url, identity):
    assert sources.identify(url) == identity


@pytest.mark.parametrize("url", [
    "https://www.linkedin.com/jobs/search/?currentJobId=123",
    "https://www.linkedin.com.evil.invalid/jobs/view/123",
    "https://user@www.linkedin.com/jobs/view/123",
    "http://www.linkedin.com/jobs/view/123",
    "https://br.indeed.com:999/viewjob?jk=0123456789abcdef",
    "https://br.indeed.com/viewjob?jk=0123456789abcdef&jk=",
    "https://br.indeed.com/rc/clk?jk=0123456789abcdef",
    "https://www.flexjobs.com/search?search=python",
    "https://www.remotejobs.io/jobs/",
    "https://weworkremotely.com/remote-jobs/search",
    "https://weworkremotely.com/remote-jobs/empresa-vaga/apply",
    "https://[www.linkedin.com/jobs/view/123",
])
def test_rejects_search_pages_redirectors_and_unsafe_urls(url):
    assert sources.identify(url) is None


@pytest.mark.parametrize(("portal", "host", "param"), [
    ("linkedin", "www.linkedin.com", "keywords"),
    ("indeed", "br.indeed.com", "q"),
])
def test_assisted_search_encodes_query(portal, host, param):
    parts = urlsplit(sources.search(portal, "  Ciência de dados & Python  "))
    assert parts.scheme == "https"
    assert parts.hostname == host
    assert parse_qs(parts.query) == {param: ["Ciência de dados & Python"]}
    with pytest.raises(ValueError, match="search keyword"):
        sources.search(portal, " ")


@pytest.mark.parametrize("portal", ["flexjobs", "remotejobs", "weworkremotely"])
def test_restricted_portals_support_only_local_identification(portal):
    with pytest.raises(ValueError, match="18|maioridade"):
        sources.search(portal, "Python")
    with pytest.raises(ValueError, match="18|maioridade"):
        sources.discover(portal, "Python")


@pytest.mark.parametrize("portal", ["linkedin", "indeed"])
def test_manual_sources_report_collection_unavailable(portal):
    with pytest.raises(ValueError, match="Automatic search is unavailable"):
        sources.discover(portal, "Python")
