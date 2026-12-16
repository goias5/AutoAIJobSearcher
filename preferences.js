function salaryControl(key,caption){
 const current=d.p[key], options=d.choices[key]
 const match=/^custom:(\d+):(\d+)$/.exec(current)
 const legacy=current&&!match&&!options.includes(current)
 return '<div><label>'+caption+'<select id="'+key+'Select" onchange="refreshSalary(this)" data-key="'+key+'">'+
 options.map(x=>'<option value="'+esc(x)+'" '+(x===current?'selected':'')+'>'+esc(x||'Ainda não informado')+'</option>').join('')+
 (legacy?'<option selected value="previous">Anterior · '+esc(current)+'</option>':'')+
 '<option value="custom" '+(match?'selected':'')+'>Faixa personalizada</option></select></label>'+
 '<div class="limits" id="'+key+'Limits">'+['De','Até'].map((l,i)=>'<label>'+l+'<input type="number" aria-label="'+caption+' '+l+'" required step="1" min="1" max="99999999" value="'+(match?match[i+1]:'')+'" oninput="refreshSalary($(this.dataset.source))" data-source="'+key+'Select"></label>').join('')+'</div></div>'
}
function refreshSalary(select){
 const k=select.dataset.key, box=$(k+'Limits'), custom=select.value==='custom'
 const [low,high]=box.querySelectorAll('input')
 box.hidden=!custom
 low.disabled=high.disabled=!custom
 high.setCustomValidity(custom&&low.valueAsNumber>high.valueAsNumber?'O limite superior precisa ser igual ou maior que o inferior.':'')
 $('prefs').elements[k].value=custom?'custom:'+low.value+':'+high.value:select.value==='previous'?d.p[k]:select.value
}
function setModes(){
 const value=d.p.workstyle|| (d.p.remote?'Remoto':'')
 const selected=value?value.split(', '):d.modes
 const legacy=selected.some(x=>!d.modes.includes(x))
 $('modeOptions').innerHTML=d.modes.map(m=>'<label><input type="checkbox" value="'+m+'" '+(selected.includes(m)?'checked':'')+' onchange="changeModes()">'+m+'</label>').join('')
 $('modeHelp').textContent=legacy?'Preferência anterior preservada · '+value+'. Selecione as modalidades para substituí-la.':''
 if(!legacy)changeModes()
}
function changeModes(all=false){
 const picked=[]
 for(const el of $('modeOptions').querySelectorAll('input')){
  if(all)el.checked=true
  if(el.checked)picked.push(el.value)
 }
 const first=$('modeOptions').querySelector('input')
 first.setCustomValidity(picked.length?'':'Escolha uma modalidade ou clique em Aceitar todas.')
 $('prefs').elements.workstyle.value=picked.join(', ')
 $('prefs').elements.remote.checked=picked.length===1&&picked[0]==='Remoto'
 $('modeHelp').textContent=!picked.length?'Selecione ao menos uma modalidade.':picked.length===d.modes.length?'Todas as modalidades aceitas.':'Aceitar '+picked.join(' ou ')+'. Vagas sem modalidade clara exigem revisão antes do envio em lote.'
}
function setupPreferences(){
 $('salaryControls').innerHTML=salaryControl('monthly','Brasil · R$ brutos por mês')+salaryControl('usd','Exterior · US$ por mês')
 for(const k of ['monthly','usd'])refreshSalary($(k+'Select'))
 setModes()
}

function profileValues(){
 const fields=$('prefs').elements
 return Object.fromEntries(Object.keys(d.p).map(k=>[k,fields[k].type==='checkbox'?fields[k].checked:fields[k].value]))
}
async function generateIntro(){
 const note=$('introNote'),b=$('introButton'),input=$('prefs').elements.summary
 if(input.value.trim()&&!confirm('Substituir a apresentação atual por uma sugestão?'))return
 b.disabled=true;note.textContent='Selecionando competências do currículo…'
 try{
  const result=await api('intro',profileValues())
  input.value=result;note.textContent='Revise a sugestão antes de salvar.'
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
