import time,sqlite3,json,threading
from concurrent.futures import ThreadPoolExecutor
import main,routing,pytest,submission
from test_app import client,J
from test_submit import document,fields

LI='https://www.linkedin.com/jobs/view/123456789'
IN='https://br.indeed.com/viewjob?jk=0123456789abcdef'
GH=J['url']
MID='https://example.org/careers'

@pytest.fixture
def portal(client,monkeypatch):
    def single(b,n):
        raw=dict(id=int(n),absolute_url=GH,title=J['title'],questions=[
            dict(required=True,label=k,fields=[dict(name=k,type='input_text')]) for k in ('first_name','email','resume')])
        return J.copy(),raw
    monkeypatch.setattr(main.listings,'single',single)
    monkeypatch.setattr(main.screening,'inspect',lambda j:main.screening.parse(j,single('test','1')[1]))
    with main.db() as c:
        main.put(c,'profile',dict(verified=True,name='Ana',surname='Teste',phone='123',email=fields['email']))
        main.store_pdf(c,document())
    return client

def test_two_sources_and_race(portal,monkeypatch):
    for source in (LI,IN):
        result=portal.post('/import-link',json=dict(chain=[source,MID,GH+'?gh_src=x']))
        assert result.json()['id']==1
    data=portal.get('/data').json()
    j,=data['jobs']
    assert {x['url'] for x in j['origins']}=={LI,IN,GH}
    assert j['available'] and not j['blocks']
    payload=dict(batch=True,confirm=True,digest=data['pdf']['hash'],url=GH,fields=dict(fields,phone='123'))
    calls=[]
    def fake(*args):
        calls.append(1)
        time.sleep(.2)
        return submission.PENDING
    monkeypatch.setattr(submission,'run',fake)
    with ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lambda _:portal.post('/submit/1',json=payload).status_code,range(2)))
    assert sorted(results)==[200,409] and calls==[1]
    portal.post('/job/1',json={'status':'Salva','notes':'guardar'})
    assert portal.post('/import-link',json=dict(chain=[IN,GH])).json()['id']==1
    assert portal.post('/submit/1',json=payload).status_code==409
    assert portal.get('/job/1').json()['notes']=='guardar'

def test_lead_linked_with_history(portal):
    ref=portal.post('/import-link',json=dict(chain=[LI])).json()['id']
    assert not portal.get('/data').json()['jobs'][0]['available']
    portal.post(f'/job/{ref}',json={'status':'Enviada','notes':'obs'})
    i=portal.post('/import-link',json=dict(chain=[LI,GH])).json()['id']
    j,=portal.get('/data').json()['jobs']
    assert j['locked'] and j['id']==i
    assert portal.get(f'/job/{i}').json()['prior_notes']==['obs']

def test_legacy_upgrade(tmp_path,monkeypatch):
    monkeypatch.setattr(main,'DATA',tmp_path)
    with sqlite3.connect(tmp_path/'local.sqlite') as c:
        c.execute("create table jobs(id integer primary key,source text unique,url text unique,data text,status text,notes text,seen integer,active int)")
        c.execute("insert into jobs values(1,?,?,?,'Salva','legado',0,1)",(J['key'],GH,json.dumps(J)))
        c.execute('pragma user_version=2')
    for _ in range(2):
        with main.db() as c:
            assert routing.lookup(c,J['key'])==1
            assert c.execute('select notes from jobs').fetchone()[0]=='legado'
            assert c.execute('pragma user_version').fetchone()[0]==3

@pytest.mark.parametrize('chain',[[LI,LI],[LI,'https://unknown.example/jobs/2'],[LI,'http://example.org',GH],[GH,GH+'2'],[GH.replace('.io/','.io.invalid/')],['https://@job-boards.greenhouse.io/test/jobs/1']])
def test_routes_rejected(chain):
    with pytest.raises(ValueError):routing.resolve(chain)

def test_requisition(client):
    with main.db() as c:
        a=main.add(c,dict(J,requisition=33))
        b=main.add(c,dict(J,key='gh:test:2',url=GH[:-1]+'2',requisition=33))
        assert a==b and len(routing.describe(c,a))==2

def test_lever_independent(client,monkeypatch):
    url='https://jobs.lever.co/test/ffffffff-0000-0000-0000-123456789abc'
    key='lever:test:'+url.split('/')[-1]
    monkeypatch.setattr(main.destinations,'fetch',lambda b:[dict(J,key=key,url=url)])
    monkeypatch.setattr(main,'fetch',lambda b:1/0)
    with main.db() as c:main.put(c,'profile',dict(lever='test',boards='other'))
    assert main.refresh()=={'other':'falha','lever:test':1}
    j,=client.get('/data').json()['jobs']
    assert j['destination']=='Lever' and j['available'] and j['blocks']
    monkeypatch.setattr(main.destinations,'fetch',lambda b:[])
    main.refresh()
    assert not client.get('/data').json()['jobs']

def test_restart_after_interruption(tmp_path,monkeypatch):
    from fastapi.testclient import TestClient
    monkeypatch.setattr(main,'DATA',tmp_path)
    with main.db() as c:
        main.add(c,J)
        c.execute('update jobs set status=?',(submission.BUSY,))
    for _ in range(2):
        with TestClient(main.app,base_url=main.BASE,headers={'Origin':main.BASE}) as browser:
            j,=browser.get('/data').json()['jobs']
            assert j['status']==submission.PENDING and j['locked']
            assert len(browser.get('/job/1').json()['history'])==1

def test_matching_lead_cannot_change_destination(portal):
    assert portal.post('/import-link',json={'chain':[LI,GH]}).is_success
    assert portal.post('/import-link',json={'chain':[LI]}).json()['id']==1
    assert portal.post('/import-link',json={'chain':[LI,'https://test.gupy.io/jobs/42']}).status_code==409
    with main.db() as c:
        assert c.execute('select count(*) from jobs').fetchone()[0]==1

def test_assisted_steps_and_receipt(client,monkeypatch):
    url='https://test.wd5.myworkdayjobs.com/en-US/Careers/job/Brazil/Developer_R-12'
    result=client.post('/import-link',json=dict(chain=[IN,url],title='Developer'))
    assert result.is_success
    class Step:
        version=1
        stage='required'
        def current(self):return url
        message=''
        def evaluate(self,script,expected):return self.stage
    step=Step()
    monkeypatch.setattr(main.other_forms,'navigation',step)
    for stage in ('required','attachment','receipt'):
        step.stage=stage
        response=client.post('/other/scan',json={}).json()
        assert response['stage']==stage and response['token'] is None
        job,=client.get('/data').json()['jobs']
        assert job['stage']==response['message'] and not job['available']
    assert job['locked'] and job['status']=='Conferir envio'

def test_no_submission_without_current_form(portal,monkeypatch):
    i=portal.post('/import-link',json=dict(chain=[GH])).json()['id']
    payload=dict(confirm=True,digest=portal.get('/data').json()['pdf']['hash'],url=GH,fields=dict(fields,phone='123'))
    monkeypatch.setattr(main.submission,'run',lambda *a:pytest.fail('Não deveria enviar'))
    monkeypatch.setattr(main.screening,'inspect',lambda j:None)
    assert portal.post(f'/submit/{i}',json=payload).status_code==409
    with main.db() as c:main.put(c,'forms',{})
    assert portal.post(f'/submit/{i}',json=payload).status_code==409
