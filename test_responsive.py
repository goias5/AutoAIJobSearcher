"""Regressões de layout do painel local e da apresentação em Edge."""
import threading
import time

import pytest
import uvicorn
from playwright.sync_api import expect, sync_playwright

import main
from test_app import J
from test_profile_answers import profile, question


@pytest.fixture
def local_panel(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'DATA', tmp_path / 'db')
    monkeypatch.setattr(main.semantic, 'available', lambda: False)
    server = uvicorn.Server(uvicorn.Config(
        main.app, host='127.0.0.1', port=0, log_level='error'))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        deadline = time.monotonic() + 10
        while not server.started:
            assert thread.is_alive() and time.monotonic() < deadline
            time.sleep(.05)
        port = server.servers[0].sockets[0].getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        monkeypatch.setattr(main, 'BASE', base)
        yield base
    finally:
        server.should_exit = True
        thread.join(5)


def assert_fits(element):
    content, width = element.evaluate('e => [e.scrollWidth, e.clientWidth]')
    assert content <= width + 1, f'{element} ocupa {content}px em {width}px'


def test_job_detail_shows_only_actionable_questions(local_panel):
    contact=question('Do you know someone that works at Example?', i=10)
    location=dict(question('Location', i=11), name='location', simple=False)
    pending=question('Why are you interested in this role?', i=12)
    with main.db() as c:
        main.put(c, 'profile', dict(profile(), residence='Curitiba, PR, Brasil',
                                   letter_mode='fixed', summary='Carta fictícia para o teste.'))
        main.add(c, J.copy())
        main.put(c, 'ranks', {J['key']: 32})
        main.put(c, 'forms', {J['key']: dict(
            questions=[contact, location, pending], resume=True, checked=time.time())})
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True, channel='msedge')
        page=browser.new_page()
        page.set_default_timeout(5000)
        page.goto(local_panel)
        expect(page.locator('#view h2')).to_have_text(J['title'])
        expect(page.locator('#list button i')).to_have_count(0)
        expect(page.locator('#view')).not_to_contain_text('/100')
        form=page.locator('#inlineQuestions')
        expect(form.locator('textarea')).to_have_count(1)
        expect(form.get_by_label(pending['label'])).to_be_visible()
        expect(page.locator('#view')).not_to_contain_text('test@example.org')
        expect(page.locator('#draft')).to_have_count(0)
        expect(page.locator('#view #send, #view #fill')).to_have_count(0)
        expect(page.locator('#view a[href="'+J['url']+'"]')).to_be_visible()
        browser.close()


@pytest.mark.parametrize('width,height', [(1440, 900), (360, 800)])
def test_responsive_navigation(local_panel, width, height):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, channel='msedge')
        page = browser.new_page(viewport={'width': width, 'height': height},
                                is_mobile=width < 600, has_touch=width < 600)
        page.set_default_timeout(5000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        with page.expect_response(local_panel + '/data') as data:
            page.goto(local_panel)
        assert data.value.ok
        expect(page.locator('html')).to_have_attribute('lang', 'en-US')
        expect(page.locator('#tabs button').first).to_be_visible()
        assert page.evaluate('innerWidth') == width
        assert_fits(page.locator('html'))
        expect(page.locator('#emptyTitle')).to_have_text('Start with your profile')
        page.locator('#tabs button').nth(1).click()
        expect(page.locator('#emptyTitle')).to_have_text('No saved jobs')
        page.locator('#q').fill('teste')
        page.locator('#emptyAction').click()
        expect(page.locator('#q')).to_have_value('')
        for name, selector in [('My profile', '#profile'), ('Job sites', '#otherBox')]:
            page.get_by_role('button', name=name, exact=True).first.click()
            dialog = page.locator(selector)
            expect(dialog).to_be_visible()
            assert_fits(dialog)
            bounds = dialog.bounding_box()
            assert 0 <= bounds['x'] <= width - bounds['width'] + 1
            dialog.get_by_role('button', name='Close', exact=True).click()
            expect(dialog).to_be_hidden()

        presentation = page.locator('a[href="/apresentacao"]:visible').first
        expect(presentation).to_be_visible()
        presentation.click()
        expect(page).to_have_url(local_panel + '/apresentacao')
        expect(page.locator('html')).to_have_attribute('lang', 'en')
        expect(page.locator('h1')).to_be_visible()
        assert page.evaluate('innerWidth') == width
        assert_fits(page.locator('html'))
        with main.db() as c:
            main.put(c, 'profile', dict(boards='test', verified=True))
            main.add(c, J.copy())
            main.put(c, 'forms', {J['key']: dict(questions=[], resume=True, checked=time.time())})
        page.locator('a[href="/"]:visible').first.click()
        expect(page).to_have_url(local_panel + '/')
        expect(page.locator('#tabs button').first).to_be_visible()
        expect(page.locator('#view h2')).to_have_text(J['title'])
        expect(page.locator('#status option:checked')).to_have_text('New')
        expect(page.locator('#status')).to_have_value('Nova')
        for selector in ['html', '#list', '#view']:
            assert_fits(page.locator(selector))
        page.locator('#q').fill('sem correspondência')
        expect(page.locator('#split')).to_be_hidden()
        page.locator('#emptyAction').click()
        expect(page.locator('#view h2')).to_have_text(J['title'])
        assert not errors
        browser.close()
