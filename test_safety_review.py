"""Regressões de revisão independente, com dados e navegação simulados."""
import facts
import pytest
import submission
from playwright.sync_api import sync_playwright
from test_app import J
from test_profile_answers import profile, question
from test_submit import document, fields
from profile_answers import resolve


@pytest.mark.parametrize("label", [
    "How many years of experience do you have at this company?",
    "Quantos anos de experiência você tem nesta empresa?",
])
def test_company_tenure_stays_with_its_company(label):
    assert facts.reusable_key(question(label)) == ""


def test_assisted_project_does_not_answer_independent_experience():
    q = question("Do you have independent professional experience with Rust?", ["Yes", "No"])
    assert not resolve(q, dict(profile(), skills="Rust", projects="Projeto Rust com assistência de IA"), {})[0]


def test_submitter_with_different_destination_needs_review():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, **submission.assist.OPTIONS)
        try:
            page = browser.new_page()
            page.route("**/*", lambda route: route.fulfill(content_type="text/html", body="<title>Teste</title>"))
            page.goto(J["url"])
            page.set_content("""<form onsubmit="event.preventDefault();document.body.innerHTML='<h1>Application submitted!</h1>'">
              <input id="first_name"><input id="last_name"><input id="email"><input type="file" id="resume">
              <button formaction="https://destino.invalid/">Submit application</button></form>""")
            assert submission.send(page, J["url"], fields, document()) == submission.REVIEW
        finally:
            browser.close()


def test_temporary_permission_requires_known_validity():
    import json
    q = question("Do you have authorization to live and work in your country?", ["Yes", "No"])
    p = dict(profile(), common=json.dumps({"home_permit": "Sim", "permit_type": "Até uma data"}))
    assert not resolve(q, p, {})[0]
