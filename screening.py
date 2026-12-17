from profile_answers import resolve, deliverable, conflict, is_none
import facts
import hashlib, json, re, time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import httpx
from jobs import norm,assess,terms
from assist import permitted

def opportunity(j):
    return not re.search(r'banco de talentos?|talent (pool|community|network)|future opportunities|cadastro reserva|banco de curriculos|open application|pipeline de talentos|general application|spontaneous application|candidatura espontanea',norm(j['title']))

def eligible_listing(j,p):
    from routing import greenhouse
    key=j['key'].split(':')
    return (len(key)==3 and key[0]=='gh' and (key[1] in terms(p['boards'])[:12] or j.get('imported',False)) and
            permitted(j['url']) and greenhouse(j['url'])==tuple(key[1:]) and opportunity(j))

def identifier(company,label):
    return hashlib.sha256((company+'|'+label.strip()).encode()).hexdigest()[:24]

def parse(j,raw):
    if str(raw['id'])!=j['key'].split(':')[2] or raw['absolute_url']!=j['url'] or raw['title'].strip()!=j['title'].strip():return
    if raw.get('application_deadline') and datetime.fromisoformat(raw['application_deadline']).timestamp()<time.time():return
    questions=[]
    names=set()
    cover={}
    required=False
    for q in (raw.get('questions') or [])+(raw.get('location_questions') or []):
        for field in q.get('fields',[]):
            key=field.get('name')
            if (key,field.get('type')) in [('cover_letter','input_file'),('cover_letter_text','textarea')]:
                cover[key]=True
                required=required or bool(q.get('required'))
        if not q.get('required'): continue
        label=q['label'].strip()
        f=q['fields'][0]
        name=f['name']
        if f['type']=='input_hidden':continue
        names.add(name)
        if name in cover:continue
        if name in ['first_name','last_name','email','phone','resume']: continue
        options=[str(v['label']) for v in f.get('values',[]) if v.get('label')]
        manual=bool(re.search(r'cpf|documento|passport|deficien|pcd|disabilit|genero|gender|race|\braca\b|endereco|etni|saude|privac|confidential|consent|accommoda|nascimento|orienta[cç]|relig|password|senha|medical|sexual|social security|special needs|politic|public officer|address|identidade',norm(label)))
        simple=bool(not manual and f['type']=='input_text' and re.fullmatch(r'question_\d+',name))
        questions.append(dict(code=identifier(j['key'] if conflict(label) else j['company'],label),label=label,options=options,manual=manual,
                              name=name,simple=simple,kind=f['type']))
    if not {'first_name','email'}<=names:return
    return dict(cover='cover_letter' if 'cover_letter' in cover else 'cover_letter_text' if cover else '',cover_required=required,checked=time.time(),questions=questions,updated=raw.get('updated_at'),resume='resume' in names)

def inspect(j):
    _,b,n=j['key'].split(':')
    if not re.fullmatch('[a-z0-9_-]+',b) or not n.isdigit():return
    try:
        r=httpx.get(f'https://boards-api.greenhouse.io/v1/boards/{b}/jobs/{n}?questions=true',timeout=12)
        r.raise_for_status()
        return parse(j,r.json())
    except (ValueError,KeyError,TypeError,IndexError,httpx.HTTPError):return

def scan(rows,p):
    selected=[j for j in rows if eligible_listing(j,p) and not assess(j,p)['reasons']]
    with ThreadPoolExecutor(3) as pool:
        return {j['key']:result for j,result in zip(selected,pool.map(inspect,selected)) if result}

def fields(p):
    return dict(first_name=p['name'].split()[0] if p['name'].strip() else '',last_name=p['surname'],email=p['email'],phone=p['phone'])

def scoped(j,form):
    if not form:return form
    adapted=[]
    declaration=''
    for q in form['questions']:
        q=dict(q,job_location=j.get('location',''))
        facts.link_permit(q,adapted)
        kind=conflict(q['label'])
        if kind:
            q=dict(q,code=identifier(j['key'],q['label']),declaration=kind)
            if kind=='declaration':declaration=q['code']
            elif declaration:q['depends']=declaration
        adapted.append(q)
    return dict(form,questions=adapted)

def experience_gap(j,p):
    if p.get('node_years') not in ('0','0.0','0,0'):return ''
    text=norm(j.get('description',''))
    if re.search(r'prior experience[^.]{0,95}node\.js/typescript.{0,65}mandatory requirements',text):
        return 'This job requires hands-on backend experience with Node.js and TypeScript. Your profile lists zero years.'
    return ''

def plan(j,p,form,answers,attached,resolved=None):
    form=scoped(j,form)
    blocks=[]
    extra={}
    if experience_gap(j,p):blocks.append(experience_gap(j,p))
    if not p['verified']: blocks.append('Confirm your profile information')
    if not attached: blocks.append('Attach your resume')
    if not p['surname'].strip() or '@' not in p['email'] or not p['phone'].strip(): blocks.append('Complete your contact details')
    if not form or time.time()-form['checked']>86400: blocks.append('Refresh jobs to check the form')
    if not form:return blocks,extra
    if not form['resume']: blocks.append('Review the attachment on the site')
    if re.search(r'exclusiv|affirmative|afirmativa|\bpcd\b',norm(j['title'])):blocks.append('Review the job’s eligibility criteria on the company site')
    for q in form['questions']:
        value,source=resolve(q,p,answers)
        if resolved is not None and value:
            resolved.append(dict(label=q['label'],value=value,source=source,automatic=bool(deliverable(q))))
        if source=='site': blocks.append('On site · '+q['label'])
        elif not value: blocks.append('Answer · '+q['label'])
        elif not deliverable(q): blocks.append('Answered · complete on site · '+q['label'])
        else: extra[q['name']]=value
    return blocks,extra
