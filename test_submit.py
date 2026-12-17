import io,base64,pytest
import main,submission
from test_app import client,J
from pypdf import PdfWriter
from playwright.sync_api import sync_playwright

fields=dict(first_name='Ana',last_name='Teste',email='teste@example.org',phone='')
def document():
    w=PdfWriter()
    w.add_blank_page(width=200,height=200)
    out=io.BytesIO()
    w.write(out)
    return out.getvalue()

@pytest.mark.parametrize('outcome',['Enviada','Conferir envio'])
def test_once(client,monkeypatch,outcome):
    import time
    form=dict(checked=time.time(),questions=[],resume=True)
    monkeypatch.setattr(main.screening,'inspect',lambda j:form)
    client.post('/profile',json=dict(boards='test',name='Ana',surname='Teste',email=fields['email'],verified=True))
    with main.db() as c:
        main.add(c,J)
        main.put(c,'forms',{J['key']:form})
    payload=dict(fields=fields,url=J['url'],pdf=base64.b64encode(document()).decode())
    calls=[]
    def fake(*args):
        calls.append(args)
        return outcome
    monkeypatch.setattr(submission,'run',fake)
    assert client.post('/submit/1',json=payload).status_code==400
    payload.update(confirm=True)
    assert client.post('/submit/1',json=dict(payload,url='https://example.org/')).status_code==409
    assert client.post('/submit/1',json=payload).json()==outcome
    client.post('/job/1',json={'status':'Salva','notes':''})
    assert client.post('/submit/1',json=payload).status_code==409
    assert len(calls)==1

def test_browser_submission():
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,**submission.assist.OPTIONS)
        page=b.new_page()
        page.route('**/*',lambda r:r.fulfill(content_type='text/html',body='<title>Simulado</title>'))
        page.goto(J['url'])
        for extra,expected in [('<input required>','Completar no navegador'),('<input type="password">','Login'),('<div data-sitekey="a">Desafio</div>','CAPTCHA'),('<input type="checkbox" checked>','Completar no navegador'),('','Enviada'),('','Conferir envio')]:
            after="document.body.innerHTML='<h1>Thank you for applying!</h1>'" if expected!='Conferir envio' else "document.body.innerHTML='<h1>Retorno desconhecido</h1>'"
            page.set_content(f"""<form onsubmit="event.preventDefault();window.sent=1;{after}">
              <input id="first_name" required><input id="last_name" required><input id="email" type="email" required>
              <input id="resume" type="file" required>{extra}<button>Submit application</button></form>""")
            page.evaluate("window.sent=0")
            assert submission.send(page,J['url'],fields,document())==expected
            assert page.evaluate('window.sent')==int(not extra)
        for key in ('cover_letter','cover_letter_text'):
            page.set_content("""<form onsubmit="event.preventDefault();document.body.innerHTML='<h1>Thank you for applying!</h1>'">
            <input id="first_name"><input id="last_name"><input id="email"><input id="resume" type="file">
            <select required id="question_13"><option value="">Choose</option><option value="7">BRA (+55)</option></select><input type="file" id="cover_letter"><textarea id="cover_letter_text"></textarea>
            <button>Submit application</button></form>""")
            assert submission.send(page,J['url'],dict(fields,question_13='BRA (+55)',**{key:'Teste de carta'}),document())=='Enviada'
        page.set_content("""<form onsubmit="event.preventDefault();document.body.innerHTML='<h1>Thank you for applying!</h1>'">
        <input id="first_name"><input id="last_name"><input id="email"><input id="resume" type="file">
        <div class="select__control"><input id="candidate-location" role="combobox" aria-required="true"
          oninput="document.getElementById('matches').hidden=false"></div>
        <div id="matches" hidden><div role="option" onclick="document.getElementById('candidate-location').value='';
          document.querySelector('.select__control').insertAdjacentHTML('afterbegin','<span class=select__single-value>Goiânia, State of Goiás, Brazil</span>');
          this.parentElement.hidden=true">Goiânia, State of Goiás, Brazil</div></div>
        <button>Submit application</button></form>""")
        assert submission.send(page,J['url'],dict(fields,location='Goiânia, GO, Brazil'),document())=='Enviada'
        b.close()
