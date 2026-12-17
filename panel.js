const batchStatuses=['Nova','Salva','Revisada']
function batchProblems(j){
 const issues=[]
 if(j.locked)issues.push('Submission already recorded or uncertain. Check the receipt.')
 if(!batchStatuses.includes(j.status))issues.push('Status · '+uiLabel(j.status))
 if(!j.available)issues.push('Unavailable for this batch. Check the listing and refresh jobs.')
 if(!d.browser&&j.key.startsWith('gh:'))issues.push('No supported browser detected. Open the destination to apply manually.')
 return [...new Set([...issues,...j.reasons,...j.unknown,...j.blocks].map(uiLabel))]
}
function canReviewContract(j){
 return !!j.contract_review&&j.unknown.length===1&&!j.blocks.length&&batchProblems(j).length===1
}
function ready(j){
 return j.key.startsWith('gh:')&&!batchProblems(j).length
}
function needsReview(j){
 return batchStatuses.includes(j.status)&&!ready(j)
}
function batchNotice(j){
 if(['Login','CAPTCHA','Completar no navegador'].includes(j.status))return '<p class="note">Complete the required step in the browser. If you already applied, record the submission below. This job is excluded from automatic submission.</p>'
 if(!needsReview(j))return ''
 const issues=batchProblems(j).filter(x=>!j.key.startsWith('gh:')||j.locked||j.gap||!j.blocks.includes(x))
 if(canReviewContract(j))issues.push('Open Auto-apply to accept an unspecified contract for this job only, or review Contract types in My profile.')
 else if(j.unknown.length)issues.push('Check your filters in My profile or apply on the company site.')
 return issues.length?'<p class="note"><b>Excluded from automatic submission</b><br>'+issues.map(esc).join('<br>')+'</p>':''
}
function overview(){
 $('rank').hidden=!d.ai
 const active=d.jobs.filter(j=>j.available).length, pending=d.questions.filter(x=>questionState(x)==='pending').length
 $('message').textContent=d.jobs.length?
   active+(active===1?' open job':' open jobs')+' · '+pending+(pending===1?' unanswered question':' unanswered questions'):
   'Organize your job search and track each application.'
 $('batch').title='Review all jobs in this filtered list. The number shows how many are ready.'
 $('pdfstate').textContent=d.pdf?'Resume saved · '+Math.ceil(d.pdf.size/1024)+' KB':'Upload your resume PDF'
 $('download').hidden=!d.pdf
}
async function analyze(){
 const b=$('rank');b.disabled=true;b.textContent='Reordenando…'
 try{await api('rank',{});await load()}finally{b.disabled=false;b.textContent='Reordenar com IA local'}
}
async function reviewBatch(){
 const modal=$('batchModal'),send=$('goBatch'),finish=$('finishBatch'),result=$('batchResult')
 const allow=$('batchAllow'),protectedAllow=$('multiAllow'),issues=$('batchIssues')
 const rows=visible.map(j=>({...j,problems:batchProblems(j)})),p=d.p
 const fields={first_name:p.name.trim().split(/\s+/)[0],last_name:p.surname,email:p.email,phone:p.phone}
 const hash=d.pdf?.hash,version=d.protectedVersion
 const candidates=[]
 let list=[],stop=false
 $('batchReview').hidden=false
 $('batchSummary').textContent='Checking '+rows.length+' jobs…'
 issues.replaceChildren()
 $('batchInfo').textContent=$('progress').textContent=''
 send.hidden=result.hidden=$('batchConsent').hidden=$('multiConsent').hidden=true
 allow.disabled=protectedAllow.disabled=false
 finish.textContent='Close'
 finish.onclick=()=>modal.close()
 modal.oncancel=null
 modal.showModal()
 modal.scrollTop=0
 const run=Symbol()
 modal.review=run
 for(const j of rows){
  j.optional=canReviewContract(j)
  if(j.problems.length&&!j.optional)continue
  try{
   if(j.cover||j.cover_required){
    const letter=await api('job/'+j.id)
    if(!modal.open||modal.review!==run)return
    if(j.cover_required&&!letter.draft)throw Error('Review the required cover letter in My profile.')
    if(letter.cover&&letter.draft){
     j.extra={...j.extra,[letter.cover]:letter.draft}
     j.labels={...j.labels,[letter.cover]:letterNotice(letter)}
    }
   }
   candidates.push(j)
  }catch(e){j.optional=false;j.problems.push(e.message)}
 }
 function preview(){
  list=candidates.filter(j=>!j.optional||j.accepted)
  const count=list.length
  $('batchSummary').textContent=!rows.length?'No jobs in this view. Clear the search, switch tabs or refresh jobs.':
   (count?'After you confirm, the assistant will automatically apply to all '+count+' jobs listed in the preview, in order. Keep this window open. ':'No jobs ready for automatic submission. Review each reason below. ')+
   (rows.length-count)+' of '+rows.length+' jobs in this view will be skipped.'
  $('batchInfo').textContent=count?'Submission preview · Saved resume · '+Object.values(fields).join(' · ')+'\n\n'+list.map((j,i)=>
   (i+1)+'. '+j.company+' · '+j.title+'\n'+j.url+(j.accepted?'\nUnspecified contract accepted for this application.':'')+'\n'+
   Object.entries(j.extra).map(([k,v])=>(j.labels[k]||k)+' — '+v).join('\n')).join('\n\n'):''
  send.hidden=$('batchConsent').hidden=!count
  send.textContent='Start applications ('+count+')'
  allow.checked=false
  privateConsent('multi',list)
  send.disabled=true
 }
 for(const j of rows.filter(j=>j.problems.length)){
  const row=document.createElement('div')
  row.innerHTML='<b>'+esc(j.company+' · '+j.title)+'</b><br>'+j.problems.map(esc).join('<br>')+'<br><button>View job</button>'
  row.querySelector('button').onclick=()=>{
   modal.close()
   show(j.id,true)
   $('b'+j.id)?.scrollIntoView({block:'nearest'})
  }
  if(j.optional){
   const label=document.createElement('label')
   label.innerHTML='<input type="checkbox"> Include this job even though the contract type is unspecified.'
   label.onchange=e=>{j.accepted=e.target.checked;preview()}
   row.append(label)
  }
  issues.append(row)
 }
 preview()
 allow.onchange=protectedAllow.onchange=()=>{
  send.disabled=!allow.checked||(!$('multiConsent').hidden&&!protectedAllow.checked)
 }
 send.onclick=async()=>{
  if(send.disabled||!allow.checked||!list.length)return
  if(version!==d.protectedVersion)return alert('Protected data changed. Close and review the batch again.')
  for(const j of list)personalVersion('multi',j)
  send.disabled=send.hidden=$('batchReview').hidden=true
  $('batch').disabled=true
  result.hidden=false
  modal.scrollTop=0
  let confirmed=0,attempted=0
  finish.textContent='Stop after current application'
  finish.onclick=()=>{stop=true;finish.textContent='Stopping after this application…'}
  modal.oncancel=e=>{e.preventDefault();finish.click()}
  try{
   for(const j of list){
    if(stop)break
    const title=(++attempted)+' / '+list.length+' · '+j.company+' · '+j.title
    result.textContent='Applying · '+title
    let outcome
    try{
     const status=await api('submit/'+j.id,{url:j.url,fields:{...fields,...j.extra},digest:hash,protected_version:j.protected.length?version:'',accepted_contract_review:j.accepted?j.contract_review:'',batch:true,confirm:true})
     if(status==='Enviada')confirmed++
     outcome=uiLabel(status)
    }catch(e){outcome=e.message}
    $('progress').textContent+=title+' — '+outcome+'\n'
    $('progress').scrollTop=$('progress').scrollHeight
   }
  }finally{
   result.textContent='Confirmed applications: '+confirmed+' of '+list.length+(attempted<list.length?' · Stopped with '+(list.length-attempted)+' remaining.':'')
   finish.textContent='Close'
   finish.onclick=()=>modal.close()
   modal.oncancel=null
   try{await load()}finally{$('batch').disabled=false}
  }
 }
}
function letterNotice(a){
 if(!a.cover)return 'Automatic submission will proceed without a cover letter because no compatible field was found.'
 if(!a.draft)return 'No cover letter is ready. Review your profile preferences and skills.'
 return a.cover==='cover_letter'?'Automatic submission attaches the cover letter as a PDF (carta.pdf).':'Automatic submission enters the cover letter in the text field.'
}
function updateLetterMode(){
 const mode=$('prefs').elements.letter_mode.value
 $('manualLetter').hidden=mode!=='fixed'
 $('prefs').elements.summary.required=mode==='fixed'
 $('letterHint').textContent=mode==='auto'?'Local AI matches the job description to your confirmed skills. Review the letter before submission. It accompanies the resume when the site supports it. Your saved letter stays available.':mode==='fixed'?'The text below is used for every cover letter.':'Jobs that require a cover letter will need review.'
}

function showEmpty(){
 let title,hint,label,act
 if(q){
  title='No search results'
  hint='Try another job title, company, location, or job site.'
  label='Clear search'
  act=()=>{q=$('q').value='';render();$('q').focus()}
 }else if(!d.jobs.length&&!d.p.verified&&tab===0){
  title='Start with your profile'
  hint='Add your resume and choose which roles and locations to search.'
  label='Set up my profile'
  act=openProfile
 }else{
  [title,hint]=[
   ['No jobs to review','Check the companies in your profile or import a link under Job sites.'],
   ['No saved jobs','Previously saved jobs appear here.'],
   ['No action needed','Jobs that require a browser action or submission check appear here.'],
   ['No recorded submissions','Track your submissions and employer responses here.'],
   ['No open jobs','Refresh the listings or update your profile preferences.']
  ][tab]
  const available=tab!==4&&d.jobs.some(j=>j.available)
  label=available?'View open jobs':'Update my profile'
  act=available?()=>changeTab(4):openProfile
 }
 $('emptyTitle').textContent=title
 $('emptyHint').textContent=hint
 $('emptyAction').textContent=label
 $('emptyAction').onclick=act
}
