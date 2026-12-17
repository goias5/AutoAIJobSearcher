import threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
import pytest
import assist,firefox_agent
from test_submit import fields,document

def test_defaults():
    assert assist.identify('FirefoxURL-308046B0AF4A39CB')=='Firefox'
    assert assist.identify('ChromeHTML')=='Chrome'
    assert assist.identify('MSEdgeHTM')=='Edge'
    assert not assist.identify('Unknown')

@pytest.mark.skipif(assist.BROWSER!='Firefox',reason='Requer Firefox padrão')
def test_firefox(tmp_path,monkeypatch):
    site=tmp_path/'site'
    site.mkdir()
    (site/'index.html').write_text("""<form onsubmit="event.preventDefault(); document.body.innerHTML='<h1>Thank you for applying!</h1>'">
    <input id="first_name" required><input id="last_name" required><input id="email" required>
    <select id="question_13" required><option value="">Choose</option><option value="7">Fluent</option></select><input id="resume" type="file" required><input id="cover_letter" type="file"><textarea id="cover_letter_text"></textarea><button>Submit application</button></form>""")
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(site)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    monkeypatch.setattr(assist,'permitted',lambda u:u==url)
    d=firefox_agent.start(tmp_path/'profile',True)
    try:
        d.get(url)
        assert firefox_agent.handle(d,url,fields).startswith('Filled 3 ')
        d.execute_script("document.querySelector('form').insertAdjacentHTML('beforeend','<div data-sitekey=x>Teste</div>')")
        assert firefox_agent.handle(d,url,fields,document())=='CAPTCHA'
        d.get(url)
        for key in ('cover_letter','cover_letter_text'):
            d.get(url)
            assert firefox_agent.handle(d,url,dict(fields,question_13='Fluent',**{key:'Olá, equipe!\n\nTexto de teste.'}),document())=='Enviada'

    finally:
        d.quit()
        server.shutdown()
        server.server_close()
