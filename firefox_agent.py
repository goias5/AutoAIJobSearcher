"""Firefox instalado, usando somente o perfil de automação do aplicativo."""
import os
import re
import tempfile
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, WebDriverException, StaleElementReferenceException
import assist

driver=None

def start(folder,headless=False):
    os.environ.setdefault('SE_AVOID_STATS','true')
    folder.mkdir(parents=True,exist_ok=True)
    opts=webdriver.FirefoxOptions()
    opts.add_argument('-profile')
    opts.add_argument(str(folder.resolve()))
    if headless: opts.add_argument('-headless')
    instance=webdriver.Firefox(options=opts)
    instance.set_page_load_timeout(35)
    return instance

def visible(root,css):
    return [e for e in root.find_elements('css selector',css) if e.is_displayed()]

def stop(d):
    if visible(d,'input[type=password],input[autocomplete="one-time-code"]'): return 'Login'
    if visible(d,'iframe[title*="captcha" i],iframe[title*="challenge" i],[data-sitekey]'): return 'CAPTCHA'

def open_job(folder,url):
    global driver
    if not assist.permitted(url): raise ValueError()
    if driver is not None:
        try: driver.switch_to.new_window('tab')
        except WebDriverException: driver=None
    if driver is None: driver=start(folder)
    driver.get(url)
    try: WebDriverWait(driver,6).until(lambda d:visible(d,'input#first_name') or stop(d))
    except TimeoutException: pass
    return driver

def handle(d,url,fields,pdf=None):
    import submission as s
    clicked=False
    upload=None
    try:
        if not assist.permitted(url) or d.current_url!=url: return s.REVIEW
        blocked=stop(d)
        if blocked: return blocked
        forms=[f for f in visible(d,'form') if visible(f,'input#first_name')]
        if len(forms)!=1: return s.REVIEW
        form=forms[0]
        count=0
        verified_fields=dict(fields)
        for key,value in fields.items():
            if not value: continue
            if key=='cover_letter':continue
            if re.fullmatch(r'question_\d+\[\]',key):
                boxes=form.find_elements('name',key)
                for label in value.splitlines():
                    matches=[b for b in boxes if b.get_attribute('type')=='checkbox' and b.accessible_name.strip()==label]
                    if len(matches)!=1 or d.current_url!=url:return s.REVIEW
                    if not matches[0].is_selected():matches[0].click()
                continue
            els=visible(form,'textarea#cover_letter_text' if key=='cover_letter_text' else 'input#'+key+',select#'+key+',textarea#'+key)
            if key=='location':els+=visible(form,'input#candidate-location[role=combobox]')
            if not els and (key=='phone' or pdf is None): continue
            if len(els)!=1 or d.current_url!=url: return s.REVIEW
            el=els[0]
            if el.tag_name=='select' and pdf is not None:
                from selenium.webdriver.support.ui import Select
                choice=Select(el)
                if el.get_property('value') and choice.first_selected_option.text.strip()!=value:return s.REVIEW
                if not el.get_property('value'):choice.select_by_visible_text(value)
                if choice.first_selected_option.text.strip()!=value:return s.REVIEW
                continue
            if el.get_attribute('role')=='combobox' and pdf is not None:
                if el.get_property('value'):return s.REVIEW
                if key=='location':el.send_keys(value)
                else:el.click()
                if key=='location':
                    candidates=WebDriverWait(d,3.5).until(lambda browser:visible(browser,'[role=option]'))
                    value=s.location_option(value,[o.text.strip() for o in candidates])
                    if not value:return s.REVIEW
                    verified_fields[key]=value
                options=WebDriverWait(d,2).until(lambda browser:[o for o in visible(browser,'[role=option]') if o.text.strip()==value])
                if len(options)!=1 or d.current_url!=url:return s.REVIEW
                options[0].click()
                continue
            old=el.get_property('value')
            if old and old!=value and pdf is not None: return s.REVIEW
            if not old and el.is_enabled() and not el.get_property('readOnly'):
                el.send_keys(value)
                count+=1
            if pdf is not None and el.get_property('value')!=value: return s.REVIEW
        if pdf is None: return f'Filled {count} field(s). Review the form in Firefox.'
        files=form.find_elements('css selector','input#resume[type=file]')
        if len(files)!=1 or files[0].get_property('value') or d.current_url!=url: return s.REVIEW
        blocked=stop(d)
        if blocked: return blocked
        upload=tempfile.TemporaryDirectory(prefix='vaga-',ignore_cleanup_errors=True)
        path=Path(upload.name)/'curriculo.pdf'
        path.write_bytes(pdf)
        files[0].send_keys(str(path))
        if fields.get('cover_letter'):
            if d.current_url!=url or stop(d):return s.REVIEW
            letter=form.find_elements('css selector','input#cover_letter[type=file]')
            if len(letter)!=1 or letter[0].get_property('value'):return s.REVIEW
            attachment=Path(upload.name)/'carta.pdf'
            attachment.write_bytes(s.pdf_bytes(fields['cover_letter']))
            letter[0].send_keys(str(attachment))
            if not d.execute_script('return arguments[0].files.length===1 && arguments[0].files[0].size===arguments[1]',letter[0],attachment.stat().st_size):return s.REVIEW
        buttons=[b for b in visible(form,'button,input[type=submit]') if s.BUTTON.fullmatch(b.text.strip() or b.get_property('value') or '')]
        if len(buttons)!=1 or not buttons[0].is_enabled(): return s.REVIEW
        button=buttons[0]
        def confirmed(browser):
            return any(s.DONE.fullmatch(e.text.strip()) for e in visible(browser,'h1,h2,h3,[role=status]'))
        if confirmed(d) or not d.execute_script('return ('+s.READY+')(arguments[0],arguments[1])',form,verified_fields): return s.REVIEW
        if not d.execute_script('return arguments[0].files.length===1 && arguments[0].files[0].size===arguments[1]',files[0],len(pdf)): return s.REVIEW
        blocked=stop(d)
        if blocked: return blocked
        if d.current_url!=url or button.get_dom_attribute('formaction'): return s.REVIEW
        clicked=True
        button.click()
        WebDriverWait(d,12,ignored_exceptions=(StaleElementReferenceException,)).until(confirmed)
        base=url.split('?')[0].rstrip('/')
        if d.current_url.split('?')[0].rstrip('/') not in (base,base+'/confirmation'): return s.PENDING
        try:
            if button.is_displayed(): return s.PENDING
        except StaleElementReferenceException: pass
        return s.SUCCESS
    except Exception:
        return s.PENDING if clicked else s.REVIEW
    finally:
        if upload: upload.cleanup()

def run(folder,url,fields,pdf=None):
    return handle(open_job(folder,url),url,fields,pdf)
