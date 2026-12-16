function setupCommon(){
 const box=$('commonControls')
 const hidden=$('prefs').elements.common
 const values=JSON.parse(hidden.value||'{}')
 const defs={...d.factDefs}
 for(const q of d.questions)if(q.fact?.startsWith('time_'))defs[q.fact]=[q.label,'duration']
 let html='', learned=false
 const headings={city:'Residência e elegibilidade',education:'Formação e links',english_talk:'Comunicação e trabalho',manager:'Tempo de experiência'}
 const numberOptions=(n,current)=>'<option value="">—</option>'+Array.from({length:n},(_,i)=>'<option '+(current===i?'selected':'')+'>'+i+'</option>').join('')
 for(const [k,[name,kind]] of Object.entries(defs)){
  const v=values[k]||''
  if(k.startsWith('learned_')&&!learned){html+='<h4>Novas perguntas profissionais</h4><small>O app guarda a primeira resposta para perguntas equivalentes. Apague o valor e salve para deixar de reutilizá-lo.</small>';learned=true}
  if(headings[k])html+='<h4>'+headings[k]+'</h4>'
  const choices=Array.isArray(kind)
  let control
  if(choices)control='<select><option value="">Ainda não informado</option>'+kind.map(o=>'<option '+(v===o?'selected':'')+'>'+esc(o)+'</option>').join('')+'</select>'
  else if(kind==='duration')control='<div class="row"><label>Anos<select>'+numberOptions(81,v?Math.floor(+v/12):-1)+'</select></label><label>Meses<select>'+numberOptions(12,v?+v%12:-1)+'</select></label><button type="button" onclick="resetTime(this)">Limpar</button></div>'
  else control='<input type="'+kind+'" maxlength="500" value="'+esc(v)+'" '+(kind==='url'?'placeholder="https://"':'')+'>'
  html+='<div class="factRow" data-key="'+k+'" data-time="'+(kind==='duration')+'"><span>'+esc(name)+'</span>'+control+'</div>'
 }
 box.innerHTML=html
 function permitVisibility(){
  const row=k=>box.querySelector('[data-key="'+k+'"]')
  const allowed=row('home_permit').querySelector('select').value==='Sim'
  row('permit_type').hidden=!allowed
  const dated=allowed&&row('permit_type').querySelector('select').value==='Até uma data'
  const input=row('permit_until').querySelector('input')
  row('permit_until').hidden=!dated
  input.required=dated
  input.min=new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,10)
 }
 permitVisibility()
 function update(){
  permitVisibility()
  for(const row of box.children){
   if(!row.dataset.key)continue
   const k=row.dataset.key
   const [a,b]=row.querySelectorAll('input,select')
   const value=row.dataset.time==='true'?(a.value||b.value?String(+a.value*12+Number(b.value)):''):a.value.trim()
   if(value)values[k]=value
   else delete values[k]
  }
  hidden.value=JSON.stringify(values)
 }
 box.oninput=box.onchange=update
}
function resetTime(button){
 for(const input of button.parentNode.querySelectorAll('select'))input.value=''
 $('commonControls').onchange()
}
function goCommon(b){
 const key=b.dataset.fact
 if($('questions').open)$('questions').close()
 if(!$('profile').open)openProfile()
 const node=key==='node_years'
 goProfile(document.querySelector('[data-dest="'+(node?'employmentSection':'commonSection')+'"]'))
 const field=node?$('prefs').elements.node_years:$('commonControls').querySelector('[data-key="'+key+'"]')
 field?.scrollIntoView({block:'center'})
 if(field)field.querySelector('input,select')?.focus()
}
