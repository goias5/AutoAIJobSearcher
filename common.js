const educationFacts=['education','course','school','portfolio','github']
const residenceFacts=['city','state','based_br','based_sp']
const englishFacts=['english_talk','english_team','english_meeting']
const permitFacts=['home_permit','permit_type','permit_until','eligible_br','resident_br','sponsor_br']

function setupCommon(){
 const box=$('commonControls')
 const resume=$('resumeControls')
 const hidden=$('prefs').elements.common
 const values=JSON.parse(hidden.value||'{}')
 const defs={...d.factDefs}
 for(const q of d.questions){
  if(q.fact?.startsWith('time_')&&values[q.fact]&&!defs[q.fact])defs[q.fact]=[q.label,'duration']
 }
 const numberOptions=(n,current)=>'<option value="">—</option>'+Array.from({length:n},(_,i)=>'<option '+(current===i?'selected':'')+'>'+i+'</option>').join('')
 function row(k){
  const [originalName,kind]=defs[k]
  const name=factTitles[k]??originalName; const v=values[k]||''
  const choices=Array.isArray(kind)
  const id='fact-'+k
  let control
  if(choices)control='<select id="'+id+'"><option value="">Not provided</option>'+kind.map(o=>'<option value="'+esc(o)+'" '+(v===o?'selected':'')+'>'+esc(factOption(k,o))+'</option>').join('')+'</select>'
  else if(kind==='duration')control='<div class="row"><label>Years<select>'+numberOptions(81,v?Math.floor(+v/12):-1)+'</select></label><label>Months<select>'+numberOptions(12,v?+v%12:-1)+'</select></label><button type="button" onclick="resetTime(this)">Clear</button></div>'
  else control='<input id="'+id+'" type="'+kind+'" maxlength="500" value="'+esc(v)+'" '+(kind==='url'?'placeholder="https://"':'')+'>'
  const title=kind==='duration'?'<span>'+esc(name)+'</span>':'<label for="'+id+'">'+esc(name)+'</label>'
  return '<div class="factRow" data-key="'+k+'" data-time="'+(kind==='duration')+'">'+title+control+'</div>'
 }
 const details=(title,keys,help='')=>keys.length?'<details><summary>'+title+'</summary>'+help+keys.map(row).join('')+'</details>':''
 const saved=Object.keys(defs).filter(key=>values[key]&&/^(time_|learned_)/.test(key))
 const prior=[...residenceFacts,...englishFacts].filter(key=>values[key])
 const standard=['learn','focus','relocate','travel',...['support_exp','front_exp','manager'].filter(key=>values[key])]
 resume.innerHTML=educationFacts.map(row).join('')
 box.innerHTML=details('Work authorization',permitFacts)+
  details('Preferences and experience',standard)+
  details('Saved residence and English proficiency answers',prior,'<small>Review answers you previously provided. To update your residence or language proficiency, use Resume or Availability.</small>')+
  details('Saved employer answers',saved,'<small>Questions and options are shown as written by the employer. Clear an answer and save to stop reusing it.</small>')
 function permitVisibility(){
  const row=k=>box.querySelector('[data-key="'+k+'"]')
  const allowed=row('home_permit').querySelector('select').value==='Sim'
  row('permit_type').hidden=!allowed
  const dated=allowed&&row('permit_type').querySelector('select').value==='Até uma data'
  const input=row('permit_until').querySelector('input')
  row('permit_until').hidden=!dated
  input.required=dated
 }
 box.querySelector('[data-key="permit_until"] input').addEventListener('invalid',event=>{
  event.target.closest('details').open=true
 })
 permitVisibility()
 function update(){
  permitVisibility()
  for(const row of $('prefs').querySelectorAll('.factRow[data-key]')){
   const k=row.dataset.key
   const [a,b]=row.querySelectorAll('input,select')
   const value=row.dataset.time==='true'?(a.value||b.value?String(+a.value*12+Number(b.value)):''):a.value.trim()
   if(value)values[k]=value
   else delete values[k]
  }
  hidden.value=JSON.stringify(values)
 }
 box.oninput=box.onchange=update
 resume.oninput=resume.onchange=update
}
function resetTime(button){
 for(const input of button.parentNode.querySelectorAll('select'))input.value=''
 $('commonControls').onchange()
}
function goCommon(b){
 const key=b.dataset.fact
 if($('questions').open)$('questions').close()
 if(!$('profile').open)openProfile()
 if(key==='node_years')$('nodePractice').hidden=false
 const row=document.getElementById('fact-'+key)?.closest('.factRow')||
  $('commonControls').querySelector('[data-key="'+key+'"]')
 const fields=$('prefs').elements
 const target=row||({
  home_location:fields.residence,city:fields.residence,state:fields.residence,
  based_br:fields.residence,based_sp:fields.residence,
  english_talk:$('availabilityLanguageRows'),english_team:$('availabilityLanguageRows'),
  node_years:fields.node_years,
 })[key]
 if(!target){goProfile(document.querySelector('[data-dest="commonSection"]'));return}
 const details=target.closest('details')
 if(details)details.open=true
 target.scrollIntoView({block:'center'})
 const input=target.matches('input')?target:target.querySelector('input,select')
 input?.focus({preventScroll:true})
}
const uiLabels = new Map(Object.entries({
 Nova:'New', Salva:'Saved', Revisada:'Reviewed', Enviada:'Submitted',
 Entrevista:'Interview', Recusada:'Rejected', Arquivada:'Archived',
 'Completar no navegador':'Complete in browser', 'Conferir envio':'Verify submission',
 'Em processamento':'Processing', Login:'Sign-in required',
 Remoto:'Remote', Híbrido:'Hybrid', Presencial:'On-site',
 'Modalidade não informada':'Work arrangement unspecified',
 'Interna ou externa a confirmar':'Application destination to verify',
 'Conferir no site':'Check on site', 'Indeed Brasil':'Indeed Brazil',
 falha:'Failed', CPF:'CPF', Nacionalidade:'Nationality',
 'Deficiência':'Disability', 'Deficiência ou neurodiversidade':'Disability or neurodivergence',
 Sim:'Yes', Não:'No', 'Sem preferência':'No preference',
 'N/A (não sou estrangeiro)':'Not applicable (I am a citizen)',
 Permanente:'Permanent', 'Até uma data':'Until a specific date',
 Imediata:'Immediately', 'Em até 15 dias':'Within 15 days',
 'Em até 30 dias':'Within 30 days', 'Em até 60 dias':'Within 60 days',
 'A combinar':'Negotiable', 'Horário comercial':'Business hours',
 Manhã:'Morning', Tarde:'Afternoon', Noite:'Evening', Madrugada:'Overnight',
 Flexível:'Flexible', 'Fins de semana':'Weekends',
 Básico:'Basic', Intermediário:'Intermediate', Avançado:'Advanced',
 Fluente:'Fluent', Nativo:'Native',
 'Sem pretensão definida':'No salary expectation set',
 'A confirmar':'To be confirmed',
 'Desenvolvimento de software':'Software development', 'Suporte técnico':'Technical support',
 'Operações':'Operations', 'Automação':'Automation', 'Dados e IA':'Data and AI',
 'Segurança da informação':'Information security', 'Testes e qualidade':'Testing and quality',
 'Produto e design':'Product and design', 'Infraestrutura e redes':'Infrastructure and networking',
 'Cargo fora do filtro':'Job title outside your filters',
 'Modalidade fora do filtro':'Work arrangement outside your filters',
 'Local fora do filtro':'Location outside your filters',
 'Confirmar modalidade de trabalho':'Verify the work arrangement',
 'Confirmar nível de experiência':'Verify the experience level',
 'Confirmar opções de nível de experiência':'Verify the available experience levels',
 'Nível de experiência fora do filtro':'Experience level outside your filters',
 'Confirmar tipo de contrato':'Verify the contract type',
 'Confirmar opções de tipo de contrato':'Verify the available contract types',
 'Tipo de contrato fora do filtro':'Contract type outside your filters',
 'Conclua o acesso ou a verificação no navegador assistido. Depois analise a etapa novamente.':
  'Sign in or complete verification in the assistant browser, then scan this step again.',
 'A página exibe um possível comprovante. Confira a empresa e a requisição antes de registrar o resultado. Evite repetir o envio.':
  'The page shows a possible receipt. Verify the company and requisition before recording the outcome. Avoid submitting again.',
 'Selecione o currículo no site e confira o nome do arquivo e os dados importados antes de avançar.':
  'Select your resume on the site and check the filename and imported data before continuing.',
 'Revise os campos sinalizados e as perguntas que aparecerem após suas respostas. Analise novamente ao avançar.':
  'Review flagged fields and any follow-up questions. Scan again after proceeding.',
 'Responda no site com seu perfil e revise as declarações e perguntas condicionais antes de avançar.':
  'Use your profile to answer on the site. Review declarations and conditional questions before continuing.',
 'Confira a vaga e a etapa no site. Após o envio manual, confira o comprovante da requisição.':
  'Review the job and the current step on the site. After submitting manually, check the receipt for this requisition.'
}))
const uiLabel = value => uiLabels.get(value) ?? value

const factTitles = {
 city:'Current city', state:'State or province', based_br:'Do you live in Brazil?',
 based_sp:'Do you live in the city of São Paulo?',
 home_permit:'Are you authorized to live and work in your country of residence?',
 permit_type:'Validity of your authorization', permit_until:'Valid until',
 eligible_br:'Are you legally authorized to work in Brazil?',
 resident_br:'Are you a citizen or permanent resident of Brazil?',
 sponsor_br:'Do you need visa sponsorship to work in Brazil?',
 education:'Education level', course:'Field of study', school:'School or university',
 portfolio:'Website or portfolio', github:'GitHub',
 english_talk:'Are you comfortable speaking English?',
 english_team:'Are you comfortable working in teams that primarily use English?',
 english_meeting:'Are you comfortable leading meetings in English with international participants?',
 support_exp:'Do you have customer service experience?',
 front_exp:'Do you have hands-on frontend software engineering experience?',
 learn:'Are you open to learning and working with other languages and technologies?',
 focus:'Development focus', relocate:'Are you willing to relocate?',
 travel:'Are you willing to travel for work?', manager:'Years and months of management experience'
}
const educationTitles = new Map(Object.entries({
 'Ensino fundamental':'Elementary school', 'Ensino médio':'High school',
 'Curso técnico':'Technical program', 'Graduação tecnológica':'Technology degree',
 Graduação:'Bachelor’s degree', Especialização:'Postgraduate specialization',
 Mestrado:'Master’s degree', Doutorado:'Doctorate'
}))
function factOption(key, value) {
 if(key!=='education')return uiLabel(value)
 const match=/^(.+) (incomplet[oa]|complet[oa])$/.exec(value)
 const title=match&&educationTitles.get(match[1])
 return title?title+' · '+(match[2].startsWith('in')?'Incomplete':'Completed'):value
}
