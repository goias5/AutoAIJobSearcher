function salaryLabel(value){
 return uiLabel(value).replace(/^Até /,'Up to ').replace(/^Acima de /,'Above ').replace(/ a (?=(R\$|US\$))/,' to ').replace(/(?<=\d)\.(?=\d{3}\b)/g,',')
}

function salaryControl(key,caption){
 const current=d.p[key], options=d.choices[key]
 const match=/^custom:(\d+):(\d+)$/.exec(current)
 const legacy=current&&!match&&!options.includes(current)
 return '<div><label>'+caption+'<select id="'+key+'Select" onchange="refreshSalary(this)" data-key="'+key+'">'+
 options.map(x=>'<option value="'+esc(x)+'" '+(x===current?'selected':'')+'>'+esc(x ? salaryLabel(x) : 'Not provided')+'</option>').join('')+
 (legacy?'<option selected value="previous">Previous · '+esc(current)+'</option>':'')+
 '<option value="custom" '+(match?'selected':'')+'>Custom range</option></select></label>'+
 '<div class="limits" id="'+key+'Limits">'+['From','To'].map((l,i)=>'<label>'+l+'<input type="number" aria-label="'+caption+' '+l+'" required step="1" min="1" max="99999999" value="'+(match?match[i+1]:'')+'" oninput="refreshSalary($(this.dataset.source))" data-source="'+key+'Select"></label>').join('')+'</div></div>'
}
function refreshSalary(select){
 const k=select.dataset.key, box=$(k+'Limits'), custom=select.value==='custom'
 const [low,high]=box.querySelectorAll('input')
 box.hidden=!custom
 low.disabled=high.disabled=!custom
 high.setCustomValidity(custom&&low.valueAsNumber>high.valueAsNumber?'The upper limit must be at least the lower limit.':'')
 $('prefs').elements[k].value=custom?'custom:'+low.value+':'+high.value:select.value==='previous'?d.p[k]:select.value
}
function setModes(){
 const value=d.p.workstyle|| (d.p.remote?'Remoto':'')
 const selected=value?value.split(', '):d.modes
 const legacy=selected.some(x=>!d.modes.includes(x))
 $('modeOptions').innerHTML=d.modes.map(m=>'<label><input type="checkbox" value="'+m+'" '+(selected.includes(m)?'checked':'')+' onchange="changeModes()">'+esc(uiLabel(m))+'</label>').join('')
 $('modeHelp').textContent=legacy?'Previous preference preserved · '+value+'. Select work arrangements to replace it.':''
 if(!legacy)changeModes()
}
function changeModes(all=false){
 const picked=[]
 for(const el of $('modeOptions').querySelectorAll('input')){
  if(all)el.checked=true
  if(el.checked)picked.push(el.value)
 }
 const first=$('modeOptions').querySelector('input')
 first.setCustomValidity(picked.length?'':'Select a work arrangement or choose Accept all.')
 $('prefs').elements.workstyle.value=picked.join(', ')
 $('prefs').elements.remote.checked=picked.length===1&&picked[0]==='Remoto'
 $('modeHelp').textContent=!picked.length?'Select at least one work arrangement.':picked.length===d.modes.length?'All work arrangements accepted.':'Accept '+picked.map(uiLabel).join(' or ')+'. Review jobs with an unspecified work arrangement before batch submission.'
}
function setupPreferences(){
 $('salaryControls').innerHTML=salaryControl('monthly','Brazil · Gross R$ per month')+salaryControl('usd','International · US$ per month')
 for(const k of ['monthly','usd'])refreshSalary($(k+'Select'))
 setModes()
}

function profileValues(){
 const fields=$('prefs').elements
 return Object.fromEntries(Object.keys(d.p).map(k=>[k,fields[k].type==='checkbox'?fields[k].checked:fields[k].value]))
}
async function generateIntro(){
 const note=$('introNote'),b=$('introButton'),input=$('prefs').elements.summary
 if(input.value.trim()&&!confirm('Replace the saved cover letter with a suggested draft?'))return
 b.disabled=true;note.textContent='Selecting skills from your resume…'
 try{
  const result=await api('intro',profileValues())
  input.value=result;note.textContent='Review the draft before saving.'
 }catch(err){note.textContent=err.message}
 finally{b.disabled=false}
}
function goProfile(el){
 const dialog=$('profileBody')
 dialog.scrollTop=el.dataset.dest==='personal'?0:$(el.dataset.dest).offsetTop
 highlightProfile()
}
function highlightProfile(){
 const dialog=$('profileBody')
 const links=Array.from($('profile').querySelectorAll('button[data-dest]'))
 const pos=dialog.scrollTop+14
 const focus=dialog.scrollTop+dialog.clientHeight>=dialog.scrollHeight-2?links.at(-1):links.filter(el=>$(el.dataset.dest).offsetTop<=pos).at(-1)||links[0]
 for(const link of links)link.setAttribute('aria-current',String(link===focus))
}
$('profileBody').addEventListener('scroll',highlightProfile)
