import pytest,threading,time,uvicorn
from test_app import J,client
import preferences,main,assist
from jobs import assess

def test_salary_validation(client):
    for v in ['-1','custom:0:5000','custom:1000:900','custom:50:100.5','custom:10:']:
        assert client.post('/profile',json={'monthly':v}).status_code==400
    for v in preferences.OPTIONS['monthly']+['custom:900:1500']:
        assert client.post('/profile',json={'monthly':v}).is_success
        assert client.get('/data').json()['p']['monthly']==v
    assert client.post('/profile',json={'workstyle':'errado'}).status_code==400

def test_filters():
    p=main.Profile(workstyle='Remoto, Híbrido').model_dump()
    assert not assess(dict(J,location='Hybrid'),p)['reasons']
    assert not assess(dict(J,location='Remota'),p)['reasons']
    assert assess(dict(J,location='Presencial'),p)['reasons']
    assert assess(J,p)['unknown']
    assert assess(J,dict(p,exclude_body='COBOL, Python e SQL'))['reasons']

@pytest.mark.skipif(assist.BROWSER!='Firefox',reason='Firefox padrão')
def test_firefox_preferences(tmp_path,monkeypatch):
    import firefox_agent
    from selenium.webdriver.support.ui import WebDriverWait,Select
    monkeypatch.setattr(main,'DATA',tmp_path/'db')
    monkeypatch.setattr(main,'check_forms',lambda:0)
    monkeypatch.setattr(main.semantic,'available',lambda:False)
    server=uvicorn.Server(uvicorn.Config(main.app,host='127.0.0.1',port=0,log_level='error'))
    t=threading.Thread(target=server.run,daemon=True)
    t.start()
    browser=None
    try:
        for _ in range(100):
            if server.started:break
            time.sleep(.05)
        base='http://127.0.0.1:'+str(server.servers[0].sockets[0].getsockname()[1])
        monkeypatch.setattr(main,'BASE',base)
        browser=firefox_agent.start(tmp_path/'firefox',True)
        browser.get(base)
        wait=WebDriverWait(browser,7)
        def el(css):return browser.find_element('css selector',css)
        def show():
            wait.until(lambda _:el('#tabs').text)
            el('header button').click()
            wait.until(lambda _:el('#monthlySelect').is_displayed())
        show()
        Select(el('#monthlySelect')).select_by_value('custom')
        low=el('#monthlyLimits input')
        high=el('#monthlyLimits label:last-child input')
        low.send_keys('7000')
        high.send_keys('5000')
        assert not browser.execute_script("return document.querySelector('#prefs').checkValidity()")
        high.clear()
        high.send_keys('9500')
        Select(el('#usdSelect')).select_by_value(preferences.FLEX)
        el('#modeOptions input[value="Remoto"]').click()
        el('.clearModes').click()
        assert len(browser.find_elements('css selector','#modeOptions input:checked'))==3
        el('#modeOptions input[value="Presencial"]').click()
        from selenium.webdriver.common.keys import Keys
        wait.until(lambda _:el('#cityQuery')).send_keys('Goiâ')
        options=browser.find_elements('css selector','#cityResults button')
        assert 'Goiânia, Goiás, Brasil' in [x.text for x in options]
        next(item for item in options if item.text=='Goiânia, Goiás, Brasil').click()
        el('#countrySummary').click()
        assert len(browser.find_elements('css selector','#countryResults input'))==249
        el('#countryQuery').send_keys('Brasil')
        el('[data-country=BR]').click()
        wait.until(lambda _:el('#countryChips img').get_property('naturalWidth')>0)
        el('[data-role-options=categories] input[value=support]').click()
        el('#roleTitleInput').send_keys('Analista GIS',Keys.ENTER)
        Select(el('#availabilityTimezone')).select_by_value('America/Sao_Paulo')
        Select(el('#availabilityStart')).select_by_value('Imediata')
        el('#prefs button.go').click()
        wait.until(lambda _:not el('#profile').is_displayed())
        browser.refresh()
        show()
        assert el('#monthlyLimits input').get_property('value')=='7000'
        assert el('#usdSelect').get_property('value')==preferences.FLEX
        assert len(browser.find_elements('css selector','#modeOptions input:checked'))==2
        wait.until(lambda _:'Goiânia' in el('#cityChips').get_property('textContent'))
        assert 'Brasil' in el('#countryChips').get_property('textContent')
        assert 'Analista GIS' in el('#roleTitleChips').get_property('textContent')
        assert el('[data-role-options=categories] input[value=support]').is_selected()
        assert el('#availabilityTimezone').get_property('value')=='America/Sao_Paulo'
        assert el('#availabilityStart').get_property('value')=='Imediata'
        assert el('#profileBody').get_property('scrollWidth')<=el('#profileBody').get_property('clientWidth')+1
        assert el('#profile').get_property('scrollWidth')<=el('#profile').get_property('clientWidth')+1
    finally:
        if browser:browser.quit()
        server.should_exit=True
        t.join(4)
