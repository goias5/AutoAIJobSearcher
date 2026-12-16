"""Local selection of relevant, verified skills for each vacancy."""
import io,re
import semantic

# Each topic requires matching language in the listing. Only approved profile
# skills may appear as candidate facts, never arbitrary text from the posting.
TOPICS=[
 (r'\b(?:apis?|restful|integrac\w*|integrations?)\b','integrar sistemas por meio de APIs','integrating systems through APIs'),
 (r'\b(?:back[ -]?end|microservices?|microsservicos?)\b','desenvolver e manter serviços de backend','building and maintaining backend services'),
 (r'\b(?:front[ -]?end|user interfaces?|interfaces? web|react)\b','desenvolver interfaces para a web','building web interfaces'),
 (r'\b(?:automacao|automatizar|automating|automation|automate)\b','automatizar tarefas repetitivas','automating repetitive work'),
 (r'\b(?:data analysis|analytics|analise de dados|dashboards?|reports?|relatorios?)\b','transformar dados em informações para a tomada de decisões','turning data into insights for decision-making'),
 (r'\b(?:data pipelines?|etl|data engineering|engenharia de dados)\b','organizar o processamento e a entrega de dados','building reliable data pipelines'),
 (r'\b(?:databases?|bancos? de dados|sql)\b','trabalhar com consultas e organização de dados','working with databases and queries'),
 (r'\b(?:quality assurance|automated tests?|test automation|testes? automatizados?|qa)\b','verificar a qualidade do software com testes','improving software quality through testing'),
 (r'\b(?:technical support|customer support|troubleshooting|suporte tecnico|atendimento ao cliente)\b','investigar problemas e orientar clientes','investigating problems and helping customers'),
 (r'\b(?:cloud|nuvem|kubernetes|infraestrutura|infrastructure)\b','manter a infraestrutura e os serviços em operação','keeping infrastructure and services running reliably'),
 (r'\b(?:payment processing|faturamento|billing|conciliacao financeira)\b','acompanhar e conferir operações financeiras','monitoring and reconciling financial operations'),
 (r'\b(?:process improvement|melhoria de processos|process optimization|otimizacao de processos)\b','identificar e melhorar processos de trabalho','identifying and improving work processes'),
]

def text(j,p,assessment):
    from jobs import norm
    if not p['verified'] or not p['name'].strip() or p.get('letter_mode')=='off':return ''
    en=p['english']
    company=' '.join(j['company'].split())
    company={'vtex':'VTEX','gympass':'Wellhub','stone':'Stone','quintoandar':'QuintoAndar'}.get(company.lower(),company)
    title=' '.join(j['title'].split())
    manual=p['summary'].strip() if p.get('letter_mode')=='fixed' else ''
    if p.get('letter_mode')=='fixed' and not manual:return ''
    names={norm(x):x.strip() for x in p['skills'].split(',') if x.strip()}
    skills=[names[k] for k in assessment['hits'] if k in names][:30]
    topic=''
    if not manual:
        focus=norm(title+' '+j['description'])
        topics=[(pt,eng) for pattern,pt,eng in TOPICS if re.search(pattern,focus)]
        if not skills and not topics:return ''
        if semantic.available():
            with semantic.lock:
                target=semantic.vector(title+' '+title+' '+j['description'][:1600])
                if skills:
                    skills.sort(key=lambda x:float(semantic.vector(x)@target),reverse=True)
                if topics:
                    topics.sort(key=lambda x:float(semantic.vector(x[1])@target),reverse=True)
        if topics:topic=topics[0][int(en)]
    skills=skills[:3]
    joined=(' and ' if en else ' e ').join([', '.join(skills[:-1]),skills[-1]]) if len(skills)>1 else ''.join(skills)
    if en:
        parts=[f'Hello {company} team,',f'I’m applying for the {title} position.']
        if manual:parts.append(manual)
        elif topic and joined:parts.append(f'The opportunity to focus on {topic} caught my attention. I would bring my skills in {joined} to that work.')
        elif joined:parts.append(f'I’d like to put my skills in {joined} to work on the challenges outlined in the role.')
        else:parts.append(f'I’m particularly interested in the part of the role that involves {topic}.')
        parts.extend(['I would welcome a conversation about the team’s priorities and where I could contribute first.','Best regards,\n'+p['name'].strip()])
    else:
        parts=[f'Olá, equipe da {company}!',f'Tenho interesse na vaga de {title}.']
        if manual:parts.append(manual)
        elif topic and joined:parts.append(f'A oportunidade de {topic} chamou minha atenção. Quero aplicar meus conhecimentos de {joined} nesse trabalho.')
        elif joined:parts.append(f'Quero colocar meus conhecimentos de {joined} em prática nas atividades descritas para essa função.')
        else:parts.append(f'Tenho interesse especial na oportunidade de {topic}.')
        parts.extend(['Fico à disposição para conversar sobre as prioridades da equipe e como posso contribuir.','Atenciosamente,\n'+p['name'].strip()])
    return '\n\n'.join(parts)

def pdf_bytes(body):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from pathlib import Path
    font='Helvetica'
    path=Path('C:/Windows/Fonts/arial.ttf')
    if path.exists():
        font='LetterArial'
        if font not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(font,str(path)))
        if any(ord(c) not in pdfmetrics.getFont(font).face.charToGlyph for c in body if not c.isspace()):
            raise ValueError('Caracteres incompatíveis com o PDF.')
    else:body.encode('cp1252')
    stream=io.BytesIO()
    canvas=Canvas(stream,pagesize=A4,invariant=True)
    canvas.setTitle('Carta de apresentação / Cover letter')
    width,height=A4
    def page():
        canvas.setFillColorRGB(.04,.37,.33)
        canvas.rect(65,height-75,53,3,fill=1,stroke=0)
        canvas.setFillColorRGB(.09,.16,.20)
        canvas.setFont(font,12)
        return height-116
    y=page()
    for paragraph in body.split('\n'):
        if not paragraph.strip():
            y-=14
            continue
        for line in simpleSplit(paragraph,font,12,width-130):
            if pdfmetrics.stringWidth(line,font,12)>width-129:raise ValueError('Linha longa demais para o PDF.')
            if y<72:canvas.showPage();y=page()
            canvas.drawString(65,y,line)
            y-=19
    canvas.save()
    return stream.getvalue()
