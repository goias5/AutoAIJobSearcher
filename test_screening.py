import time
import main,screening
from test_app import client,J
from test_submit import document,fields

def test_form_validation():
    def question(name,label):
        return dict(required=True,label=label,fields=[dict(name=name,type='input_text')])
    listing=dict(J,key='gh:test:1')
    raw=dict(id=1,title=J['title'],absolute_url=J['url'],questions=[question('first_name','Nome'),question('email','Email'),question('question_12','Qual seu CPF?')])
    assert screening.parse(listing,raw)['questions'][0]['manual']
    assert not screening.parse(listing,dict(raw,application_deadline='2020-01-01T00:00:00Z'))
    assert not screening.eligible_listing(dict(J,title='Banco de talentos'),dict(boards='test'))

def test_batch(client,monkeypatch):
    form=dict(checked=time.time(),resume=True,questions=[dict(label='Idioma',name='question_9',code='lang',manual=False,simple=True,options=[],kind='input_text')])
    pdf=document()
    with main.db() as c:
        main.put(c,'profile',dict(boards='test',verified=True,name='Ana',surname='Teste',phone='123',email=fields['email']))
        main.store_pdf(c,pdf)
        main.add(c,J)
        main.put(c,'forms',{J['key']:form})
    assert client.get('/resume').content==pdf
    data=client.get('/data').json()
    assert data['jobs'][0]['blocks']
    assert client.post('/answers',json={'lang':'Português'}).is_success
    assert client.get('/data').json()['jobs'][0]['blocks']==[]
    payload=dict(batch=True,confirm=True,digest=data['pdf']['hash'],url=J['url'],fields=dict(fields,phone='123',question_9='Português'))
    monkeypatch.setattr(screening,'inspect',lambda j:dict(form,questions=[]))
    assert client.post('/submit/1',json=payload).status_code==409
    monkeypatch.setattr(screening,'inspect',lambda j:form)
    monkeypatch.setattr(main.submission,'run',lambda *args:'Enviada')
    assert client.post('/submit/1',json=payload).json()=='Enviada'
    assert client.post('/submit/1',json=payload).status_code==409


def test_contract_exception_is_specific_to_job_and_preferences(client,monkeypatch):
    form=dict(checked=time.time(),resume=True,questions=[])
    profile=dict(boards='test',verified=True,name='Ana',surname='Teste',phone='123',email=fields['email'],contracts='clt')
    with main.db() as c:
        main.put(c,'profile',profile)
        main.store_pdf(c,document())
        main.add(c,J)
        main.put(c,'forms',{J['key']:form})
    monkeypatch.setattr(screening,'inspect',lambda j:form)
    monkeypatch.setattr(main.submission,'run',lambda *args:'Enviada')
    data=client.get('/data').json()
    review=data['jobs'][0]['contract_review']
    assert review and review!=main.contract_review(dict(J,title='Other'),profile,dict(unknown=['Confirmar tipo de contrato']))
    payload=dict(batch=True,confirm=True,digest=data['pdf']['hash'],url=J['url'],fields=dict(fields,phone='123'))
    assert client.post('/submit/1',json=payload).status_code==409
    payload['accepted_contract_review']=review
    with main.db() as c:
        main.put(c,'profile',dict(profile,contracts='pj'))
    assert client.post('/submit/1',json=payload).status_code==409
    with main.db() as c:
        main.put(c,'profile',profile)
    assert client.post('/submit/1',json=payload).json()=='Enviada'
