import json
import pytest
from playwright.sync_api import sync_playwright
import main,other_forms,screening,facts,assist
from test_profile_answers import question,profile

def test_shared_answers():
    p=profile()
    p['common']=json.dumps(dict(eligible_br='Sim',manager='36',based_br='Sim'))
    for name in ('Are you based in Brazil?','Você está localizado no Brasil?'):
        assert screening.resolve(question(name,['Yes','No']),p,{})[0]=='Yes'
    q=question('Are you eligible to work in the country you’re applying for?',['Yes','No'])
    assert screening.resolve(dict(q,job_location='Brazil'),p,{})[0]=='Yes'
    assert screening.resolve(dict(q,job_location='Portugal'),p,{})[0]==''
    assert screening.resolve(question('Do you have at least 4 years of experience as a manager?',['Yes','No']),p,{})[0]=='No'
    a=question('How many years of experience do you have with Rust?')
    b=question('How many months of experience do you have with Rust?')
    p['common']=json.dumps({facts.fact_key(a):'30'})
    assert screening.resolve(a,p,{})[0]=='2 years and 6 months'
    assert screening.resolve(b,p,{})[0]=='30'
    assert screening.resolve(question('Quantos meses de experiência com Rust?'),p,{})[0]=='30'
    assert not screening.resolve(question('How many months of experience do you have with Python?'),p,{})[0]

def test_another_site(monkeypatch):
    p=profile()
    p['common']=json.dumps(dict(based_br='Sim'))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,**assist.OPTIONS)
        page=browser.new_page()
        page.route('**/*',lambda route:route.fulfill(content_type='text/html',body="""<form><label>First name<input id="name"></label>
        <label>E-mail<input id="email" type="email"></label><label>CPF<input id="cpf"></label>
        <label>Are you based in Brazil?<select id="country"><option value="">Choose</option><option value="y">Yes</option><option value="n">No</option></select></label>
        <label>Phone<input value="existing"></label><button type="submit">Submit</button></form>"""))
        page.goto('https://job-boards.greenhouse.io/test/jobs/1')
        monkeypatch.setattr(other_forms,'navigation',other_forms.Navigation(page))
        result=other_forms.scan(p)
        assert len(result['items'])==3
        ids=[v['i'] for v in result['items'] if v['label']!='E-mail']
        assert other_forms.fill(result['token'],ids,p)==2
        assert page.locator('#name').input_value()==p['name']
        assert not page.locator('#email').input_value()
        assert not page.locator('#cpf').input_value()
        assert page.locator('#country').input_value()=='y'
        with pytest.raises(ValueError):other_forms.fill(result['token'],ids,p)
        browser.close()
