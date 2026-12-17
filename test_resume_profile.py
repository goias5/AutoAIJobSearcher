import json
import time

import main
import resume_profile
import screening
from letters import pdf_bytes
from test_app import J, client
from test_profile_answers import profile, question
from test_responsive import local_panel


CV = """Nome: Ana Teste
Sobrenome: Teste
Goiânia, GO, Brasil
ana@example.test | +55 (62) 99999-1234
LinkedIn: linkedin.com/in/ana-teste/
GitHub: github.com/ana-teste
Portfólio: https://ana.example.test/
Formação acadêmica
Universidade Exemplo — Bacharelado em Sistemas de Informação (concluído)
Idiomas: Português (Nativo); Inglês (Fluente)
Experiência profissional
Usei SQL para gerar relatórios.
Used Python for data analytics.
Conduzi reuniões em inglês com participantes internacionais.
Projetos pessoais
Used Docker to start a database.
Competências técnicas
SQL: Avançado
Python para análise de dados: Intermediário
"""

TALK = 'Are you comfortable communicating in English?'
TEAM = 'Você se sente confortável em equipes que trabalham principalmente em inglês?'
MEETINGS = 'Are you comfortable conducting meetings in English with international participants?'
SCALE = 'Which of the following best describes your technical proficiency and practical experience with {}?'


def test_import_and_confirm(client, monkeypatch):
    monkeypatch.setattr(main, 'check_forms', lambda: None)
    assert client.post('/cv', content=pdf_bytes(CV)).is_success
    data = client.get('/data').json()
    p = data['p']
    assert not p['verified']
    assert p['name'] == 'Ana Teste' and p['surname'] == 'Teste'
    assert p['email'] == 'ana@example.test' and p['phone'].startswith('+55')
    assert p['residence'] == 'Goiânia, GO, Brasil'
    assert p['languages'] == 'Português (Nativo); Inglês (Fluente)'
    assert p['linkedin'] == 'https://linkedin.com/in/ana-teste/'
    assert json.loads(p['common']) == {
        'course': 'Sistemas de Informação', 'school': 'Universidade Exemplo', 'education': 'Graduação completa',
        'github': 'https://github.com/ana-teste', 'portfolio': 'https://ana.example.test/',
    }
    talk = question(TALK, ['Yes', 'No'], 1)
    practice = question(SCALE.format('SQL'), ['Basic', 'Intermediate', 'Advanced'], 2)
    unresolved = question('Do you have experience with Rust?', ['Yes', 'No'], 3)
    p['boards'] = 'test'
    assert client.post('/profile', json=p).is_success
    form = dict(questions=[talk, practice, unresolved], checked=time.time(), resume=True)
    with main.db() as c:
        main.add(c, J)
        main.put(c, 'forms', {J['key']: form})
    assert not client.get('/data').json()['jobs'][0]['extra']
    p['verified'] = True
    assert client.post('/profile', json=p).is_success
    data = client.get('/data').json()
    assert data['jobs'][0]['extra'] == {'question_1': 'Yes', 'question_2': 'Advanced'}
    assert [item['source'] for item in data['jobs'][0]['questions']] == ['perfil', 'curriculo', 'pendente']
    assert unresolved['label'] not in str(data['factDefs'])
    assert client.post('/answers', json={'1': 'No', '2': 'Basic', '3': 'Yes'}).is_success
    updated = client.get('/data').json()
    assert updated['answers'] == {'1': 'No', '2': 'Basic'}
    assert updated['jobs'][0]['extra'] == {'question_1': 'No', 'question_2': 'Basic', 'question_3': 'Yes'}
    assert unresolved['label'] in str(updated['factDefs'])
    assert client.post('/answers', json={'1': '', '2': ''}).is_success
    data = client.get('/data').json()
    assert data['jobs'][0]['extra']['question_2'] == 'Advanced'
    monkeypatch.setattr(main.screening, 'inspect', lambda job: form)
    monkeypatch.setattr(main.assist, 'BROWSER', 'edge')
    monkeypatch.setattr(main.submission, 'run', lambda *args: 'Enviada')
    payload = dict(url=J['url'], digest=data['pdf']['hash'], confirm=True,
                   fields=screening.fields(p) | data['jobs'][0]['extra'])
    assert client.post('/submit/1', json=payload).json() == 'Enviada'


def test_first_pdf_completes_existing_profile(client):
    common = {'school': 'Outra instituição', 'eligible_br': 'Sim'}
    with main.db() as c:
        main.put(c, 'profile', dict(name='Ana Silva', common=json.dumps(common), ai_skills='Docker'))

    assert client.post('/cv', content=pdf_bytes(CV)).is_success
    p = client.get('/data').json()['p']
    assert p['name'] == 'Ana Silva'
    assert p['surname'] == 'Teste'
    assert p['email'] == 'ana@example.test'
    assert p['ai_skills'] == 'Docker' and 'Docker' not in p['skills']
    updated = json.loads(p['common'])
    assert updated['school'] == common['school']
    assert updated['eligible_br'] == 'Sim'
    assert updated['course'] == 'Sistemas de Informação'


def test_replacing_pdf_preserves_profile_and_answers(client):
    replacement = pdf_bytes(CV)
    p = profile()
    p.update(name='Ana Maria Silva', surname='Silva', residence='Curitiba, PR, Brasil',
             linkedin='https://linkedin.com/in/ana-silva', skills='Excel', ai_skills='Docker', ai_tools='Codex', node_years='0',
             verified=True, employment='employed', employer='Empresa Exemplo', current_pay='2000', share_pay=True,
             variable_pay='yes', variable_details='Bônus', hours='Manhã', timezone='America/Sao_Paulo',
             availability='A combinar', summary='Apresentação preparada por mim.', letter_mode='fixed')
    code = 'learned_' + 'a' * 24
    p['common'] = json.dumps({'school': 'Outra instituição', code: 'Resposta anterior'})
    protected = {'cpf': '123.456.789-09', 'nationality': 'Canadian', 'combined': 'decline', 'disability': 'yes'}
    answers = {'43': 'Resposta específica da empresa'}
    definitions = {code: ['Pergunta da empresa', 'text']}
    forms = {J['key']: dict(questions=[], checked=time.time(), resume=True)}
    with main.db() as c:
        main.store_pdf(c, pdf_bytes('Currículo anterior'))
        main.put(c, 'cv', 'Currículo anterior')
        main.put(c, 'profile', p)
        record = main.personal.encode(protected)
        main.put(c, 'protected', record)
        main.put(c, 'answers', answers)
        main.put(c, 'learned_defs', definitions)
        main.put(c, 'forms', forms)
        main.put(c, 'ranks', {J['key']: 80})

    assert client.post('/cv', content=replacement).is_success
    data = client.get('/data').json()
    assert data['p'] == dict(p, verified=False)
    assert data['answers'] == answers
    assert data['protectedVersion'] == record['version']
    assert data['cvSuggestions']['email'] == 'ana@example.test'
    assert client.post('/personal/read').json()['values'] == protected
    assert client.get('/resume').content == replacement
    with main.db() as c:
        assert main.get(c, 'protected') == record
        assert main.get(c, 'learned_defs') == definitions
        assert main.get(c, 'forms') == forms
        assert not main.get(c, 'ranks')
        main.put(c, 'profile', p)

    assert client.post('/cv', content=replacement).is_success
    assert client.post('/cv', content=b'PDF invalido').status_code == 400
    assert client.get('/resume').content == replacement
    assert client.get('/data').json()['p'] == p


def test_matches_and_ambiguity():
    p = profile()
    extracted = resume_profile.extract(CV)
    p.update(residence=extracted['residence'], common=json.dumps(extracted['common']), skills='SQL, Python, Docker')
    main.add_resume_evidence(p, CV)

    def answer(label, options=()):
        return screening.resolve(question(label, options), p, {})[0]

    assert answer('City') == 'Goiânia'
    assert answer('State') == 'GO'
    assert answer('Are you based in Brazil?', ['Yes', 'No']) == 'Yes'
    assert answer('Do you live in São Paulo?', ['Yes', 'No']) == 'No'
    assert not answer('Are you legally authorized to work in Brazil?', ['Yes', 'No'])
    assert not answer('Do you require visa sponsorship to work in Brazil?', ['Yes', 'No'])
    assert answer('What is your highest level of education?', ["Bachelor's degree (completed)", 'High school']) == "Bachelor's degree (completed)"
    assert answer('Field of study') == 'Sistemas de Informação'
    assert answer('University') == 'Universidade Exemplo'
    assert answer('GitHub') == 'https://github.com/ana-teste'
    assert answer('Portfolio URL') == 'https://ana.example.test/'
    assert answer(TEAM, ['Sim', 'Não']) == 'Sim'
    assert answer(MEETINGS, ['Yes', 'No']) == 'Yes'
    assert answer('Você possui experiência profissional com SQL?', ['Sim', 'Não']) == 'Sim'
    assert answer(SCALE.format('Python for data analytics'), ['Basic', 'Intermediate', 'Advanced']) == 'Intermediate'
    assert not answer(SCALE.format('SQL'), ['Advanced / Expert: certificação e 5 anos', 'Intermediate'])
    assert not answer('Do you have experience with Docker?', ['Yes', 'No'])
    assert not answer('How many years of experience with SQL?')
    assert not answer('Do you have experience with SQL at this company?', ['Yes', 'No'])
    p['ai_tools'] = 'Codex, Docker'
    main.add_resume_evidence(p, CV + '\nExperiência profissional com Codex.')
    assert answer('Você possui experiência profissional com SQL?', ['Sim', 'Não']) == 'Sim'
    assert not answer('Do you have experience with Codex?', ['Yes', 'No'])
    p['residence'] = 'Campinas, SP, Brasil'
    assert not answer('Do you live in São Paulo?', ['Yes', 'No'])
    assert answer('Do you live in the city of São Paulo?', ['Yes', 'No']) == 'No'
    p['languages'] = 'Inglês (Avançado)'
    assert not answer(TALK, ['Yes', 'No'])
    assert not answer(MEETINGS, ['Yes', 'No'])
    p['languages'] = 'English (Fluent); Inglês (Básico)'
    assert not answer(TALK, ['Yes', 'No'])
    main.add_resume_evidence(p, 'Professional experience with Python and Docker with the help of AI.')
    assert not answer('Do you have experience with Python?', ['Yes', 'No'])


def test_conflicting_resume_fields():
    extracted = resume_profile.extract("""Education
    Bachelor in Computer Science — Example University
    Master in Statistics — Other University
    Languages
    English (Fluent); English (Basic)
    github.com/someone/repository
    Website: https://name:token@example.test/
    """)
    assert extracted == {}
    ongoing = resume_profile.extract('Education\nBachelor in Computing (in progress)\nExample University')
    assert ongoing['common']['education'] == 'Graduação incompleta'
    no_completion = resume_profile.extract('Education\nBachelor in Computing\nExample University')
    assert 'education' not in no_completion['common']


def test_use_saved_cv_in_browser(local_panel):
    from playwright.sync_api import expect, sync_playwright

    duration = question('How many years of experience with SQL?')
    facts = {'school': 'Outra instituição', main.facts.fact_key(duration): '24'}
    with main.db() as c:
        main.store_pdf(c, pdf_bytes(CV))
        main.put(c, 'cv', CV)
        main.put(c, 'profile', dict(name='Ana Silva', verified=True, common=json.dumps(facts), boards='test'))
        main.add(c, J)
        main.put(c, 'forms', {J['key']: dict(questions=[duration], checked=time.time(), resume=True)})
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, channel='msedge')
        page = browser.new_page()
        page.goto(local_panel)
        page.get_by_role('button', name='My profile', exact=True).first.click()
        expect(page.locator('#commonControls')).not_to_contain_text('Novas perguntas profissionais')
        expect(page.locator('#commonControls')).not_to_contain_text('Confortável')
        expect(page.locator('#commonControls')).to_contain_text(duration['label'])
        page.get_by_role('button', name='Fill fields from saved PDF').click()
        expect(page.locator('#educationProfile')).to_have_attribute('open', '')
        expect(page.get_by_label('Full name', exact=True)).to_have_value('Ana Silva')
        expect(page.get_by_label('School or university', exact=True)).to_have_value('Outra instituição')
        expect(page.get_by_label('Field of study', exact=True)).to_have_value('Sistemas de Informação')
        expect(page.locator('[name=verified]')).not_to_be_checked()
        expect(page.locator('[name=languages]')).to_have_value('Português (Nativo); Inglês (Fluente)')
        page.locator('[name=verified]').check()
        with page.expect_response(local_panel + '/profile') as saved:
            page.get_by_role('button', name='Save profile', exact=True).click()
        assert saved.value.ok
        expect(page.locator('#profile')).not_to_be_visible()
        browser.close()


def test_replace_pdf_in_browser(local_panel):
    from playwright.sync_api import expect, sync_playwright

    protected = {'cpf': '123.456.789-09', 'nationality': 'Canadian', 'combined': 'decline'}
    with main.db() as c:
        main.store_pdf(c, pdf_bytes('Currículo anterior'))
        main.put(c, 'profile', dict(name='Ana Maria Silva', surname='Silva', verified=True))
        main.put(c, 'protected', main.personal.encode(protected))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, channel='msedge')
        page = browser.new_page()

        def serve_legacy_data(route):
            response = route.fetch()
            data = response.json()
            data.pop('cvKeepsProfile')
            data['p'].pop('ai_tools')
            route.fulfill(response=response, json=data)

        page.route(local_panel + '/data', serve_legacy_data)
        page.goto(local_panel)
        page.get_by_role('button', name='My profile', exact=True).first.click()
        expect(page.get_by_label('Hands-on experience with AI tools and technologies')).to_be_disabled()
        expect(page.locator('#aiToolsRestart')).to_be_visible()
        page.get_by_text('Upload or replace resume', exact=True).click()
        expect(page.get_by_role('button', name='Replace resume', exact=True)).to_be_disabled()
        expect(page.locator('#resumeSuggestionStatus')).to_contain_text('Restart the app')

        page.unroute(local_panel + '/data', serve_legacy_data)
        page.goto(local_panel)
        page.get_by_role('button', name='My profile', exact=True).first.click()
        page.get_by_label('Phone with international dialing code').fill('+55 11 99999-0000')
        page.get_by_text('Upload or replace resume', exact=True).click()
        page.get_by_label('Resume PDF', exact=True).set_input_files({
            'name': 'novo.pdf', 'mimeType': 'application/pdf', 'buffer': pdf_bytes(CV),
        })
        page.once('dialog', lambda dialog: dialog.accept())
        page.get_by_role('button', name='Replace resume', exact=True).click()
        expect(page.locator('#resumeSuggestionStatus')).to_contain_text('Resume updated')
        expect(page.get_by_label('Full name', exact=True)).to_have_value('Ana Maria Silva')
        expect(page.get_by_label('Last name for forms')).to_have_value('Silva')
        expect(page.get_by_label('Phone with international dialing code')).to_have_value('+55 11 99999-0000')
        expect(page.locator('[name=verified]')).not_to_be_checked()
        page.get_by_role('button', name='CPF, nationality, and disability or neurodivergence').click()
        box = page.locator('#personalBox')
        expect(box.get_by_label('CPF', exact=True)).to_have_value(protected['cpf'])
        expect(box.get_by_role('combobox', name='Nationality', exact=True)).to_have_value(protected['nationality'])
        expect(box.locator('[name=combined]')).to_have_value(protected['combined'])
        browser.close()
