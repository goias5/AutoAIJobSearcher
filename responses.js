const responseSources={pessoal:'Completar no perfil',protegido:'Perfil protegido',perfil:'Do perfil',salva:'Resposta salva',memoria:'Reutilizada do perfil',site:'No site',busca:'Busca com IA',declaracao:'Conforme declaração',revisar:'Revisar opções'}
function questionState(q){
 if(q.privateKey)return q.value?'answered':'pending'
 return q.manual?'manual':!q.value?'pending':'answered'
}
function renderQuestion(q){
 const v=q.value||'', state=questionState(q), name=esc(q.code)
 const multi=q.kind==='multi_value_multi_select'&&q.options.length
 let field=''
 if(q.privateKey)field='<button type="button" data-private="'+q.privateKey+'" onclick="openPersonal(this.dataset.private)">'+(v?'Revisar':'Informar')+' '+esc(privateNames[q.privateKey])+' no perfil</button>'
 else if(q.duration)field=durationField(q)
 else if(q.manual)field='<small>Preencha no site da empresa. O app não guarda esta informação.</small>'
 else if(multi){
  field=q.options.map(o=>'<label class="checkLine"><input type="checkbox" name="'+name+'" value="'+esc(o)+'" '+(v.split('\n').includes(o)?'checked':'')+'>'+esc(o)+'</label>').join('')
 }else if(q.options.length){
  field='<select name="'+name+'" aria-label="'+esc(q.label)+'"><option value="">Selecione uma resposta</option>'+q.options.map(o=>'<option '+(v===o?'selected':'')+'>'+esc(o)+'</option>').join('')+'</select>'
 }else field='<textarea maxlength="2000" name="'+name+'" aria-label="'+esc(q.label)+'" placeholder="Digite sua resposta">'+esc(v)+'</textarea>'
 if(q.source==='salva')field+='<button type="button" onclick="clearAnswer(this)">Remover resposta específica</button>'
 if(v&&!q.manual&&!q.privateKey)field+='<button type="button" onclick="copyAnswer(this)">Copiar resposta</button>'
 let note=''
 if(q.fact&&Object.hasOwn(d.factDefs,q.fact)||q.fact?.startsWith('time_')||q.fact==='node_years'||q.fact?.startsWith('learned_')){
  note='<button type="button" onclick="goCommon(this)" data-fact="'+esc(q.fact)+'">Responder uma vez no perfil</button> A primeira resposta compatível é salva no perfil.'
 }
 if(q.fact==='home_location')note='A primeira resposta será salva como residência no perfil.'
 if(q.fact==='permit_type')note='<button type="button" onclick="goCommon(this)" data-fact="home_permit">Definir autorização e validade</button> Use N/A se não for estrangeiro, Permanent ou AAAA-MM-DD.'
 if(q.privateKey&&!q.value)note='Se as opções oferecidas não forem compatíveis com o perfil, confira a pergunta diretamente no site.'
 if(q.declaration==='declaration')note='Declaração individual desta vaga. Leia todas as opções. Só marque que não há conflito se isso for verdadeiro. A confirmação final é no site.'
 if(q.declaration==='details')note='Se não houver conflito, o app usará “Não se aplica” depois que você confirmar a opção correspondente. Confira no site.'
 if(q.source==='busca')note='O app encontrou a vaga na busca pública. A lista da empresa não tem uma opção específica para IA.'
 return '<section class="answerRow" data-filter="'+(q.privateKey?'personal':q.duration?'duration':multi?'checks':'')+'" data-state="'+state+'" data-code="'+name+'" data-kind="'+esc(q.declaration||'')+'" data-depends="'+esc(q.depends||'')+'"><small class="tag">'+esc(q.company)+' · '+esc(q.scope||q.count+' vaga(s)')+' · '+(responseSources[q.source]||'Falta responder')+'</small><p>'+esc(q.label)+'</p>'+(note?'<small class="note">'+note+'</small>':'')+field+'</section>'
}
function questions(job=null){
 const modal=$('questions')
 const items=job?job.questions:d.questions.slice().sort((a,b)=>Number(a.manual)-Number(b.manual)||b.count-a.count)
 $('scope').textContent=job?job.title:'Central de respostas'
 $('questionStatus').value='pending'
 $('questionList').innerHTML=items.map(renderQuestion).join('')
 $('filterQ').value=''
 filterQuestions()
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
function inlineQuestions(j){
 const rows=j.blocks.map((block,i)=>{
  const q=j.questions.find(item=>block.endsWith(' · '+item.label))
  const index='<b class="itemNo">'+(i+1)+' / '+j.blocks.length+'</b>'
  if(q)return '<div class="pendingItem">'+index+renderQuestion(q)+(q.value&&!q.canFill?'<small>Resposta salva. Confirme no site da empresa.</small>':'')+'</div>'
  return '<div class="pendingItem">'+index+'<p>'+esc(block)+'</p><button type="button" onclick="openProfile()">Revisar perfil</button></div>'
 })
 const count=j.blocks.length
 return '<details '+(count?'open':'')+'><summary>'+count+' pendências para envio em lote</summary>'+
  (count?'<form id="inlineQuestions" onsubmit="saveResponses(event)"><p>Responda abaixo ou abra <button type="button" onclick="openEmployment()">Meu perfil</button> para reutilizar informações.</p>'+rows.join('')+'<div class="answerBar"><button class="go">Salvar respostas da vaga</button></div></form>':'<p>Sem perguntas pendentes.</p>')+'</details>'
}
function answerValue(row){
 const controls=[...row.querySelectorAll('[name]')]
 return controls[0]?.type==='checkbox'?controls.filter(x=>x.checked).map(x=>x.value).join('\n'):controls[0]?.value||''
}
async function copyAnswer(b){
 await navigator.clipboard.writeText(answerValue(b.closest('section')))
 b.textContent='Copiada'
}
function clearAnswer(b){
 const row=b.closest('section')
 for(const el of row.querySelectorAll('[name]')){if(el.type==='checkbox')el.checked=false;else el.value=''}
 row.dataset.dirty='1';b.disabled=true;b.textContent='Remoção pendente'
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
 $('questionCount').textContent=n?n+' pergunta(s) nesta lista':'Nenhuma pergunta nesta seleção.'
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
