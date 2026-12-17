import main,screening
from test_app import client,J
from profile_answers import resolve

def profile():
    return main.Profile(verified=True,name='Teste',phone='+55 11 99999-0000',surname='Teste',email='test@example.org',languages='Inglês (Fluente); Português (Nativo)',monthly='Sem pretensão definida',places='Brasil',boards='test').model_dump()

def question(label,opts=(),i=9):
    return dict(name=f'question_{i}',label=label,kind='multi_value_single_select' if opts else 'input_text',simple=not opts,manual=False,options=list(opts),code=str(i))

def test_reuse():
    p=profile()
    for q,v in [(question('Please select your Country Phone Code',['USA (+1)','BRA (+55)']),'BRA (+55)'),
                (question('What is your English proficiency level?', ['Basic','Fluent']),'Fluent'),
                (question('Qual é o seu nível de inglês?', ['Básico','Fluente / Nativo']),'Fluente / Nativo'),
                (question('Telefone'),p['phone']),(question('E-mail'),p['email']),
                (question('What is your expected base salary for this role? (in reais)'),'No fixed salary expectation')]:
        assert resolve(q,p,{})==(v,'perfil')
        assert not resolve(q,dict(p,verified=False),{})[0]
    for label in ['Location','What is your current base salary? (in reais)','Are you based in Brazil?','Are you a citizen or permanent resident?','Do you have four years of experience?', 'Email of the person who referred you']:
        assert not resolve(question(label),p,{})[0]
    assert resolve(question('Location'),dict(p,residence='Goiânia'),{})[0]=='Goiânia'
    assert not resolve(question('Qual sua pretensão salarial?', ['1000','2000']),p,{})[0]

def test_priority(client):
    import time
    q=question('What is your English level?', ['Basic','Fluent'])
    with main.db() as c:
        from test_submit import document
        main.store_pdf(c,document())
        main.put(c,'profile',profile())
        main.put(c,'forms',{J['key']:dict(questions=[q],checked=time.time(),resume=True)})
        main.add(c,J)
    def read():
        data=client.get('/data').json()
        assert not data['jobs'][0]['blocks']
        return data['jobs'][0]['extra']['question_9']
    assert read()=='Fluent'
    assert client.post('/answers',json={'9':'Basic'}).is_success
    assert read()=='Basic'
    assert client.post('/answers',json={'9':''}).is_success
    assert read()=='Fluent'

def test_contact_and_residence_use_defaults_in_application_plan(client):
    import time
    from test_submit import document

    contact=dict(question('Do you know someone that works at Example? If you do, please write down his/her name here :)'),
                 kind='textarea',simple=False)
    residence=dict(question('Location',i=10),name='location',simple=False)
    select=question('Você conhece alguém que trabalha na empresa?', ['Sim','Não'],i=11)
    p=dict(profile(),residence='Curitiba, PR, Brasil')
    with main.db() as c:
        main.store_pdf(c,document())
        main.put(c,'profile',p)
        main.put(c,'forms',{J['key']:dict(questions=[contact,residence,select],checked=time.time(),resume=True)})
        main.put(c,'answers',{'9':'Old answer','10':'Old location','11':'Sim'})
        main.add(c,J)
    job=client.get('/data').json()['jobs'][0]
    assert job['blocks']==[]
    assert job['extra']=={'question_9':'No','location':p['residence'],'question_11':'Não'}
    assert [item['source'] for item in job['questions']]==['contato','perfil','contato']
    assert not resolve(question(select['label'], ['Sim','Prefiro não responder']),p,{})[0]
    assert not resolve(question('Qual é o nome do funcionário que indicou você?'),p,{})[0]
