import time,pytest,json
import main,personal,screening
from test_app import client,J
from test_profile_answers import profile,question
from test_submit import document,fields

def test_duration():
    assert personal.duration(question('How many years of hands-on experience?'))=='years'
    assert personal.duration(question('Quantos meses de prática?'))=='months'
    assert not personal.duration(question('Do you have at least 5 years?',['Yes','No']))
    assert not personal.duration(question('What is your nationality?'))

def test_protected_answers(client,monkeypatch):
    p=profile()
    cpf=question('CPF',i=21)
    cpf.update(manual=True,simple=False)
    disability=question('Do you have any disability/neurodiversity?', ['Yes','No',"I don't know","I'd rather not say"],22)
    disability['manual']=True
    nationality=question('What is your nationality?', ['Brazilian','Canadian'],23)
    form=dict(checked=time.time(),resume=True,questions=[cpf,disability,nationality])
    with main.db() as c:
        main.put(c,'profile',p)
        main.store_pdf(c,document())
        main.add(c,J)
        main.put(c,'forms',{J['key']:form})
    assert len(client.get('/data').json()['jobs'][0]['blocks'])==3
    assert client.post('/personal/save',json={'cpf':'00000000000'}).status_code==400
    assert client.post('/answers',json={'21':'invalid'}).status_code==400
    data={'cpf':'12345678909','combined':'decline','nationality':'Canadian'}
    assert client.post('/personal/save',json=data).is_success
    with main.db() as c:
        encrypted=json.dumps(main.get(c,'protected'))
        assert '123.456' not in encrypted and 'Canadian' not in encrypted
    out=client.get('/data').json()
    job=out['jobs'][0]
    assert len(job['protected'])==3 and not job['blocks']
    assert '123.456.789-09' not in str(out)
    assert job['extra']['question_22'].endswith('(perfil protegido)')
    assert client.post('/personal/read').json()['values']['nationality']=='Canadian'
    monkeypatch.setattr(screening,'inspect',lambda j:form)
    calls=[]
    def stub(*args):
        calls.append(args[2])
        return 'Enviada'
    monkeypatch.setattr(main.submission,'run',stub)
    payload=dict(fields={**fields,'phone':p['phone'],'first_name':p['name'], 'last_name':p['surname'], 'email':p['email'],**job['extra']},digest=out['pdf']['hash'],batch=True,url=J['url'],confirm=True)
    assert client.post('/submit/1',json=payload).status_code==409
    assert not calls
    payload['protected_version']=out['protectedVersion']
    assert client.post('/submit/1',json=payload).json()=='Enviada'
    assert calls[0]['question_22']=="I'd rather not say"
    assert calls[0]['question_21']=='123.456.789-09'
    assert client.post('/personal/save',json={'version':out['protectedVersion']}).is_success
    assert not client.post('/personal/read').json()['values']
