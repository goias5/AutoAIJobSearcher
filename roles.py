import re
import unicodedata


DEFAULT_ROLES = ('software,developer,desenvolv,backend,back-end,fullstack,full stack,'
                 'frontend,front-end,operações,operations,automação,automation')

CATEGORIES = {
    'software': ('Desenvolvimento de software', r'software|developer|desenvolv|back[ -]?end|full[ -]?stack|front[ -]?end|\bprogramador'),
    'support': ('Suporte técnico', r'\b(?:suporte|help[ -]?desk|service desk|technical support|it support|desktop support)\b'),
    'operations': ('Operações', r'operacoes|operations|\b(?:devops|sre|operacional|operational)\b'),
    'automation': ('Automação', r'automacao|automation|\brpa\b'),
    'data': ('Dados e IA', r'\b(?:dados|data|analytics|machine learning|artificial intelligence|inteligencia artificial|mlops|ia|ai)\b'),
    'security': ('Segurança da informação', r'\b(?:cybersecurity|ciberseguranca|seguranca da informacao|information security|security engineer|security analyst|security operations|appsec|infosec)\b'),
    'quality': ('Testes e qualidade', r'\b(?:qa|testes?|test engineer|test analyst|quality assurance|quality engineer|sdet)\b'),
    'product': ('Produto e design', r'\b(?:produto|product|designer|ui|ux|user experience)\b'),
    'infrastructure': ('Infraestrutura e redes', r'\b(?:infraestrutura|infrastructure|cloud|redes|network|sysadmin|administrador de sistemas|systems administrator)\b'),
}

CONTRACTS = {
    'clt': r'clt|celetista',
    'pj': r'pj|pessoa juridica|b2b|independent contractor|freelanc\w*',
    'internship': r'estagi\w*|intern|internship',
    'apprentice': r'(?:jovem )?aprendiz|apprentice(?:ship)?',
    'temporary': r'temporari\w*|temporary|fixed[ -]term',
    'permanent': r'permanent|permanente|efetiv[oa]|indeterminado',
}

LEVELS = {
    'intern': r'estagi\w*|intern|internship',
    'apprentice': r'(?:jovem )?aprendiz|apprentice(?:ship)?',
    'trainee': r'trainee|new grad(?:uate)?',
    'junior': r'junior|jr\.?|entry[ -]level',
    'mid': r'plen[oa]|mid(?:[ -]level)?|intermedi(?:ario|ate)',
    'senior': r'senior|sr\.?',
    'lead': r'tech lead|team lead|lead|lider|coordenador\w*|staff|principal',
    'manager': r'manager|gerente|gerencia|diretor\w*|director|head of',
}


def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.lower())
                   if not unicodedata.combining(c)).strip()


def options(value):
    return list(dict.fromkeys(normalize(item) for item in value.split(',') if item.strip()))


def role_filters(profile):
    categories = options(profile.get('categories', ''))
    titles = options(profile.get('roles', ''))
    if not categories:
        if set(titles) == set(options(DEFAULT_ROLES)):
            categories = ['software', 'operations', 'automation']
            titles = []
        support = normalize(profile.get('support', ''))
        if support == 'sim':
            categories = list(dict.fromkeys([*categories, 'support', 'operations']))
        elif support == 'somente suporte':
            categories = ['support']
        elif support == 'somente operacoes':
            categories = ['operations']
        elif support == 'nao':
            categories = [category for category in categories if category not in {'support', 'operations'}]
    return [category for category in categories if category != 'all'], titles


def exact_pattern(pattern):
    return rf'(?<!\w)(?:{pattern})(?!\w)'


def detect(title, body, patterns, labels):
    prefix = rf'(?<!\w)(?:{labels})\s*:\s*'
    item = exact_pattern('|'.join(patterns.values()))
    separator = r'(?:\s*[,/&]\s*|\s+(?:and|or|e|ou)\s+)'
    values = re.findall(prefix + rf'({item}(?:{separator}{item})*)', body)
    return {key for key, pattern in patterns.items()
            if any(re.search(exact_pattern(pattern), value) for value in [title, *values])}


def add_metadata_result(requested, detected, label, reasons, unknown):
    if not requested:
        return
    if not detected:
        unknown.append(f'Confirmar {label}')
    elif requested.isdisjoint(detected):
        reasons.append(f'{label.capitalize()} fora do filtro')
    elif not detected <= requested:
        unknown.append(f'Confirmar opções de {label}')


def match(title, body, p):
    categories, titles = role_filters(p)
    matched = [item for item in titles if item in title]
    for category in categories:
        if category in CATEGORIES:
            label, pattern = CATEGORIES[category]
        else:
            label, pattern = category, exact_pattern(re.escape(category))
        if re.search(pattern, title):
            matched.append(label)
    reasons = []
    unknown = []
    if (categories or titles) and not matched:
        reasons.append('Cargo fora do filtro')

    levels = set(options(p.get('seniority', '').replace(' e ', ',')))
    if levels:
        level_patterns = dict(LEVELS)
        requested = set()
        for level in levels:
            key = next((key for key, pattern in LEVELS.items() if level == key or re.fullmatch(pattern, level)), level)
            level_patterns.setdefault(key, re.escape(level))
            requested.add(key)
        detected = detect(title, body, level_patterns, r'seniority(?: level)?|experience level|nivel(?: de experiencia)?|senioridade')
        add_metadata_result(requested, detected, 'nível de experiência', reasons, unknown)

    contracts = set(options(p.get('contracts', '')))
    if contracts:
        contract_patterns = dict(CONTRACTS)
        for contract in contracts - CONTRACTS.keys():
            contract_patterns[contract] = re.escape(contract)
        detected = detect(title, body, contract_patterns, r'employment type|contract type|job type|tipo de contrato|regime(?: de contratacao)?|contratacao')
        add_metadata_result(contracts, detected, 'tipo de contrato', reasons, unknown)
    return list(dict.fromkeys(matched)), reasons, unknown
