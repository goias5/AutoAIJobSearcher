import json
import facts,main,screening,other_forms
from test_app import client,J
from test_profile_answers import profile,question

def test_long_language_choice():
    option='Fluent / Native: I communicate effortlessly in all professional contexts, including complex topics.'
    q=question("What's your English proficiency level?",['Advanced',option])
    assert screening.resolve(q,profile(),{})==(option,'perfil')
    assert not screening.resolve(dict(q,options=[option,'Fluent']),profile(),{})[0]

def test_permit(client):
    q=question('Do you have authorization to live and work in your country?',['Yes','No'],1)
    v=question('If yes, what is the validity? (If you are not a foreigner, put N/A)',i=2)
    form=dict(questions=[q,v])
    with main.db() as c:
        main.put(c,'forms',{J['key']:form})
        main.put(c,'profile',profile())
    assert client.post('/answers',json={'2':'N/A','1':'Yes'}).is_success
    with main.db() as c:p=main.profile(c)
    items=screening.scoped(J,form)['questions']
    assert [screening.resolve(x,p,{})[0] for x in items]==['Yes','N/A']
    assert not screening.resolve(v,p,{})[0]
    p['common']=json.dumps(dict(home_permit='Sim',permit_type='Até uma data',permit_until='2001-01-01'))
    assert all(not screening.resolve(x,p,{})[0] for x in items)

def test_remember(client):
    q=question('Do you have experience with Kubernetes?',['Yes','No'],1)
    other=question('Você possui experiência com Kubernetes?',['Sim','Não'],2)
    duration=question('How many years of experience with Rust?',i=3)
    with main.db() as c:
        main.put(c,'forms',{J['key']:dict(questions=[q,duration])})
        main.put(c,'profile',profile())
    assert client.post('/answers',json={'1':'Yes','3':'2 years and 6 months'}).is_success
    with main.db() as c:p=main.profile(c)
    assert screening.resolve(other,p,{})==('Sim','memoria')
    assert screening.resolve(question('Quantos meses de experiência com Rust?'),p,{})[0]=='30'
    assert not screening.resolve(dict(other,options=['A','B']),p,{})[0]
    assert not facts.memory_key(question('Do you have experience at this company?'))
    assert not facts.memory_key(question('Do you agree that we may share your experience?'))
    rows=[dict(i=1,label=other['label'],type='select-one',choices=other['options'])]
    assert other_forms.proposals(rows,p)[0]['answer']=='Sim'
    assert client.post('/other/start',json={'portal':'unknown'}).status_code==400
