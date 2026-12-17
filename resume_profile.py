"""Read explicit statements from local résumé text."""
import re
from urllib.parse import urlsplit

import locations
from jobs import norm, safe


LANGUAGES = {'english': 'Inglês', 'portuguese': 'Português', 'spanish': 'Espanhol',
             'french': 'Francês', 'german': 'Alemão', 'italian': 'Italiano'}
ENGLISH_LEVELS = {'basic': 'Básico', 'intermediate': 'Intermediário', 'advanced': 'Avançado',
                  'fluent': 'Fluente', 'native': 'Nativo'}
LANGUAGES.update({norm(value): value for value in list(LANGUAGES.values())})
LEVELS = {**ENGLISH_LEVELS, **{norm(value): value for value in ENGLISH_LEVELS.values()}}
SECTIONS = {
    'education': ('formacao', 'formacao academica', 'educacao', 'escolaridade', 'education', 'academic background'),
    'work': ('experiencia', 'experiencia profissional', 'historico profissional', 'experience',
             'professional experience', 'work experience', 'employment history'),
    'skills': ('habilidades', 'competencias', 'competencias tecnicas', 'skills', 'technical skills'),
    'summary': ('resumo', 'resumo profissional', 'summary', 'professional summary'),
    'other': ('certificacoes', 'cursos', 'projetos', 'projetos pessoais', 'projetos academicos',
              'projetos selecionados', 'contato', 'idiomas', 'languages',
              'projects', 'personal projects', 'academic projects', 'selected projects',
              'certifications', 'courses', 'contact'),
}
HEADINGS = {title: key for key, titles in SECTIONS.items() for title in titles}
DEGREES = {
    'ensino fundamental': 'Ensino fundamental', 'ensino medio|high school': 'Ensino médio',
    'curso tecnico': 'Curso técnico', 'tecnologo|graduacao tecnologica': 'Graduação tecnológica',
    "bacharel(?:ado)?|licenciatura|graduacao|bachelor(?:'s)?(?: degree)?|b[.]?sc[.]?|b[.]?a[.]?": 'Graduação',
    'especializacao|pos-graduacao|mba': 'Especialização',
    "mestrado|master(?:'s)?(?: degree)?|m[.]?sc[.]?": 'Mestrado',
    'doutorado|doctorate|ph[.]?d[.]?': 'Doutorado',
}
DEGREE = re.compile(r"^(" + '|'.join(DEGREES) + r")(?:[ :,(–—-]|$)")
INSTITUTION = re.compile(r'^(?:universidade|faculdade|instituto|escola|university|college|institute|school)\b|\b(?:university|college|institute)\b')
PLACE_PART = r"[\w][\w .’'-]{0,69}"
PLACE = re.compile(rf'({PLACE_PART})\s*,\s*({PLACE_PART})\s*,\s*({PLACE_PART})')


def lines(text):
    return [' '.join(line.strip(' \t•▪●').split()) for line in text.splitlines() if line.strip(' \t•▪●')]


def unique(values):
    return next(iter(values.values())) if len(values) == 1 else ''


def residence(text):
    """Return the explicit components when the country is unambiguous."""
    match = PLACE.fullmatch(text.strip())
    if not match:
        return ()
    city, state, country = match.groups()
    countries, _, _, _, codes = locations._catalog()
    candidates = {country.upper()} if country.upper() in codes else countries.get(norm(country), set())
    if len(candidates) == 1:
        return city.strip(), state.strip(), next(iter(candidates))
    return ()


def education(rows):
    result = {}
    entries = 0
    for row in rows:
        school = re.fullmatch(r'(?:instituição(?: de ensino)?|universidade|institution|school):\s*(.+)', row, re.I)
        course = re.fullmatch(r'(?:curso|área de formação|field of study|major):\s*(.+)', row, re.I)
        if school:
            result.setdefault('school', {})[norm(school[1])] = school[1]
            continue
        if course:
            result.setdefault('course', {})[norm(course[1])] = course[1]
            continue
        row = re.sub(r'^(?:escolaridade|formação(?: acadêmica)?|education(?: level)?):\s*', '', row, flags=re.I)
        parts = re.split(r'\s+[–—|\-]\s+', row)
        degrees = {part: match for part in parts if (match := DEGREE.match(norm(part)))}
        for part, degree in degrees.items():
            entries += 1
            stage = next(value for pattern, value in DEGREES.items() if re.fullmatch(pattern, degree[1]))
            status = norm(row)
            complete = re.search(r'\b(?:complet[oa]|conclu[ií]d[oa]|formad[oa]|completed|graduated)\b', status)
            incomplete = re.search(r'\b(?:incomplet[oa]|cursando|em andamento|in progress|incomplete|not completed|nao concluido)\b', status)
            if bool(complete) != bool(incomplete):
                ending = 'complet' if complete else 'incomplet'
                level = stage + ' ' + ending + ('a' if stage.startswith(('Graduação', 'Especialização')) else 'o')
                result.setdefault('education', {})[level] = level
            field = re.match(r'\s*(?:em|in|de)\s+([^,()]+)', part[len(degree[1]):], re.I)
            if field:
                name = field[1].strip()
                result.setdefault('course', {})[norm(name)] = name
        for part in parts:
            if part not in degrees and INSTITUTION.search(norm(part)):
                result.setdefault('school', {})[norm(part)] = part
    if entries > 1 or any(len(values) > 1 for values in result.values()):
        return {}
    return {key: unique(values) for key, values in result.items()}


def extract(text):
    """Return editable suggestions. A missing or conflicting statement stays blank."""
    rows = lines(text)
    top = rows[:10]
    values = {}
    common = {}
    language_levels = {}
    academic = []
    section = ''
    for row in rows:
        content = norm(row)
        heading = HEADINGS.get(content.rstrip(':'))
        if heading:
            section = heading
            continue
        if section == 'education' or re.match(r'^(?:escolaridade|formacao(?: academica)?|education(?: level)?|curso|area de formacao|field of study|major|instituicao(?: de ensino)?|institution):',content):
            academic.append(row)
        for item in content.split(';'):
            language = re.fullmatch(r'(?:idiomas?\s*:\s*|languages?\s*:\s*)?([a-z]+)(?:\s*[:–—-]\s*|\s+\(?)([a-z]+)\)?', item.strip())
            if language and language[1] in LANGUAGES and language[2] in LEVELS:
                language_levels.setdefault(LANGUAGES[language[1]], set()).add(LEVELS[language[2]])
        for match in re.finditer(r"(?:https://[^\s<>|'\"]+|(?:www\.)?(?:linkedin\.com/in|github\.com)/[\w-]+/?)(?![\w/-])", row, re.I):
            raw = match[0].rstrip('.,;:)]')
            try:
                url = safe('https://' + (raw[8:] if raw.lower().startswith('https://') else raw))
                host = urlsplit(url).hostname.removeprefix('www.')
                path = urlsplit(url).path.rstrip('/')
            except ValueError:
                continue
            if host == 'linkedin.com' and re.fullmatch(r'/in/[\w-]+', path):
                values.setdefault('linkedin', {})[path.lower()] = url
            if host == 'github.com' and re.fullmatch(r'/[\w-]+', path):
                common.setdefault('github', set()).add('https://github.com' + path.lower())
            if re.match(r'^(?:site(?: pessoal)?|portfolio|website|personal website)\s*[:–—-]\s*$', norm(row[:match.start()])):
                common.setdefault('portfolio', set()).add(url)
    profile = {key: unique(found) for key, found in values.items() if len(found) == 1}
    shared = {key: next(iter(found)) for key, found in common.items() if len(found) == 1}
    shared.update(education(academic))
    if shared:
        profile['common'] = {key: value for key, value in shared.items() if 0 < len(value) <= 500}
    languages = '; '.join(f'{lang} ({next(iter(levels))})' for lang, levels in language_levels.items() if len(levels) == 1)
    if languages:
        profile['languages'] = languages
    for key, pattern in {
        'name': r'^(?:nome(?: completo)?|full name|name):\s*([^|]{1,150})$',
        'surname': r'^(?:sobrenome|surname|last name):\s*([^|]{1,150})$',
        'email': r'[\w.+-]+@[\w.-]+\.[a-z]{2,}',
        'phone': r'\+[1-9]\d{0,2}[ .-]?(?:\(\d{2,4}\)|\d)[\d .-]{5,20}(?!\d)',
    }.items():
        found = set()
        for row in top:
            line = re.sub(r'\b(?:https?://|www\.)[^\s|]+', '', row, flags=re.I) if key in ('email','phone') else row
            for match in re.finditer(pattern, line, re.I):
                value = match[1 if match.lastindex else 0].strip(' .-')
                if key != 'phone' or 7 <= len(re.sub(r'\D', '', value)) <= 15:
                    found.add(value)
        if len(found) == 1:
            profile[key] = next(iter(found))
    places = set()
    for row in top:
        candidate = re.sub(r'^(?:localização|residência|location|city of residence):\s*', '', row.split('|')[0], flags=re.I).strip()
        if residence(candidate):
            places.add(candidate)
    if len(places) == 1:
        profile['residence'] = next(iter(places))
    return profile


ANALYTICS = r'(?:para analise de dados|for data (?:analytics|analysis))'


def topic(text):
    return re.sub(r'\s+' + ANALYTICS + '$', ' (data analytics)', text)


def professional_evidence(text, profile):
    """Collect explicit practice and stated proficiency for confirmed skills."""
    confirmed = {norm(skill) for skill in profile.get('skills', '').split(',')}
    confirmed.discard('')
    experience = set()
    levels = {}
    meetings = False
    section = ''
    for row in lines(text):
        content = norm(row).lstrip('- ')
        heading = HEADINGS.get(content.rstrip(':'))
        if heading:
            section = heading
            continue
        if re.search(r'\b(?:com ia|com auxilio de ia|with ai|with the help of ai|ai[- ]assisted|assistid[oa] por ia)\b',content):
            continue
        if section in ('', 'summary', 'work'):
            explicit = re.fullmatch(r'(?:experiencia profissional com|professional experience (?:with|in))\s+(.+?)[.]?', content)
            if explicit:
                experience.update(topic(item) for item in re.split(r'\s*[,;]\s*|\s+(?:e|and)\s+', explicit[1]))
        if section == 'skills':
            declared = re.fullmatch(r'(.+?)\s*(?::|[–—]|\s-\s)\s*([a-z]+)', content)
            if declared and declared[2] in LEVELS:
                levels.setdefault(topic(declared[1]), set()).add(LEVELS[declared[2]])
        if section != 'work':
            continue
        used = re.match(r'(?:usei|utilizei|used|using|uso de|utilizacao de)\s+(.+?)\s+(?:para|for|to)\s+(.+)', content)
        if used and used[1] in confirmed:
            experience.add(used[1])
            if re.match(r'(?:analise de dados|data (?:analytics|analysis))\b',used[2]):
                experience.add(used[1] + ' (data analytics)')
        if re.match(r'(?:conduzi reunioes em ingles com participantes internacionais|led meetings in english with international (?:participants|stakeholders))(?:[.,]|$)', content):
            meetings = True
    allowed = confirmed | {skill + ' (data analytics)' for skill in confirmed}
    return dict(experience=experience & allowed, levels={key:next(iter(values)) for key,values in levels.items()
                if key in allowed and len(values)==1}, meetings=meetings)
