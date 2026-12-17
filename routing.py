"""Identidade persistente. A URL de uma fonte nunca concede permissão de envio."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit
from jobs import safe

LABELS = dict(gh='Greenhouse', linkedin='LinkedIn Jobs', indeed='Indeed Brasil',
              lever='Lever', workday='Workday', gupy='Gupy', manual='Link informado')

def greenhouse(url):
    try:
        u = urlsplit(safe(url))
        if u.netloc not in ('job-boards.greenhouse.io','boards.greenhouse.io'):
            return None
        match = re.fullmatch(r'/([a-zA-Z0-9_-]{1,60})/jobs/([1-9][0-9]{0,19})/?',u.path)
        if match:
            return match[1].lower(),match[2]
    except ValueError:
        return None

def public_url(url):
    u = urlsplit(safe(url))
    if any(u.hostname==site or u.hostname.endswith('.'+site) for site in ('remotejobs.io','flexjobs.com','weworkremotely.com')):
        raise ValueError('This job site is unavailable due to age restrictions.')
    if len(url)>2048 or u.netloc.lower()!=u.hostname or not re.fullmatch(r'[a-z0-9.-]+\.[a-z]{2,}',u.hostname):
        raise ValueError('Use the public HTTPS link for the job.')
    query = [(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if k in ('jk','vjk','currentJobId','gh_jid')]
    if len({k for k,v in query})!=len(query) or any(not re.fullmatch('[a-zA-Z0-9_-]{1,80}',v) for k,v in query):
        raise ValueError('Ambiguous link.')
    return u._replace(netloc=u.hostname,query=urlencode(query)).geturl()

def identify(url):
    import sources, destinations
    gh = greenhouse(url)
    if gh:
        return ('gh',*gh)
    result = destinations.identify(url) or sources.identify(url)
    if result and result[0] not in LABELS:
        raise ValueError('This job site is unavailable due to age restrictions.')
    if result and result[0] in LABELS:
        return tuple(map(str,result))

def resolve(chain):
    if not 1<=len(chain)<=12:
        raise ValueError('Review the job’s navigation path.')
    seen, origins, target = set(), {}, None
    for raw in chain:
        url = public_url(raw)
        if url in seen:
            raise ValueError('The path returned to the same page. Check the final link.')
        seen.add(url)
        item = identify(url)
        if item:
            key = ':'.join(item)
            if len(item)==3:
                if target and target!=key:
                    raise ValueError('Multiple requisitions found. Import one job at a time.')
                target = key
            elif any(k.startswith(item[0]+':') and k!=key for k in origins):
                raise ValueError('Multiple listings from the same site found. Check the source.')
            origins[key] = url
    if not item or (target and target!=':'.join(item)):
        raise ValueError('Unrecognized destination. Check the site and enter the final public job link.')
    return item, url, origins

def schema(c):
    c.executescript("""
        create table if not exists origins(
          ref text primary key, job integer not null, url text not null);
        create index if not exists origin_job on origins(job);
        create table if not exists aliases(
          job integer primary key, canonical integer not null);
        create index if not exists alias_target on aliases(canonical);
        create index if not exists events_job on events(job,status);
    """)
    if c.execute('pragma user_version').fetchone()[0]<3:
        c.execute('begin immediate')
        if c.execute('pragma user_version').fetchone()[0]>=3:
            c.commit()
            return
        for row in c.execute("select * from jobs order by source not like 'gh:%',id"):
            key=row['source']
            if key.startswith('manual:'):
                try:
                    identity=identify(public_url(row['url']))
                except ValueError:
                    identity=None
                if identity:
                    key=':'.join(identity)
            existing=lookup(c,key)
            if existing and existing!=row['id']:
                merge(c,row['id'],existing)
            else:
                link(c,row['id'],key,row['url'])
        c.execute('pragma user_version=3')
        c.commit()

def lookup(c,ref):
    row=c.execute('select job from origins where ref=?',(ref,)).fetchone()
    return row[0] if row else None

def link(c,job,ref,url):
    c.execute('insert or ignore into origins values(?,?,?)',(ref,job,url))
    if lookup(c,ref)!=job:
        raise ValueError('This source is already linked to another job.')

def merge(c,old,job):
    if old==job:
        return
    c.execute('update origins set job=? where job=?',(job,old))
    c.execute('update aliases set canonical=? where canonical=?',(job,old))
    c.execute('insert into aliases values(?,?)',(old,job))

def save(c,j,origins=None,*,verified=True):
    if not c.in_transaction:
        c.execute('begin immediate')
    key=j['key']
    req=j.get('requisition')
    refs={key:j['url'],**(origins or {})}
    if req and key.startswith('gh:'):
        refs['req:'+key.split(':')[1]+':'+str(req)]=j['url']
    known=lookup(c,key)
    if key.startswith('lead:'):
        existing=lookup(c,key[5:]) or known
        if existing:
            return existing
    group=lookup(c,'req:'+key.split(':')[1]+':'+str(req)) if req and key.startswith('gh:') else None
    row=c.execute('select id,source,data,active from jobs where source=? or url=? order by source=? desc limit 1',
                  (key,j['url'],key)).fetchone()
    if row and row['source']!=key and not row['source'].startswith(('manual:','lead:')) and not known:
        raise ValueError('This address belongs to another requisition.')
    job=group or known or (row['id'] if row else None)
    if job:
        current=c.execute('select * from jobs where id=?',(job,)).fetchone()
        prior=json.loads(current['data'])
        if prior.get('imported'):
            j=dict(j,imported=True)
        legacy=current['source'].startswith('manual:')
        same=current['source']==key
        if (verified or legacy) and (legacy or same or not current['active']) and (same or not row or row['id']==job):
            c.execute('update jobs set source=?,url=?,data=?,seen=unixepoch(),active=1 where id=?',
                      (key,j['url'],json.dumps(j),job))
    else:
        job=c.execute('insert into jobs(source,url,data,seen,status) values(?,?,?,unixepoch(),?)',
                      (key,j['url'],json.dumps(j),'Nova' if verified else 'Salva')).lastrowid
    for ref,url in refs.items():
        old=lookup(c,ref)
        if old and old!=job:
            source=c.execute('select source from jobs where id=?',(old,)).fetchone()[0]
            if not source.startswith(('lead:','manual:')) and not (group and ref==key):
                raise ValueError('This source already points to another requisition. Check the links.')
            merge(c,old,job)
            if blocked(c,job):
                c.execute("update jobs set status='Conferir envio' where id=? and status in ('Nova','Salva','Revisada')",(job,))
        link(c,job,ref,url)
    return job

def history(c,job):
    return c.execute("""select status,stamp from events where job=? or job in
        (select job from aliases where canonical=?) order by stamp desc,rowid desc""",(job,job)).fetchall()

def blocked(c,job):
    return bool(c.execute("""select 1 from aliases where job=? union all
        select 1 from events where status in ('Enviada','Conferir envio','Entrevista','Recusada')
        and (job=? or job in (select job from aliases where canonical=?)) union all
        select 1 from jobs where status in ('Em processamento','Enviada','Conferir envio','Entrevista','Recusada')
        and (id=? or id in (select job from aliases where canonical=?)) limit 1""",(job,job,job,job,job)).fetchone())

def describe(c,job):
    return [dict(portal=LABELS.get(ref.split(':')[0],'Link informado'),url=url)
            for ref,url in c.execute('select ref,url from origins where job=? order by rowid',(job,))
            if not ref.startswith(('req:','lead:'))]
