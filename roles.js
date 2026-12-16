function setupRoles(){
 const fields=$('prefs').elements
 const groups={
  categories:{label:'Áreas de atuação',choices:{software:'Desenvolvimento de software',support:'Suporte técnico',operations:'Operações',automation:'Automação',data:'Dados e IA',security:'Segurança da informação',quality:'Testes e qualidade',product:'Produto e design',infrastructure:'Infraestrutura e redes'}},
  contracts:{label:'Tipos de contrato',choices:{clt:'CLT',pj:'PJ ou freelancer',internship:'Estágio',apprentice:'Jovem aprendiz',temporary:'Temporário',permanent:'Permanente / efetivo'}},
  seniority:{label:'Níveis de experiência',choices:{intern:'Estágio',apprentice:'Jovem aprendiz',trainee:'Trainee',junior:'Júnior',mid:'Pleno',senior:'Sênior',lead:'Liderança técnica / Staff',manager:'Gestão'}}
 }
 const defaultTitles='software,developer,desenvolv,backend,back-end,fullstack,full stack,frontend,front-end,operações,operations,automação,automation'
 const normalize=value=>value.trim().toLowerCase().normalize('NFD').replace(/\p{M}/gu,'')
 function parse(value){
  const items=value.split(/[,\n]+/).map(item=>item.trim()).filter(Boolean)
  return items.filter((item,index)=>items.findIndex(other=>normalize(other)===normalize(item))===index)
 }
 const picked=Object.fromEntries(Object.keys(groups).map(key=>[key,parse(fields[key].value)]))
 let titles=parse(fields.roles.value)
 if(!picked.categories.length){
  if(titles.map(normalize).sort().join(',')===parse(defaultTitles).map(normalize).sort().join(',')){
   picked.categories=['software','operations','automation']
   titles=[]
  }
  switch(normalize(fields.support.value)){
   case 'sim': picked.categories=[...new Set([...picked.categories,'support','operations'])]; break
   case 'somente suporte': picked.categories=['support']; break
   case 'somente operacoes': picked.categories=['operations']; break
   case 'nao': picked.categories=picked.categories.filter(key=>!['support','operations'].includes(key)); break
  }
 }
 picked.categories=picked.categories.filter(key=>key!=='all')
 const oldLevels={estagio:'intern',estagiario:'intern',estagiaria:'intern',internship:'intern',aprendiz:'apprentice','jovem aprendiz':'apprentice',jr:'junior','jr.':'junior','entry level':'junior','entry-level':'junior',pleno:'mid',plena:'mid','mid-level':'mid',sr:'senior','sr.':'senior',staff:'lead','tech lead':'lead',lider:'lead',gerente:'manager',gestao:'manager'}
 picked.seniority=parse(picked.seniority.flatMap(item=>item.split(/\s+e\s+/i)).map(item=>{
  const key=normalize(item)
  return Object.hasOwn(oldLevels,key)?oldLevels[key]:Object.hasOwn(groups.seniority.choices,key)?key:item
 }).join(','))
 const host=$('roleControls')
 host.innerHTML=`${Object.entries(groups).map(([key,{label,choices}])=>{
  const options=[...Object.entries(choices),...picked[key].filter(value=>!Object.hasOwn(choices,value)).map(value=>[value,value])]
  return `<fieldset class="pay"><legend>${label}</legend><div class="row roleOptions" data-role-options="${key}">${options.map(([value,text])=>
   `<label><input type="checkbox" value="${esc(value)}" ${picked[key].includes(value)?'checked':''}> ${esc(text)}</label>`).join('')}</div><small data-role-help="${key}"></small></fieldset>`
 }).join('')}
 <fieldset class="pay"><legend>Termos adicionais no título (opcional)</legend>
 <p><small>Uma vaga entra pelo título se combinar com uma área marcada ou com um destes termos.</small></p>
 <div class="row" id="roleTitleChips" aria-live="polite"></div>
 <label for="roleTitleInput">Adicionar um termo</label>
 <input id="roleTitleInput" list="roleTitleIdeas" placeholder="Ex. analista de sistemas" autocomplete="off">
 <datalist id="roleTitleIdeas"><option value="Analista de sistemas"><option value="Analista de suporte"><option value="Engenheiro de software"><option value="Desenvolvedor Python"><option value="Analista de operações"></datalist>
 <button type="button" id="roleTitleAdd">Adicionar</button></fieldset>`

 const box=$('roleTitleChips'), input=$('roleTitleInput')
 function sync(){
  fields.roles.value=parse([...titles,input.value].join(',')).join(', ')
  fields.support.value=''
  for(const key of Object.keys(groups)){
   const selected=[...host.querySelectorAll(`[data-role-options="${key}"] input:checked`)].map(el=>el.value)
   fields[key].value=selected.join(', ') || (key==='categories'?'all':'')
   host.querySelector(`[data-role-help="${key}"]`).textContent=key==='categories'
    ? selected.length?'Marque as áreas que quer buscar.':fields.roles.value?'Os termos abaixo definem o filtro de título.':'Qualquer área de atuação.'
    : selected.length?'Vagas sem essa informação ficam para revisão.':key==='contracts'?'Qualquer tipo de contrato.':'Qualquer nível de experiência.'
  }
 }
 function renderChips(){
  box.replaceChildren(...titles.map((title,index)=>{
   const button=document.createElement('button')
   button.type='button'
   button.textContent=title+' ×'
   button.setAttribute('aria-label','Remover termo '+title)
   button.addEventListener('click',()=>{
    titles.splice(index,1)
    renderChips()
    input.focus()
   })
   return button
  }))
  sync()
 }
 function addTitle(){
  titles=parse([...titles,input.value].join(','))
  input.value=''
  renderChips()
 }
 $('roleTitleAdd').addEventListener('click',()=>{addTitle();input.focus()})
 input.addEventListener('keydown',event=>{
  if(event.key==='Enter'&&!event.isComposing){event.preventDefault();addTitle()}
 })
 input.addEventListener('input',sync)
 for(const option of host.querySelectorAll('input[type=checkbox]'))option.addEventListener('change',sync)
 renderChips()
}
