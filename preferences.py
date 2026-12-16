"""Opções exibidas e validadas pelo mesmo catálogo."""
import re

MODES=('Remoto','Híbrido','Presencial')
UNSET='Ainda não informado'
FLEX='Sem pretensão definida'
LIMIT=99999999

def amount(n):
    return f'{n:,}'.replace(',','.')

def bands(currency,steps):
    def money(n):return currency+' '+amount(n)
    return ['',FLEX,'A combinar','Até '+money(steps[0]),
            *[money(lo+1)+' a '+money(hi) for lo,hi in zip(steps,steps[1:])],
            'Acima de '+money(steps[-1])]

OPTIONS=dict(monthly=bands('R$',[2000,3000,4000,5000,6000,8000,10000,12000,15000,20000,25000,30000]),
             usd=bands('US$',[500,1000,1500,2000,3000,4000,5000,6000,8000,10000,15000]))

def custom(value):
    match=re.fullmatch(r'custom:([1-9]\d{0,7}):([1-9]\d{0,7})',value)
    return bool(match and int(match[1])<=int(match[2])<=LIMIT)

def validate(p,old):
    for k,items in OPTIONS.items():
        if p[k]!=old[k] and p[k] not in items and not custom(p[k]):
            raise ValueError('Escolha uma faixa válida ou confira os limites personalizados.')
    if p['workstyle']!=old['workstyle'] and p['workstyle']:
        modes=p['workstyle'].split(', ')
        if len(set(modes))!=len(modes) or not set(modes)<=set(MODES):
            raise ValueError('Escolha uma modalidade válida.')

def chosen(p):
    modes=set(p.get('workstyle','').split(', '))
    if modes<=set(MODES): return modes
    return {'Remoto'} if p.get('remote') else set()

def detect(text):
    result=set()
    if re.search(r'\b(remote|remot[oa]|home office|work from home)\b',text):result.add('Remoto')
    if re.search(r'\b(hibrid[oa]|hybrid)\b',text):result.add('Híbrido')
    if re.search(r'\b(presencial|on[- ]?site|in[- ]office)\b',text):result.add('Presencial')
    return result
