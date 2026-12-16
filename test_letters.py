import io,time
from pypdf import PdfReader
import main,letters,screening
from test_app import client,J
from test_submit import document,fields

def test_draft():
    p=main.Profile(name='Ana Teste',skills='SQL,Python',summary='Texto anterior',verified=True).model_dump()
    def letter(desc):
        j=dict(J,description=desc)
        return main.draft(j,p,main.assess(j,p))
    a=letter('Automação com Python e Rust.')
    b=letter('Consultas SQL para bancos de dados.')
    assert 'Python' in a and 'Rust' not in a and 'SQL' not in a and 'Texto anterior' not in a
    assert 'SQL' in b and 'Python' not in b and a!=b
    doc=PdfReader(io.BytesIO(letters.pdf_bytes(a)))
    assert len(doc.pages)==1 and 'Ana Teste' in doc.pages[0].extract_text()
    p['letter_mode']='fixed'
    assert 'Texto anterior' in letter('C++')
    p['letter_mode']='off'
    assert not letter('Python')

def test_approval(client,monkeypatch):
    def q(name,kind='input_text',required=True):
        return dict(label=name,required=required,fields=[dict(name=name,type=kind)])
    raw=dict(id=1,title=J['title'],absolute_url=J['url'],questions=[q('first_name'),q('email'),q('resume','input_file'),q('cover_letter','input_file',False)])
    form=screening.parse(J,raw)
    assert form['cover']=='cover_letter' and not form['cover_required']
    with main.db() as c:
        main.put(c,'profile',dict(boards='test',verified=True,name='Ana',surname='Teste',phone='123',email=fields['email'],skills='Python'))
        main.store_pdf(c,document())
        main.add(c,J)
        main.put(c,'forms',{J['key']:form})
    monkeypatch.setattr(screening,'inspect',lambda j:form)
    calls=[]
    def fake(*args):
        calls.append(args[2])
        return 'Enviada'
    monkeypatch.setattr(main.submission,'run',fake)
    digest=client.get('/data').json()['pdf']['hash']
    payload=dict(batch=True,confirm=True,digest=digest,url=J['url'],fields=dict(fields,phone='123',cover_letter='Diferente'))
    assert client.post('/submit/1',json=payload).status_code==409
    assert not calls
    assert client.get('/letter/1').content.startswith(b'%PDF')
    body=client.get('/job/1').json()['draft']
    payload['fields']['cover_letter']=body
    assert client.post('/submit/1',json=payload).json()=='Enviada'
    assert calls==[payload['fields']]
