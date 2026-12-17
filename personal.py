"""Optional personal answers. Only masked values are included in the job list."""
import base64,json,re,uuid
import win32crypt
from jobs import norm

LABELS={'cpf':'CPF','nationality':'Nacionalidade','combined':'Deficiência ou neurodiversidade','disability':'Deficiência'}
CHOICES={'yes':('yes','sim'),'no':('no','nao'),'unknown':("i don't know",'nao sei informar','nao sei'),
         'decline':("i'd rather not say",'prefiro nao informar','prefer not to say')}

def key(q):
    s=' '.join(norm(q['label']).strip(' :?*.').split())
    if s in ('cpf','qual e o seu cpf? (formato: xxx.xxx.xxx-xx)','qual seu cpf','numero do cpf') and q.get('kind')=='input_text':return 'cpf'
    if s in ('what is your nationality','qual e a sua nacionalidade','nacionalidade','nationality'):return 'nationality'
    if s in ('do you have any disability/neurodiversity','do you have a disability or neurodiversity',
             'do you have any disability or neurodiversity','voce possui alguma deficiencia/neurodiversidade',
             'voce possui alguma deficiencia ou neurodiversidade'):return 'combined'
    if s in ('voce possui alguma deficiencia','voce e uma pessoa com deficiencia','do you have a disability'):return 'disability'
    return ''

def validate(fields,countries):
    if not set(fields)<=LABELS.keys():raise ValueError('Unknown field.')
    result={}
    for k,v in fields.items():
        v=v.strip()
        if not v:continue
        if k=='cpf':
            if not re.fullmatch(r'\d{3}\.?\d{3}\.?\d{3}-?\d{2}',v):raise ValueError('Check the CPF format.')
            digits=re.sub(r'\D','',v)
            if len(set(digits))==1:raise ValueError('Check the CPF digits.')
            for i in (9,10):
                total=sum(int(n)*(i+1-j) for j,n in enumerate(digits[:i]))
                if (total*10%11)%10!=int(digits[i]):raise ValueError('Check the CPF digits.')
            v=f'{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}'
        elif k=='nationality':
            if v not in countries:raise ValueError('Select a nationality from the list.')
        elif v not in CHOICES:raise ValueError('Invalid answer.')
        result[k]=v
    return result

def encode(values):
    raw=json.dumps(values).encode()
    blob=win32crypt.CryptProtectData(raw,'Job profile',None,None,None,1)
    return dict(blob=base64.b64encode(blob).decode(),version=uuid.uuid4().hex)

def decode(record):
    if not record:return {}
    return json.loads(win32crypt.CryptUnprotectData(base64.b64decode(record['blob']),None,None,None,1)[1])

def answer(q,values):
    k=key(q)
    v=values.get(k)
    if k=='disability' and values.get('combined')=='no':
        if v=='yes':return ''
        if not v:v='no'
    if not v:return ''
    if k=='cpf':return v
    choices=q.get('options',[])
    if k=='nationality':return v if not choices or v in choices else ''
    return next((s for s in choices if norm(s).replace('’',"'") in CHOICES[v]),'')

def mask(k):
    return LABELS[k]+' (perfil protegido)'

def duration(q):
    if q.get('manual') or q.get('kind') not in ('input_text','textarea') or q.get('options'):return ''
    s=norm(q['label'])
    if re.search(r'\b(how many|quantos|quantas|numero de|total de)\s+(?:full )?(years?|anos?|meses|months?)\b',s):
        return 'months' if re.search(r'\b(meses|months?)\b',s) else 'years'
    return ''
