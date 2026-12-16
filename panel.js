function ready(j){
 return d.browser&&!j.locked&&j.key.startsWith('gh:')&&j.available&&['Nova','Salva','Revisada'].includes(j.status)&&!j.blocks.length&&!j.unknown.length
}
function overview(){
 let count=d.jobs.filter(ready).length
 $('batch').textContent='Aplicar nas prontas ('+count+')'
 $('rank').hidden=!d.ai
 $('message').textContent=d.jobs.filter(j=>j.available).length+' anúncios verificados na fonte · '+d.questions.filter(x=>questionState(x)==='pending').length+' perguntas sem resposta no app'
 $('pdfstate').textContent=d.pdf?'Currículo salvo · '+Math.ceil(d.pdf.size/1024)+' KB':'Envie seu currículo em PDF'
 $('download').hidden=!d.pdf
 $('resumeNote').textContent=d.pdf?'Usar o PDF do perfil ou selecionar outro arquivo abaixo.':'Escolha um PDF.'
}
async function analyze(){
 const b=$('rank');b.disabled=true;b.textContent='Analisando…'
 try{await api('rank',{});await load()}finally{b.disabled=false;b.textContent='Analisar com IA local'}
}
let batchStop=false
async function reviewBatch(){
 const list=d.jobs.filter(ready).map(j=>({...j})),p=d.p
 const fields={first_name:p.name.trim().split(/\s+/)[0],last_name:p.surname,email:p.email,phone:p.phone}
 const hash=d.pdf?.hash
 for(const j of list){
  const letter=await api('job/'+j.id)
  j.batchLetter=letter
  if(j.cover_required&&!letter.draft)return alert('Confira a carta obrigatória de '+j.title)
  if(letter.cover&&letter.draft){
   j.extra={...j.extra,[letter.cover]:letter.draft}
   j.labels={...j.labels,[letter.cover]:letterNotice(letter)}
  }
 }
 $('goBatch').hidden=!list.length
 $('batchInfo').textContent=list.length?'Confira os dados e destinos. Autorize somente se você atende aos requisitos e os sites permitem automação. Será usado o currículo salvo. As cartas incluídas aparecem abaixo.\n\n'+Object.values(fields).join(' · ')+'\n\n'+list.map(j=>j.title+'\n'+j.url+'\n'+(!j.batchLetter.cover||!j.batchLetter.draft?letterNotice(j.batchLetter)+'\n':'')+Object.entries(j.extra).map(([k,v])=>j.labels[k]+' — '+v).join('\n')).join('\n\n'):'Nenhuma vaga pronta. Confira o perfil e as pendências por vaga. Perguntas sensíveis, seleções e termos exigem conferência no site.'
 $('progress').textContent=''
 privateConsent('multi',list)
 $('batchModal').showModal()
 $('goBatch').onclick=async()=>{
  for(const j of list)personalVersion('multi',j)
  batchStop=false
  $('goBatch').disabled=true
  $('finishBatch').textContent='Parar após a atual'
  $('batchModal').oncancel=e=>{e.preventDefault();batchStop=true}
  try{
   for(const j of list){
    if(batchStop)break
    $('progress').textContent+=j.title+' · '
    try{
     const result=await api('submit/'+j.id,{url:j.url,fields:{...fields,...j.extra},digest:hash,protected_version:personalVersion('multi',j),batch:true,confirm:true})
     $('progress').textContent+=result+'\n'
    }catch(e){$('progress').textContent+=e.message+'\n';continue}
   }
  }finally{
   $('goBatch').hidden=true;$('goBatch').disabled=false;$('finishBatch').textContent='Fechar';$('batchModal').oncancel=null;await load()
  }
 }
}

function letterNotice(a){
 if(!a.cover)return 'Sem campo de carta identificado. O envio automático não incluirá uma carta.'
 if(!a.draft)return 'Sem carta preparada. Confira as preferências e competências do perfil.'
 return a.cover==='cover_letter'?'Envio automático com a carta em PDF (carta.pdf).':'Envio automático com a carta no campo de texto.'
}
function updateLetterMode(){
 const mode=$('prefs').elements.letter_mode.value
 $('manualLetter').hidden=mode!=='fixed'
 $('prefs').elements.summary.required=mode==='fixed'
 $('letterHint').textContent=mode==='auto'?'A IA local cruza a descrição com suas competências confirmadas. A carta aparece na revisão e acompanha o currículo quando o site aceita. Seu texto fixo continua salvo.':mode==='fixed'?'A apresentação abaixo será usada em todas as cartas.':'Vagas que exigem carta ficarão para revisão.'
}
