const privateNames={cpf:'CPF',nationality:'Nacionalidade',combined:'Deficiência ou neurodiversidade',disability:'Deficiência'}
const privateBox=$('personalBox')
let privateVersion=''
function draftValues(form){
 if(!form)return {}
 return Object.fromEntries([...form.querySelectorAll('.answerRow[data-dirty="1"]')].map(row=>[row.dataset.code,answerValue(row)]))
}
function recoverDrafts(form,values){
 if(!form)return
 for(const row of form.querySelectorAll('.answerRow')){
  const v=values[row.dataset.code]
  if(v===undefined)continue
  for(const control of row.querySelectorAll('[name]')){
   if(control.type==='checkbox')control.checked=v.split('\n').includes(control.value)
   else control.value=v
  }
  row.dataset.dirty='1'
 }
}
async function openPersonal(key='cpf'){
 const result=await api('personal/read',{})
 const f=$('privateForm').elements
 privateVersion=result.version
 f.nationality.innerHTML='<option value="">Não informado</option>'+result.countries.map(c=>'<option value="'+esc(c)+'">'+esc(c==='Brazilian'?'Brasileira (Brazilian)':c)+'</option>').join('')
 for(const k of Object.keys(privateNames))f[k].value=result.values[k]||''
 privateBox.showModal()
 f[key].focus()
}
privateBox.addEventListener('close',()=>{
 for(const k of Object.keys(privateNames))$('privateForm').elements[k].value=''
})
$('privateForm').onsubmit=async e=>{
 e.preventDefault()
 const f=e.target
 const values=Object.fromEntries(new FormData(f))
 const temp=draftValues($('inlineQuestions')),dialogDrafts=draftValues($('responses'))
 const notes=$('notes')?.value
 const scroll=$('view').scrollTop
 const open=$('questions').open
 const active=open&&$('scope').textContent!=='Central de respostas'
 await api('personal/save',{...values,version:privateVersion})
 privateBox.close()
 await load()
 recoverDrafts($('inlineQuestions'),temp)
 $('view').scrollTop=scroll
 if($('notes')&&notes!==undefined)$('notes').value=notes
 if(open){
  questions(active?d.jobs.find(x=>x.id===id):null)
  recoverDrafts($('responses'),dialogDrafts)
 }
}
function privateConsent(prefix,rows){
 const protectedJobs=rows.filter(j=>j.protected?.length)
 $(prefix+'Allow').checked=false
 $(prefix+'Consent').hidden=!protectedJobs.length
 $(prefix+'Which').textContent=protectedJobs.map(j=>j.company+' · '+j.title+' — '+j.protected.join(', ')).join('\n')
}
function personalVersion(prefix,j){
 if(!j.protected?.length)return ''
 if(!$(prefix+'Allow').checked)throw Error('Confira os dados protegidos e autorize o compartilhamento antes de enviar.')
 return d.protectedVersion
}
function durationField(q){
 const answer=q.value||''
 let years='',months=''
 if(/^\d+$/.test(answer)){
  const total=Number(answer)*(q.duration==='years'?12:1)
  years=Math.floor(total/12); months=total%12
 }else{
  const parsed=answer.match(/^(\d+) (?:years?|anos?) (?:and|e) (\d+) (?:months?|meses|mês)$/i)
  if(parsed){years=+parsed[1];months=+parsed[2]}
 }
 const values=(max,n)=>'<option value="">—</option>'+Array.from({length:max+1},(_,i)=>'<option '+(i===n?'selected':'')+'>'+i+'</option>').join('')
 return '<div class="duration" data-unit="'+q.duration+'" data-pt="'+(/anos|meses/i.test(q.label)?1:0)+'"><div class="row"><label>Anos<select aria-label="Anos de experiência">'+values(80,years)+'</select></label><label>Meses<select aria-label="Meses de experiência">'+values(11,months)+'</select></label><button type="button" onclick="zeroDuration(this)">Sem experiência</button></div><label>Resposta para o formulário<input name="'+q.code+'" value="'+esc(answer)+'" placeholder="Selecione a duração ou escreva aqui"></label></div>'
}
function syncDuration(box){
 const [y,m]=box.querySelectorAll('select')
 const input=box.querySelector('input')
 const years=+y.value,months=+m.value,pt=box.dataset.pt==='1'
 input.value=!y.value&&!m.value?'':box.dataset.unit==='months'?String(years*12+months):!months?String(years):
 pt?years+' '+(years===1?'ano':'anos')+' e '+months+' '+(months===1?'mês':'meses'):years+' '+(years===1?'year':'years')+' and '+months+' '+(months===1?'month':'months')
 input.dispatchEvent(new Event('input',{bubbles:true}))
}
function zeroDuration(button){
 const box=button.closest('.duration')
 for(const sel of box.querySelectorAll('select'))sel.value='0'
 syncDuration(box)
}
document.addEventListener('change',e=>{
 if(e.target.matches('.duration select'))syncDuration(e.target.closest('.duration'))
})
