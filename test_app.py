import pytest
from fastapi.testclient import TestClient
import main,assist
from jobs import assess,draft,safe

J=dict(key='gh:test:1',url='https://job-boards.greenhouse.io/test/jobs/1',company='Teste',location='Brasil',description='Python e SQL',title='Software Engineer',posted='')

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DATA',tmp_path)
    with TestClient(main.app,base_url=main.BASE,headers={'Origin':main.BASE}) as c:
        yield c

def test_queue(client,monkeypatch):
    import time
    monkeypatch.setattr(main.screening,'inspect',lambda j:dict(checked=time.time(),questions=[],resume=True))
    monkeypatch.setattr(main,'fetch',lambda b:[J] if b=='test' else [])
    client.post('/profile',json={'boards':'test'})
    for _ in range(2): assert client.post('/refresh').json()=={'test':1}
    assert len(client.get('/data').json()['jobs'])==1
    assert client.post('/job/1',json={'status':'CAPTCHA','notes':'=1+1'}).is_success
    assert "'=1+1" in client.get('/export').text
    monkeypatch.setattr(main,'fetch',lambda b:[])
    client.post('/refresh')
    j=client.get('/data').json()['jobs'][0]
    assert not j['active'] and j['status']=='CAPTCHA'
    assert client.post('/assist/1').status_code==400

def test_local(client):
    assert client.post('/refresh',headers={'Origin':'https://example.com'}).status_code==403
    assert client.get('/data',headers={'Host':'example.com'}).status_code==403
    assert client.post('/profile',json={'verified':True}).status_code==400
    assert client.post('/cv',content=b'bad').status_code==400

def test_rank():
    p=main.Profile(name='Ana',skills='Python,Java',remote=True).model_dump()
    assert not draft(J,p,assess(J,p))
    p['verified']=True
    m=assess(J,p)
    assert m['unknown'] and not m['reasons']
    assert 'Python' in draft(J,p,m) and 'Java' not in draft(J,p,m)
    assert assess(dict(J,location='Presencial'),p)['reasons']

def test_links():
    for u in ['javascript:alert(1)','file:///x','http://example.com','https://a@b.com']:
        with pytest.raises(ValueError): safe(u)
    assert not assist.permitted('https://job-boards.greenhouse.io.example.com/jobs/1')

def test_browser(tmp_path,monkeypatch):
    from playwright.sync_api import sync_playwright
    import uvicorn,threading,time
    monkeypatch.setattr(main,'DATA',tmp_path/'db')
    with main.db() as c:
        main.add(c,dict(J,description='Python, SQL, OpenRouter e Hugging Face Transformers'))
        main.put(c,'profile',{'boards':'test','ai_skills':'SQL, Docker'})
    monkeypatch.setattr(main.screening,'inspect',lambda j:dict(checked=time.time(),questions=[],resume=True,cover='cover_letter_text'))
    monkeypatch.setattr(main,'check_forms',lambda:0)
    with main.db() as c: main.put(c,'forms',{J['key']:main.screening.inspect(J)})
    server=uvicorn.Server(uvicorn.Config(main.app,host='127.0.0.1',port=0,log_level='error'))
    t=threading.Thread(target=server.run,daemon=True)
    t.start()
    try:
        for _ in range(100):
            if server.started: break
            time.sleep(.05)
        base='http://127.0.0.1:'+str(server.servers[0].sockets[0].getsockname()[1])
        monkeypatch.setattr(main,'BASE',base)
        with sync_playwright() as pw:
            ctx=pw.chromium.launch_persistent_context(str(tmp_path/'edge'),headless=True,**assist.OPTIONS)
            page=ctx.new_page()
            page.set_default_timeout(5000)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(base)
            page.locator('#b1').wait_for()
            page.get_by_text('My profile',exact=True).first.click()
            page.locator('input[name=name]').fill('Ana Teste')
            page.locator('[name=skills]').fill('Python, SQL, OpenRouter')
            page.locator('[name=verified]').check()
            page.get_by_label('Hands-on experience with AI tools and technologies').fill('OpenRouter, Hugging Face Transformers')
            page.get_by_text('Save profile').click()
            page.locator('details:has(#draft) > summary').click()
            letter=page.locator('#draft').input_value()
            assert 'Python' in letter and 'SQL' in letter and 'OpenRouter' in letter
            assert 'Hugging Face' not in letter
            page.get_by_text('My profile',exact=True).first.click()
            assert page.locator('[name=skills]').input_value()=='Python, SQL, OpenRouter'
            assert page.locator('[name=ai_tools]').input_value()=='OpenRouter, Hugging Face Transformers'
            page.get_by_text('View notes from the previous field',exact=True).click()
            assert page.locator('#previousAiNotes').inner_text()=='SQL, Docker'
            page.locator('#profile').get_by_role('button',name='Close',exact=True).click()
            page.get_by_text('Mark CAPTCHA required').click()
            page.get_by_text('Action needed 1').click()
            page.locator('#b1').wait_for()
            assert not errors
            page.route('**/*',lambda r:r.fulfill(content_type='text/html',body='<input id="first_name"><input id="email" value="keep"><input type="password">'))
            page.goto(J['url'])
            fields={'first_name':'Ana','email':'abc'}
            assert assist.inspect_form(page,J['url'],fields)=='Login'
            page.set_content('<div data-sitekey="abc">Verificação</div>')
            assert assist.inspect_form(page,J['url'],fields)=='CAPTCHA'
            page.set_content('<input id="first_name"><input id="email" value="keep">')
            assert assist.inspect_form(page,J['url'],fields).startswith(('1 ', 'Filled 1 '))
            assert page.locator('#first_name').input_value()=='Ana'
            assert page.locator('#email').input_value()=='keep'
            ctx.close()
    finally:
        server.should_exit=True
        t.join(4)
