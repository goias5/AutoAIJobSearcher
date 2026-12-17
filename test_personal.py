import time,pytest,json
import main,personal,screening
from test_app import client,J
from test_profile_answers import profile,question
from test_responsive import local_panel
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

def test_one_inclusion_answer_for_recognized_forms():
    combined = question('Você possui alguma deficiência ou neurodiversidade?', ['Sim','Não'])
    specific = question('Do you have a disability?', ['Yes','No'])
    assert personal.answer(combined, {'combined':'yes'}) == 'Sim'
    assert personal.answer(combined, {'combined':'no'}) == 'Não'
    assert personal.answer(specific, {'combined':'no'}) == 'No'
    assert not personal.answer(specific, {'combined':'no','disability':'yes'})
    for value in ('yes','unknown','decline'):
        assert not personal.answer(specific, {'combined':value})
    assert personal.answer(specific, {'combined':'yes','disability':'no'}) == 'No'
    assert personal.answer(specific, {'disability':'yes'}) == 'Yes'
    assert not personal.answer(dict(specific, options=['Yes']), {'combined':'no'})

def test_single_inclusion_field_keeps_existing_answer(local_panel):
    from playwright.sync_api import expect, sync_playwright

    with main.db() as c:
        main.put(c, 'protected', personal.encode({'disability':'yes'}))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, channel='msedge')
        page = browser.new_page()
        page.goto(local_panel)
        page.get_by_role('button', name='My profile', exact=True).first.click()
        launch = page.get_by_role('button', name='CPF, nationality, and disability or neurodivergence', exact=True)
        dialog = page.locator('#personalBox')
        inclusion = dialog.get_by_label('Do you have a disability or are you neurodivergent?', exact=True)
        launch.click()
        expect(inclusion).to_have_count(1)
        expect(dialog.locator('[name="disability"]')).to_have_count(0)
        expect(inclusion).to_have_value('legacy')
        dialog.get_by_role('button', name='Save protected data').click()
        expect(dialog).not_to_be_visible()
        with main.db() as c:
            assert personal.decode(main.get(c, 'protected')) == {'disability':'yes'}
        launch.click()
        inclusion.select_option('no')
        dialog.get_by_role('button', name='Save protected data').click()
        expect(dialog).not_to_be_visible()
        with main.db() as c:
            assert personal.decode(main.get(c, 'protected')) == {'combined':'no'}
        browser.close()
