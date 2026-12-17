"""User-directed filling of visible, labelled application fields on other job sites."""
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
import re,uuid
import assist,profile_answers,personal,facts

# Only visible empty application fields. No page data about logins or existing field values is returned.
SCRIPT=r"""({expected,change})=>{
 if(location.href!==expected)return null
 const shown=e=>e.getClientRects().length&&getComputedStyle(e).visibility==='visible'&&getComputedStyle(e).display!=='none'
 if([...document.querySelectorAll('input[type=password],input[autocomplete="one-time-code"],iframe[title*="captcha" i],iframe[title*="challenge" i],[data-sitekey]')].some(shown))return null
 const items=[]
 for(const [i,el] of Array.from(document.querySelectorAll('input,select,textarea')).entries()){
  if(!shown(el)||el.disabled||el.readOnly||!['text','email','tel','url','textarea','select-one','number'].includes(el.type)||el.value)continue
  const copy=el.labels?.[0]?.cloneNode(true)
  copy?.querySelectorAll('input,select,textarea,button,script,style').forEach(node=>node.remove())
  const label=(copy?.textContent?.trim()||el.getAttribute('aria-label')||el.placeholder||'').trim().replace(/\s+/g,' ')
  if(!label||label.length>350)continue
  const choices=el.options?Array.from(el.options).filter(x=>!x.disabled&&x.value).map(x=>x.text.trim()):[]
  if(change){
   if(i!==change.i)continue
   if(location.href!==change.url||label!==change.label||change.type!==el.type||el.value)return false
   if(el.options){
    const match=Array.from(el.options).filter(x=>x.text.trim()===change.answer&&!x.disabled)
    if(match.length!==1)return false
    el.value=match[0].value
   }else{
    const proto=el.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype
    Object.getOwnPropertyDescriptor(proto,'value').set.call(el,change.answer)
   }
   el.dispatchEvent(new Event('input',{bubbles:true}))
   el.dispatchEvent(new Event('change',{bubbles:true}))
   return el.options?el.selectedOptions[0]?.text.trim()===change.answer:el.value===change.answer
  }
  if(choices.length<=400)items.push({i,label,choices,type:el.type})
  if(items.length>=100)break
 }
 return change?false:items
}"""
page=None
review=None
navigation=None
MAX_HOPS=12
UNKNOWN='Assisted form filling is unavailable for this destination. Continue manually in the browser.'
VERIFICATION='Check whether the page has changed or requires sign-in or verification.'

PORTALS={
    'blank':'','linkedin':'https://www.linkedin.com/jobs/','indeed':'https://br.indeed.com/',
    'gupy':'https://portal.gupy.io/'
}


def public_url(url):
    """Keep public job IDs and drop session query parameters and fragments."""
    if len(url)>2048 or any(character.isspace() or ord(character)<32 for character in url) or '\\' in url:
        return None
    try:
        u=urlsplit(url)
        if u.scheme!='https' or not u.hostname or u.username is not None or u.port not in (None,443):
            return None
    except ValueError:
        return None
    keys=set()
    if u.hostname in ('www.linkedin.com','linkedin.com'):
        keys={'currentJobId'}
    elif u.hostname in ('indeed.com','www.indeed.com','br.indeed.com'):
        keys={'jk','vjk'}
    elif u.hostname in ('job-boards.greenhouse.io','boards.greenhouse.io'):
        keys={'gh_jid'}
    query=[(key,value) for key,value in parse_qsl(u.query)
           if key in keys and re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',value)]
    return urlunsplit(('https',u.hostname,u.path,urlencode(query),''))


class Navigation:
    def __init__(self, root, handles=()):
        self.active=root
        self.handles=set(handles)
        self.urls=[]
        self.last=''
        self.version=0
        self.message=''

    def observe(self, url):
        if self.message or not url or url==self.last or url=='about:blank':
            return
        self.last=url
        self.version+=1
        public=public_url(url)
        if not public:
            self.message='The tab navigated away from HTTPS. Open the job in a new assistant browser session.'
        elif self.urls and public==self.urls[-1]:
            return
        elif public in self.urls:
            self.message='The tab returned to a previous address. Open the job in a new assistant browser session.'
        elif len(self.urls)>=MAX_HOPS:
            self.message='Redirect limit reached. Open the job in a new assistant browser session.'
        else:
            self.urls.append(public)

    def watch(self, tab):
        def navigated(frame):
            if tab is self.active and frame==tab.main_frame:
                if frame.url==self.last:
                    self.version+=1
                self.observe(frame.url)

        def opened(child):
            if tab is self.active and not self.message:
                self.active=child
                self.version+=1
                self.watch(child)

        def requested(request):
            if tab is not self.active or not request.is_navigation_request():
                return
            try:
                frame=request.frame
            except Exception:
                # A navigation request can arrive before its popup frame exists.
                return
            if frame==tab.main_frame and request.redirected_from:
                self.observe(request.redirected_from.url)
                self.observe(request.url)

        tab.on('request',requested)
        tab.on('framenavigated',navigated)
        tab.on('popup',opened)
        self.observe(tab.url)

    def current(self):
        if isinstance(self.active,tuple):
            driver,handle=self.active
            handles=set(driver.window_handles)
            opened=handles-self.handles
            self.handles=handles
            if len(opened)>1:
                self.message='Several tabs opened. Import the public job link manually.'
            elif opened:
                handle=next(iter(opened))
                self.active=(driver,handle)
                self.version+=1
            if handle not in handles:
                raise ValueError('The assistant browser tab was closed.')
            driver.switch_to.window(handle)
            url=driver.current_url
        else:
            if self.active.is_closed():
                raise ValueError('The assistant browser tab was closed.')
            url=self.active.url
        self.observe(url)
        return url

    def evaluate(self, script, argument=None):
        if isinstance(self.active,tuple):
            driver,_=self.active
            return driver.execute_script('return ('+script+')(arguments[0])',argument)
        return self.active.evaluate(script,argument)


def start(folder,portal='blank',url=None):
    global page,review,navigation
    target=url if url is not None else PORTALS[portal]
    page=review=navigation=None
    if assist.BROWSER=='Firefox':
        import firefox_agent as ff
        if ff.driver is not None:
            try:
                ff.driver.switch_to.new_window('tab')
            except Exception:
                ff.driver=None
        if ff.driver is None:
            ff.driver=ff.start(folder)
        page=(ff.driver,ff.driver.current_window_handle)
        navigation=Navigation(page,ff.driver.window_handles)
    elif assist.BROWSER in ('Chrome','Edge'):
        page=assist.new_tab(folder)
        navigation=Navigation(page)
        navigation.watch(page)
    else:
        raise ValueError('This browser does not support assisted form filling.')
    if target:
        navigation.observe(target)
        if isinstance(page,tuple):
            page[0].get(target)
        else:
            page.goto(target,wait_until='domcontentloaded')
        navigation.current()
    return True


def route():
    if navigation is None:
        return []
    current=navigation.current()
    if navigation.message or not public_url(current):
        return []
    return list(navigation.urls)


def interact(change=None, expected=None):
    if navigation is None:
        raise ValueError('Open an assistant browser tab first.')
    current=navigation.current()
    if navigation.message:
        raise ValueError(navigation.message)
    version=navigation.version
    if expected is not None and expected!=(version,current):
        raise ValueError('The page changed. Scan the fields again.')
    if not public_url(current):
        raise ValueError(UNKNOWN)

    import destinations
    import routing
    if destinations.identify(current):
        def evaluate(script):
            return navigation.evaluate(
                '(expected)=>location.href===expected ? ('+script+')() : null',current
            )
        info=destinations.inspect_page(current,evaluate)
        if not info or not info['allow_fill']:
            if info and info.get('stage') and change is None and navigation.current()==current:
                return (version,current),[],info
            raise ValueError((info or {}).get('message') or UNKNOWN)
        message=info['message']
    elif routing.greenhouse(current):
        message=''
    else:
        raise ValueError(UNKNOWN)
    if navigation.current()!=current or navigation.version!=version:
        raise ValueError('The page changed. Scan the fields again.')
    data=navigation.evaluate(SCRIPT,dict(expected=current,change=change))
    if data is None:
        raise ValueError(VERIFICATION)
    return (version,current),data,message


def proposals(rows,p,missing=None):
    if not p.get('verified'):return []
    result=[]
    previous=[]
    for row in rows:
        label=row['label']
        q=dict(label=label,manual=False,kind='multi_value_single_select' if row['type']=='select-one' else 'input_text',options=row['choices'])
        facts.link_permit(q,previous)
        previous.append(q)
        if re.search('salary|salario|compensation|remuneracao|password|senha|consent|accept|declaro|declare|cpf|disability|deficiencia|nationality|nacionalidade',facts.label(label)):continue
        if personal.key(q) or profile_answers.discovery(label):continue
        answer=profile_answers.from_profile(q,p) or facts.recall(q,p) or profile_answers.resume_answer(q,p)
        if not answer and missing is not None:
            key=facts.reusable_key(q)
            if (key in facts.DEFS and key not in ('support_exp','front_exp','english_meeting','manager')
                    or key in ('home_location','node_years') or key in facts.get_values(p)):
                missing[key]=[label,'duration' if key.startswith('time_') else (row['choices'] or 'text')]
        if not answer or (row['type']=='select-one' and answer not in row['choices']):continue
        if row['type']=='number' and not re.fullmatch(r'\d+',answer):continue
        result.append(dict(i=row['i'],type=row['type'],label=label,answer=answer))
    return result

def scan(p):
    global review
    review=None
    try:
        state,rows,message=interact()
    except ValueError as error:
        return dict(token=None,host='',items=[],total=0,missing={},message=str(error))
    missing={}
    if isinstance(message,dict):
        import destinations
        return dict(token=None,host=urlsplit(state[1]).hostname,items=[],total=0,missing={},
                    message=message['message'],stage=message['stage'],ref=':'.join(destinations.identify(state[1])))
    results=proposals(rows,p,missing)
    token=uuid.uuid4().hex
    review=(token,state,results)
    return dict(token=token,host=urlsplit(state[1]).hostname,items=results,total=len(rows),
                missing=missing,message=message)


def fill(token,indices,p):
    global review
    if not review or review[0]!=token:
        raise ValueError('Scan the fields again.')
    _,state,items=review
    review=None
    _,rows,_=interact(expected=state)
    if proposals(rows,p)!=items:
        raise ValueError('The fields changed. Scan again.')
    count=0
    for item in items:
        if item['i'] not in indices:
            continue
        _,ok,_=interact(dict(item,url=state[1]),expected=state)
        if not ok:
            break
        count+=1
    return count
