from types import SimpleNamespace
import sys

import pytest

import other_forms as forms


ORIGIN = 'https://www.linkedin.com/jobs/view/42'
COMPANY = 'https://example.com/careers/42'
DESTINATION = 'https://job-boards.greenhouse.io/example/jobs/42'


class Tab:
    def __init__(self, url='about:blank'):
        self.url = url
        self.handlers = {}
        self.main_frame = self
        self.closed = False
        self.scripts = []

    def on(self, event, callback):
        self.handlers[event] = callback

    def goto(self, url, **kwargs):
        self.url = url
        self.handlers['framenavigated'](self)

    def is_closed(self):
        return self.closed

    def evaluate(self, script, argument):
        self.scripts.append(argument)
        return []


@pytest.fixture
def tab(monkeypatch):
    root = Tab()
    monkeypatch.setattr(forms.assist, 'BROWSER', 'Chrome')
    monkeypatch.setattr(forms.assist, 'new_tab', lambda folder: root)
    monkeypatch.setitem(sys.modules, 'destinations', SimpleNamespace(identify=lambda url: None))
    monkeypatch.setitem(sys.modules, 'routing', SimpleNamespace(
        greenhouse=lambda url: ('example', '42') if url == DESTINATION else None
    ))
    forms.start(None, url=ORIGIN)
    yield root
    forms.page = forms.navigation = forms.review = None


def test_popup_chain_and_unknown_uses_no_dom(tab):
    assert not forms.scan({})['token']
    assert tab.scripts == []
    child = Tab(COMPANY + '?session=secret#private')
    tab.handlers['popup'](child)
    child.goto(DESTINATION)
    assert forms.route() == [ORIGIN, COMPANY, DESTINATION]
    assert forms.scan({})['token']
    assert len(child.scripts) == 1


def test_popup_invalidates_review_even_on_same_url(tab):
    tab.goto(DESTINATION)
    token = forms.scan({})['token']
    child = Tab(DESTINATION)
    tab.handlers['popup'](child)
    with pytest.raises(ValueError, match='page changed'):
        forms.fill(token, [], {})
    assert child.scripts == []


def test_cycle_and_limit_block_dom(tab):
    tab.goto(COMPANY)
    tab.goto(ORIGIN)
    assert forms.route() == []
    assert 'returned' in forms.scan({})['message']
    assert tab.scripts == []
    forms.navigation = forms.Navigation(tab)
    for index in range(forms.MAX_HOPS + 1):
        forms.navigation.observe(f'https://example.com/{index}')
    assert 'Redirect limit' in forms.scan({})['message']


def test_destination_inspection_can_block_before_form_scan(tab, monkeypatch):
    destination = SimpleNamespace(
        identify=lambda url: ('lever', 'example', '42'),
        inspect_page=lambda url, evaluate: dict(allow_fill=False, message='Login'),
    )
    monkeypatch.setitem(sys.modules, 'destinations', destination)
    assert forms.scan({})['message'] == 'Login'
    assert tab.scripts == []


class Driver:
    def __init__(self):
        self.urls = {'root': ORIGIN}
        self.handle = 'root'
        self.switch_to = self

    def window(self, handle):
        self.handle = handle

    @property
    def window_handles(self):
        return list(self.urls)

    @property
    def current_url(self):
        return self.urls[self.handle]


def test_firefox_follows_single_new_handle_and_blocks_ambiguity():
    driver = Driver()
    navigation = forms.Navigation((driver, 'root'), driver.window_handles)
    navigation.current()
    driver.urls['new'] = COMPANY
    assert navigation.current() == COMPANY
    driver.urls['new'] = DESTINATION
    assert navigation.current() == DESTINATION
    assert navigation.urls == [ORIGIN, COMPANY, DESTINATION]
    driver.urls.update(second=ORIGIN, third=DESTINATION)
    navigation.current()
    assert 'Several tabs' in navigation.message


def test_protected_and_salary_fields_stay_out_of_proposals():
    rows = [dict(i=i, label=label, type='text', choices=[]) for i, label in enumerate(
        ('CPF', 'Nacionalidade', 'What is your current base salary? (in reais)',
         'I declare that this information is accurate', 'Email')
    )]
    assert forms.proposals(rows, {'verified': True, 'email': 'candidate@example.test'}) == [
        dict(i=4, type='text', label='Email', answer='candidate@example.test')
    ]


def test_playwright_tracks_redirect_requests_and_drops_private_parameters(tab):
    redirect = SimpleNamespace(
        frame=tab, url=DESTINATION, redirected_from=SimpleNamespace(url=COMPANY + '?auth=private'),
        is_navigation_request=lambda: True,
    )
    tab.handlers['request'](redirect)
    tab.goto(DESTINATION)
    assert forms.route() == [ORIGIN, COMPANY, DESTINATION]
