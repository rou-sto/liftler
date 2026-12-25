// Liftler V1.3: zeigt window.LIFTLER (aus daten.js) im Holzschnitt-Design.
// Keine Bibliotheken, kein Server nötig. Fehlende Werte erscheinen als "n/a" oder "–" oder werden
// ausgeblendet, nie als 0 oder als Beispielwert.
(function () {
  'use strict';
  let D = window.LIFTLER; // wird beim Zurückkehren auf die Seite und alle 15 Minuten neu geladen
  const TZ = 'Europe/Vienna';
  const ALT_STUNDEN = 6; // ab so vielen Stunden seit dem Abruf wird die Stand-Zeile rot

  const WX_TXT = { sun: 'Sunny', partly: 'Partly sunny', cloud: 'Cloudy', snow: 'Snowfall', rain: 'Rain' };
  const LVL_TXT = { 1: 'poor snow', 2: 'fair snow', 3: 'good snow' };
  const FARBEN = [['blue', 'p-b'], ['red', 'p-r'], ['black', 'p-s']];

  const state = { day: null, open: null };

  // ---------- Icons ----------
  // Flocke S1 (Linie mit Ästen) als Pfad im 24er Raster
  const FLOCKE_D = (() => {
    const g = [];
    for (let k = 0; k < 6; k++) {
      const w = (k * 60 - 90) * Math.PI / 180, c = Math.cos(w), s = Math.sin(w);
      g.push(`M12 12L${(12 + 10 * c).toFixed(2)} ${(12 + 10 * s).toFixed(2)}`);
      [[0.55, 3.4], [0.82, 2.2]].forEach(([t, L]) => {
        const bx = 12 + 10 * t * c, by = 12 + 10 * t * s;
        [-1, 1].forEach((v) => {
          const b = w + v * 42 * Math.PI / 180;
          g.push(`M${bx.toFixed(2)} ${by.toFixed(2)}L${(bx + L * Math.cos(b)).toFixed(2)} ${(by + L * Math.sin(b)).toFixed(2)}`);
        });
      });
    }
    return g.join(' ');
  })();

  const ICON = {
    pfeil: '<svg class="ico-pfeil" viewBox="0 0 10 10" aria-hidden="true"><path d="M2 8L8 2M3.2 2H8v4.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    winkel: '<svg class="ico-winkel" viewBox="0 0 12 8" aria-hidden="true"><path d="M1.5 1.5L6 6l4.5-4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    cam: '<svg class="cam" viewBox="0 0 26 20" aria-hidden="true"><rect width="26" height="20" rx="3" fill="#1b1512" fill-opacity=".78"/><rect x="4.5" y="5.5" width="11" height="9" rx="1.8" fill="#f7f0e0"/><path d="M17 9l4.5-2.8v7.6L17 11z" fill="#f7f0e0"/></svg>',
    berg: '<svg class="ico" viewBox="0 0 12 10" aria-hidden="true"><path d="M0.5 9.5 L4.5 2 L6.6 5.6 L8.2 3.6 L11.5 9.5 Z" fill="currentColor"/></svg>',
    // N1: Neuschnee = Flocke mit feinem Pfeil dahinter
    neu: '<svg class="ico ico-neu" viewBox="0 0 30 24" aria-hidden="true"><path d="M23.5 9v12.5M20.3 18.6l3.2 3.4 3.2-3.4" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<g transform="translate(1 1) scale(.9)"><path d="' + FLOCKE_D + '" fill="none" class="halo" stroke-width="4.2" stroke-linecap="round"/><path d="' + FLOCKE_D + '" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></g></svg>',
    thermo: '<svg class="ico" viewBox="0 0 8 12" aria-hidden="true"><path d="M2.6 1.6a1.4 1.4 0 0 1 2.8 0v5.3a2.6 2.6 0 1 1-2.8 0z" fill="none" stroke="currentColor" stroke-width="1.2"/><circle cx="4" cy="9" r="1.4" fill="currentColor"/><path d="M4 8V4" stroke="currentColor" stroke-width="1.2"/></svg>',
    // E4: Gondel + P für die Einstiege
    einstieg: '<svg class="ico-ein" viewBox="0 0 28 28" aria-hidden="true"><rect x="1" y="1" width="26" height="26" rx="5" fill="#2f6fe0"/><path d="M3 7.5L25 3.5" stroke="#fff" stroke-width="1.2"/><path d="M10 6.2v3.3" stroke="#fff" stroke-width="1.2"/><rect x="5.3" y="9.5" width="9.4" height="8.6" rx="2" fill="#fff"/><rect x="6.7" y="11.1" width="6.6" height="2.9" rx=".7" fill="#2f6fe0"/><text x="20.6" y="24.6" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="13" fill="#fff" text-anchor="middle">P</text></svg>'
  };

  let flockenId = 0;
  function flocken(n, cls) {
    if (n === null || n === undefined) return '';
    let out = `<span class="flocken ${cls}" role="img" aria-label="${n} of 4 snowflakes">`;
    for (let i = 0; i < 4; i++) {
      const w = n >= i + 1 ? 1 : n >= i + 0.5 ? 0.5 : 0;
      const id = 'fl' + (++flockenId);
      const leer = `<path d="${FLOCKE_D}" class="leer"/>`, voll = `<path d="${FLOCKE_D}" class="voll"/>`;
      out += '<svg viewBox="0 0 24 24" aria-hidden="true">' + (w === 1 ? voll : w === 0 ? leer :
        `<defs><clipPath id="${id}"><rect width="12" height="24"/></clipPath></defs>${leer}<g clip-path="url(#${id})">${voll}</g>`) + '</svg>';
    }
    return out + '</span>';
  }
  // Gleiche Formel wie liftler/ansicht.py, nur falls "flakes" in alten Daten fehlt
  const flockenWert = (x) => (x.flakes !== null && x.flakes !== undefined ? x.flakes :
    x.score === null || x.score === undefined ? null : Math.max(0, Math.min(4, Math.round(x.score / 2.5 * 2) / 2)));

  // ---------- kleine Helfer ----------
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const leer = (v) => v === null || v === undefined;
  const na = (v, f) => (leer(v) ? 'n/a' : f ? f(v) : String(v));
  const num = (n) => String(n).replace('-', '−');
  const euro = (v) => '€' + Number(v).toFixed(2);
  const link = (href, inhalt, cls) => `<a${cls ? ` class="${cls}"` : ''} href="${esc(href)}" target="_blank" rel="noopener">${inhalt}</a>`;
  const datumWien = (d) => new Intl.DateTimeFormat('en-CA', { timeZone: TZ }).format(d); // JJJJ-MM-TT
  const plusTage = (iso, n) => { const d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const uhrzeit = (iso) => new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: TZ });
  const zeitpunkt = (iso) => new Date(iso).toLocaleString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: TZ });

  function tagLabel(iso) {
    const heute = datumWien(new Date());
    if (iso === heute) return 'Today';
    if (iso === plusTage(heute, 1)) return 'Tomorrow';
    return new Date(iso + 'T12:00:00Z').toLocaleDateString('en-GB', { weekday: 'long', timeZone: 'UTC' });
  }

  // ---------- Druck je Gebiet: Himmel = Wetter, Weiß = Schneelage (web/drucke, aus werkzeuge/drucke.py) ----------
  function druck(a, x) {
    const wx = x.wx === 'rain' ? 'cloud' : (x.wx || 'none');
    const lvl = x.level || 0;
    const label = (WX_TXT[x.wx] || 'No forecast') + ', ' + (LVL_TXT[x.level] || 'snow unknown');
    return `<img src="drucke/${esc(a.id)}-${wx}-${lvl}.svg" alt="${esc(label)}" width="150" height="150">`;
  }

  // ---------- Texte ----------
  function frisch(x, lang) {
    if (leer(x.fresh_cm)) return lang ? 'n/a' : '–';
    return x.fresh_cm > 0 ? '+' + x.fresh_cm : '0';
  }
  function preisKurz(p) {
    return leer(p.day) ? 'Price n/a' : euro(p.day);
  }
  function pistenKurz(p) {
    if (p && !leer(p.open)) return 'Slopes ' + p.open + (p.total ? '/' + p.total : ' open');
    if (p && !leer(p.open_km)) return p.open_km + (p.total_km ? '/' + p.total_km : '') + ' km open';
    return 'Slopes n/a';
  }
  function pistenText(p) {
    if (p && !leer(p.open)) return p.open + (p.total ? ' of ' + p.total : '') + ' runs open';
    if (p && !leer(p.open_km)) return p.open_km + (p.total_km ? ' of ' + p.total_km : '') + ' km open';
    return '';
  }
  function lifte(l) {
    if (!l || leer(l.open)) return 'n/a';
    return l.open + (l.total ? '/' + l.total : '') + ' open';
  }
  function standText(b) {
    if (!b || !b.time) return '';
    return (b.time_kind === 'reported' ? 'reported ' : 'fetched ') + uhrzeit(b.time) + (b.stale ? ', old' : '');
  }

  // ---------- Karte ----------
  function karte(a, x) {
    const L = a.links || {};
    const held = x.rank === 1; // Nr. 1: blau, Detailansicht immer offen
    const offen = held || state.open === a.id;
    const temp = leer(x.temp_max) ? 'n/a' : num(x.temp_max) + '°';
    const station = x.mountain_from === 'station' ? '*' : '';

    const bildInhalt = druck(a, x) + `<span class="rang">${x.rank}</span>` + (L.webcam ? ICON.cam : '');
    const bild = L.webcam ?
      `<a class="bild" href="${esc(L.webcam)}" target="_blank" rel="noopener" title="Webcam${L.webcam_title ? ': ' + esc(L.webcam_title) : ''}">${bildInhalt}</a>` :
      `<span class="bild">${bildInhalt}</span>`;
    // Name ist nur in der offenen Karte ein Link, sonst klappt ein Tipp darauf die Karte auf
    const name = L.website && offen ? link(L.website, esc(a.short), 'name') : `<span class="name">${esc(a.short)}</span>`;

    const kopf = `<span class="kopfzeile">${name}${flocken(flockenWert(x), held ? 'hell' : 'blau')}</span>` +
      '<span class="zahlen">' +
      `<b>${ICON.berg}${na(x.mountain_cm)}${leer(x.mountain_cm) ? '' : station + '<small> cm</small>'}</b>` +
      `<b>${ICON.neu}${frisch(x)}${leer(x.fresh_cm) ? '' : '<small> cm</small>'}</b>` +
      `<b>${ICON.thermo}${temp}</b>` +
      '</span>' +
      `<span class="unter"><span>${esc(preisKurz(x.price))} · ${esc(pistenKurz(a.pistes))}</span>${held ? '' : ICON.winkel}</span>` +
      (x.alerts.length ? `<span class="warn">${esc(x.alerts.join(' · '))}</span>` : '');

    // Nr. 1 klappt nicht zu; die übrigen Karten klappen beim Antippen auf (Links im Kopf ausgenommen).
    const auf = held ? '' : ` role="button" tabindex="0" aria-expanded="${offen}" data-id="${esc(a.id)}"`;
    return `<article class="karte${held ? ' held' : ''}${offen ? ' offen' : ''}" aria-label="${esc(a.name)}, rank ${x.rank}">` +
      `<div class="kk"${auf}>${bild}<span class="text">${kopf}</span></div>` +
      (offen ? details(a, x) : '') + '</article>';
  }

  const wochentag = (iso) => new Date(iso).toLocaleDateString('en-GB', { weekday: 'short', timeZone: TZ });

  function details(a, x) {
    const L = a.links || {};
    const p = x.price;
    const pi = a.pistes || {};
    const boeen = leer(x.gusts_kmh) ? '' : 'gusts ' + x.gusts_kmh + ' km/h';
    const tief = leer(x.temp_min) ? '' : 'low ' + num(x.temp_min) + '°';
    // "2 below 1800 m · 3 above 1800 m" passt gekürzt in eine Spalte, alles andere bekommt eine eigene Zeile
    const lw = /^(\S+) below (.+?) · (\S+) above \2$/.exec(a.avalanche || '');

    const farben = pi.by_color ? FARBEN.filter(([f]) => pi.by_color[f] && !leer(pi.by_color[f].total))
      .map(([f, c]) => `<span class="piste ${c}" title="${f} runs open of all">${na(pi.by_color[f].open)}<small>/${pi.by_color[f].total}</small></span>`).join('') : '';
    const pistenZeile = farben || L.map ?
      `<div class="d-pisten">${farben}${L.map ? link(L.map, 'open map' + ICON.pfeil) : ''}</div>` : '';

    const zeile = (k, w, z, cls) => `<div class="d-zeile${cls ? ' ' + cls : ''}"><span>${k}</span><b>${w}</b>${z ? `<em>${z}</em>` : ''}</div>`;
    const einstiege = (L.entries || []).map((e) =>
      link(e.maps, ICON.einstieg + esc(e.label), 'einstieg')).join('');

    const prognose = x.forecast_text ?
      `<p class="d-prognose">${esc(x.forecast_text)}${x.weather_stale ? ' <small>(old forecast)</small>' : ''}</p>` : '';

    return '<div class="details">' +
      prognose + pistenZeile +
      '<div class="d-grid">' +
      zeile('Valley snow', na(x.valley_cm, (v) => v + ' cm'), x.mountain_from === 'station' ? '* mountain: station' : '') +
      zeile('Conditions', esc(x.slopes || 'not reported'), '') +
      zeile('Half day', na(p.half, euro), p.half_from ? 'from ' + esc(p.half_from) : '') +
      zeile('Weather', na(x.sun_h, (v) => v + ' h sun'), [tief, boeen].filter(Boolean).join(', ')) +
      zeile('Lifts', esc(lifte(a.lifts)), esc(standText(a.lifts))) +
      (lw ? zeile('Avalanche', `${esc(lw[1])} / ${esc(lw[3])}`, `below / above ${esc(lw[2])}`) :
        a.avalanche ? zeile('Avalanche', esc(a.avalanche), '', 'breit') : '') +
      '</div>' +
      (einstiege ? `<div class="d-ein">${einstiege}</div>` : '') +
      `<p class="d-quelle">Snow report: ${esc(a.snow_source || 'n/a')}${a.snow_stale ? ' (old)' : ''}.` +
      (leer(x.score) ? '' : ` Score ${x.score.toFixed(1)} of 10.`) +
      (x.fresh_forecast_cm > 0 ? ` Fresh snow includes ${x.fresh_forecast_cm} cm forecast.` : '') +
      (p.note ? ' Ticket: ' + esc(p.note) + '.' : '') + '</p>' +
      '</div>';
  }

  // ---------- Seite aufbauen ----------
  function sichtbareTage() {
    const heute = datumWien(new Date());
    // höchstens 3 Tage ab heute; daten.js enthält einen Tag mehr als Puffer für ausgefallene Abrufe
    const ab = D.days.filter((d) => d.date >= heute).slice(0, 3);
    return ab.length ? ab : D.days.slice(-1);
  }

  function zeichnen() {
    const tage = sichtbareTage();
    if (!tage.some((d) => d.date === state.day)) state.day = tage[0].date;

    document.getElementById('tage').innerHTML = tage.map((d) =>
      `<button type="button" class="tag" data-day="${d.date}" aria-pressed="${d.date === state.day}">${esc(tagLabel(d.date))}</button>`).join('') +
      // Nur für kommende Tage: Schnee ist gemeldet, nicht vorhergesagt
      (state.day > datumWien(new Date(D.fetched)) ? `<span class="stand">Snow as of ${wochentag(D.fetched)}</span>` : '');

    const reihe = D.areas.filter((a) => a.days[state.day])
      .sort((p, q) => p.days[state.day].rank - q.days[state.day].rank);
    document.getElementById('liste').innerHTML = reihe.length ? reihe.map((a) => karte(a, a.days[state.day])).join('') :
      '<p class="leer">No data for this day.</p>';

    const stunden = (Date.now() - new Date(D.fetched).getTime()) / 3.6e6;
    const tag = D.days.find((d) => d.date === state.day);
    const ausfall = D.sources.filter((s) => !s.ok).map((s) => s.name);
    const alt = stunden >= ALT_STUNDEN;
    document.getElementById('fuss').innerHTML =
      `<p class="f-stand">Updated ${esc(zeitpunkt(D.fetched))}` +
      (alt ? ` <b>· ${Math.round(stunden)} h old</b>` : '') +
      (ausfall.length ? ` <b>· not reached: ${esc(ausfall.join(', '))}</b>` : ' · all sources ok') + '</p>' +
      (tag && tag.close ? '<p class="f-knapp">Close call: the top two are within 0.3 points.</p>' : '') +
      '<p class="f-legende">Snowflakes rate snow, fresh snow, sun, wind and open slopes, 0 to 4. ' +
      'In each print the sky is the weather from 9 to 16 h, the white is the snow. Tap a print for the webcam.</p>' +
      '<p class="f-quellen">Data: area snow reports, Ski Arlberg, Bregenzerwald Tourismus, avalanche.report (CC BY 4.0), ' +
      'Open-Meteo with GeoSphere Austria (CC BY 4.0). Slope maps link to the areas and bergfex.</p>';
  }

  function umschalten(el) {
    state.open = state.open === el.dataset.id ? null : el.dataset.id;
    zeichnen();
  }

  document.addEventListener('click', (e) => {
    if (e.target.closest('a')) return; // Links (Webcam, Website, Karte …) öffnen nur sich selbst
    const tag = e.target.closest('[data-day]');
    if (tag) { state.day = tag.dataset.day; state.open = null; zeichnen(); return; }
    const k = e.target.closest('[data-id]');
    if (k) umschalten(k);
  });
  document.addEventListener('keydown', (e) => {
    if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('[data-id]')) { e.preventDefault(); umschalten(e.target); }
  });

  // ---------- Easter Egg: 4x schnell aufs Kopfbild tippen, dann regnet es 6 Sekunden Herzen ----------
  const HERZ = 'M12 21.2C5.4 15.6 2 12.4 2 8.4 2 5.4 4.4 3 7.3 3c1.9 0 3.6 1 4.7 2.6C13.1 4 14.8 3 16.7 3 19.6 3 22 5.4 22 8.4c0 4-3.4 7.2-10 12.8z';
  const HERZ_FARBEN = ['#7e1b28', '#c0262d', '#e8b52a', '#f7f0e0', '#ff9a8c', '#9cc2ff'];
  let tipps = 0, tippZeit = 0, herzenAn = false;
  function herzregen() {
    if (herzenAn) return;
    herzenAn = true;
    const ruhig = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    const feld = document.createElement('div');
    feld.className = 'herzen';
    feld.setAttribute('aria-hidden', 'true');
    const anzahl = ruhig ? 18 : 60;
    for (let i = 0; i < anzahl; i++) {
      const h = document.createElement('span');
      const g = 9 + Math.random() * 17; // 9 bis 26 px
      const voll = Math.random() > 0.25;
      const farbe = HERZ_FARBEN[Math.floor(Math.random() * HERZ_FARBEN.length)];
      h.className = 'herz';
      h.style.cssText = `left:${Math.random() * 100}%;width:${g}px;height:${g}px;` +
        `animation-duration:${(2.6 + Math.random() * 2.2).toFixed(2)}s;animation-delay:${(Math.random() * 1.8).toFixed(2)}s;` +
        `--dreh:${Math.round(Math.random() * 50 - 25)}deg;--weg:${Math.round(Math.random() * 80 - 40)}px;`;
      h.innerHTML = `<svg viewBox="0 0 24 24"><path d="${HERZ}" fill="${voll ? farbe : 'none'}" stroke="${farbe}" stroke-width="${voll ? 0 : 2.2}"/></svg>`;
      feld.appendChild(h);
    }
    document.body.appendChild(feld);
    setTimeout(() => { feld.classList.add('aus'); }, 5600);
    setTimeout(() => { feld.remove(); herzenAn = false; }, 6200);
  }
  document.querySelector('.kopf').addEventListener('click', () => {
    const jetzt = Date.now();
    tipps = jetzt - tippZeit < 600 ? tipps + 1 : 1;
    tippZeit = jetzt;
    if (tipps >= 4) { tipps = 0; herzregen(); }
  });

  // Eine offene Seite (Tab, Home-Bildschirm) holt neue Daten selbst, sonst zeigt sie tagelang den
  // Stand vom Öffnen. Klappt das nicht (offline), bleiben die alten Daten mit ihrem Alter stehen.
  async function nachladen() {
    try {
      const r = await fetch('daten.js?t=' + Date.now(), { cache: 'no-store' });
      if (r.ok) {
        const t = await r.text();
        const neu = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1));
        if (neu && neu.days && neu.days.length && (!D || neu.fetched !== D.fetched)) D = neu;
      }
    } catch (e) { /* alte Daten bleiben */ }
    if (D && D.days && D.days.length) zeichnen();
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) nachladen(); });
  setInterval(() => { if (!document.hidden) nachladen(); }, 15 * 60 * 1000);

  if (!D || !D.days || !D.days.length) {
    document.getElementById('liste').innerHTML = '<p class="leer">No data yet. Run: python3 -m liftler</p>';
  } else {
    zeichnen();
  }
})();
