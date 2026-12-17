// Liftler V1: zeigt window.LIFTLER (aus daten.js) im Holzschnitt-Design 14b.
// Keine Bibliotheken, kein Server nötig. Fehlende Werte erscheinen als "n/a" oder "–", nie als 0.
(function () {
  'use strict';
  const D = window.LIFTLER;
  const TZ = 'Europe/Vienna';
  const ALT_STUNDEN = 6; // ab so vielen Stunden seit dem Abruf wird ein Hinweis angezeigt

  const WX_TXT = { sun: 'Sunny', partly: 'Partly sunny', cloud: 'Cloudy', snow: 'Snowfall', rain: 'Rain' };
  const LVL_TXT = { 1: 'Poor snow', 2: 'Fair snow', 3: 'Good snow' };
  const PART_TXT = { snow: 'snow', fresh: 'fresh', sun: 'sun', wind: 'wind', slopes: 'slopes', rain: 'rain' };

  const state = { day: null, open: null };

  // ---------- kleine Helfer ----------
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const na = (v, f) => (v === null || v === undefined ? 'n/a' : f ? f(v) : String(v));
  const num = (n) => String(n).replace('-', '−');
  const euro = (v) => '€' + Number(v).toFixed(2);
  const datumWien = (d) => new Intl.DateTimeFormat('en-CA', { timeZone: TZ }).format(d); // JJJJ-MM-TT
  const plusTage = (iso, n) => { const d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const wochentag = (iso, lang) => new Date(iso + 'T12:00:00Z').toLocaleDateString('en-GB', { weekday: lang ? 'long' : 'short', day: lang ? undefined : 'numeric', month: lang ? undefined : 'short', timeZone: 'UTC' });
  const uhrzeit = (iso) => new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: TZ });
  const zeitpunkt = (iso) => new Date(iso).toLocaleString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: TZ });

  function tagLabel(iso) {
    const heute = datumWien(new Date());
    if (iso === heute) return 'Today';
    if (iso === plusTage(heute, 1)) return 'Tomorrow';
    return wochentag(iso, true);
  }

  // ---------- Holzschnitt-Vignette: Himmel = Wetter, Weiß = Schneelage ----------
  function himmel(wx) {
    switch (wx) {
      case 'sun': return '<rect width="110" height="84" fill="#efc95a"/>' +
        '<path d="M60 22 A22 22 0 0 1 104 22 M52 22 A30 30 0 0 1 112 22 M44 22 A38 38 0 0 1 120 22" fill="none" stroke="#f6dc8c" stroke-width="2"/>' +
        '<circle cx="82" cy="22" r="11" fill="#d9611e"/>';
      case 'partly': return '<rect width="110" height="84" fill="#7e1b28"/>' +
        '<path d="M58 20 A24 24 0 0 1 106 20 M50 20 A32 32 0 0 1 114 20" fill="none" stroke="#a63239" stroke-width="2"/>' +
        '<circle cx="82" cy="20" r="10" fill="#e8b52a"/>' +
        '<polygon points="40,30 46,22 58,24 64,16 78,18 84,26 94,28 92,34 44,36" fill="#5f6b5c"/>';
      case 'cloud': return '<rect width="110" height="84" fill="#5f6b5c"/>' +
        '<polygon points="0,14 18,8 40,13 62,6 90,12 110,8 110,20 84,24 58,18 30,24 0,22" fill="#8c977f"/>' +
        '<polygon points="10,32 34,27 60,31 88,26 110,30 110,36 70,38 30,37 10,38" fill="#7b8670"/>';
      case 'snow': return '<rect width="110" height="84" fill="#1d2b55"/><g fill="#e7eef1">' +
        [[12, 10, 1.6], [30, 20, 1.4], [48, 8, 1.6], [66, 18, 1.4], [84, 9, 1.6], [100, 22, 1.4], [20, 34, 1.4], [92, 36, 1.4], [56, 30, 1.2]]
          .map((c) => `<circle cx="${c[0]}" cy="${c[1]}" r="${c[2]}"/>`).join('') + '</g>';
      case 'rain': return '<rect width="110" height="84" fill="#4c5648"/>' +
        '<polygon points="0,12 22,6 46,11 70,5 96,10 110,7 110,18 80,22 52,16 24,21 0,19" fill="#6f7a64"/>' +
        '<path d="M14 26l-4 9M32 30l-4 9M50 24l-4 9M68 29l-4 9M86 25l-4 9M102 31l-4 9" stroke="#1b1512" stroke-width="1.6"/>';
      default: return '<rect width="110" height="84" fill="#d8ccb0"/>' +
        '<path d="M8 14h30M60 22h40M20 30h26" stroke="#bfb194" stroke-width="2"/>';
    }
  }
  function schnee(lvl) {
    if (lvl === 3) return '<polygon points="46,24 58,40 53,38 50,46 44,40 38,46 34,40 40,32" fill="#e7eef1"/>' +
      '<polygon points="72,36 84,46 78,46 74,52 70,46 66,48" fill="#e7eef1"/>' +
      '<polygon points="18,40 24,47 19,47 16,51 13,46" fill="#e7eef1"/>' +
      '<polygon points="-2,68 30,62 60,66 112,60 112,84 -2,84" fill="#e7eef1"/>' +
      '<path d="M8 74h20M40 78h26M74 72h22M20 80h14" stroke="#9fbcd3" stroke-width="1.6"/>';
    if (lvl === 2) return '<polygon points="46,24 54,35 50,34 47,39 43,34 41,36" fill="#e7eef1"/>' +
      '<polygon points="72,36 79,42 75,42 72,45 69,42" fill="#e7eef1"/>' +
      '<polygon points="-2,70 30,66 60,70 112,64 112,84 -2,84" fill="#7e1b28"/>' +
      '<polygon points="-2,74 24,70 40,76 30,84 -2,84" fill="#e7eef1"/>' +
      '<polygon points="62,78 84,72 112,76 112,84 58,84" fill="#e7eef1"/>';
    if (lvl === 1) return '<polygon points="46,24 50,30 47,30 45,32 43,29" fill="#e7eef1"/>' +
      '<polygon points="-2,70 30,66 60,70 112,64 112,84 -2,84" fill="#7e1b28"/>' +
      '<path d="M10 76h18M44 80h22M80 74h20" stroke="#a63239" stroke-width="1.6"/>';
    return '<polygon points="-2,70 30,66 60,70 112,64 112,84 -2,84" fill="#6b4a3a"/>';
  }
  function vignette(x) {
    const label = (WX_TXT[x.wx] || 'No forecast') + ', ' + (LVL_TXT[x.level] || 'snow unknown');
    return `<svg viewBox="0 0 110 84" role="img" aria-label="${esc(label)}"><g filter="url(#rough)">` +
      himmel(x.wx) +
      '<polygon points="-2,70 18,40 28,50 46,24 62,46 72,36 94,56 112,46 112,84 -2,84" fill="#22408c"/>' +
      '<polygon points="46,24 40,44 46,70 30,70 28,50" fill="#142a57"/>' +
      '<polygon points="72,36 68,50 74,72 60,72 62,46" fill="#142a57"/>' +
      schnee(x.level) + '</g></svg>';
  }

  // ---------- Texte je Karte ----------
  function frisch(x, lang) {
    if (x.fresh_cm === null || x.fresh_cm === undefined) return lang ? 'n/a' : '–';
    return x.fresh_cm > 0 ? '+' + x.fresh_cm : '0';
  }
  function preisKurz(p) {
    if (p.day !== null && p.day !== undefined) return (p.kind === 'dynamic' ? 'from ' : '') + euro(p.day);
    return p.kind === 'dynamic' ? 'Dynamic price' : 'Price n/a';
  }
  function lifteKurz(a) {
    const l = a.lifts;
    if (!l || l.open === null || l.open === undefined) return 'Lifts n/a';
    return 'Lifts ' + l.open + (l.total ? '/' + l.total : ' open');
  }
  function pistenText(p) {
    if (!p) return 'n/a';
    if (p.open !== null && p.open !== undefined) return p.open + (p.total ? ' of ' + p.total : '') + ' runs';
    if (p.open_km !== null && p.open_km !== undefined) return p.open_km + (p.total_km ? ' of ' + p.total_km : '') + ' km';
    return 'n/a';
  }
  function standText(b) {
    if (!b) return '';
    const t = b.time ? uhrzeit(b.time) : '';
    return (b.time_kind === 'reported' ? 'reported ' : 'fetched ') + t + (b.stale ? ', old' : '');
  }

  function karte(a, x) {
    const offen = state.open === a.id;
    const beste = x.rank === 1;
    const temp = x.temp_max === null || x.temp_max === undefined ? 'n/a' : num(x.temp_max) + '°';
    const station = x.mountain_from === 'station' ? '*' : '';
    let html = `<article class="karte${beste ? ' beste' : ''}">` +
      `<button type="button" aria-expanded="${offen}" data-id="${esc(a.id)}" aria-label="${esc(a.name)}, rank ${x.rank}">` +
      `<span class="bild">${vignette(x)}<span class="rang">${x.rank}</span></span>` +
      '<span class="text">' +
      `<span class="kopfzeile"><span class="name">${esc(a.short)}</span><span class="wert">${x.score.toFixed(1)}</span></span>` +
      '<span class="zahlen">' +
      `<span><b>${na(x.mountain_cm)}${station}<small> cm</small></b><i>mountain</i></span>` +
      `<span><b>${frisch(x)}<small> cm</small></b><i>fresh</i></span>` +
      `<span><b>${temp}</b><i>${esc((WX_TXT[x.wx] || 'no forecast').toLowerCase())}</i></span>` +
      '</span>' +
      `<span class="unter">${esc(preisKurz(x.price))} · ${esc(lifteKurz(a))}</span>` +
      (x.alerts.length ? `<span class="warn">${esc(x.alerts.join(' · '))}</span>` : '') +
      '</span></button>';
    if (offen) html += details(a, x);
    return html + '</article>';
  }

  function details(a, x) {
    const p = x.price;
    const tal = na(x.valley_cm);
    const berg = na(x.mountain_cm) + (x.mountain_from === 'station' ? '*' : '');
    const zustand = x.slopes || 'not reported';
    const temp = x.temp_min === null || x.temp_min === undefined ? 'n/a' : num(x.temp_min) + '° to ' + num(x.temp_max) + '°';
    const teile = Object.entries(x.parts).map(([k, v]) =>
      `${PART_TXT[k]} ${Math.round(v.points)}${v.max ? '/' + v.max : ''}${v.missing ? ' (n/a)' : ''}`).join(' · ');
    const preis = p.day === null || p.day === undefined ? (p.kind === 'dynamic' ? 'dynamic' : 'n/a') :
      (p.kind === 'dynamic' ? 'from ' : '') + euro(p.day) + ' / ' + (p.half === null || p.half === undefined ? 'n/a' : euro(p.half));
    const links = [`<a href="${esc(a.directions)}" target="_blank" rel="noopener">Directions →</a>`];
    if (p.url) links.push(`<a href="${esc(p.url)}" target="_blank" rel="noopener">Tickets →</a>`);
    return '<div class="details">' +
      `<div><span>Mountain / valley</span><br><b>${berg} / ${tal} cm</b></div>` +
      `<div><span>Fresh snow</span><br><b>${frisch(x, true)} cm</b></div>` +
      `<div><span>Slopes</span><br><b>${esc(zustand)}</b><br><span class="klein">${esc(pistenText(a.pistes))}</span></div>` +
      `<div><span>Sun, gusts</span><br><b>${na(x.sun_h, (v) => v + ' h')}, ${na(x.gusts_kmh, (v) => v + ' km/h')}</b><br><span class="klein">${temp}, 9–16 h</span></div>` +
      `<div><span>Day / from noon</span><br><b>${esc(preis)}</b>${p.note ? `<br><span class="klein">${esc(p.note)}</span>` : ''}</div>` +
      `<div><span>Lifts open</span><br><b>${esc(lifteKurz(a).replace('Lifts ', ''))}</b><br><span class="klein">${esc(standText(a.lifts))}</span></div>` +
      (a.avalanche ? `<div class="breit"><span>Avalanche danger</span><br><b>${esc(a.avalanche)}</b></div>` : '') +
      `<div class="breit klein">Score parts: ${esc(teile)}. Snow report: ${esc(a.snow_source || 'n/a')}${a.snow_time ? ', ' + esc(zeitpunkt(a.snow_time)) : ', no time given'}${a.snow_stale ? ' (old)' : ''}.` +
      (x.mountain_from === 'station' ? ' *From a weather station, the area reports no value.' : '') + '</div>' +
      `<div class="breit links">${links.join('')}</div>` +
      '</div>';
  }

  // ---------- Seite aufbauen ----------
  function sichtbareTage() {
    const heute = datumWien(new Date());
    const ab = D.days.filter((d) => d.date >= heute);
    return ab.length ? ab : D.days.slice(-1);
  }

  function zeichnen() {
    const tage = sichtbareTage();
    if (!tage.some((d) => d.date === state.day)) state.day = tage[0].date;

    document.getElementById('tage').innerHTML = tage.map((d) =>
      `<button type="button" class="tag" data-day="${d.date}" aria-pressed="${d.date === state.day}">${esc(tagLabel(d.date))}</button>`).join('');

    const reihe = D.areas.filter((a) => a.days[state.day])
      .sort((p, q) => p.days[state.day].rank - q.days[state.day].rank);
    document.getElementById('liste').innerHTML = reihe.length ? reihe.map((a) => karte(a, a.days[state.day])).join('') :
      '<p class="leer">No data for this day.</p>';

    const stunden = (Date.now() - new Date(D.fetched).getTime()) / 3.6e6;
    const tag = D.days.find((d) => d.date === state.day);
    const ausfall = D.sources.filter((s) => !s.ok).map((s) => s.name);
    document.getElementById('fuss').innerHTML =
      `<p${stunden >= ALT_STUNDEN ? ' class="alt"' : ''}>Data fetched ${esc(zeitpunkt(D.fetched))}${stunden >= ALT_STUNDEN ? ', ' + Math.round(stunden) + ' hours ago' : ''}.` +
      (ausfall.length ? ` Not reached: ${esc(ausfall.join(', '))}; older values are marked.` : ' All sources reached.') + '</p>' +
      (tag && tag.close ? '<p>The top two are within 0.3 points: a close call.</p>' : '') +
      '<p>Each print shows the place: the sky is the weather from 9 to 16 h, the white is the snow. ' +
      'Top right is the score from 0 to 10 (snow, fresh snow, sun, wind, open slopes; a first proposal). Tap a card for details.</p>' +
      '<p>Sources: area snow reports, Ski Arlberg, Bregenzerwald Tourismus, avalanche.report (CC BY 4.0), Open-Meteo with GeoSphere Austria (CC BY 4.0).</p>';
  }

  document.addEventListener('click', (e) => {
    const tag = e.target.closest('[data-day]');
    if (tag) { state.day = tag.dataset.day; state.open = null; zeichnen(); return; }
    const k = e.target.closest('button[data-id]');
    if (k) { state.open = state.open === k.dataset.id ? null : k.dataset.id; zeichnen(); }
  });

  if (!D || !D.days || !D.days.length) {
    document.getElementById('liste').innerHTML = '<p class="leer">No data yet. Run: python3 -m liftler</p>';
  } else {
    zeichnen();
  }
})();
