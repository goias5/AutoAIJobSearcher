"""Match exact, reusable questions to confirmed profile facts."""
import re
from jobs import norm
import personal, facts, resume_profile

LEVELS={norm(value):(english,norm(value)) for english,value in resume_profile.ENGLISH_LEVELS.items()}
LANG={key:norm(value) for key,value in resume_profile.LANGUAGES.items()}
LEVEL_ALIASES={key:norm(value) for key,value in resume_profile.LEVELS.items()}
PROFILE_KINDS=('input_text','textarea','multi_value_single_select')
def clean(s):
    return ' '.join(norm(s).replace('’',"'").strip(' .?:*').split())

def exact(options,accept):
    hits=[option for option in options if accept(clean(option))]
    return hits[0] if len(hits)==1 else ''

def is_none(value):
    return clean(value) in ('i have nothing to declare','nao tenho nada a declarar','none of the above','nenhuma das anteriores')

def conflict(label):
    text=clean(label)
    if 'conflicts of interest' in text or 'conflitos de interesse' in text:return 'declaration'
    if text.startswith(('if you checked any of the options above, please provide the details','caso tenha assinalado qualquer uma das opcoes acima, descreva os detalhes')):return 'details'
    return ''

def discovery(label):
    return clean(label) in ('how did you hear about this opportunity','como voce ficou sabendo sobre esta oportunidade','how did you find this job','como voce soube desta vaga')

def employee_contact(label):
    prompt=clean(label).split('?',1)[0].strip()
    if re.fullmatch(r'do you (?:personally )?know (?:anyone|someone|anybody) (?:(?:who |that )?(?:currently )?works?|(?:currently )?working) (?:at|for|in) .+',prompt):
        return 'No'
    if re.fullmatch(r'(?:voce )?conhece (?:alguem que trabalh[ae]|algum (?:funcionario|colaborador)(?: que trabalh[ae])?) (?:na|no|em|para|da|do|de) .+',prompt):
        return 'Não'
    return ''

def language_levels(text):
    levels={}
    for lang,level in re.findall(r'([^;()]+)\s*\(([^()]+)\)',text):
        key=LANG.get(clean(lang))
        if key:
            levels.setdefault(key,set()).add(LEVEL_ALIASES.get(clean(level),''))
    return {lang:next(iter(values)) for lang,values in levels.items() if len(values)==1}

def positive(choices,english):
    return exact(choices,lambda x:x in ('yes','sim')) if choices else ('Yes' if english else 'Sim')

def resume_answer(q,p):
    if q.get('kind') not in PROFILE_KINDS:return ''
    label=clean(q['label'])
    options=q.get('options',[])
    evidence=p.get('_resume_evidence',{})
    experience=evidence.get('experience',())
    if facts.fact_key(q)=='english_meeting':
        if (evidence.get('meetings') and not facts.get_values(p).get('english_meeting')
                and language_levels(p.get('languages','')).get('ingles') in ('nativo','fluente')):
            return positive(options,label.startswith('are '))
        return ''
    if not facts.memory_key(q):return ''
    en=re.fullmatch(r'(?:do you have|have you got) (?:any )?(?:professional )?experience (?:with|in) (.+)',label)
    pt=re.fullmatch(r'(?:voce )?(?:tem|possui) (?:alguma )?experiencia (?:profissional )?(?:com|em) (.+)',label)
    if en or pt:
        return positive(options,en is not None) if resume_profile.topic((en or pt)[1]) in experience else ''
    scale_en=re.fullmatch(r'which of the following best describes your technical proficiency and practical experience with (.+)',label)
    scale_pt=re.fullmatch(r'qual das (?:opcoes|alternativas) melhor descreve sua proficiencia tecnica e experiencia pratica com (.+)',label)
    if scale_en or scale_pt:
        subject=resume_profile.topic((scale_en or scale_pt)[1])
        level=clean(evidence.get('levels',{}).get(subject,''))
        if subject in experience and level in LEVELS:
            if options:return exact(options,lambda option:option in LEVELS[level])
            return LEVELS[level][0].capitalize() if scale_en else evidence['levels'][subject]
    return ''

def from_profile(q,p):
    if not p.get('verified') or q.get('manual'):return ''
    label=clean(q['label'])
    contact=employee_contact(label)
    if contact and q.get('kind') in PROFILE_KINDS:
        options=q.get('options',[])
        if options or q['kind']=='multi_value_single_select':
            return exact(options,lambda x:x in ('no','nao'))
        return contact
    common=facts.answer(q,p)
    if common:return common
    choices=q.get('options',[])
    values=language_levels(p.get('languages',''))
    key=facts.fact_key(q)
    if (key in ('english_talk','english_team') and q.get('kind') in PROFILE_KINDS
            and not facts.get_values(p).get(key) and values.get('ingles') in ('nativo','fluente')):
        return positive(choices,label.startswith('are '))
    en=label.startswith(('what','if you','how ','do you','where ','are you'))
    if discovery(label):
        if choices:return exact(choices,lambda x:x in ('other','outro','outros','outra'))
        return 'AI-assisted job search on public job boards' if en else 'Busca de vagas públicas com auxílio de IA'
    if label=='how many years of hands-on experience do you have building backend applications with node.js and typescript':
        return p.get('node_years','').replace(',','.')
    employment=p.get('employment')
    if label in ("if you're currently employed, where are you currently working? (please enter the full company name)",'em qual empresa voce esta trabalhando atualmente? (por favor, insira o nome completo da empresa)'):
        if employment=='unemployed':return 'Not currently employed' if en else 'Não estou trabalhando atualmente'
        if employment=='independent':return p.get('employer','').strip() or ('Self-employed' if en else 'Autônomo')
        if employment=='employed':return p.get('employer','').strip()
    if label in ('what is your current base salary? (in reais)','qual e o seu salario base atual? (em reais)'):
        if employment=='unemployed':return 'Not applicable' if en else 'Não se aplica'
        if p.get('share_pay'):return p.get('current_pay','')
    if label.startswith(('do you currently receive any variable compensation (e.g.,','voce recebe algum tipo de remuneracao variavel no seu cargo atual')):
        if p.get('variable_pay')=='no':return 'No' if en else 'Não'
        if p.get('variable_pay')=='yes':return p.get('variable_details','').strip()
    if q.get('kind') not in PROFILE_KINDS:return ''
    def value(text):
        if choices:return exact(choices,lambda opt:opt==clean(text))
        return text.strip()
    if label in ('email','e-mail','email address','e-mail address','e-mail de contato','seu e-mail','your email','endereco de e-mail','qual e o seu e-mail'):
        return value(p['email'])
    if label in ('telefone','celular','telefone de contato','numero de telefone','telefone celular','phone','phone number','mobile phone','mobile number','your phone number'):
        return value(p['phone'])
    if label in ('linkedin','perfil no linkedin','linkedin profile','linkedin url','perfil linkedin','linkedin profile url','qual e o seu perfil do linkedin','link do linkedin','url do linkedin'):
        return value(p['linkedin'])
    if label in ('location','localizacao','cidade de residencia','cidade atual','current city','current location','cidade onde reside'):
        return value(p.get('residence',''))
    if label in ('please select your country phone code','country phone code','phone country code','ddi','codigo telefonico do pais','country calling code','country dial code'):
        digits=re.sub(r'[\s().-]','',p['phone'])
        if not re.fullmatch(r'\+[1-9]\d{6,14}',digits):return ''
        return exact(choices,lambda opt:any(digits.startswith(code) for code in re.findall(r'\+\d{1,3}(?!\d)',opt)))
    if label in ('availability to start','when can you start','quando pode comecar','disponibilidade de inicio','qual a sua disponibilidade para inicio','qual sua disponibilidade para inicio'):
        start=p.get('availability','')
        if label in ('availability to start','when can you start'):
            start={'Imediata':'Immediately','Em até 15 dias':'Within 15 days','Em até 30 dias':'Within 30 days','Em até 60 dias':'Within 60 days','A combinar':'Negotiable'}.get(start,'')
        return value(start)
    en=re.fullmatch(r"(?:what is your |what's your |your )?(english|portuguese|spanish|french|german|italian) (?:proficiency(?: level)?|level)",label)
    pt=re.fullmatch(r'(?:(?:qual (?:e )?(?:o )?(?:seu |o seu )?)?)nivel de (?:proficiencia (?:no |em |na )?)?(ingles|espanhol|portugues|frances|alemao|italiano)',label)
    fluent_en=re.fullmatch(r'are you fluent in (english|spanish|portuguese|french|italian|german)',label)
    fluent_pt=re.fullmatch(r'(?:voce )?(?:e fluente em|fala fluentemente) (ingles|espanhol|portugues|frances|alemao|italiano)',label)
    if en or pt or fluent_en or fluent_pt:
        level=values.get(LANG[(en or pt or fluent_en or fluent_pt)[1]])
        if level not in LEVELS:return ''
        if fluent_en or fluent_pt:
            return positive(choices,fluent_en is not None) if level in ('nativo','fluente') else ''
        if choices:
            return exact(choices,lambda opt:any(w.strip() in LEVELS[level] for w in opt.split(':')[0].split('/')))
        return LEVELS[level][0].capitalize() if en else level.capitalize()
    # Never derive pay history, annual compensation or a number from a range.
    if re.fullmatch(r'(?:what is your expected base salary for this role\?? \(in reais\)|(?:qual (?:e )?(?:a )?sua |sua )?(?:pretensao salarial(?: fixa)?(?: para (?:esta posicao|essa vaga))?|expectativa de salario base mensal para essa vaga\?? \(em reais\)))',label):
        pref=p['monthly']
        if pref in ('Sem pretensão definida','A combinar') and not choices:
            return ('No fixed salary expectation' if pref=='Sem pretensão definida' else 'Negotiable') if label.startswith('what') else pref
        if choices and pref:return value(pref)
    if label=='voce tem disponibilidade para trabalhar presencialmente' and 'Presencial' in p.get('workstyle','').split(', '):
        return exact(choices,lambda opt:opt in ('sim','yes'))
    return ''

def resolve(q,p,answers):
    if personal.key(q):
        known=personal.answer(q,p.get('_personal',{}))
        return (personal.mask(personal.key(q)),'protegido') if known else ('','pessoal')
    if q['manual']:return '','site'
    if q.get('depends') and is_none(answers.get(q['depends'],'')):
        return ('Not applicable' if clean(q['label']).startswith('if ') else 'Não se aplica'),'declaracao'
    auto=from_profile(q,p)
    if employee_contact(q['label']):
        if auto:return auto,'contato'
        if p.get('verified'):return '','site'
    if facts.fact_key(q) in (*facts.RESIDENCE_KEYS,'home_location') and auto:
        return auto,'perfil'
    saved=answers.get(q['code'],'').strip()
    if saved:
        if q.get('options') and any(v not in q['options'] for v in saved.splitlines()):return '','revisar'
        return saved,'salva'
    if auto and discovery(q['label']):return auto,'busca'
    if not auto and p.get('verified'):
        remembered=facts.recall(q,p)
        if remembered:return remembered,'memoria'
        evidence=resume_answer(q,p)
        if evidence:return evidence,'curriculo'
    return (auto,'perfil') if auto else ('','pendente')

def deliverable(q):
    if conflict(q['label']):return False
    if q['name']=='location' and q.get('kind')=='input_text' and not q.get('manual') and facts.fact_key(q)=='home_location':
        return True
    if personal.key(q):return bool(re.fullmatch(r'question_\d+',q['name'])) and q.get('kind') in ('multi_value_single_select','input_text')
    if q.get('kind')=='multi_value_multi_select' and not q.get('manual') and re.fullmatch(r'question_\d+\[\]',q['name']):return True
    if q.get('kind')=='textarea' and not q.get('manual') and re.fullmatch(r'question_\d+',q['name']):return True
    if discovery(q['label']) and q['kind']=='multi_value_multi_select' and re.fullmatch(r'question_\d+\[\]',q['name']):return True
    return q.get('simple') or (q.get('kind')=='multi_value_single_select' and q.get('options') and bool(re.fullmatch(r'question_\d+',q['name'])))
