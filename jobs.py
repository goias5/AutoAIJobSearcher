import roles, locations
from preferences import chosen,detect,MODES
import html, re, unicodedata
from urllib.parse import urlsplit
import httpx

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c)).strip()

def terms(s):
    return list(dict.fromkeys(norm(x) for x in s.split(',') if x.strip()))

def contains(text,t):
    return re.search(r'(?<!\w)'+re.escape(t)+r'(?!\w)',text) is not None

def safe(url):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username is not None or any(ord(c)<32 for c in url) or '\\' in url or any(c.isspace() for c in url):
        raise ValueError("Informe uma URL HTTPS válida.")
    return u._replace(fragment='').geturl()

def fetch(board):
    if not re.fullmatch('[a-z0-9_-]{1,60}',board):
        raise ValueError('Código de empresa inválido')
    r=httpx.get(f'https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true',timeout=22)
    r.raise_for_status()
    for j in r.json()['jobs']:
        yield normalize(board,j)

def normalize(board,j):
    desc=html.unescape(re.sub('<[^>]*>', ' ',html.unescape(j.get('content') or '')))
    ref=j.get('internal_job_id')
    req='internal:'+str(ref) if ref else ('req:'+str(j['requisition_id']) if j.get('requisition_id') else None)
    return dict(requisition=req,key=f"gh:{board}:{j['id']}", company=board, title=j['title'],
                   location=j['location']['name'] or 'A confirmar',url=safe(j['absolute_url']),
                   description=' '.join(desc.split())[:30000],posted=j.get('first_published') or '')

def single(board,number):
    r=httpx.get(f'https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{number}?questions=true',timeout=12)
    r.raise_for_status()
    raw=r.json()
    return normalize(board,raw),raw

def assess(j,p):
    title=norm(j['title'])
    loc=norm(j['location'])
    body=norm(j['description'])
    match,reasons,unknown=roles.match(title,body,p)
    skills=terms(p['skills']) if p['verified'] else []
    hits=[x for x in skills if contains(title+' '+body,x)]
    modes=detect(title+' '+loc)
    remote='Remoto' in modes
    requested=chosen(p)
    if any(x in title for x in terms(p['exclude'])): reasons.append('Termo excluído')
    if any(x in body for x in terms(p.get('exclude_body',''))): reasons.append('Expressão excluída na descrição')
    if requested and requested!=set(MODES):
        if not modes: unknown.append('Confirmar modalidade de trabalho')
        elif modes.isdisjoint(requested): reasons.append('Modalidade fora do filtro')
        elif not modes<=requested: unknown.append('Confirmar opções de modalidade')
    if (p['places'] or p.get('countries')) and not locations.match(j['location'],p):
        if remote or loc=='a confirmar': unknown.append('Confirmar região elegível')
        else: reasons.append('Local fora do filtro')
    score=(50 if match else 0)+round(50*min(1,len(hits)/min(4,max(1,len(skills)))))
    return dict(score=score,hits=hits,roles=match,reasons=reasons,unknown=unknown,
                modality=" / ".join(x for x in MODES if x in modes) or "Modalidade não informada",missing=[x for x in skills if x not in hits],remote=remote)

def draft(j,p,m):
    from letters import text
    return text(j,p,m)
