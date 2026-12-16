"""Preenchimento limitado à página pública escolhida pelo candidato."""
import winreg

def identify(progid):
    value=progid.lower()
    if value.startswith('firefoxurl'): return 'Firefox'
    if value.startswith('chromehtml'): return 'Chrome'
    if value.startswith('msedgehtm'): return 'Edge'
    return ''

def default_browser():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice') as key:
            return identify(winreg.QueryValueEx(key,'ProgId')[0])
    except OSError: return ''

BROWSER=default_browser()
PROFILE=BROWSER.lower()
OPTIONS=dict(channel='chrome' if BROWSER=='Chrome' else 'msedge')

from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright

worker=ThreadPoolExecutor(max_workers=1)
engine=None
browser=None

def permitted(url):
    from routing import greenhouse
    return bool(greenhouse(url) and urlsplit(url).netloc=='job-boards.greenhouse.io')

def inspect_form(page,url,fields):
    if page.url!=url or not permitted(url): return 'Endereço mudou. Confira a página manualmente.'
    if page.locator('input[type=password]:visible').count(): return 'Login'
    if page.locator('iframe[title*="captcha" i]:visible,iframe[title*="challenge" i]:visible,[data-sitekey]:visible').count():
        return 'CAPTCHA'
    count=0
    for key,value in fields.items():
        if not value or page.url!=url: continue
        el=page.locator(f'input#{key}:visible:not([disabled]):not([readonly])')
        if el.count()==1 and not el.input_value(timeout=1500):
            el.fill(value,timeout=2000)
            count+=1
    return f'{count} campo(s) preenchido(s). Confira o formulário e conclua no navegador.'

def new_tab(folder):
    global engine,browser
    if BROWSER not in ("Chrome","Edge"): raise ValueError()
    if engine is None: engine=sync_playwright().start()
    if browser is None or (browser.browser and not browser.browser.is_connected()):
        browser=engine.chromium.launch_persistent_context(str(folder),headless=False,**OPTIONS)
    try: page=browser.new_page()
    except Exception:
        browser=None
        raise
    return page

def open_page(folder,url):
    if not permitted(url):raise ValueError()
    page=new_tab(folder)
    page.goto(url,wait_until='domcontentloaded',timeout=30000)
    try: page.locator('input#first_name:visible').first.wait_for(timeout=4500)
    except Exception: pass
    return page

def open_form(folder,url,fields):
    if BROWSER=='Firefox':
        import firefox_agent
        return firefox_agent.run(folder,url,fields)
    return inspect_form(open_page(folder,url),url,fields)
