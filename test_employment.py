import time
import main,screening
from profile_answers import resolve
from test_app import client,J
from test_profile_answers import question,profile

def test_answers():
    p=dict(profile(),employment='employed',employer='Empresa Exemplo',variable_pay='no',node_years='0',current_pay='3500',share_pay=False)
    def read(text):return resolve(question(text),p,{})[0]
    assert read('What is your current base salary? (in reais)')==''
    assert read('If you’re currently employed, where are you currently working? (please enter the full company name)')=='Empresa Exemplo'
    p['share_pay']=True
    assert read('What is your current base salary? (in reais)')=='3500'
    assert read('How many years of hands-on experience do you have building backend applications with Node.js and TypeScript?')=='0'
    assert not read('How many years of experience do you have with Python?')
    assert not read('Are you a citizen or permanent resident?')
    assert screening.experience_gap(dict(J,description='prior experience in backend software engineering with Node.js/TypeScript and SQL databases are mandatory requirements.'),p)
    assert not screening.experience_gap(J,p)
    q=question('How did you hear about this opportunity?', ['LinkedIn','Other'])
    q.update(kind='multi_value_multi_select',name='question_25[]')
    assert resolve(q,p,{})==('Other','busca')
    assert not resolve(dict(q,label='How did you hear about our company?'),p,{})[0]

def test_declaration(client):
    none='I have nothing to declare.'
    q=question('Review potential conflicts of interest.',[none,'Another employment'])
    q.update(kind='multi_value_multi_select',name='question_45[]')
    detail=question('If you checked any of the options above, please provide the details.',i=42)
    f=dict(questions=[q,detail],resume=True,checked=time.time())
    with main.db() as c:
        main.put(c,'profile',profile())
        main.add(c,J)
        main.put(c,'forms',{J['key']:f})
    q1,q2=client.get('/data').json()['jobs'][0]['questions']
    assert q1['value']==q2['value']==''
    assert q1['code']!=screening.scoped(dict(J,key='gh:test:2'),f)['questions'][0]['code']
    assert client.post('/answers',json={q1['code']:none+'\nAnother employment'}).status_code==400
    assert client.post('/answers',json={q1['code']:none}).is_success
    j=client.get('/data').json()['jobs'][0]
    assert j['questions'][1]['value']=='Not applicable'
    assert not j['extra']
