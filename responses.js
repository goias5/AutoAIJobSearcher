const responseSources={pessoal:'Complete in profile',protegido:'Protected profile',perfil:'From profile',curriculo:'From resume',salva:'Saved answer',memoria:'Reused from profile',site:'On site',busca:'AI search',declaracao:'Based on declaration',revisar:'Review options'}
responseSources.contato='Automatic answer'
function profileResidence(q){return residenceFacts.includes(q.fact)||q.fact==='home_location'}
function automaticAnswer(q){return q.source==='contato'||(q.source==='perfil'&&profileResidence(q))}
function questionState(q){
 if(q.privateKey)return q.value?'answered':'pending'
 return q.manual||q.source==='site'?'manual':!q.value?'pending':'answered'
}
function renderQuestion(q){
 const v=q.value||'', state=questionState(q), name=esc(q.code)
 const multi=q.kind==='multi_value_multi_select'&&q.options.length
 let field=''
 if(q.privateKey)field='<button type="button" data-private="'+q.privateKey+'" onclick="openPersonal(this.dataset.private)">'+(v||q.privateKey==='disability'?'Review':'Enter')+' '+esc(privateNames[q.privateKey])+' in profile</button>'
 else if(automaticAnswer(q))field='<textarea readonly aria-label="'+esc(q.label)+'">'+esc(v)+'</textarea>'
 else if(q.duration)field=durationField(q)
 else if(q.manual||q.source==='site')field='<small>Preencha no site da empresa.</small>'
 else if(multi){
  field=q.options.map(o=>'<label class="checkLine"><input type="checkbox" name="'+name+'" value="'+esc(o)+'" '+(v.split('\n').includes(o)?'checked':'')+'>'+esc(o)+'</label>').join('')
 }else if(q.options.length){
  field='<select name="'+name+'" aria-label="'+esc(q.label)+'"><option value="">Select an answer</option>'+q.options.map(o=>'<option '+(v===o?'selected':'')+'>'+esc(o)+'</option>').join('')+'</select>'
 }else field='<textarea maxlength="2000" name="'+name+'" aria-label="'+esc(q.label)+'" placeholder="Enter your answer">'+esc(v)+'</textarea>'
 if(q.source==='salva')field+='<button type="button" onclick="clearAnswer(this)">Remove specific answer</button>'
 if(v&&!q.manual&&!q.privateKey)field+='<button type="button" onclick="copyAnswer(this)">Copy answer</button>'
 let note=''
 const profileLink=(text,key=q.fact)=>'<button type="button" onclick="goCommon(this)" data-fact="'+esc(key)+'">'+text+'</button>'
 if(educationFacts.includes(q.fact))note=profileLink('Review education and links')
 else if(profileResidence(q)&&!v)note=profileLink('Enter your residence in My profile')
 else if(['english_talk','english_team'].includes(q.fact))note=profileLink('Review English proficiency')+' You can adjust this answer for the employer.'
 else if(q.fact==='english_meeting')note='Confirm whether you are comfortable leading meetings in this context.'
 else if(permitFacts.includes(q.fact))note=profileLink('Review work authorization','home_permit')
 else if(q.fact==='node_years')note=profileLink('Review time spent practicing')
 else if(!v&&q.fact?.startsWith('learned_'))note='The first compatible answer can be reused for equivalent questions.'
 if(q.source==='curriculo')note='This answer uses information from your resume. You can adjust it for this employer.'
 if(q.privateKey&&!q.value)note=q.privateKey==='disability'?'If your profile answer does not cover this question, answer it directly on the company site.':'If the options do not match your profile, review the question on the company site.'
 if(q.declaration==='declaration')note='This declaration applies to this job only. Read all options. Select no conflict only if it is true. Confirm the declaration on the company site.'
 if(q.declaration==='details')note='If there is no conflict, the app uses “Not applicable” after you confirm the matching option. Review it on the company site.'
 if(q.source==='busca')note='The app found this job through public search. The employer offers no specific option for AI.'
 return '<section class="answerRow" data-filter="'+(q.privateKey?'personal':q.duration?'duration':multi?'checks':'')+'" data-state="'+state+'" data-code="'+name+'" data-kind="'+esc(q.declaration||'')+'" data-depends="'+esc(q.depends||'')+'"><small class="tag">'+esc(q.company)+' · '+esc(q.scope||q.count+' job(s)')+' · '+(responseSources[q.source]||'Unanswered')+'</small><p>'+esc(q.label)+'</p>'+(note?'<small class="note">'+note+'</small>':'')+field+'</section>'
}
function questions(job=null){
 const modal=$('questions')
 const items=job?job.questions:d.questions.slice().sort((a,b)=>Number(a.manual)-Number(b.manual)||b.count-a.count)
 $('scope').textContent=job?job.title:'Answer center'
 $('questionStatus').value='pending'
 $('questionList').innerHTML=items.map(renderQuestion).join('')
 $('filterQ').value=''
 filterQuestions()
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
function inlineQuestions(j){
 if(!j.blocks.length)return ''
 let editable=false
 const rows=j.blocks.map(block=>{
  const q=j.questions.find(item=>block.endsWith(' · '+item.label))
  if(q){
   editable ||= questionState(q)!=='manual'&&!q.privateKey&&!automaticAnswer(q)
   return '<div class="pendingItem">'+renderQuestion(q)+(q.value&&!q.canFill?'<small>Use this answer on the company’s form.</small>':'')+'</div>'
  }
  const action={
   'Confirm your profile information':'<button type="button" onclick="openProfile()">Open My profile</button>',
   'Attach your resume':'<button type="button" onclick="openProfile()">Open My profile</button>',
   'Complete your contact details':'<button type="button" onclick="openProfile()">Open My profile</button>',
   'Refresh jobs to check the form':'<button type="button" onclick="document.getElementById(\'sync\').click()">Refresh jobs</button>'
  }[block]||''
  return '<div class="pendingItem"><p>'+esc(block)+'</p>'+action+'</div>'
 })
 return '<details open><summary>Items to review before batch submission ('+j.blocks.length+')</summary>'+
  '<form id="inlineQuestions" onsubmit="saveResponses(event)">'+rows.join('')+
  (editable?'<div class="answerBar"><button class="go">Save answers for this job</button></div>':'')+'</form></details>'
}
function answerValue(row){
 const controls=[...row.querySelectorAll('[name]')]
 return controls[0]?.type==='checkbox'?controls.filter(x=>x.checked).map(x=>x.value).join('\n'):controls[0]?.value||''
}
async function copyAnswer(b){
 const row=b.closest('section')
 await navigator.clipboard.writeText(row.querySelector('textarea[readonly]')?.value??answerValue(row))
 b.textContent='Copied'
}
function clearAnswer(b){
 const row=b.closest('section')
 for(const el of row.querySelectorAll('[name]')){if(el.type==='checkbox')el.checked=false;else el.value=''}
 row.dataset.dirty='1';b.disabled=true;b.textContent='Removal pending'
}
function isNone(v){return /^(i have nothing to declare|não tenho nada a declarar|none of the above|nenhuma das anteriores)\.?$/i.test(v.trim())}
function edited(event){
 const row=event.target.closest('.answerRow')
 if(!row||!event.target.name)return
 row.dataset.dirty='1'
 const input=event.target
 if(input.type==='checkbox'&&input.checked){
  for(const el of row.querySelectorAll('input'))if(el!==input&&(isNone(el.value)||isNone(input.value)))el.checked=false
 }
 if(row.dataset.kind==='declaration'){
  const details=input.form.querySelector('[data-depends="'+row.dataset.code+'"]')
  if(details){
   const inactive=isNone(answerValue(row))
   details.hidden=inactive
   details.dataset.skip=inactive?'1':''
  }
 }
}
for(const event of ['input','change'])document.addEventListener(event,edited)
function filterQuestions(){
 let n=0
 const state=$('questionStatus').value
 for(let el of $('questionList').children){
  el.hidden=el.dataset.skip==='1'||(state!=='all'&&el.dataset.state!==state&&el.dataset.filter!==state)||!el.textContent.toLowerCase().includes($('filterQ').value.toLowerCase())
  if(!el.hidden)n++
 }
 $('questionCount').textContent=n?n+' question(s) in this list':'No questions match this selection.'
}
async function saveResponses(e){
 e.preventDefault()
 const form=e.target,values={}
 for(const row of form.querySelectorAll('.answerRow[data-dirty="1"]')){
  if(!row.dataset.skip)values[row.dataset.code]=answerValue(row)
 }
 if(!Object.keys(values).length)return
 const b=form.querySelector('button.go')
 b.disabled=true
 try{
  await api('answers',values)
  if(form.id==='responses')$('questions').close()
  await load()
 }finally{b.disabled=false}
}
$('responses').onsubmit=saveResponses
function openEmployment(){
 openProfile()
 goProfile(document.querySelector('[data-dest="employmentSection"]'))
}
function updateEmployment(){
 const f=$('prefs').elements
 const inactive=f.employment.value==='unemployed'
 $('employerBlock').hidden=inactive
 $('variableBlock').hidden=inactive||f.variable_pay.value!=='yes'
 f.current_pay.required=!inactive&&f.share_pay.checked
 f.current_pay.disabled=inactive
}
