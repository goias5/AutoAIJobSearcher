"""Envio único de uma candidatura autorizada pelo painel local."""
import re
from letters import pdf_bytes
import assist
from locations import _catalog, normalize
from resume_profile import residence
from playwright.sync_api import TimeoutError as BrowserTimeout

PENDING='Conferir envio'
REVIEW='Completar no navegador'
BUSY='Em processamento'
SUCCESS='Enviada'
DONE=re.compile(r'^(thank you for applying|application submitted|your application has been submitted|obrigad[oa] por se candidatar|candidatura enviada|inscrição enviada|agradecemos (?:a )?sua candidatura)[.! ]*$',re.I)

BUTTON=re.compile(r'^(submit application|enviar candidatura|enviar inscrição|candidatar-se)$',re.I)
READY="""(f,fields)=>{
          if(fields.cover_letter){
            const letter=f.querySelector('input#cover_letter[type=file]')
            if(!letter || letter.files.length!==1 || letter.files[0].name!=='carta.pdf')return false
          }
          if(fields.cover_letter_text && f.querySelector('textarea#cover_letter_text')?.value!==fields.cover_letter_text)return false
          if (new URL(f.action,location.href).origin!==location.origin || !f.checkValidity()) return false
          for(const [name,value] of Object.entries(fields)){
            if(!name.endsWith('[]'))continue
            const labels=[...f.elements].filter(el=>el.type==='checkbox'&&el.name===name&&el.checked).map(el=>el.labels?.[0]?.textContent.trim())
            if(!labels.length||labels.sort().join('\\n')!==value.split('\\n').sort().join('\\n'))return false
          }
          for(const el of f.querySelectorAll('input,textarea,select,[role=combobox],[contenteditable=true]')){
            if(el.type==='hidden'||el.type==='submit'||el.type==='button') continue
            if(el.id==='resume'&&el.type==='file') continue
            if(el.id==='cover_letter'&&fields.cover_letter&&el.type==='file')continue
            if(el.type==='file'){if(el.files.length||el.required)return false;continue}
            if(el.type==='radio'||el.type==='checkbox'){if(el.type==='checkbox'&&el.name.endsWith('[]')&&Object.hasOwn(fields,el.name))continue;if(el.checked||el.required)return false;continue}
            const key=el.id==='candidate-location'?'location':el.id
            if(key && Object.hasOwn(fields,key) && fields[key]){
              if(el.tagName==='SELECT'&&!el.multiple&&el.selectedOptions.length===1&&el.selectedOptions[0].text.trim()===fields[key])continue
              if(el.getAttribute('role')==='combobox'){
                const wrapper=el.closest('[class*="__control"], [class*="-control"]')
                const selected=wrapper?.querySelector('[class*="single-value"], [class*="singleValue"]')
                if(!el.value&&selected?.textContent.trim()===fields[key])continue
                return false
              }
              if(el.tagName!=='SELECT'&&el.value===fields[key])continue
            }
            if(el.value||el.required||el.getAttribute('aria-required')==='true'||el.isContentEditable)return false
          }
          return !f.querySelector('[aria-invalid=true], [aria-busy=true], [role=alert]:not(:empty)')
        }"""

def location_option(value,labels):
    def canonical(text):
        place=residence(text)
        if not place:return ()
        city,state,country=place
        state=re.sub(r'^state of |^estado de ', '', normalize(state))
        codes=_catalog()[3].get((country,state),())
        return normalize(city),next(iter(codes)).lower() if len(codes)==1 else state,country
    expected=canonical(value)
    matches=[label for label in labels if normalize(label)==normalize(value) or (expected and canonical(label)==expected)]
    return matches[0] if len(matches)==1 else ''

def challenge(page):
    if page.locator('input[type=password]:visible,input[autocomplete="one-time-code"]:visible').count():
        return 'Login'
    if page.locator('iframe[title*="captcha" i]:visible,iframe[title*="challenge" i]:visible,[data-sitekey]:visible').count():
        return 'CAPTCHA'
    return None

def send(page,url,fields,pdf):
    clicked=False
    try:
        if not assist.permitted(url) or page.url!=url: return REVIEW
        stop=challenge(page)
        if stop: return stop
        form=page.locator('form').filter(has=page.locator('input#first_name:visible'))
        if form.count()!=1: return REVIEW
        verified_fields=dict(fields)
        for k,v in fields.items():
            if not v: continue
            if k=='cover_letter':continue
            if re.fullmatch(r'question_\d+\[\]',k):
                for label in v.splitlines():
                    box=form.get_by_role('checkbox',name=label,exact=True)
                    if page.url!=url or box.count()!=1 or box.get_attribute('name')!=k:return REVIEW
                    box.check(timeout=2000)
                continue
            el=form.locator('textarea#cover_letter_text:visible' if k=='cover_letter_text' else f'input#{k}:visible,select#{k}:visible,textarea#{k}:visible')
            if k=='location':el=el.or_(form.locator('input#candidate-location:visible[role=combobox]'))
            if k=='phone' and not el.count(): continue
            if el.count()!=1 or page.url!=url: return REVIEW
            if el.evaluate("e=>e.tagName==='SELECT'"):
                if el.input_value() and el.locator('option:checked').inner_text().strip()!=v:return REVIEW
                if not el.input_value():el.select_option(label=v,timeout=2000)
                continue
            if el.get_attribute('role')=='combobox':
                if el.input_value():return REVIEW
                if k=='location':el.fill(v,timeout=2000)
                else:el.click(timeout=2000)
                if k=='location':
                    options=page.get_by_role('option')
                    options.first.wait_for(timeout=3500)
                    v=location_option(v,options.all_inner_texts())
                    if not v:return REVIEW
                    verified_fields[k]=v
                option=page.get_by_role('option',name=v,exact=True)
                option.first.wait_for(timeout=2000)
                if option.count()!=1 or page.url!=url:return REVIEW
                option.click(timeout=2000)
                continue
            old=el.input_value(timeout=2000)
            if old and old!=v: return REVIEW
            if not old: el.fill(v,timeout=2500)
        attach=form.locator('input#resume[type=file]')
        if page.url!=url or attach.count()!=1 or attach.input_value(): return REVIEW
        stop=challenge(page)
        if stop: return stop
        attach.set_input_files(dict(name='curriculo.pdf',mimeType='application/pdf',buffer=pdf),timeout=4000)
        if fields.get('cover_letter'):
            if page.url!=url or challenge(page):return REVIEW
            letter=form.locator('input#cover_letter[type=file]')
            if letter.count()!=1 or letter.input_value():return REVIEW
            raw=pdf_bytes(fields['cover_letter'])
            letter.set_input_files(dict(name='carta.pdf',mimeType='application/pdf',buffer=raw),timeout=4000)
            if not letter.evaluate("(e,n)=>e.files.length===1 && e.files[0].size===n",len(raw)):return REVIEW
        button=form.get_by_role('button',name=BUTTON)
        if button.count()!=1 or button.get_attribute('formaction') is not None: return REVIEW
        try: button.click(trial=True,timeout=3500)
        except BrowserTimeout: return challenge(page) or REVIEW
        stop=challenge(page)
        if stop: return stop
        if page.url!=url or page.get_by_text(DONE).count(): return REVIEW
        # Don't submit unknown answers, preselected consent or invalid controls.
        ready=form.evaluate(READY,verified_fields)
        if not ready or page.url!=url or challenge(page): return REVIEW
        if not attach.count() or not attach.evaluate("(e,n)=>e.files.length===1 && e.files[0].size===n",len(pdf)): return REVIEW
        clicked=True
        button.click(timeout=4000)
        page.get_by_text(DONE).first.wait_for(state='visible',timeout=12000)
        if page.url.split('?')[0].rstrip('/') not in (url.split('?')[0].rstrip('/'),url.split('?')[0].rstrip('/')+'/confirmation'):
            return PENDING
        if button.is_visible(): return PENDING
        return SUCCESS
    except Exception:
        return PENDING if clicked else REVIEW

def run(folder,url,fields,pdf):
    if assist.BROWSER=='Firefox':
        import firefox_agent
        return firefox_agent.run(folder,url,fields,pdf)
    page=assist.open_page(folder,url)
    return send(page,url,fields,pdf)
