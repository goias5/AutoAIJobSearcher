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
  $('otherNote').textContent='Opening…'
  await api('other/start',{portal:$('otherPortal').value,query:$('portalQuery').hidden?'':$('otherQuery').value.trim()})
  $('otherNote').textContent='Open the application form in that tab, then select Scan fields here.'
 }catch(e){$('otherNote').textContent=e.message}finally{$('otherStart').disabled=false}
}
$('otherScan').onclick=async()=>{
 resetOther()
 $('otherNote').textContent='Checking visible fields…'
 try{
  proposal=await api('other/scan',{})
  $('otherNote').textContent=uiLabel(proposal.message)||proposal.host+' · '+proposal.items.length+' matching answers across '+proposal.total+' visible empty fields.'
  if(proposal.stage)await load()
  const missing=Object.keys(proposal.missing)
  if(missing.length){
   const b=$('otherMissing')
   b.hidden=false
   b.textContent='Review in profile ('+missing.length+')'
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
  $('otherNote').textContent=count+' of '+indices.length+' fields filled. Review them on the site before submitting.'
 }catch(e){$('otherNote').textContent=e.message}
 finally{resetOther();$('otherFill').disabled=false}
}
$('otherPortal').onchange=()=>{
 $('portalQuery').hidden=!['indeed','linkedin'].includes($('otherPortal').value)
}
$('readRoute').onclick=async()=>{
 try{
  const urls=await api('other/route',{})
  if(!urls.length)throw Error('The navigation history is unavailable or ambiguous. Paste the public job links.')
  $('routeLinks').value=urls.join('\n')
  $('importNote').textContent='Review the pages and remove any links unrelated to this job.'
 }catch(e){$('importNote').textContent=e.message}
}
$('importLink').onclick=async()=>{
 const chain=$('routeLinks').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)
 if(!chain.length){$('importNote').textContent='Paste the listing URL.';return}
 $('importLink').disabled=true
 $('importNote').textContent='Checking destination…'
 try{
  const result=await api('import-link',{chain,title:$('jobTitle').value,company:$('jobCompany').value})
  d=await api('data')
  const item=d.jobs.find(j=>j.id===result.id)
  if(!item)throw Error('This job is outside the list. Check filters, status, and availability.')
  id=item.id;tab=groups.findIndex((_,n)=>belong(item,n));q=''
  if(tab<0)throw Error('This job is already recorded and archived.')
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
 $('otherNote').textContent='Opening the listing…'
 try{
  await api('other/start',{url:j.url})
  $('otherNote').textContent='Check the destination in the tab. Use its navigation history to link an external application.'
 }catch(e){$('otherNote').textContent=e.message}
}
