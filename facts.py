"""Candidate facts shared across sources, independently of employer names and field IDs."""
import re,json,hashlib
from datetime import date
from jobs import norm
import personal
import resume_profile

def label(text):
    return ' '.join(norm(text).replace('’',"'").strip(' .?:*').split())

YESNO=['Sim','Não']
EDU=[f'{stage} {outcome}' for stage in ['Ensino fundamental','Ensino médio','Curso técnico','Graduação tecnológica','Graduação','Especialização','Mestrado','Doutorado'] for outcome in (['incompleta','completa'] if stage.startswith(('Graduação','Especialização')) else ['incompleto','completo'])]
SPECS=[
 ('city','Cidade atual','text',['city','cidade','current city','cidade atual','current city of residence','cidade de residencia','cidade de residencia atual','cidade onde reside']),
 ('state','Estado ou província','text',['state','state/province','estado','estado de residencia','estado ou provincia']),
 ('based_br','Mora no Brasil?',YESNO,['are you based in brazil','voce esta localizado no brasil','voce mora no brasil','do you live in brazil']),
 ('based_sp','Mora na cidade de São Paulo?',YESNO,['voce reside em sao paulo','do you live in sao paulo','mora na cidade de sao paulo','voce mora na cidade de sao paulo','do you live in the city of sao paulo']),
 ('home_permit','Tem autorização para morar e trabalhar no seu país de residência?',YESNO,['do you have authorization to live and work in your country','are you authorized to live and work in your country','are you legally authorized to live and work in your country of residence','voce tem autorizacao para morar e trabalhar no seu pais','voce possui autorizacao para viver e trabalhar no seu pais']),
 ('permit_type','Validade dessa autorização',['N/A (não sou estrangeiro)','Permanente','Até uma data'],[]),
 ('permit_until','Válida até','date',[]),
 ('eligible_br','Tem autorização legal para trabalhar no Brasil?',YESNO,['are you legally authorized to work in brazil','are you eligible to work in brazil','voce esta legalmente autorizado a trabalhar no brasil']),
 ('resident_br','Tem cidadania ou residência permanente no Brasil?',YESNO,['are you a citizen or permanent resident of brazil','voce tem cidadania ou residencia permanente no brasil']),
 ('sponsor_br','Precisa de patrocínio de visto para trabalhar no Brasil?',YESNO,['do you require visa sponsorship to work in brazil','precisa de patrocinio de visto para trabalhar no brasil']),
 ('education','Escolaridade',EDU,['qual e o seu grau de escolaridade','qual seu grau de escolaridade','qual a sua escolaridade','qual e a sua escolaridade','escolaridade','grau de escolaridade','nivel de escolaridade','education level','level of education','highest level of education','what is your highest level of education']),
 ('course','Curso ou área de formação','text',['curso','area de formacao','field of study','major','degree subject']),
 ('school','Instituição de ensino','text',['instituicao de ensino','university','college/university','school','universidade']),
 ('portfolio','Site ou portfólio','url',['website','portfolio','portfolio url','personal website','site pessoal','link do portfolio','website url']),
 ('github','GitHub','url',['github','github url','github profile','github profile url','perfil no github']),
 ('english_talk','Confortável conversando em inglês?',YESNO,['are you comfortable communicating in english','are you comfortable speaking english','are you comfortable speaking in english','voce se sente confortavel para se comunicar em ingles','voce se sente confortavel conversando em ingles','voce se sente confortavel falando ingles']),
 ('english_team','Confortável em equipes que trabalham principalmente em inglês?',YESNO,['are you comfortable working in teams that primarily operate in english','voce se sente confortavel trabalhando em equipes que operam principalmente em ingles','voce se sente confortavel em equipes que trabalham principalmente em ingles']),
 ('english_meeting','Confortável conduzindo reuniões em inglês com participantes internacionais?',YESNO,['are you comfortable conducting meetings in english, including with international stakeholders','are you comfortable conducting meetings in english with international participants','voce se sente confortavel conduzindo reunioes em ingles com participantes internacionais']),
 ('support_exp','Já trabalhou com atendimento ao cliente?',YESNO,['voce possui experiencia previa com atendimento ao cliente','do you have previous customer service experience','tem experiencia com atendimento ao cliente']),
 ('front_exp','Tem experiência prática em engenharia de software no frontend?',YESNO,['do you have previous hands on background in software engineering (front-end)','tem experiencia pratica em engenharia de software no frontend']),
 ('learn','Aceita aprender e trabalhar com outras linguagens e tecnologias?',YESNO,['are you open to learning and working with different programming languages and technology stacks','aceita aprender novas linguagens e tecnologias']),
 ('focus','Preferência de desenvolvimento',['Backend','Frontend','Fullstack','Mobile','Sem preferência'],['do you have a preference between backend, frontend, fullstack, or mobile development','qual sua preferencia entre backend, frontend, fullstack ou mobile']),
 ('relocate','Aceita mudar de cidade?',YESNO,['are you willing to relocate','are you open to relocation','tem disponibilidade para mudanca de cidade']),
 ('travel','Aceita viajar a trabalho?',YESNO,['are you willing to travel','tem disponibilidade para viajar','possui disponibilidade para viagens']),
 ('manager','Anos e meses em funções de gestão','duration',['how many years of management experience do you have','quantos anos de experiencia em gestao voce tem']),
]
DEFS={key:(title,kind) for key,title,kind,_ in SPECS}
EDUCATION_KEYS=('education','course','school','portfolio','github')
RESIDENCE_KEYS=('city','state','based_br','based_sp')
ENGLISH_KEYS=('english_talk','english_team','english_meeting')
EDUCATION_EN=('Elementary school','High school','Technical program','Technology degree',
              "Bachelor's degree",'Postgraduate specialization',"Master's degree",'Doctorate')
ALIASES={alias:key for key,_,_,aliases in SPECS for alias in aliases}
ALIASES.update({'first name':'first','primeiro nome':'first','full name':'name','nome completo':'name','last name':'surname','sobrenome':'surname','e-mail':'email','email':'email','phone':'phone','telefone':'phone','linkedin':'linkedin','phone number':'phone','mobile':'phone','celular':'phone','linkedin profile':'linkedin','email address':'email'})
def get_values(p):
    raw=p.get('common','')
    if not raw:return {}
    v=json.loads(raw)
    if not isinstance(v,dict):raise ValueError()
    for k,s in v.items():
        if not isinstance(s,str) or len(s)>500:raise ValueError()
        if k in DEFS:
            kind=DEFS[k][1]
            if isinstance(kind,list) and s not in kind:raise ValueError()
            if kind=='url' and not s.startswith('https://'):raise ValueError()
            if kind=='duration' and (not s.isdigit() or int(s)>971):raise ValueError()
            if kind=='date':date.fromisoformat(s)
        elif re.fullmatch('learned_[a-f0-9]{24}',k):continue
        elif not re.fullmatch('time_[a-f0-9]{24}',k) or not s.isdigit() or int(s)>971:raise ValueError()
    return v

def fact_key(q):
    s=label(q['label'])
    if s in ALIASES:return ALIASES[s]
    if q.get('permit_followup'):return 'permit_type'
    if s in ('location','localizacao','current location'):return 'home_location'
    if s=='do you have at least 4 years of experience as a manager':return 'manager'
    if label(q.get('job_location','')) in ('brasil','brazil','brazil (remote)','brasil (remoto)') or re.search(r', (?:brazil|brasil)$',label(q.get('job_location',''))):
        if s in ("are you eligible to work in the country you're applying for",'voce esta legalmente autorizado(a) a trabalhar no pais onde a vaga esta localizada'):return 'eligible_br'
        if s in ('are you a citizen or permanent resident of the country where this position is based','voce tem cidadania ou residencia permanente no pais onde esta vaga esta localizada'):return 'resident_br'
    if personal.duration(q):
        if re.search(r'\b(this|our|here|company|employer|empresa|empregador|aqui|nesta|nossa|nosso|vaga|position|role)\b',s):return ''
        if s=='how many years of hands-on experience do you have building backend applications with node.js and typescript':return 'node_years'
        pattern=r'(?:how many|quantos|quantas|numero de|total de)\s+(?:years?|months?|anos?|meses)\b'
        canonical=re.sub(pattern,'duration',s)
        canonical=re.sub(r'^duration (?:of experience (?:do you have )?(?:working )?(?:with|in)|de experiencia (?:voce tem )?(?:trabalhando )?(?:com|em)) ', 'experience ',canonical)
        return 'time_'+hashlib.sha256(canonical.encode()).hexdigest()[:24]
    return ''

def answer(q,p):
    k=fact_key(q)
    if not k:return ''
    if k=='first':return p['name'].split()[0] if p['name'].strip() else ''
    if k in ('name','surname','email','phone','linkedin'):return p[k]
    if k=='node_years':return ''
    if k=='home_location':
        place=p.get('residence','')
        return place if not q.get('options') or place in q['options'] else ''
    s=label(q['label'])
    values=get_values(p)
    value=values.get(k)
    if k in RESIDENCE_KEYS:
        place=resume_profile.residence(p.get('residence',''))
        if place:
            city,state,country=place
            value={'city':city,'state':state,'based_br':'Sim' if country=='BR' else 'Não'}.get(k,value)
            if k=='based_sp':
                if country!='BR' or label(state) not in ('sp','sao paulo'):
                    value='Não'
                elif label(city)=='sao paulo':
                    value='Sim'
                elif s in ('mora na cidade de sao paulo','voce mora na cidade de sao paulo','do you live in the city of sao paulo'):
                    value='Não'
    if k in ('home_permit','permit_type'):
        expiry=values.get('permit_until')
        if values.get('permit_type')=='Até uma data' and (not expiry or date.fromisoformat(expiry)<date.today()):return ''
        if k=='permit_type':
            if values.get('home_permit')!='Sim':return ''
            value={'N/A (não sou estrangeiro)':'N/A','Permanente':'Permanent' if s.startswith('if ') else 'Permanente','Até uma data':expiry}.get(value)
    if not value:return ''
    if k=='manager' and s.startswith('do you have at least'):value='Sim' if int(value)>=48 else 'Não'
    elif k.startswith('time_') or k=='manager':
        y,m=divmod(int(value),12)
        if personal.duration(q)=='months':return value
        if not m:return str(y)
        if 'anos' in s:return f"{y} {'ano' if y==1 else 'anos'} e {m} {'mês' if m==1 else 'meses'}"
        return f"{y} year{'s' if y!=1 else ''} and {m} month{'s' if m!=1 else ''}"
    options=q.get('options',[])
    if k=='education':
        index=EDU.index(value)
        stage=EDUCATION_EN[index//2]
        status='completed' if index%2 else 'incomplete'
        english=(f'{stage} ({status})', f'{stage} {status}', f'{status} {stage}')
        if options:
            accepted={label(x) for x in (value,*english)}
            matches=[option for option in options if label(option) in accepted]
            return matches[0] if len(matches)==1 else ''
        if s.startswith(('what ','education ','highest ','level of education')):
            return english[0]
    if options:
        equivalents={'Sim':('yes','sim'),'Não':('no','nao')}.get(value,(label(value),))
        matches=[x for x in options if label(x) in equivalents]
        return matches[0] if len(matches)==1 else ''
    if s.startswith(('are ','do ','how ','have ')):return {'Sim':'Yes','Não':'No','Sem preferência':'No preference'}.get(value,value)
    return value


def link_permit(q,previous):
    if not previous or ALIASES.get(label(previous[-1]['label']))!='home_permit':return
    if label(q['label']) in (
        'if yes, what is the validity? (if you are not a foreigner, put n/a)',
        'if yes, what is the validity','if yes, when does it expire',
        'se sim, qual a validade','se sim, qual e a validade'):
        q['permit_followup']=True

# Preserve the subject, negations, country, thresholds and qualifiers.
# Only normalize equivalent introductory phrases for professional questions.
def memory_key(q):
    if q.get('manual') or personal.key(q) or fact_key(q) or q.get('declaration'):return ''
    if q.get('kind') not in ('input_text','textarea','multi_value_single_select'):return ''
    s=label(q['label'])
    if len(s)>260 or re.search(r'\b(this|our|us|here|above|if|agree|consent|declare|conflict|salary|pay|compensation|company|role|position|job|visa|permit|authorization|citizen|passport|health|disability|gender|age|pronoun|password|cpf|cid|senha|genero|idade|salario|remuneracao|vaga|empresa|nosso|nossa|aqui|concorda|autorizacao|visto|declaracao|deficiencia|nacionalidade|english|ingles)\b',s):return ''
    if not re.search(r'\b(experience|experiencia|experiencias|skills|habilidades|technical|tecnica|tecnico|technologies|tecnologias|certifications?|certificacoes|certificacao|tools|ferramentas|programming|programacao|frameworks?|expertise|portfolio|education|graduation|formacao|graduacao|degree|specialty|especialidade|software|proficiencia|proficiency|stack)\b',s):return ''
    s=re.sub(r"^(?:please |por favor,? )",'',s)
    s=re.sub(r"^(?:what is your|what's your|qual e (?:a |o )?sua|qual sua) ",'your ',s)
    s=re.sub(r'^(?:do you have|have you got|voce tem|voce possui|possui|tem) (?:any |alguma )?(?:experience (?:with|in)|experiencia (?:com|em)) ','experience with ',s)
    s=re.sub(r'^(?:how many years (?:of )?(?:experience do you have (?:with|in)|have you worked with)|quantos anos de experiencia (?:voce tem )?(?:com|em)) ','years with ',s)
    return 'learned_'+hashlib.sha256(s.encode()).hexdigest()[:24]

def reusable_key(q):
    if q.get('manual') or personal.key(q):return ''
    return fact_key(q) or memory_key(q)

def recall(q,p):
    key=memory_key(q)
    if not key:return ''
    value=get_values(p).get(key,'')
    if not value:return ''
    options=q.get('options',[])
    accept=('yes','sim') if label(value) in ('yes','sim') else ('no','nao') if label(value) in ('no','nao') else (label(value),)
    if options:
        matches=[x for x in options if label(x) in accept]
        return matches[0] if len(matches)==1 else ''
    if len(accept)==2:
        pt=label(q['label']).startswith(('voce ','tem ','possui ','qual '))
        return ('Sim' if pt else 'Yes') if accept[0]=='yes' else ('Não' if pt else 'No')
    return value

def learn(q,value,values):
    """Promote a first answer. Further local edits stay scoped to the employer."""
    key=reusable_key(q)
    if not key or key in values or not value or len(value)>500 or '\n' in value:return False
    if key.startswith('time_') or key=='manager':
        unit=personal.duration(q)
        if not unit:return False
        pair=re.fullmatch(r'(\d{1,2}) (?:years?|anos?) (?:and|e) (\d{1,2}) (?:months?|meses|mes)',label(value))
        if pair and int(pair[2])<12:total=int(pair[1])*12+int(pair[2])
        elif value.isdigit() and value.isascii():total=int(value)*(12 if unit=='years' else 1)
        else:return False
        if total>971:return False
        value=str(total)
    elif key.startswith('learned_'):pass
    elif key in DEFS:
        kind=DEFS[key][1]
        if kind==YESNO:value={'yes':'Sim','no':'Não','sim':'Sim','nao':'Não'}.get(label(value))
        elif key=='permit_type':
            if values.get('home_permit')!='Sim':return False
            if label(value) in ('permanent','permanente'):value='Permanente'
            elif label(value)=='n/a':value='N/A (não sou estrangeiro)'
            else:
                try:expiry=date.fromisoformat(value)
                except ValueError:return False
                if expiry<date.today():return False
                values['permit_until']=expiry.isoformat()
                value='Até uma data'
        elif isinstance(kind,list) and value not in kind:return False
        elif kind=='url' and not value.startswith('https://'):return False
        elif kind=='duration':return False
        if not value:return False
    else:return False
    values[key]=value
    return True
