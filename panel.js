function ready(j){
 return d.browser&&!j.locked&&j.key.startsWith('gh:')&&j.available&&['Nova','Salva','Revisada'].includes(j.status)&&!j.blocks.length&&!j.unknown.length
}
function overview(){
 let count=d.jobs.filter(ready).length
 $('batch').textContent='Review batch ('+count+')'
 $('rank').hidden=!d.ai
 const active=d.jobs.filter(j=>j.available).length, pending=d.questions.filter(x=>questionState(x)==='pending').length
 $('message').textContent=d.jobs.length?
   active+(active===1?' open job':' open jobs')+' · '+pending+(pending===1?' unanswered question':' unanswered questions'):
   'Organize your job search and track each application.'
 $('batch').title='Review ready applications before authorizing submission.'
 $('pdfstate').textContent=d.pdf?'Resume saved · '+Math.ceil(d.pdf.size/1024)+' KB':'Upload your resume PDF'
 $('download').hidden=!d.pdf
}
async function analyze(){
 const b=$('rank');b.disabled=true;b.textContent='Reordenando…'
 try{await api('rank',{});await load()}finally{b.disabled=false;b.textContent='Reordenar com IA local'}
}
let batchStop=false
async function reviewBatch(){
 const list=d.jobs.filter(ready).map(j=>({...j})),p=d.p
 const fields={first_name:p.name.trim().split(/\s+/)[0],last_name:p.surname,email:p.email,phone:p.phone}
 const hash=d.pdf?.hash
 for(const j of list){
  const letter=await api('job/'+j.id)
  if(j.cover_required&&!letter.draft)return alert('Review the required cover letter for '+j.title)
  if(letter.cover&&letter.draft){
   j.extra={...j.extra,[letter.cover]:letter.draft}
   j.labels={...j.labels,[letter.cover]:letterNotice(letter)}
  }
 }
 $('goBatch').hidden=!list.length
 $('batchInfo').textContent=list.length?'Este lote usa o currículo salvo e inclui todas as vagas prontas, inclusive fora da aba atual. Confira os destinos e autorize apenas onde o site permite automação.\n\n'+Object.values(fields).join(' · ')+'\n\n'+list.map(j=>j.title+'\n'+j.url+'\n'+Object.entries(j.extra).map(([k,v])=>j.labels[k]+' — '+v).join('\n')).join('\n\n'):'Nenhuma vaga pronta. Confira as pendências no painel.'
 const allow=$('batchAllow'), send=$('goBatch'), resultCount=$('batchResult')
 $('batchConsent').hidden=!list.length
 allow.checked=allow.disabled=false
 send.disabled=true
 resultCount.hidden=true
 $('progress').textContent=''
 privateConsent('multi',list)
 const protectedAllow=$('multiAllow')
 allow.onchange=protectedAllow.onchange=()=>{
  send.disabled=!allow.checked||(!$('multiConsent').hidden&&!protectedAllow.checked)
 }
 $('batchModal').showModal()
 send.onclick=async()=>{
  if(!allow.checked)return
  for(const j of list)personalVersion('multi',j)
  batchStop=false
  send.disabled=allow.disabled=protectedAllow.disabled=true
  let confirmed=0
  $('finishBatch').textContent='Stop after current application'
  $('batchModal').oncancel=e=>{e.preventDefault();batchStop=true}
  try{
   for(const j of list){
    if(batchStop)break
    $('progress').textContent+=j.title+' · '
    try{
     const result=await api('submit/'+j.id,{url:j.url,fields:{...fields,...j.extra},digest:hash,protected_version:personalVersion('multi',j),batch:true,confirm:true})
     if(result==='Enviada')confirmed++
     $('progress').textContent+=uiLabel(result)+'\n'
    }catch(e){$('progress').textContent+=e.message+'\n';continue}
   }
  }finally{
   resultCount.textContent='Envios confirmados: '+confirmed+' de '+list.length
   resultCount.hidden=false
   $('batchConsent').hidden=true
   allow.disabled=protectedAllow.disabled=false
   send.hidden=true;$('finishBatch').textContent='Close';$('batchModal').oncancel=null;await load()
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
