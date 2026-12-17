import preferences,roles
import routing, jobs as listings, destinations, sources
import personal,facts,other_forms,resume_profile
import screening, semantic, hashlib, re
import assist, submission, base64
import os
import io, json, sqlite3, threading, time, webbrowser, sys, csv
from pathlib import Path
from contextlib import contextmanager,asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import HTMLResponse,Response,FileResponse
from pydantic import BaseModel, ConfigDict, Field
from pypdf import PdfReader
from jobs import assess,draft,fetch,safe,terms,norm,contains
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'private'
BASE='http://127.0.0.1:8765'
states=[submission.REVIEW,submission.PENDING,submission.BUSY,'Nova','Salva','Login','CAPTCHA','Revisada','Enviada','Entrevista','Recusada','Arquivada']
lock=threading.Lock()

class Profile(BaseModel):
    model_config=ConfigDict(extra='forbid',str_max_length=4000,strict=True)
    name:str=''
    phone:str=''
    residence:str=''
    common:str=Field(default='',max_length=100000)
    email:str=''
    surname:str=''
    roles:str='software,developer,desenvolv,backend,back-end,fullstack,full stack,frontend,front-end,operações,operations,automação,automation'
    skills:str=''
    places:str=Field(default='',max_length=40000)
    countries:str=''
    categories:str=''
    contracts:str=''
    timezone:str=''
    hours:str=''
    exclude:str=''
    exclude_body:str=''
    lever:str=''
    boards:str='stone,quintoandar,vtex,gympass'
    remote:bool=False
    english:bool=False
    verified:bool=False
    auto:bool=False
    summary:str=''
    letter_mode:str=Field(default='auto',pattern='^(auto|fixed|off)$')
    linkedin:str=''
    monthly:str=''
    usd:str=''
    workstyle:str=''
    support:str=''
    eligibility:str=''
    experience:str=''
    languages:str=''
    availability:str=''
    seniority:str=''
    employment:str=Field(default='',pattern='^(employed|independent|unemployed|)$')
    employer:str=''
    current_pay:str=Field(default='',pattern=r'^(?:[0-9]{1,9}(?:[.,][0-9]{1,2})?)?$')
    share_pay:bool=False
    variable_pay:str=Field(default='',pattern='^(yes|no|)$')
    variable_details:str=''
    ai_skills:str=''  # Anotações do campo anterior, preservadas para perfis existentes.
    ai_tools:str=''
    node_years:str=Field(default='',pattern=r'^(?:[0-9]{1,2}(?:[.,][0-9])?)?$')


@contextmanager
def db():
    DATA.mkdir(exist_ok=True)
    c=sqlite3.connect(DATA/'local.sqlite',timeout=15)
    c.row_factory=sqlite3.Row
    try:
        with c:
            c.executescript("""
            create table if not exists settings(k text primary key,v text);
            create table if not exists jobs(id integer primary key,source text unique,url text unique,
              data text,status text default 'Nova',notes text default '',seen integer,active int default 1);
            create table if not exists events(job integer,status text,stamp integer);
            create table if not exists documents(id integer primary key,pdf blob,digest text);
            """)
            routing.schema(c)
            yield c
    finally: c.close()

def put(c,k,v):
    c.execute('replace into settings values(?,?)',(k,json.dumps(v)))

def get(c,k,default=None):
    row=c.execute('select v from settings where k=?',(k,)).fetchone()
    return json.loads(row[0]) if row else default

def profile(c): return Profile(**get(c,'profile',{})).model_dump()

def add_resume_evidence(p,text):
    if p['verified'] and text:
        p['_resume_evidence']=resume_profile.professional_evidence(text,p)

def store_pdf(c,raw):
    c.execute('replace into documents values(1,?,?)',(raw,hashlib.sha256(raw).hexdigest()))

def import_cv(raw):
    if len(raw)>8_000_000 or not raw.startswith(b'%PDF'): raise ValueError()
    doc=PdfReader(io.BytesIO(raw))
    if len(doc.pages)>15: raise ValueError()
    s='\n'.join(page.extract_text() or '' for page in doc.pages).strip()
    if not s: raise ValueError()
    saved_text=s[:60000]
    digest=hashlib.sha256(raw).hexdigest()
    with db() as c:
        c.execute('begin immediate')
        previous=c.execute('select digest from documents where id=1').fetchone()
        if previous and previous['digest']==digest:
            return len(s)
        p=profile(c)
        if not previous:
            extracted=resume_profile.extract(saved_text)
            suggestions=extracted.pop('common',{})
            for key,value in extracted.items():
                if not p[key].strip():p[key]=value
            if suggestions:
                common=facts.get_values(p)
                additions={key:value for key,value in suggestions.items() if not common.get(key)}
                if additions:
                    merged=json.dumps(common | additions,ensure_ascii=False)
                    if len(merged)<=100000:p['common']=merged
            if not p['skills'].strip():
                catalog='Python,Java,JavaScript,TypeScript,SQL,React,FastAPI,Pydantic,Excel,FFmpeg,Selenium,pytest,Docker,Google Cloud Run,RunPod,SQL Server,Redis,Firestore,Node.js,Power BI,Git,Customer Support,AWS,Azure,Angular,CSS,HTML,PostgreSQL'
                assisted=set(terms(p['ai_skills']))
                normalized=norm(s)
                p['skills']=', '.join(x for x in catalog.split(',') if norm(x) not in assisted and contains(normalized,norm(x)))
        p['verified']=False
        store_pdf(c,raw)
        put(c,'ranks',{})
        put(c,'profile',p)
        put(c,'cv',saved_text)
    return len(s)

def add(c,j):
    return routing.save(c,j)

def lever_boards(p):
    return terms(p['lever'])[:12]

def refresh():
    if not lock.acquire(False): return 'Busca em andamento'
    try:
        with db() as c: p=profile(c)
        boards=terms(p['boards'])[:12]+['lever:'+b for b in lever_boards(p)]
        def collect(b):
            try:
                rows=destinations.fetch(b[6:]) if b.startswith('lever:') else fetch(b)
                return b,list(rows)
            except Exception: return b,None
        health={}
        with ThreadPoolExecutor(3) as pool:
            for b,items in pool.map(collect,boards):
                health[b]='falha'
                if items is None: continue
                prefix='lever:'+b[6:].removeprefix('eu:') if b.startswith('lever:') else 'gh:'+b
                try:
                    with db() as c:
                        c.execute("update jobs set active=0 where instr(source,?)=1",(prefix+':',))
                        for j in items:
                            if b.startswith('lever:'):j['published']=True
                            add(c,j)
                    health[b]=len(items)
                except (ValueError,sqlite3.IntegrityError):
                    continue
        with db() as c:
            put(c,'health',health)
            put(c,'last',time.time())
        check_forms()
        if semantic.available():rank()
        return health
    finally: lock.release()

def check_forms():
    started=time.time()
    with db() as c:
        p=profile(c)
        health=get(c,'health',{})
        rows=[json.loads(r[0]) for r in c.execute('select data from jobs where active=1')]
    rows=[j for j in rows if j['key'].startswith('gh:') and (j.get('imported') or isinstance(health.get(j['key'].split(':')[1]),int))]
    forms=screening.scan(rows,p)
    with db() as c:
        c.execute('begin immediate')
        # Preserve imports completed while network scans were in flight.
        previous=get(c,'forms',{})
        for key,form in previous.items():
            if form['checked']>max(started,forms.get(key,{}).get('checked',0)):
                forms[key]=form
        put(c,'forms',forms)
    return len(forms)

def schedule(stop):
    while not stop.wait(30):
        with db() as c: due=profile(c)['auto'] and time.time()-get(c,'last',0)>=21600
        if due: refresh()

@asynccontextmanager
async def lifespan(app):
    with db() as c:
        c.execute('begin immediate')
        for row in c.execute("select id from jobs where status=?",(submission.BUSY,)).fetchall():
            c.execute('update jobs set status=? where id=?',(submission.PENDING,row[0]))
            c.execute('insert into events values(?,?,unixepoch())',(row[0],submission.PENDING))
    stop=threading.Event()
    threading.Thread(target=schedule,args=(stop,),daemon=True).start()
    yield
    stop.set()

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
@app.middleware('http')
async def local(req:Request,next_call):
    if req.headers.get('host')!=BASE.split('//')[1] or (req.method!='GET' and req.headers.get('origin')!=BASE):
        return Response(status_code=403)
    r=await next_call(req)
    r.headers.update({'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
        'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'self'"})
    return r

@app.get('/')
def home():
    page=(ROOT/'index.html').read_text('utf8')
    link='<a class="push" href="/apresentacao">About the assistant</a>'
    return HTMLResponse(page.replace('<!-- presentation-link -->',link))

@app.get('/apresentacao')
def presentation(): return HTMLResponse((ROOT/'apresentacao.html').read_text('utf8'))

@app.get('/geo/locations.json')
def location_list():
    return FileResponse(ROOT/'geo/locations.json',media_type='application/json')

@app.get('/geo/flags/{flag}')
def country_flag(flag:str):
    if not re.fullmatch(r'[a-z]{2}\.svg',flag): raise HTTPException(404)
    path=ROOT/'geo/flags'/flag
    if not path.is_file(): raise HTTPException(404)
    return FileResponse(path,media_type='image/svg+xml')

@app.get('/ui/{asset}')
def profile_script(asset:str):
    if asset not in {'availability.js','locations.js','roles.js','responses.js','personal.js','common.js','other.js','profile.css'}: raise HTTPException(404)
    return FileResponse(ROOT/asset,media_type='text/css' if asset.endswith('.css') else 'application/javascript')

@app.post('/intro')
def suggest_intro(p:Profile):
    with db() as c: cv=get(c,'cv','')
    names=list(dict.fromkeys(x.strip() for x in p.skills.split(',') if x.strip() and len(x.strip())<=70))
    if not names: raise HTTPException(400,'Enter your skills before generating a cover letter.')
    candidates=[x for x in names if contains(norm(cv),norm(x))] if cv else names
    if not candidates:raise HTTPException(400,'Check which skills are listed in your resume.')
    categories,titles=roles.role_filters(p.model_dump())
    areas=[roles.CATEGORIES[key][0] for key in categories if key in roles.CATEGORIES]
    focus=' '.join(areas+titles)
    return semantic.introduction(candidates,focus,p.english,areas)

@app.get('/preferences.js')
def preferences_script():return Response((ROOT/'preferences.js').read_text('utf8'),media_type='application/javascript')

@app.get('/panel.js')
def panel_script():return Response((ROOT/'panel.js').read_text('utf8'),media_type='application/javascript')

@app.get('/last')
def last():
    with db() as c: return get(c,'last',0)

def contract_review(job, profile, match):
    # Only a missing contract type can be accepted for a single listing.
    if match['unknown'] != ['Confirmar tipo de contrato']:
        return ''
    snapshot=json.dumps([job,profile['contracts']],sort_keys=True)
    return hashlib.sha256(snapshot.encode()).hexdigest()

@app.get('/data')
def data():
    with db() as c:
        p=profile(c)
        jobs=[]
        forms=get(c,'forms',{})
        answers=get(c,'answers',{})
        doc=c.execute('select digest,length(pdf) from documents').fetchone()
        cv_text=get(c,'cv','')
        if doc:add_resume_evidence(p,cv_text)
        ranks=get(c,'ranks',{})
        questions={}
        record=get(c,'protected',{})
        private=personal.decode(record)
        p['_personal']=private
        for r in c.execute('select * from jobs where id not in (select job from aliases) order by id desc'):
            j=json.loads(r['data'])
            m=assess(j,p)
            if j['key'].startswith('gh:') and not j.get('imported') and j['key'].split(':')[1] not in terms(p['boards'])[:12]:
                m['reasons'].append('Source disabled')
            f=screening.scoped(j,forms.get(j['key']))
            valid=bool(r['active'] and f and screening.eligible_listing(j,p) and time.time()-f['checked']<86400 and not m['reasons'])
            provider=j['key'].split(':')[0]
            if provider=='lever':
                board=('eu:' if j['url'].startswith('https://jobs.eu.') else '')+j['key'].split(':')[1]
                valid=bool(r['active'] and board in lever_boards(p) and time.time()-r['seen']<86400
                           and screening.opportunity(j) and not m['reasons'] and j.get('published'))
            if not valid and r['status']=='Nova':continue
            if provider=='gh':
                j['contract_review']=contract_review(j,p,m)
            j['origins']=routing.describe(c,r['id'])
            j['stage']=get(c,'stage:'+str(r['id']),'')
            j['destination']=routing.LABELS.get(provider,'Application destination to verify' if provider=='lead' else 'Conferir no site')
            j['locked']=routing.blocked(c,r['id'])
            j['available']=valid
            j['gap']=screening.experience_gap(j,p)

            j['cover']=f.get('cover','') if f else ''
            j['cover_required']=bool(f and f.get('cover_required'))
            j['semantic']=ranks.get(j['key'])
            j['resolved']=[]
            j['blocks'],j['extra']=screening.plan(j,p,f,answers,bool(doc),j['resolved'])
            if provider=='gh' and not assist.permitted(j['url']):
                j['blocks'].append('Open the destination and apply manually. This address does not support automatic submission.')
            if provider!='gh':
                j['blocks']=['Check the requirements and complete and submit the application on the site. Batch submission is unavailable.']
            if j['locked']:
                j['blocks'].append('A submission or attempt is already recorded. Check the history.')
            if j['cover_required'] and (p['letter_mode']=='off' or (p['letter_mode']=='fixed' and not p['summary'].strip())):
                j['blocks'].append('A cover letter is required. Check your cover letter preferences.')
            j['codes']=[q['code'] for q in f['questions']] if f else []
            j['questions']=[]
            j['protected']=[]
            if f:
                for question in f['questions']:
                    answer,origin=screening.resolve(question,p,answers)
                    if origin=='protegido' and question['name'] in j['extra']:
                        j['protected'].append(personal.LABELS[personal.key(question)])
                    j['questions'].append(dict(**question,value=answer,source=origin,company=j['company'],count=1,
                        privateKey=personal.key(question),duration=personal.duration(question),canFill=bool(screening.deliverable(question)),fact=facts.reusable_key(question)))
            j['labels']={q['name']:q['label'] for q in f['questions']} if f else {}
            if valid and f:
                for q in f['questions']:
                    value,source=screening.resolve(q,p,answers)
                    item=questions.setdefault(q['code'],dict(**q,privateKey=personal.key(q),duration=personal.duration(q),fact=facts.reusable_key(q),canFill=bool(screening.deliverable(q)),company=j['company'],count=0,value=value,source=source,scope=j['title'] if q.get('declaration') else ''))
                    if item['value']!=value or item['options']!=q['options']:
                        item.update(value='',source='revisar')
                    item['count']+=1
            j.pop('description')
            jobs.append(dict(**j,**m,id=r['id'],status=r['status'],active=r['active']))
        p.pop('_personal')
        p.pop('_resume_evidence',None)
        common=facts.get_values(p)
        definitions={key:value for key,value in get(c,'learned_defs',{}).items() if key in common}
        return dict(factDefs={**facts.DEFS,**definitions},protectedVersion=record.get('version',''),choices=preferences.OPTIONS,modes=preferences.MODES,jobs=sorted(jobs,key=lambda j:-(j['score']+(j.get('semantic') or 0)*.35)),questions=list(questions.values()),
                    answers=answers,pdf=dict(hash=doc[0],size=doc[1]) if doc else None,ai=semantic.available(),p=p,cv=cv_text,cvSuggestions=resume_profile.extract(cv_text) if doc else {},cvKeepsProfile=True,states=states,browser=assist.BROWSER,
                    health=get(c,'health',{}),last=get(c,'last',0))

def nationality_choices(c):
    return sorted({opt for f in get(c,'forms',{}).values() for q in f['questions'] if personal.key(q)=='nationality' for opt in q['options']})

class FormChoice(BaseModel):
    token:str=''
    indices:list[int]=Field(default_factory=list)
    portal:str='blank'
    query:str=Field(default='',max_length=150)
    url:str=Field(default='',max_length=2048)

@app.post('/other/{action}')
def handle_other(action:str,choice:FormChoice|None=None):
    with db() as c:
        p=profile(c)
        if action in ('scan','fill') and c.execute('select 1 from documents').fetchone():
            add_resume_evidence(p,get(c,'cv',''))
    if action=='fill' and not p['verified']:raise HTTPException(400,'Review your profile before filling out forms.')
    if action=='start':
        portal=choice.portal if choice else 'blank'
        if portal not in other_forms.PORTALS:raise HTTPException(400,'Unknown job site.')
        url=None
        try:
            if choice and choice.url:
                _,url,_=routing.resolve([choice.url])
            elif choice and choice.query:
                url=sources.search(portal,choice.query)
        except ValueError as exc:raise HTTPException(400,str(exc))
        call,args=other_forms.start,[DATA/assist.PROFILE,portal,url]
    elif action=='route':call,args=other_forms.route,[]
    elif action=='scan':call,args=other_forms.scan,[p]
    elif action=='fill' and choice:call,args=other_forms.fill,[choice.token,choice.indices,p]
    else:raise HTTPException(400)
    try:
        result=assist.worker.submit(call,*args).result()
        if action=='scan' and result.get('stage'):
            with db() as c:
                c.execute('begin immediate')
                job=routing.lookup(c,result['ref'])
                if job:
                    put(c,'stage:'+str(job),result['message'])
                    if result['stage']=='receipt' and not routing.blocked(c,job):
                        c.execute('update jobs set status=? where id=?',(submission.PENDING,job))
                        c.execute('insert into events values(?,?,unixepoch())',(job,submission.PENDING))
        if action=='scan' and not p['verified'] and not result.get('message'):
            result['message']='Confirm your profile information before filling the form.'
        if action=='scan' and result['missing']:
            with db() as c:
                c.execute('begin immediate')
                defs=get(c,'learned_defs',{})
                for key,(title,kind) in result['missing'].items():
                    if key.startswith(('learned_','time_')) and len(defs)<250 and len(str(kind))<=5000:
                        defs.setdefault(key,[title,kind])
                put(c,'learned_defs',defs)
        return result
    except ValueError as exc:raise HTTPException(409,str(exc) or 'Check the assistant browser tab before continuing.')
    except Exception:raise HTTPException(409,'Check the HTTPS application tab, complete any verification, then scan the fields again.')

@app.post('/personal/read')
def read_personal():
    with db() as c:
        record=get(c,'protected',{})
        values=personal.decode(record)
        countries=nationality_choices(c)
        if values.get('nationality') and values['nationality'] not in countries:countries.append(values['nationality'])
        return dict(values=values,countries=countries,version=record.get('version',''))

@app.post('/personal/save')
def save_personal(values:dict[str,str]):
    with db() as c:
        c.execute('begin immediate')
        record=get(c,'protected',{})
        if values.pop('version','')!=record.get('version',''):raise HTTPException(409,'The data changed. Reopen this dialog.')
        countries=nationality_choices(c)
        old=personal.decode(record).get('nationality')
        if old:countries.append(old)
        try: valid=personal.validate(values,countries)
        except ValueError as err:raise HTTPException(400,str(err))
        if valid:put(c,'protected',personal.encode(valid))
        else:c.execute("delete from settings where k='protected'")

@app.post('/profile')
def save(p:Profile):
    if p.verified and not p.name.strip(): raise HTTPException(400,'Enter your name to confirm your profile.')
    with db() as c:
        c.execute('begin immediate')
        old=profile(c)
        new=p.model_dump()
        try:
            common=facts.get_values(new)
            if common.get('home_permit')!='Sim':common.pop('permit_type',None)
            if common.get('permit_type')!='Até uma data':common.pop('permit_until',None)
            elif not common.get('permit_until'):raise HTTPException(400,'Enter the work authorization expiration date.')
            if new['common']:new['common']=json.dumps(common,ensure_ascii=False)
            defs=get(c,'learned_defs',{})
            for form in get(c,'forms',{}).values():
                for q in form['questions']:
                    k=facts.memory_key(q)
                    if k and k in common:defs.setdefault(k,[q['label'],q['options'] or 'text'])
            put(c,'learned_defs',defs)
        except (ValueError,TypeError):raise HTTPException(400,'Check your profile information and HTTPS links.')

        if p.employment=='unemployed':
            new.update(employer='',current_pay='',share_pay=False,variable_pay='',variable_details='')
        if p.variable_pay!='yes':new['variable_details']=''
        try: preferences.validate(new,old)
        except ValueError as exc: raise HTTPException(400,str(exc))
        put(c,'profile',new)
        put(c,'ranks',{})
    def filters(v):
        modes=preferences.chosen(v) or set(preferences.MODES)
        categories,titles=roles.role_filters(v)
        return (modes,set(categories),set(titles),*[v[k] for k in ('contracts','seniority','exclude','exclude_body','places','countries','boards')])
    if filters(old)!=filters(new): check_forms()

@app.get('/resume')
def resume():
    with db() as c:
        doc=c.execute('select pdf from documents').fetchone()
        if not doc:raise HTTPException(404)
        return Response(doc[0],media_type='application/pdf',headers={'Content-Disposition':'attachment; filename=curriculo.pdf'})

@app.post('/answers')
def save_answers(values:dict[str,str]):
    with db() as c:
        c.execute('begin immediate')
        p=profile(c)
        candidate=dict(p)
        if c.execute('select 1 from documents').fetchone():
            add_resume_evidence(candidate,get(c,'cv',''))
        common=facts.get_values(p)
        definitions=get(c,'learned_defs',{})
        available={q['code']:q for key,f in get(c,'forms',{}).items() for q in screening.scoped({'key':key},f)['questions'] if not q['manual'] and not personal.key(q)}
        answers=get(c,'answers',{})
        for k,v in sorted(values.items(),key=lambda pair:bool(available.get(pair[0],{}).get('permit_followup'))):
            if k not in available or len(v)>2000: raise HTTPException(400,'Review the current answers.')
            q=available[k]
            values_list=v.strip().splitlines()
            if v.strip() and q['options'] and (any(x not in q['options'] for x in values_list) or (len(values_list)>1 and (q['kind']!='multi_value_multi_select' or any(screening.is_none(x) for x in values_list)))):
                raise HTTPException(400,'Review the options. “Nothing to declare” cannot be combined with another declaration.')
            if facts.fact_key(q) in ('home_permit','permit_type') and v.strip() and (k in answers or facts.fact_key(q) in common):
                raise HTTPException(400,'Update your work authorization and expiration under My profile → Answers.')
            if facts.fact_key(q)=='home_location' and not p['residence'] and v.strip() and len(v.strip())<=200:
                p['residence']=v.strip()
                put(c,'profile',p)
                continue
            fact=facts.fact_key(q)
            preserve_specific=(fact in facts.RESIDENCE_KEYS or fact in facts.ENGLISH_KEYS or not fact) and (
                screening.resolve(q,candidate,{})[1] in ('perfil','curriculo'))
            if k not in answers and not preserve_specific and facts.learn(q,v.strip(),common):
                key=facts.reusable_key(q)
                if key.startswith(('time_','learned_')):definitions[key]=[q['label'],'duration' if key.startswith('time_') else q['options'] or 'text']
                continue
            if q.get('permit_followup') and v.strip():raise HTTPException(400,'Set your work authorization and expiration under My profile → Answers.')
            if v.strip():answers[k]=v.strip()
            else:answers.pop(k,None)
        if common!=facts.get_values(p):
            p['common']=json.dumps(common,ensure_ascii=False)
            if len(p['common'])>100000:raise HTTPException(400,'Profile size limit reached.')
            put(c,'profile',p)
            put(c,'learned_defs',definitions)
        put(c,'answers',answers)

@app.post('/rank')
def rank():
    if not semantic.available():raise HTTPException(503,'Local model unavailable.')
    with db() as c:
        p=profile(c)
        forms=get(c,'forms',{})
        p['cv_text']=get(c,'cv','')
        rows=[json.loads(r[0]) for r in c.execute('select data from jobs where active=1')]
    scores=semantic.rank(p,[j for j in rows if j['key'] in forms or j.get('published')])
    with db() as c:put(c,'ranks',scores)
    return len(scores)

@app.post('/cv')
async def cv(req:Request):
    raw=await req.body()
    try: return import_cv(raw)
    except Exception: raise HTTPException(400,'Use a PDF with selectable text, up to 8 MB and 15 pages.')

@app.post('/refresh')
def search(): return refresh()

class Manual(BaseModel):
    title:str=Field(min_length=1,max_length=180)
    company:str=Field(min_length=1,max_length=120)
    location:str=Field(max_length=200)
    description:str=Field(max_length=30000)
    url:str=Field(max_length=2000)

@app.post('/manual')
def manual(j:Manual):
    try: url=routing.public_url(j.url)
    except ValueError: raise HTTPException(400,'Check the HTTPS address.')
    with db() as c:
        if c.execute('select 1 from jobs where url=?',(url,)).fetchone(): raise HTTPException(409,'This job is already recorded.')
        identity=routing.identify(url)
        refs={':'.join(identity):url} if identity else {}
        if any(routing.lookup(c,ref) for ref in refs):raise HTTPException(409,'This requisition is already recorded.')
        routing.save(c,dict(j.model_dump(),url=url,key='manual:'+url,posted=''),refs,verified=False)

class ImportRoute(BaseModel):
    chain:list[str]=Field(min_length=1,max_length=12)
    title:str=Field(default='',max_length=180)
    company:str=Field(default='',max_length=120)

@app.post('/import-link')
def import_link(request:ImportRoute):
    try:
        identity,url,origins=routing.resolve(request.chain)
    except ValueError as exc:
        raise HTTPException(400,str(exc))
    provider=identity[0]
    key=':'.join(identity)
    form=None
    if provider=='gh':
        try:
            j,raw=listings.single(*identity[1:])
            if j['key']!=key or routing.greenhouse(j['url'])!=identity[1:] or not assist.permitted(j['url']):
                raise ValueError()
            form=screening.parse(j,raw)
            if not form or not screening.opportunity(j):raise ValueError()
            j['imported']=True
        except Exception:
            raise HTTPException(409,'Greenhouse did not confirm an open job with a supported form. Check the company site.')
    else:
        if len(identity)==2:
            if len(origins)>1:raise HTTPException(400,'Import one listing hosted on the job site at a time.')
            key='lead:'+key
        j=dict(key=key,url=url,title=request.title.strip() or 'Listing '+identity[-1],
               company=request.company.strip() or (identity[1] if len(identity)==3 else 'Empresa a conferir'),
               location='A confirmar',description='',posted='')
    with db() as c:
        c.execute('begin immediate')
        try:
            job=routing.save(c,j,origins,verified=bool(form))
        except (ValueError,sqlite3.IntegrityError):
            raise HTTPException(409,'This source is linked to another requisition. Review the links before continuing.')
        if form:
            forms=get(c,'forms',{})
            forms[key]=form
            put(c,'forms',forms)
            if assess(j,profile(c))['reasons']:
                c.execute("update jobs set status='Salva' where id=? and status='Nova'",(job,))
        return dict(id=job,portal=routing.LABELS[provider],verified=bool(form))

@app.get('/job/{i}')
def detail(i:int):
    with db() as c:
        row=c.execute('select * from jobs where id=?',(i,)).fetchone()
        if not row: raise HTTPException(404)
        j=json.loads(row['data'])
        p=profile(c)
        form=get(c,'forms',{}).get(j['key'],{})
        return dict(description=j['description'],draft=draft(j,p,assess(j,p)),cover=form.get('cover',''),notes=row['notes'],
           history=[list(r) for r in routing.history(c,i)], prior_notes=[x[0] for x in c.execute('select notes from jobs join aliases on jobs.id=aliases.job where canonical=? and notes!=?',(i,''))])

@app.get('/letter/{i}')
def get_letter(i:int):
    import letters
    body=detail(i)['draft']
    if not body:raise HTTPException(404,'No cover letter for this job.')
    try: raw=letters.pdf_bytes(body)
    except ValueError: raise HTTPException(400,'Check the cover letter formatting.')
    return Response(raw,media_type='application/pdf',headers={'Content-Disposition':'attachment; filename=carta.pdf'})

class Change(BaseModel):
    status:str
    notes:str=Field(max_length=8000)

@app.post('/job/{i}')
def change(i:int,a:Change):
    if a.status not in states: raise HTTPException(400)
    with db() as c:
        c.execute('begin immediate')
        current=c.execute('select status from jobs where id=?',(i,)).fetchone()
        if a.status==submission.BUSY or (current and current[0]==submission.BUSY):
            raise HTTPException(409,'Submission is processing. Wait for it to finish.')
        if current and current[0] in ('Conferir envio','Enviada','Entrevista','Recusada'):
            if not c.execute('select 1 from events where job=? and status=?',(i,current[0])).fetchone():
                c.execute('insert into events values(?,?,unixepoch())',(i,current[0]))
        if not c.execute('update jobs set status=?,notes=? where id=?',(a.status,a.notes,i)).rowcount: raise HTTPException(404)
        c.execute('insert into events values(?,?,unixepoch())',(i,a.status))

@app.post('/assist/{i}')
def prefill(i:int):
    with db() as c:
        p=profile(c)
        r=c.execute("select * from jobs where id=? and active=1 and source like 'gh:%' and status in ('Nova','Salva','Revisada','CAPTCHA','Login')",(i,)).fetchone()
        if not assist.BROWSER or not r or not p['verified'] or not assist.permitted(r['url']): raise HTTPException(400,'Use the official application page.')
        if routing.blocked(c,i) or routing.greenhouse(r['url'])!=tuple(r['source'].split(':')[1:]):raise HTTPException(409,'Check the requisition and history.')
        if screening.experience_gap(json.loads(r['data']),p):raise HTTPException(409,'Required hands-on experience is missing.')
        fields=screening.fields(p)
    try: result=assist.worker.submit(assist.open_form,DATA/assist.PROFILE,r['url'],fields).result()
    except Exception: raise HTTPException(503,'The assistant browser could not open. Use the job link.')
    if result in ('Login','CAPTCHA'):
        with db() as c:
            if c.execute('update jobs set status=? where id=? and status=?',(result,i,r['status'])).rowcount:
                c.execute('insert into events values(?,?,unixepoch())',(i,result))
    return result

class Authorization(BaseModel):
    url:str
    fields:dict[str,str]
    pdf:str=Field(default='',max_length=11000000)
    digest:str=''
    batch:bool=False
    accepted_contract_review:str=''
    confirm:bool=False
    protected_version:str=''

@app.post('/submit/{i}')
def submit(i:int,a:Authorization):
    if not a.confirm: raise HTTPException(400,'Authorize this application.')
    try:
        if a.digest:
            with db() as c: pdf=c.execute('select pdf from documents where digest=?',(a.digest,)).fetchone()[0]
        else:pdf=base64.b64decode(a.pdf,validate=True)
        if not pdf.startswith(b'%PDF') or len(pdf)>8000000 or not PdfReader(io.BytesIO(pdf)).pages: raise ValueError()
    except Exception: raise HTTPException(400,'Select a valid PDF up to 8 MB.')
    with db() as c:
        rec=c.execute('select data from jobs where id=?',(i,)).fetchone()
        if not rec: raise HTTPException(404)
        listing=json.loads(rec[0])
        if routing.blocked(c,i) or listing['url']!=a.url:
            raise HTTPException(409,'Check the history and job address.')
        if listing['key'] not in get(c,'forms',{}) or not screening.eligible_listing(listing,profile(c)):
            raise HTTPException(409,'Refresh the job and review the form before submitting.')
    fresh=screening.inspect(listing)
    if not fresh: raise HTTPException(409,'The job could not be verified.')
    with db() as c:
        c.execute('begin immediate')
        p=profile(c)
        j=c.execute('select * from jobs where id=?',(i,)).fetchone()
        if not assist.BROWSER or not j or not p['verified'] or not j['active'] or not j['source'].startswith('gh:') or j['url']!=a.url or not assist.permitted(a.url):
            raise HTTPException(409,'Invalid profile or destination. Refresh the dashboard.')
        if routing.blocked(c,i) or routing.greenhouse(a.url)!=tuple(j['source'].split(':')[1:]) or j['status'] not in ('Nova','Salva','Revisada','CAPTCHA','Login',submission.REVIEW):
            raise HTTPException(409,'A submission or attempt is already recorded. Check the history before continuing manually.')
        if screening.experience_gap(json.loads(j['data']),p):
            raise HTTPException(409,'The listing requires hands-on experience your profile does not confirm.')
        fields=screening.fields(p)
        current=json.loads(j['data'])
        known=get(c,'forms',{}).get(j['source'])
        if (not known or time.time()-known['checked']>86400 or listing!=current
                or not screening.eligible_listing(current,p)
                or any(fresh.get(k)!=known.get(k) for k in ('resume','questions','updated','cover','cover_required'))):
            raise HTTPException(409,'The form changed or expired. Refresh and review the job.')
        if a.digest and not c.execute('select 1 from documents where digest=?',(a.digest,)).fetchone():
            raise HTTPException(409,'Your resume changed. Review the application again.')
        record=get(c,'protected',{})
        p['_personal']=personal.decode(record)
        if c.execute('select 1 from documents').fetchone():add_resume_evidence(p,get(c,'cv',''))
        reasons,extra=screening.plan(listing,p,fresh,get(c,'answers',{}),bool(a.digest))
        match=assess(listing,p)
        if a.batch and match['unknown']:
            review=contract_review(listing,p,match)
            if not review or a.accepted_contract_review!=review:
                raise HTTPException(409,'Review the job preferences again before submitting.')
        if a.batch and (reasons or match['reasons'] or j['status'] not in ('Nova','Salva','Revisada')):
            raise HTTPException(409,'Check the requirements before submitting.')
        fields.update(extra)
        field=known.get('cover')
        if field and p['letter_mode']!='off':
            body=draft(current,p,assess(current,p))
            if body:
                if a.fields.get(field)!=body:raise HTTPException(409,'The cover letter changed. Review the application again.')
                fields[field]=body
        if known.get('cover_required') and not fields.get(field):
            raise HTTPException(409,'This job requires a cover letter. Review your profile or complete the application on the company site.')
        if a.fields!=fields or not p['surname'].strip() or '@' not in p['email']:
            raise HTTPException(400,'Check your first name, last name, and email under My profile.')
        for question in (known or {}).get('questions',[]):
            field=question['name']
            key=personal.key(question)
            if not key or field not in fields:continue
            if not a.protected_version or a.protected_version!=record.get('version') or fields[field]!=personal.mask(key):
                raise HTTPException(409,'Review and authorize sharing personal data for this application.')
            fields[field]=personal.answer(question,p['_personal'])
            if not fields[field]:raise HTTPException(409,'The personal answer does not match the form.')
        c.execute('update jobs set status=? where id=?',(submission.BUSY,i))
        c.execute('insert into events values(?,?,unixepoch())',(i,submission.BUSY))
    try:
        result=assist.worker.submit(submission.run,DATA/assist.PROFILE,a.url,fields,pdf).result()
    except Exception: result=submission.PENDING
    with db() as c:
        c.execute('update jobs set status=? where id=?',(result,i))
        c.execute('insert into events values(?,?,unixepoch())',(i,result))
    return result

@app.get('/export')
def export():
    out=io.StringIO()
    w=csv.writer(out,delimiter=';')
    w.writerow(['Empresa','Vaga','Local','Link','Status','Notas','Rascunho','Origens'])
    with db() as c:
        p=profile(c)
        for r in c.execute("select * from jobs where status not in ('Nova','Arquivada') and id not in (select job from aliases)"):
            j=json.loads(r['data'])
            values=[j['company'],j['title'],j['location'],j['url'],r['status'],r['notes'],draft(j,p,assess(j,p)),' | '.join(x['portal']+' '+x['url'] for x in routing.describe(c,r['id']))]
            w.writerow(["'"+v if v.lstrip().startswith(('=','+','-','@')) else v for v in values])
    return Response(out.getvalue().encode('utf-8-sig'),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=fila.csv'})

if __name__=='__main__':
    if len(sys.argv)>1:
        if sys.argv[1]=='refresh': print(refresh())
        elif sys.argv[1]=='import': print(import_cv(Path(sys.argv[2]).read_bytes()))
        else: sys.exit('Use refresh ou import caminho.pdf')
    else:
        import uvicorn
        threading.Timer(1.5,lambda:os.startfile(BASE)).start()
        uvicorn.run(app,host='127.0.0.1',port=8765,access_log=False)
