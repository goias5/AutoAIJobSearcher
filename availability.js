const availabilityStarts = ['Imediata', 'Em até 15 dias', 'Em até 30 dias', 'Em até 60 dias', 'A combinar']
const availabilityShifts = ['Horário comercial', 'Manhã', 'Tarde', 'Noite', 'Madrugada', 'Flexível', 'Fins de semana']
const availabilityLevels = ['Básico', 'Intermediário', 'Avançado', 'Fluente', 'Nativo']
const availabilityLanguageCodes = 'aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kg ki kj kk kl km kn ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn no nr nv ny oc oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to tr ts tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu'
const availabilityLanguageNames = new Intl.DisplayNames('pt-BR', {type: 'language', fallback: 'none'})
const englishLanguageNames = new Intl.DisplayNames('en', {type: 'language', fallback: 'none'})
const languageLabels = new Map(availabilityLanguageCodes.split(' ').map(code => [availabilityLanguageNames.of(code), englishLanguageNames.of(code)]))
const availabilityLanguages = Array.from(new Set(availabilityLanguageCodes.split(' ').map(code => availabilityLanguageNames.of(code)).filter(Boolean)))
 .map(name => name.charAt(0).toLocaleUpperCase('pt-BR') + name.slice(1))
 .sort((left, right) => left.localeCompare(right, 'pt-BR'))

function availabilityOption(value, label, selected = false) {
 return '<option value="' + esc(value) + '"' + (selected ? ' selected' : '') + '>' + esc(label) + '</option>'
}

function setupAvailability() {
 const controls = $('availabilityControls')
 const fields = $('prefs').elements
 const start = fields.availability.value
 const date = /^A partir de (\d{2})\/(\d{2})\/(\d{4})$/.exec(start)
 const previousStart = start && !date && !availabilityStarts.includes(start)
 const savedHours = fields.hours.value.split('; ')
 const selectedShifts = savedHours.filter(value => availabilityShifts.includes(value))
 const hoursDetail = savedHours.filter(value => !availabilityShifts.includes(value)).join('; ')
 controls.innerHTML = `
  <label for="availabilityStart">Availability to start</label>
  <select id="availabilityStart" style="max-width:100%">
   ${availabilityOption('', 'Not provided')}
   ${availabilityStarts.map(value => availabilityOption(value, uiLabel(value), value === start)).join('')}
   ${availabilityOption('date', 'Starting on a specific date', !!date)}
   ${previousStart ? availabilityOption('previous', 'Previous · ' + start, true) : ''}
  </select>
  <div id="availabilityDateGroup"${date ? '' : ' hidden'}>
   <label for="availabilityDate">Start date</label>
   <input id="availabilityDate" type="date" style="max-width:220px" value="${date ? [date[3], date[2], date[1]].join('-') : ''}" required${date ? '' : ' disabled'}>
  </div>
  <fieldset style="margin:12px 0 0;border:0;padding:0">
   <legend>Preferred hours and shifts</legend>
   <div id="availabilityShifts" class="row">
    ${availabilityShifts.map(value => '<label><input type="checkbox" value="' + esc(value) + '"' +
     (selectedShifts.includes(value) ? ' checked' : '') + '> ' + esc(uiLabel(value)) + '</label>').join('')}
   </div>
   <label for="availabilityHoursDetail">Specific days or hours <small>(optional)</small></label>
   <input id="availabilityHoursDetail" placeholder="Example: Monday to Friday, 9 AM to 5 PM" value="${esc(hoursDetail)}">
  </fieldset>
  <label for="availabilityTimezone">Time zone <small>(optional)</small></label>
  <select id="availabilityTimezone" aria-describedby="availabilityTimezoneHelp" style="width:100%">
   ${availabilityTimezoneOptions(fields.timezone.value)}
  </select>
  <small id="availabilityTimezoneHelp">Daylight saving time may change the displayed offset.</small>
  <fieldset style="margin:12px 0;border:0;padding:0">
   <legend>Languages and proficiency</legend>
   <div id="availabilityLanguageRows"></div>
   <button id="availabilityAddLanguage" type="button" style="margin-top:6px">Add language</button>
  </fieldset>`
 const startSelect = $('availabilityStart')
 const dateInput = $('availabilityDate')
 function syncStart() {
  const useDate = startSelect.value === 'date'
  $('availabilityDateGroup').hidden = dateInput.disabled = !useDate
  fields.availability.value = useDate
   ? (dateInput.value ? 'A partir de ' + dateInput.value.split('-').reverse().join('/') : '')
   : startSelect.value === 'previous' ? start : startSelect.value
 }
 startSelect.addEventListener('change', syncStart)
 dateInput.addEventListener('input', syncStart)
 const shifts = $('availabilityShifts')
 const detail = $('availabilityHoursDetail')
 function syncHours() {
  const values = Array.from(shifts.querySelectorAll('input:checked'), checkbox => checkbox.value)
  if (detail.value.trim()) values.push(detail.value.trim())
  fields.hours.value = values.join('; ')
 }
 shifts.addEventListener('change', syncHours)
 detail.addEventListener('input', syncHours)
 $('availabilityTimezone').addEventListener('change', event => { fields.timezone.value = event.target.value })
 setupAvailabilityLanguages(fields.languages)
}

let availabilityZoneGroups
function availabilityTimezoneOptions(current) {
 if (!availabilityZoneGroups) {
  const groups = new Map()
  const now = new Date()
  const known = new Set([...availabilityTimezones.split(/\s+/), ...(Intl.supportedValuesOf?.('timeZone') || [])])
  known.delete('America/Sao_Paulo')
  known.delete('UTC')
  for (const zone of known) {
   const offset = availabilityTimezoneOffset(zone, now)
   if (!groups.has(offset)) groups.set(offset, [])
   groups.get(offset).push(zone)
  }
  availabilityZoneGroups = [...groups].sort(([left], [right]) => left - right).map(([offset, zones]) => ({
   label: Number.isFinite(offset) ? availabilityOffsetLabel(offset) : 'Other IANA time zones',
   offset,
   zones: zones.sort((left, right) => left.localeCompare(right, 'pt-BR'))
  }))
 }
 const featured = ['America/Sao_Paulo', 'UTC']
 const previousZone = current && !featured.includes(current) && !availabilityZoneGroups.some(group => group.zones.includes(current))
 const now = new Date()
 return availabilityOption('', 'Not provided') +
  featured.map(zone => availabilityOption(zone, availabilityTimezoneName(zone) + ' · ' +
   availabilityOffsetLabel(availabilityTimezoneOffset(zone, now)), current === zone)).join('') +
  (previousZone ? availabilityOption(current, 'Previous · ' + current, true) : '') +
  availabilityZoneGroups.map(({label, offset, zones}) => '<optgroup label="' + esc(label) + '">' +
   zones.map(zone => availabilityOption(zone, availabilityTimezoneName(zone) +
    (Number.isFinite(offset) ? ' · ' + label : ''), current === zone)).join('') +
   '</optgroup>').join('')
}

function availabilityTimezoneOffset(zone, date) {
 try {
  const parts = new Intl.DateTimeFormat('en-US', {timeZone: zone, timeZoneName: 'longOffset'}).formatToParts(date)
  const offset = parts.find(part => part.type === 'timeZoneName').value
  if (offset === 'GMT') return 0
  const [, sign, hours, minutes] = /^GMT([+-])(\d{2}):(\d{2})$/.exec(offset)
  return (sign === '-' ? -1 : 1) * (Number(hours) * 60 + Number(minutes))
 } catch {
  return Infinity
 }
}

function availabilityOffsetLabel(offset) {
 const absolute = Math.abs(offset)
 const hours = String(Math.floor(absolute / 60)).padStart(2, '0')
 const minutes = String(absolute % 60).padStart(2, '0')
 return 'UTC' + (offset < 0 ? '−' : '+') + hours + ':' + minutes
}

function availabilityTimezoneName(zone) {
 if (zone === 'UTC') return 'UTC'
 if (zone === 'America/Sao_Paulo') return 'São Paulo, Brazil (America/Sao_Paulo)'
 const name = zone.split('/').at(-1).replaceAll('_', ' ')
 return name === zone ? zone : name + ' (' + zone + ')'
}

function setupAvailabilityLanguages(field) {
 const rows = $('availabilityLanguageRows')
 function syncLanguages() {
  const values = []
  for (const row of rows.children) {
   const legacy = row.querySelector('input')
   if (legacy) {
    if (legacy.value.trim()) values.push(legacy.value.trim())
    continue
   }
   const [language, level] = row.querySelectorAll('select')
   language.required = !!level.value
   level.required = !!language.value
   if (language.value && level.value) values.push(language.value + ' (' + level.value + ')')
  }
  field.value = values.join('; ')
 }
 function addRow(value = '') {
  const row = document.createElement('div')
  row.className = 'row'
  row.style.marginTop = '6px'
  const match = /^(.+) \(([^()]+)\)$/.exec(value)
  if (!value || (match && availabilityLanguages.includes(match[1]) && availabilityLevels.includes(match[2]))) {
   row.innerHTML = `<select aria-label="Language" style="min-width:155px;max-width:100%">
    ${availabilityOption('', 'Choose language')}
    ${availabilityLanguages.map(language => availabilityOption(language, languageLabels.get(language.toLocaleLowerCase('pt-BR')) || language, language === match?.[1])).join('')}
   </select>
   <select aria-label="Proficiency level" style="max-width:100%">
    ${availabilityOption('', 'Choose level')}
    ${availabilityLevels.map(level => availabilityOption(level, uiLabel(level), level === match?.[2])).join('')}
   </select>`
  } else {
   row.innerHTML = '<label style="flex:1">Previously entered language<input value="' + esc(value) + '"></label>'
  }
  const remove = document.createElement('button')
  remove.type = 'button'
  remove.textContent = 'Remove'
  remove.setAttribute('aria-label', value ? 'Remove language ' + value : 'Remove language row')
  remove.addEventListener('click', () => {
   const focus = row.nextElementSibling?.querySelector('select, input') || $('availabilityAddLanguage')
   row.remove()
   syncLanguages()
   focus.focus()
  })
  row.append(remove)
  rows.append(row)
  return row
 }
 for (const value of field.value.split('; ').filter(Boolean)) addRow(value)
 if (!rows.children.length) addRow()
 rows.addEventListener('input', syncLanguages)
 $('availabilityAddLanguage').addEventListener('click', () => { addRow().querySelector('select').focus() })
}

// Identificadores de zonas e aliases da base de fusos IANA 2026f.
const availabilityTimezones = `Africa/Abidjan Africa/Accra Africa/Addis_Ababa Africa/Algiers Africa/Asmara Africa/Asmera
Africa/Bamako Africa/Bangui Africa/Banjul Africa/Bissau Africa/Blantyre Africa/Brazzaville
Africa/Bujumbura Africa/Cairo Africa/Casablanca Africa/Ceuta Africa/Conakry Africa/Dakar
Africa/Dar_es_Salaam Africa/Djibouti Africa/Douala Africa/El_Aaiun Africa/Freetown Africa/Gaborone
Africa/Harare Africa/Johannesburg Africa/Juba Africa/Kampala Africa/Khartoum Africa/Kigali
Africa/Kinshasa Africa/Lagos Africa/Libreville Africa/Lome Africa/Luanda Africa/Lubumbashi
Africa/Lusaka Africa/Malabo Africa/Maputo Africa/Maseru Africa/Mbabane Africa/Mogadishu
Africa/Monrovia Africa/Nairobi Africa/Ndjamena Africa/Niamey Africa/Nouakchott Africa/Ouagadougou
Africa/Porto-Novo Africa/Sao_Tome Africa/Timbuktu Africa/Tripoli Africa/Tunis Africa/Windhoek
America/Adak America/Anchorage America/Anguilla America/Antigua America/Araguaina
America/Argentina/Buenos_Aires America/Argentina/Catamarca America/Argentina/ComodRivadavia
America/Argentina/Cordoba America/Argentina/Jujuy America/Argentina/La_Rioja
America/Argentina/Mendoza America/Argentina/Rio_Gallegos America/Argentina/Salta
America/Argentina/San_Juan America/Argentina/San_Luis America/Argentina/Tucuman
America/Argentina/Ushuaia America/Aruba America/Asuncion America/Atikokan America/Atka America/Bahia
America/Bahia_Banderas America/Barbados America/Belem America/Belize America/Blanc-Sablon
America/Boa_Vista America/Bogota America/Boise America/Buenos_Aires America/Cambridge_Bay
America/Campo_Grande America/Cancun America/Caracas America/Catamarca America/Cayenne America/Cayman
America/Chicago America/Chihuahua America/Ciudad_Juarez America/Coral_Harbour America/Cordoba
America/Costa_Rica America/Coyhaique America/Creston America/Cuiaba America/Curacao
America/Danmarkshavn America/Dawson America/Dawson_Creek America/Denver America/Detroit
America/Dominica America/Edmonton America/Eirunepe America/El_Salvador America/Ensenada
America/Fort_Nelson America/Fort_Wayne America/Fortaleza America/Glace_Bay America/Godthab
America/Goose_Bay America/Grand_Turk America/Grenada America/Guadeloupe America/Guatemala
America/Guayaquil America/Guyana America/Halifax America/Havana America/Hermosillo
America/Indiana/Indianapolis America/Indiana/Knox America/Indiana/Marengo America/Indiana/Petersburg
America/Indiana/Tell_City America/Indiana/Vevay America/Indiana/Vincennes America/Indiana/Winamac
America/Indianapolis America/Inuvik America/Iqaluit America/Jamaica America/Jujuy America/Juneau
America/Kentucky/Louisville America/Kentucky/Monticello America/Knox_IN America/Kralendijk
America/La_Paz America/Lima America/Los_Angeles America/Louisville America/Lower_Princes
America/Maceio America/Managua America/Manaus America/Marigot America/Martinique America/Matamoros
America/Mazatlan America/Mendoza America/Menominee America/Merida America/Metlakatla
America/Mexico_City America/Miquelon America/Moncton America/Monterrey America/Montevideo
America/Montreal America/Montserrat America/Nassau America/New_York America/Nipigon America/Nome
America/Noronha America/North_Dakota/Beulah America/North_Dakota/Center
America/North_Dakota/New_Salem America/Nuuk America/Ojinaga America/Panama America/Pangnirtung
America/Paramaribo America/Phoenix America/Port-au-Prince America/Port_of_Spain America/Porto_Acre
America/Porto_Velho America/Puerto_Rico America/Punta_Arenas America/Rainy_River
America/Rankin_Inlet America/Recife America/Regina America/Resolute America/Rio_Branco
America/Rosario America/Santa_Isabel America/Santarem America/Santiago America/Santo_Domingo
America/Sao_Paulo America/Scoresbysund America/Shiprock America/Sitka America/St_Barthelemy
America/St_Johns America/St_Kitts America/St_Lucia America/St_Thomas America/St_Vincent
America/Swift_Current America/Tegucigalpa America/Thule America/Thunder_Bay America/Tijuana
America/Toronto America/Tortola America/Vancouver America/Virgin America/Whitehorse America/Winnipeg
America/Yakutat America/Yellowknife Antarctica/Casey Antarctica/Davis Antarctica/DumontDUrville
Antarctica/Macquarie Antarctica/Mawson Antarctica/McMurdo Antarctica/Palmer Antarctica/Rothera
Antarctica/South_Pole Antarctica/Syowa Antarctica/Troll Antarctica/Vostok Arctic/Longyearbyen
Asia/Aden Asia/Almaty Asia/Amman Asia/Anadyr Asia/Aqtau Asia/Aqtobe Asia/Ashgabat Asia/Ashkhabad
Asia/Atyrau Asia/Baghdad Asia/Bahrain Asia/Baku Asia/Bangkok Asia/Barnaul Asia/Beirut Asia/Bishkek
Asia/Brunei Asia/Calcutta Asia/Chita Asia/Choibalsan Asia/Chongqing Asia/Chungking Asia/Colombo
Asia/Dacca Asia/Damascus Asia/Dhaka Asia/Dili Asia/Dubai Asia/Dushanbe Asia/Famagusta Asia/Gaza
Asia/Harbin Asia/Hebron Asia/Ho_Chi_Minh Asia/Hong_Kong Asia/Hovd Asia/Irkutsk Asia/Istanbul
Asia/Jakarta Asia/Jayapura Asia/Jerusalem Asia/Kabul Asia/Kamchatka Asia/Karachi Asia/Kashgar
Asia/Kathmandu Asia/Katmandu Asia/Khandyga Asia/Kolkata Asia/Krasnoyarsk Asia/Kuala_Lumpur
Asia/Kuching Asia/Kuwait Asia/Macao Asia/Macau Asia/Magadan Asia/Makassar Asia/Manila Asia/Muscat
Asia/Nicosia Asia/Novokuznetsk Asia/Novosibirsk Asia/Omsk Asia/Oral Asia/Phnom_Penh Asia/Pontianak
Asia/Pyongyang Asia/Qatar Asia/Qostanay Asia/Qyzylorda Asia/Rangoon Asia/Riyadh Asia/Saigon
Asia/Sakhalin Asia/Samarkand Asia/Seoul Asia/Shanghai Asia/Singapore Asia/Srednekolymsk Asia/Taipei
Asia/Tashkent Asia/Tbilisi Asia/Tehran Asia/Tel_Aviv Asia/Thimbu Asia/Thimphu Asia/Tokyo Asia/Tomsk
Asia/Ujung_Pandang Asia/Ulaanbaatar Asia/Ulan_Bator Asia/Urumqi Asia/Ust-Nera Asia/Vientiane
Asia/Vladivostok Asia/Yakutsk Asia/Yangon Asia/Yekaterinburg Asia/Yerevan Atlantic/Azores
Atlantic/Bermuda Atlantic/Canary Atlantic/Cape_Verde Atlantic/Faeroe Atlantic/Faroe
Atlantic/Jan_Mayen Atlantic/Madeira Atlantic/Reykjavik Atlantic/South_Georgia Atlantic/St_Helena
Atlantic/Stanley Australia/ACT Australia/Adelaide Australia/Brisbane Australia/Broken_Hill
Australia/Canberra Australia/Currie Australia/Darwin Australia/Eucla Australia/Hobart Australia/LHI
Australia/Lindeman Australia/Lord_Howe Australia/Melbourne Australia/NSW Australia/North
Australia/Perth Australia/Queensland Australia/South Australia/Sydney Australia/Tasmania
Australia/Victoria Australia/West Australia/Yancowinna Brazil/Acre Brazil/DeNoronha Brazil/East
Brazil/West CET CST6CDT Canada/Atlantic Canada/Central Canada/Eastern Canada/Mountain
Canada/Newfoundland Canada/Pacific Canada/Saskatchewan Canada/Yukon Chile/Continental
Chile/EasterIsland Cuba EET EST EST5EDT Egypt Eire Etc/GMT Etc/GMT+0 Etc/GMT+1 Etc/GMT+10 Etc/GMT+11
Etc/GMT+12 Etc/GMT+2 Etc/GMT+3 Etc/GMT+4 Etc/GMT+5 Etc/GMT+6 Etc/GMT+7 Etc/GMT+8 Etc/GMT+9 Etc/GMT-0
Etc/GMT-1 Etc/GMT-10 Etc/GMT-11 Etc/GMT-12 Etc/GMT-13 Etc/GMT-14 Etc/GMT-2 Etc/GMT-3 Etc/GMT-4
Etc/GMT-5 Etc/GMT-6 Etc/GMT-7 Etc/GMT-8 Etc/GMT-9 Etc/GMT0 Etc/Greenwich Etc/UCT Etc/UTC
Etc/Universal Etc/Zulu Europe/Amsterdam Europe/Andorra Europe/Astrakhan Europe/Athens Europe/Belfast
Europe/Belgrade Europe/Berlin Europe/Bratislava Europe/Brussels Europe/Bucharest Europe/Budapest
Europe/Busingen Europe/Chisinau Europe/Copenhagen Europe/Dublin Europe/Gibraltar Europe/Guernsey
Europe/Helsinki Europe/Isle_of_Man Europe/Istanbul Europe/Jersey Europe/Kaliningrad Europe/Kiev
Europe/Kirov Europe/Kyiv Europe/Lisbon Europe/Ljubljana Europe/London Europe/Luxembourg
Europe/Madrid Europe/Malta Europe/Mariehamn Europe/Minsk Europe/Monaco Europe/Moscow Europe/Nicosia
Europe/Oslo Europe/Paris Europe/Podgorica Europe/Prague Europe/Riga Europe/Rome Europe/Samara
Europe/San_Marino Europe/Sarajevo Europe/Saratov Europe/Simferopol Europe/Skopje Europe/Sofia
Europe/Stockholm Europe/Tallinn Europe/Tirane Europe/Tiraspol Europe/Ulyanovsk Europe/Uzhgorod
Europe/Vaduz Europe/Vatican Europe/Vienna Europe/Vilnius Europe/Volgograd Europe/Warsaw
Europe/Zagreb Europe/Zaporozhye Europe/Zurich Factory GB GB-Eire GMT GMT+0 GMT-0 GMT0 Greenwich HST
Hongkong Iceland Indian/Antananarivo Indian/Chagos Indian/Christmas Indian/Cocos Indian/Comoro
Indian/Kerguelen Indian/Mahe Indian/Maldives Indian/Mauritius Indian/Mayotte Indian/Reunion Iran
Israel Jamaica Japan Kwajalein Libya MET MST MST7MDT Mexico/BajaNorte Mexico/BajaSur Mexico/General
NZ NZ-CHAT Navajo PRC PST8PDT Pacific/Apia Pacific/Auckland Pacific/Bougainville Pacific/Chatham
Pacific/Chuuk Pacific/Easter Pacific/Efate Pacific/Enderbury Pacific/Fakaofo Pacific/Fiji
Pacific/Funafuti Pacific/Galapagos Pacific/Gambier Pacific/Guadalcanal Pacific/Guam Pacific/Honolulu
Pacific/Johnston Pacific/Kanton Pacific/Kiritimati Pacific/Kosrae Pacific/Kwajalein Pacific/Majuro
Pacific/Marquesas Pacific/Midway Pacific/Nauru Pacific/Niue Pacific/Norfolk Pacific/Noumea
Pacific/Pago_Pago Pacific/Palau Pacific/Pitcairn Pacific/Pohnpei Pacific/Ponape Pacific/Port_Moresby
Pacific/Rarotonga Pacific/Saipan Pacific/Samoa Pacific/Tahiti Pacific/Tarawa Pacific/Tongatapu
Pacific/Truk Pacific/Wake Pacific/Wallis Pacific/Yap Poland Portugal ROC ROK Singapore Turkey UCT
US/Alaska US/Aleutian US/Arizona US/Central US/East-Indiana US/Eastern US/Hawaii US/Indiana-Starke
US/Michigan US/Mountain US/Pacific US/Samoa UTC Universal W-SU WET Zulu`
