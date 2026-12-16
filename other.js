let proposal
function resetOther(){
 proposal=null
 $('otherMissing').hidden=true
 $('otherFill').hidden=true
 $('otherChoices').replaceChildren()
}
$('otherBox').onclose=resetOther
$('otherStart').onclick=async()=>{
 resetOther()
 $('routeLinks').value=''
 $('importNote').textContent=''
 $('otherStart').disabled=true
 try{
  $('otherNote').textContent='Abrindo…'
  await api('other/start',{portal:$('otherPortal').value,query:$('portalQuery').hidden?'':$('otherQuery').value.trim()})
  $('otherNote').textContent='Acesse o formulário nessa aba e clique em Analisar campos aqui.'
 }catch(e){$('otherNote').textContent=e.message}finally{$('otherStart').disabled=false}
}
$('otherScan').onclick=async()=>{
 resetOther()
 $('otherNote').textContent='Verificando campos visíveis…'
 try{
  proposal=await api('other/scan',{})
  $('otherNote').textContent=proposal.message||proposal.host+' · '+proposal.items.length+' respostas compatíveis em '+proposal.total+' campos visíveis e vazios.'
  if(proposal.stage)await load()
  const missing=Object.keys(proposal.missing)
  if(missing.length){
   const b=$('otherMissing')
   b.hidden=false
   b.textContent='Revisar no perfil ('+missing.length+')'
   b.onclick=async()=>{
    $('otherBox').close()
    await load()
    goCommon({dataset:{fact:missing[0]}})
   }
  }
  $('otherChoices').innerHTML=proposal.items.map(x=>'<label class="checkLine"><input type="checkbox" checked value="'+x.i+'"><span>'+esc(x.label)+'<br><b>'+esc(x.answer)+'</b></span></label>').join('')
  $('otherFill').hidden=!proposal.items.length
 }catch(e){$('otherNote').textContent=e.message}
}
$('otherFill').onclick=async()=>{
 const indices=[...$('otherChoices').querySelectorAll('input:checked')].map(x=>Number(x.value))
 if(!indices.length)return
 $('otherFill').disabled=true
 try{
  const count=await api('other/fill',{token:proposal.token,indices})
  $('otherNote').textContent=count+' de '+indices.length+' campos preenchidos. Confira no site antes de enviar.'
 }catch(e){$('otherNote').textContent=e.message}
 finally{resetOther();$('otherFill').disabled=false}
}
$('otherPortal').onchange=()=>{
 $('portalQuery').hidden=!['indeed','linkedin'].includes($('otherPortal').value)
}
$('readRoute').onclick=async()=>{
 try{
  const urls=await api('other/route',{})
  if(!urls.length)throw Error('Percurso indisponível ou ambíguo. Cole os links públicos da vaga.')
  $('routeLinks').value=urls.join('\n')
  $('importNote').textContent='Confira as páginas e retire links que não pertencem à vaga.'
 }catch(e){$('importNote').textContent=e.message}
}
$('importLink').onclick=async()=>{
 const chain=$('routeLinks').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)
 if(!chain.length){$('importNote').textContent='Cole o endereço do anúncio.';return}
 $('importLink').disabled=true
 $('importNote').textContent='Conferindo destino…'
 try{
  const result=await api('import-link',{chain,title:$('jobTitle').value,company:$('jobCompany').value})
  d=await api('data')
  const item=d.jobs.find(j=>j.id===result.id)
  if(!item)throw Error('Registro fora da lista. Confira filtros, status e disponibilidade.')
  id=item.id;tab=groups.findIndex((_,n)=>belong(item,n));q=''
  if(tab<0)throw Error('Vaga já registrada e arquivada.')
  $('otherBox').close()
  for(const k of ['routeLinks','jobTitle','jobCompany'])$(k).value=''
  $('importNote').textContent=''
  await load()
 }catch(e){$('importNote').textContent=e.message}
 finally{$('importLink').disabled=false}
}
async function resumePortal(n){
 const j=d.jobs.find(x=>x.id===n)
 resetOther()
 $('otherBox').showModal()
 $('routeLinks').value=j.url
 $('otherNote').textContent='Abrindo a vaga…'
 try{
  await api('other/start',{url:j.url})
  $('otherNote').textContent='Confira o destino na aba. Use o percurso para vincular uma candidatura externa.'
 }catch(e){$('otherNote').textContent=e.message}
}
