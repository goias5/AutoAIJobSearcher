const locationQuery = value => value.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('pt-BR').trim().replace(/\s+/g, ' ')
let locationCatalog

async function setupLocations() {
 const root = $('locationControls')
 const form = $('prefs')
 const placeValue = form.elements.places
 const countryValue = form.elements.countries
 placeValue.value = d.p.places || ''
 countryValue.value = d.p.countries || ''
 const loading = document.createElement('p')
 loading.textContent = 'Loading cities, regions, and countries…'
 root.replaceChildren(loading)

 let data
 try {
  locationCatalog ||= fetch('/geo/locations.json').then(response => {
   if (!response.ok) throw new Error('Location catalog unavailable')
   return response.json()
  })
  data = await locationCatalog
 } catch {
  locationCatalog = undefined
  loading.textContent = 'The location catalog is unavailable. Reopen your profile to try again.'
  return
 }
 if (!loading.isConnected) return

 let selectedPlaces
 try {
  selectedPlaces = JSON.parse(placeValue.value)
  if (!Array.isArray(selectedPlaces)) throw new Error()
  selectedPlaces = selectedPlaces.filter(place => typeof place === 'string' || (place && typeof place.name === 'string' && typeof place.country === 'string'))
 } catch {
  selectedPlaces = placeValue.value.split(',').map(item => item.trim()).filter(Boolean)
 }
 const selectedCountries = new Set(countryValue.value.split(',').map(code => code.trim().toUpperCase()).filter(Boolean))
 const names = data.countries
 const regionNames = new Intl.DisplayNames('en', {type:'region', fallback:'none'})
 const countryName = code => regionNames.of(code.toUpperCase()) || names[code]?.[0] || code
 const placeLabel = item => typeof item === 'string' ? item : [item.name, item.region, countryName(item.country)].filter(Boolean).join(', ')
 const labelKey = item => locationQuery(placeLabel(item))

 root.innerHTML = '<div style="grid-column:1/-1;min-width:0">' +
  '<label for="cityQuery">Cities and regions</label>' +
  '<input id="cityQuery" type="search" placeholder="Example: Goiânia or Goiás" autocomplete="off" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="cityResults">' +
  '<div id="cityResults" role="listbox" aria-label="Location suggestions" hidden style="max-height:15rem;overflow:auto"></div>' +
  '<div id="cityChips" aria-label="Selected locations" style="display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.4rem"></div>' +
  '<details style="margin-top:.65rem"><summary id="countrySummary">Countries and territories</summary>' +
  '<label for="countryQuery">Search for a country or territory</label>' +
  '<input id="countryQuery" type="search" placeholder="Example: Brazil or BR" autocomplete="off">' +
  '<div id="countryResults" style="max-height:14rem;overflow:auto"></div></details>' +
  '<div id="countryChips" aria-label="Selected countries" style="display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.4rem"></div>' +
  '<small>Jobs can match any selected city, region, or country.</small></div>'

 const cityInput = $('cityQuery')
 const cityResults = $('cityResults')
 const countryInput = $('countryQuery')
 const countryResults = $('countryResults')
 const countries = Object.keys(names).sort((a, b) => countryName(a).localeCompare(countryName(b), 'en'))
 const regions = data.places.map(([name, region, country, code, kind = 'city', aliases = []]) => {
  const item = {name, region, country, code, kind}
  const labels = [name, ...aliases].map(label => label.toLowerCase())
  const nameKeys = labels.map(locationQuery)
  return {item, labels, nameKeys, fullKey: locationQuery([placeLabel(item), ...(names[country] ?? []), code].join(' ')).replaceAll(',', '')}
 })
 const flag = code => {
  const img = document.createElement('img')
  img.alt = ''
  img.width = 20
  img.height = 15
  img.loading = 'lazy'
  img.style.verticalAlign = 'middle'
  if (Object.hasOwn(names, code)) img.src = '/geo/flags/' + code.toLowerCase() + '.svg'
  return img
 }
 const chip = (text, remove, code) => {
  const button = document.createElement('button')
  button.type = 'button'
  button.setAttribute('aria-label', 'Remove ' + text)
  if (code) button.append(flag(code), ' ')
  button.append(text + ' ×')
  button.addEventListener('click', remove)
  return button
 }
 const drawPlaces = () => {
  $('cityChips').replaceChildren(...selectedPlaces.map((item, index) => chip(placeLabel(item), () => {
   selectedPlaces.splice(index, 1)
   savePlaces()
   cityInput.focus()
  })))
 }
 const savePlaces = () => {
  placeValue.value = selectedPlaces.length ? JSON.stringify(selectedPlaces) : ''
  drawPlaces()
  drawResults()
 }
 let results = []
 let activeIndex = -1

 function activate(index) {
  const options = [...cityResults.children].filter(node => node.getAttribute('role') === 'option')
  activeIndex = index
  options.forEach((node, i) => {
   node.setAttribute('aria-selected', String(i === index))
   node.style.backgroundColor = i === index ? '#eaf8f3' : ''
  })
  if (options[index]) {
   cityInput.setAttribute('aria-activedescendant', options[index].id)
   options[index].scrollIntoView({block: 'nearest'})
  } else {
   cityInput.removeAttribute('aria-activedescendant')
  }
 }

 function drawResults() {
  const query = locationQuery(cityInput.value).replaceAll(',', ' ').replace(/\s+/g, ' ').trim()
  cityResults.replaceChildren()
  results = []
  if (query.length >= 2) {
   const literal = cityInput.value.trim().toLowerCase()
   const words = query.split(' ')
   const picked = new Set(selectedPlaces.map(labelKey))
   const matches = []
   for (const {item, labels, nameKeys, fullKey} of regions) {
    let rank = 3
    if (nameKeys.includes(query)) rank = 0
    else if (labels.some(label => label.startsWith(literal))) rank = 0.5
    else if (nameKeys.some(key => key.startsWith(query))) rank = 1
    else if (words.every(word => fullKey.includes(word))) rank = 2
    if (rank < 3 && !picked.has(labelKey(item))) matches.push({item, rank})
   }
   matches.sort((a, b) => a.rank - b.rank)
   results = matches.slice(0, 12).map(entry => entry.item)
   if (!results.length && !picked.has(locationQuery(cityInput.value))) results.push(cityInput.value.trim())
   results.forEach((item, index) => {
    const row = document.createElement('button')
    row.id = 'city-result-' + index
    row.type = 'button'
    row.tabIndex = -1
    row.setAttribute('role', 'option')
    row.setAttribute('aria-selected', 'false')
    row.style.cssText = 'display:block;width:100%;text-align:left;margin:.2rem 0'
    row.textContent = typeof item === 'string' ? 'Add “' + item + '”' : placeLabel(item)
    row.addEventListener('mousedown', event => event.preventDefault())
    row.addEventListener('click', () => pick(index))
    cityResults.append(row)
   })
  }
  cityResults.hidden = !results.length
  cityInput.setAttribute('aria-expanded', String(!!results.length))
  activate(-1)
 }

 function pick(index) {
  if (!results[index]) return
  selectedPlaces.push(results[index])
  cityInput.value = ''
  savePlaces()
  cityInput.focus()
 }
 cityInput.addEventListener('input', drawResults)
 cityInput.addEventListener('focus', drawResults)
 cityInput.addEventListener('blur', () => {
  cityResults.hidden = true
  cityInput.setAttribute('aria-expanded', 'false')
  activate(-1)
 })
 cityInput.addEventListener('keydown', event => {
  if (event.key === 'Escape' && !cityResults.hidden) {
   event.preventDefault()
   cityResults.hidden = true
   cityInput.setAttribute('aria-expanded', 'false')
   activate(-1)
  }
  if (event.key === 'Enter') {
   event.preventDefault()
   if (!cityResults.hidden) pick(Math.max(0, activeIndex))
  }
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
   if (cityResults.hidden) drawResults()
   if (!results.length) return
   event.preventDefault()
   const next = activeIndex < 0
    ? (event.key === 'ArrowUp' ? results.length - 1 : 0)
    : (activeIndex + (event.key === 'ArrowUp' ? -1 : 1) + results.length) % results.length
   activate(next)
  }
 })

 function drawCountries() {
  const query = locationQuery(countryInput.value)
  const shown = countries.filter(code => [code, countryName(code), ...names[code]].some(name => locationQuery(name).includes(query)))
  const rows = shown.map(code => {
   const label = document.createElement('label')
   label.style.cssText = 'display:flex;align-items:center;gap:.45rem;margin:.25rem 0'
   const box = document.createElement('input')
   box.type = 'checkbox'
   box.checked = selectedCountries.has(code)
   box.dataset.country = code
   box.style.width = 'auto'
   box.addEventListener('change', () => {
    if (box.checked) selectedCountries.add(code)
    else selectedCountries.delete(code)
    saveCountries()
   })
   label.append(box, flag(code), countryName(code))
   return label
  })
  countryResults.replaceChildren(...(rows.length ? rows : ['No countries found.']))
 }

 function drawCountryChips() {
  const count = selectedCountries.size
  $('countrySummary').textContent = 'Countries and territories' + (count ? ' (' + count + ')' : '')
  $('countryChips').replaceChildren(...[...selectedCountries].map(code => chip(countryName(code), () => {
   selectedCountries.delete(code)
   const box = [...countryResults.querySelectorAll('input')].find(input => input.dataset.country === code)
   if (box) box.checked = false
   saveCountries()
   $('countrySummary').focus()
  }, code)))
 }
 function saveCountries() {
  countryValue.value = [...selectedCountries].join(',')
  drawCountryChips()
 }
 countryInput.addEventListener('input', drawCountries)
 countryInput.addEventListener('keydown', event => {
  if (event.key === 'Enter') event.preventDefault()
 })
 drawPlaces()
 drawCountries()
 drawCountryChips()
}
