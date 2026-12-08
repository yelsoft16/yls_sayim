
'use strict';
/* ===================== durum ===================== */
const E = window.FurisanEngine;
let D = null;
let LOADING = false;
async function loadLive(first) {
  if (LOADING) return; LOADING = true;
  const lm = document.getElementById('loadmsg'); if (lm) lm.style.display = 'inline';
  const keep = first ? null : Object.assign({}, ST.F || {});
  try {
    let url = (window.TICARI && window.TICARI.api) || '/api/method/yls_sayim.ticari.get_data';
    if (keep && keep.dStart && keep.dEnd) {
      url += '?rapor_tarihi=' + encodeURIComponent(keep.dEnd) +
             '&donem_bas=' + encodeURIComponent(keep.dStart) +
             '&donem_bit=' + encodeURIComponent(keep.dEnd);
    }
    const r = await fetch(url, { credentials: 'same-origin' });
    if (!r.ok) throw new Error('HTTP ' + r.status + ' — yetki veya sunucu hatası');
    const j = await r.json();
    D = j.message || j;
    fillFilters();
    if (keep) applyInputs(keep);
    readFilters();
    if (first) { ST.selMus = ''; ST.selUrun = ''; }
    ST.lastRap = ((D.Parametreler || []).find(p => p.Parametre === 'RaporTarihi') || {}).Deger || '';
    recompute();
    toast('Canlı veri yüklendi · ' + ((D._meta && D._meta.Olusturma) || ''));
  } catch (e) {
    toast('Veri yüklenemedi: ' + e.message);
    const wb = document.getElementById('warnbar');
    wb.style.display = 'flex';
    wb.innerHTML = '<span>⚠</span><div><b>Canlı veri alınamadı.</b> ' + esc(e.message) + ' — sayfayı yenileyin veya <a href="javascript:loadLive(true)">tekrar deneyin</a>.</div>';
  } finally { LOADING = false; if (lm) lm.style.display = 'none'; }
}
function applyInputs(F) {
  const set = (id, v) => { const e = $(id); if (e) e.value = v || ''; };
  set('#fMus', (F.musteri || [])[0]); set('#fMusGrp', (F.musteriGrubu || [])[0]);
  set('#fUrunGrp', (F.urunGrubu || [])[0]); set('#fUrun', (F.urun || [])[0]);
  set('#fTip', F.satisTipi || 'Tümü'); set('#fBag', F.baglantiNo || '');
  set('#fBas', F.dStart); set('#fBit', F.dEnd); set('#fTes', F.teslimDonem || '');
  set('#fSor', (F.sorumlu || [])[0]); set('#fStok', F.stok || '');
}
const ST = { tab: 'ozet', F: {}, unit: 'kg', selMus: '', selUrun: '', bagDurum: '', degTur: '', degOnem: '', lastRap: '' };
let R = null; const CH = {};
const $ = s => document.querySelector(s);
const el = (t, a = {}, h = '') => { const e = document.createElement(t); Object.entries(a).forEach(([k, v]) => e.setAttribute(k, v)); if (h) e.innerHTML = h; return e; };
const esc = s => String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const nf0 = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 0 }), nf1 = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 }), nf2 = new Intl.NumberFormat('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const N0 = v => (v === null || v === undefined || isNaN(v)) ? '–' : nf0.format(v);
const N2 = v => (v === null || v === undefined || isNaN(v) || v === 0) ? '–' : nf2.format(v);
const PC = v => (v === null || v === undefined || isNaN(v)) ? '–' : nf1.format(v * 100) + '%';
const KG = v => N0(v) + ' kg';
const TL = v => N0(v) + ' TL';
const BIG = v => { if (v === null || v === undefined || isNaN(v)) return '–'; const a = Math.abs(v); return a >= 1e9 ? nf1.format(v / 1e9) + ' mr' : a >= 1e6 ? nf1.format(v / 1e6) + ' mn' : a >= 1e4 ? nf1.format(v / 1e3) + ' bin' : nf0.format(v); };
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const toast = m => { const t = $('#toast'); t.textContent = m; t.classList.add('on'); clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('on'), 2600); };
const dl = (name, blob) => { const a = el('a', { href: URL.createObjectURL(blob), download: name }); document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 400); };
try { const th = localStorage.getItem('furisan-theme'); if (th) document.documentElement.setAttribute('data-theme', th); } catch (e) { }

const TABS = [['ozet', 'A', 'Genel Durum'], ['urun', 'B', 'Ürün / Stok Bazında'], ['mus', 'C', 'Müşteri Bazında'], ['bag', 'D', 'Siparişler (Bağlantılar)'], ['sevk', 'E', 'Sevkiyatlar – Kime Ne Sattık'],
  ['deg', 'F', 'Dikkat Edilecekler'], ['kontrol', 'G', 'Veri Kontrol']];
$('#tabs').innerHTML = TABS.map(([k, l, t]) => `<button data-t="${k}"><span class="k">${l}</span>${t}</button>`).join('');
$('#tabs').addEventListener('click', e => { const b = e.target.closest('button'); if (b) go(b.dataset.t); });
function go(t, opts) { ST.tab = t; if (opts) Object.assign(ST, opts); document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.t === t)); document.querySelectorAll('section.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + t)); renderView(); window.scrollTo({ top: 0, behavior: 'smooth' }); }

/* ===================== filtreler ===================== */
function P() { return E.params(D); }
function fillFilters() {
  const p = P(); const mus = (D.Musteriler || []).slice().sort((a, b) => a.MusteriUnvani.localeCompare(b.MusteriUnvani, 'tr'));
  const urn = (D.Urunler || []).slice().sort((a, b) => a.UrunAdi.localeCompare(b.UrunAdi, 'tr'));
  const opt = (v, t) => `<option value="${esc(v)}">${esc(t)}</option>`;
  $('#fMus').innerHTML = opt('', 'Tümü') + mus.map(m => opt(m.MusteriKodu, m.MusteriUnvani.slice(0, 48) + ' · ' + m.MusteriKodu)).join('');
  $('#fMusGrp').innerHTML = opt('', 'Tümü') + [...new Set(mus.map(m => m.MusteriGrubu))].sort().map(g => opt(g, g)).join('');
  $('#fUrunGrp').innerHTML = opt('', 'Tümü') + [...new Set(urn.map(u => u.UrunGrubu))].sort().map(g => opt(g, g)).join('');
  $('#fUrun').innerHTML = opt('', 'Tümü') + urn.map(u => opt(u.UrunKodu, u.UrunAdi.slice(0, 46) + ' · ' + u.UrunKodu)).join('');
  $('#fBag').innerHTML = opt('', 'Tümü') + [...new Set((D.Baglantilar || []).map(b => b.BaglantiNo))].sort().map(b => opt(b, b)).join('');
  $('#fTes').innerHTML = opt('', 'Tümü') + [...new Set((D.TeslimatPlani || []).map(t => t.PlanDonem))].sort().map(b => opt(b, b)).join('');
  $('#fSor').innerHTML = opt('', 'Tümü') + [...new Set(mus.map(m => m.SatisSorumlusu))].sort().map(g => opt(g, g)).join('');
  $('#fBas').value = p.DonemBaslangic; $('#fBit').value = p.DonemBitis; $('#fTip').value = 'Tümü'; $('#fStok').value = '';
  ['#fMus', '#fMusGrp', '#fUrunGrp', '#fUrun', '#fBag', '#fTes', '#fSor'].forEach(s => $(s).value = '');
}
function readFilters() {
  const v = s => $(s).value; const arr = s => v(s) ? [v(s)] : [];
  ST.F = { musteri: arr('#fMus'), musteriGrubu: arr('#fMusGrp'), urunGrubu: arr('#fUrunGrp'), urun: arr('#fUrun'), satisTipi: v('#fTip'), baglantiNo: v('#fBag'),
    dStart: v('#fBas'), dEnd: v('#fBit'), teslimDonem: v('#fTes'), sorumlu: arr('#fSor'), stok: v('#fStok') };
  if (ST.F.dStart > ST.F.dEnd) { toast('Dönem başı, dönem sonundan sonra olamaz – tarihler değiştirildi.'); [ST.F.dStart, ST.F.dEnd] = [ST.F.dEnd, ST.F.dStart]; $('#fBas').value = ST.F.dStart; $('#fBit').value = ST.F.dEnd; }
}
let _ftmr = null;
document.querySelectorAll('#filters select,#filters input').forEach(x => x.addEventListener('change', () => {
  readFilters(); if (ST.F.musteri.length) ST.selMus = ST.F.musteri[0]; if (ST.F.urun.length) ST.selUrun = ST.F.urun[0];
  clearTimeout(_ftmr);
  _ftmr = setTimeout(() => { if (ST.F.dEnd && ST.lastRap && ST.F.dEnd !== ST.lastRap) loadLive(false); else recompute(); }, 350);
}));
$('#btnReset').onclick = () => { ST.F = {}; loadLive(true); };
$('#unitSel').onchange = e => { ST.unit = e.target.value; renderView(); };

/* ===================== hesaplama ===================== */
function recompute() {
  const t0 = performance.now(); R = E.compute(D, ST.F, 'Baz'); R._ms = performance.now() - t0; R._D = D;
  Object.values(R.U).forEach(u => { u.kgF = u.ERPBirim === 'KİLOGRAM' ? 1 : (+u.AmbalajKg || 1); u.birimAd = u.ERPBirim === 'KİLOGRAM' ? 'kg' : 'adet'; });
  renderChips(); renderWarn(); renderView();
}
function stokOK(u) { const f = ST.F.stok; if (!f) return true; return f === 'serbest' ? u.serbestKg > 0 : f === 'tahsis' ? u.tahsisKg > 0 : f === 'bloke' ? u.blokeKg > 0 : f === 'acik' ? u.acigiKg > 0 : f === 'yasli' ? (u.yas['90+'] || 0) > 0 : true; }
function renderChips() {
  const c = []; const F = ST.F; const M = R.M, U = R.U;
  if (F.musteri.length) c.push('Müşteri: ' + (M[F.musteri[0]] || {}).MusteriUnvani); if (F.musteriGrubu.length) c.push('Müşteri grubu: ' + F.musteriGrubu[0]);
  if (F.urunGrubu.length) c.push('Ürün grubu: ' + F.urunGrubu[0]); if (F.urun.length) c.push('Ürün: ' + (U[F.urun[0]] || {}).UrunAdi);
  if (F.satisTipi && F.satisTipi !== 'Tümü') c.push('Tip: ' + F.satisTipi); if (F.baglantiNo) c.push('Bağlantı: ' + F.baglantiNo); if (F.teslimDonem) c.push('Teslim: ' + F.teslimDonem);
  if (F.sorumlu.length) c.push('Sorumlu: ' + F.sorumlu[0]); if (F.stok) c.push('Stok: ' + $('#fStok').selectedOptions[0].text);
  let box = $('#chips'); if (!box) { box = el('div', { id: 'chips', class: 'chips' }); $('#filters').after(box); }
  box.innerHTML = c.map(x => `<span class="chip">${esc(x)}</span>`).join('');
}
function renderWarn() {
  const meta = D._meta || {};
  const real = (meta.VeriSeti || 'GERCEK') === 'GERCEK';
  $('#dsBadge').className = 'badge ' + (real ? 'real' : 'sample'); $('#dsBadge').textContent = real ? 'CANLI VERİ · ' + fmtD(R.P.RaporTarihi) : 'ÖRNEK (VARSAYIMSAL) VERİ';
  $('#hdrSub').textContent = (meta.Kaynak || '') + ' · Stok/bağlantı: ' + fmtD(R.P.RaporTarihi) + ' · Satış dönemi: ' + fmtD(R.F.dStart) + ' – ' + fmtD(R.F.dEnd);
  const msgs = [];
  if (real) msgs.push("<b>Canlı veri:</b> ERPNext'ten " + ((meta.Olusturma || "")) + " itibarıyla çekildi (" + esc(meta.Kaynak || "") + "). <b>Pozisyon tarihi: " + fmtD(R.P.RaporTarihi) + "</b> — stok, kalan sipariş ve üretim bu tarihe göredir; üstteki <b>dönem sonu</b> tarihini değiştirince pozisyon da o tarihe kayar.");
  $('#warnbar').innerHTML = '<span>⚠</span><div>' + msgs.join('<br>') + '</div>'; $('#warnbar').style.display = msgs.length ? 'flex' : 'none';
}
const fmtD = s => s ? s.slice(8, 10) + '.' + s.slice(5, 7) + '.' + s.slice(0, 4) : '';

/* ===================== tablo bileşeni ===================== */
function DT(host, cols, rows, o = {}) {
  // cols: [{k,t,f:'n0'|'n2'|'pc'|'kg'|'tl'|fn, sum:true, cls, w}]
  const st = { q: '', sort: o.sort || null, dir: o.dir || -1, page: 0, ps: o.ps || 25 };
  const card = el('div', { class: 'card pad0' });
  card.innerHTML = `<div class="tbar">${o.title ? `<h3 style="margin:0 8px 0 0">${esc(o.title)}</h3>` : ''}${o.note ? `<span class="mut" style="font-size:12px">${o.note}</span>` : ''}<span class="sp" style="flex:1"></span><input type="search" placeholder="Tabloda ara…" aria-label="Tabloda ara"><span class="cnt"></span><button class="btn" data-x="csv">CSV</button><button class="btn" data-x="xlsx">Excel</button></div><div class="tblwrap"><table class="dt"><thead></thead><tbody></tbody><tfoot></tfoot></table></div><div class="pager"></div>`;
  host.appendChild(card);
  const qv = (v, r) => ST.unit === 'kg' ? (+v || 0) : (+v || 0) / ((r && r.kgF) || 1);
  if (o.hideEmpty && rows.length) cols = cols.filter((c, i) => i === 0 || !(c.q || ['n0', 'n2', 'pc'].includes(c.f)) || rows.some(r => +r[c.k]));
  cols = cols.map(c => c.q ? Object.assign({}, c, { f: (v, r) => N0(qv(v, r)), n: true, sum: c.sum ? (a => ST.unit === 'erp' && new Set(a.map(r => r.birimAd || 'kg')).size > 1 ? '<span class="mut" title="Farklı birimler toplanamaz">karma</span>' : N0(a.reduce((t, r) => t + qv(r[c.k], r), 0))) : false, t: c.t + (ST.unit === 'kg' ? ' (kg)' : '') }) : c);
  if (ST.unit === 'erp' && cols.some(c => c.q || (c.f && c.n)) && rows.length && rows[0].birimAd !== undefined && !cols.some(c => c.k === 'birimAd')) cols.splice(1, 0, { k: 'birimAd', t: 'Birim' });
  const fmt = (c, v, r) => typeof c.f === 'function' ? c.f(v, r) : c.f === 'n0' ? N0(v) : c.f === 'n2' ? N2(v) : c.f === 'pc' ? PC(v) : c.f === 'kg' ? N0(v) : c.f === 'tl' ? N0(v) : c.f === 'd' ? fmtD(v) : esc(v);
  const isN = c => ['n0', 'n2', 'pc', 'kg', 'tl'].includes(c.f) || c.n;
  const thead = card.querySelector('thead'), tbody = card.querySelector('tbody'), tfoot = card.querySelector('tfoot');
  thead.innerHTML = '<tr>' + cols.map((c, i) => `<th data-i="${i}" class="${isN(c) ? 'n' : ''}" title="${esc(c.h || '')}">${esc(c.t)}<span class="ar"></span></th>`).join('') + '</tr>';
  const filt = () => { const q = st.q.toLocaleLowerCase('tr'); let a = q ? rows.filter(r => cols.some(c => String(r[c.k] === undefined ? '' : r[c.k]).toLocaleLowerCase('tr').includes(q))) : rows.slice();
    if (st.sort !== null) { const c = cols[st.sort]; a.sort((x, y) => { const p = x[c.k], q2 = y[c.k]; if (typeof p === 'number' || typeof q2 === 'number') return ((+p || 0) - (+q2 || 0)) * st.dir; return String(p || '').localeCompare(String(q2 || ''), 'tr') * st.dir; }); }
    return a; };
  const draw = () => { const a = filt(); const pages = Math.max(1, Math.ceil(a.length / st.ps)); st.page = Math.min(st.page, pages - 1);
    const pg = a.slice(st.page * st.ps, (st.page + 1) * st.ps);
    tbody.innerHTML = pg.length ? pg.map(r => `<tr class="${o.onRow ? 'click' : ''}">` + cols.map(c => { const v = r[c.k]; const cl = (isN(c) ? 'n ' : '') + (c.cls ? (typeof c.cls === 'function' ? c.cls(v, r) : c.cls) : ''); return `<td class="${cl}" title="${isN(c) ? '' : esc(v)}">${fmt(c, v, r)}</td>`; }).join('') + '</tr>').join('') : `<tr><td colspan="${cols.length}" class="empty">Kayıt yok</td></tr>`;
    if (o.onRow) [...tbody.rows].forEach((tr, i) => pg[i] && tr.addEventListener('click', () => o.onRow(pg[i])));
    tfoot.innerHTML = cols.some(c => c.sum) ? '<tr>' + cols.map((c, i) => { if (i === 0) return `<td>Toplam (${a.length})</td>`; if (c.sum === true) return `<td class="n">${fmt(c, a.reduce((t, r) => t + (+r[c.k] || 0), 0))}</td>`; if (typeof c.sum === 'function') return `<td class="n">${c.sum(a)}</td>`; return '<td></td>'; }).join('') + '</tr>' : '';
    card.querySelector('.cnt').textContent = a.length + ' kayıt';
    card.querySelector('.pager').innerHTML = pages > 1 ? `<button class="btn" data-p="-1">‹</button> Sayfa ${st.page + 1} / ${pages} <button class="btn" data-p="1">›</button> <select aria-label="Sayfa boyu">${[25, 50, 100, 500].map(n => `<option ${n === st.ps ? 'selected' : ''}>${n}</option>`).join('')}</select>` : '';
    thead.querySelectorAll('th').forEach(th => th.querySelector('.ar').textContent = +th.dataset.i === st.sort ? (st.dir > 0 ? '▲' : '▼') : ''); };
  thead.addEventListener('click', e => { const th = e.target.closest('th'); if (!th) return; const i = +th.dataset.i; st.dir = st.sort === i ? -st.dir : (isN(cols[i]) ? -1 : 1); st.sort = i; draw(); });
  card.querySelector('input[type=search]').addEventListener('input', e => { st.q = e.target.value; st.page = 0; draw(); });
  card.querySelector('.pager').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { st.page += +b.dataset.p; if (st.page < 0) st.page = 0; draw(); } });
  card.querySelector('.pager').addEventListener('change', e => { st.ps = +e.target.value; st.page = 0; draw(); });
  card.querySelector('[data-x=csv]').onclick = () => { const a = filt(); const lines = [cols.map(c => c.t).join(';')].concat(a.map(r => cols.map(c => { let v = r[c.k]; if (c.q && ST.unit === 'erp') v = (+v || 0) / (r.kgF || 1); if (typeof v === 'number') v = String(Math.round(v * 100) / 100).replace('.', ','); return '"' + String(v === undefined || v === null ? '' : v).replace(/"/g, '""') + '"'; }).join(';')));
    dl((o.file || 'furisan_tablo') + '.csv', new Blob(['﻿' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })); };
  card.querySelector('[data-x=xlsx]').onclick = () => { const a = filt().map(r => { const o2 = {}; cols.forEach(c => { let v = r[c.k]; if (c.q && ST.unit === 'erp') v = (+v || 0) / (r.kgF || 1); o2[c.t] = v; }); return o2; }); const ws = XLSX.utils.json_to_sheet(a); const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, ws, 'Veri'); XLSX.writeFile(wb, (o.file || 'furisan_tablo') + '.xlsx'); };
  if (st.sort === null && o.sortKey) st.sort = cols.findIndex(c => c.k === o.sortKey);
  draw(); return card;
}

/* ===================== grafik yardımcıları ===================== */
function chart(id, cfg) {
  if (CH[id]) { CH[id].destroy(); delete CH[id]; }
  const cv = document.getElementById(id); if (!cv) return;
  const ink2 = css('--ink-2'), muted = css('--muted'), grid = css('--grid'), surf = css('--surface');
  Chart.defaults.font.family = 'system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif'; Chart.defaults.font.size = 12; Chart.defaults.color = ink2;
  cfg.options = cfg.options || {}; const o = cfg.options; o.maintainAspectRatio = false; o.responsive = true; o.animation = { duration: 250 };
  o.plugins = Object.assign({ legend: { position: 'bottom', labels: { boxWidth: 10, boxHeight: 10, usePointStyle: false, color: ink2 } },
    tooltip: { backgroundColor: css('--ink'), titleColor: surf, bodyColor: surf, padding: 9, cornerRadius: 6, callbacks: {} } }, o.plugins || {});
  o.interaction = o.interaction || { mode: 'nearest', intersect: true };
  const ax = (a, isCat) => Object.assign({ grid: { color: grid, drawTicks: false }, border: { color: css('--axis') }, ticks: { color: muted, padding: 6 } }, a || {});
  if (cfg.type !== 'doughnut' && cfg.type !== 'pie') { o.scales = o.scales || {}; o.scales.x = ax(o.scales.x); o.scales.y = ax(o.scales.y); if (cfg.type === 'bar') { (o.indexAxis === 'y' ? o.scales.y : o.scales.x).grid = { display: false }; } }
  (cfg.data.datasets || []).forEach(d => { if (cfg.type === 'bar' || d.type === 'bar') { d.borderRadius = d.borderRadius ?? 4; d.borderSkipped = 'start'; d.borderWidth = 0; d.maxBarThickness = d.maxBarThickness || 26; }
    if (cfg.type === 'line' || d.type === 'line') { d.borderWidth = 2; d.pointRadius = d.pointRadius ?? 3; d.pointHoverRadius = 5; d.tension = 0.25; d.pointBackgroundColor = d.borderColor; } });
  CH[id] = new Chart(cv, cfg); return CH[id];
}
const kgTip = { callbacks: { label: c => ` ${c.dataset.label}: ${N0(c.parsed.y ?? c.parsed)} kg` } };
const tlTip = { callbacks: { label: c => ` ${c.dataset.label}: ${N0(c.parsed.y ?? c.parsed)} TL` } };
const tickBig = { callback: v => BIG(v) };

/* ===================== görünümler ===================== */
function renderView() { if (!R) return; Object.keys(CH).forEach(k => { try { CH[k].destroy(); } catch (e) { } delete CH[k]; }); document.querySelectorAll('section.view').forEach(s => { if (!s.classList.contains('on')) s.innerHTML = ''; }); const v = ST.tab; const host = $('#v-' + v); host.innerHTML = ''; ({ ozet: vOzet, urun: vUrun, mus: vMus, bag: vBag, sevk: vSevk, deg: vDeg, kontrol: vKontrol })[v](host); }
function kpi(lab, v, unit, sub, cls, onclick, dotc) {
  const k = el('div', { class: 'card kpi ' + (cls || ''), role: 'button', tabindex: '0', title: 'Ayrıntı için tıklayın' }, `<div class="lb">${dotc ? `<i class="dot" style="background:${dotc}"></i>` : ''}${lab}</div><div class="v num">${v}<small>${unit || ''}</small></div><div class="s">${sub || ''}</div>${onclick ? '<span class="go">↗</span>' : ''}`);
  if (onclick) { k.onclick = onclick; k.onkeydown = e => { if (e.key === 'Enter') onclick(); }; } else k.style.cursor = 'default'; return k;
}
const TON = v => BIG(v) + ' kg';
const UQ = (kg, code) => { const u = R.U[code] || {}; return ST.unit === 'kg' || u.birimAd === 'kg' ? N0(kg) + ' kg' : N0(kg / (u.kgF || 1)) + ' adet'; };
const withU = (row, code) => { const u = R.U[code] || {}; row.kgF = u.kgF || 1; row.birimAd = u.birimAd || 'kg'; return row; };
const durumL = v => v === 'Gecikmiş' ? 'Eski (>' + R.P.BaglantiSuresiGun + ' gün)' : v;
const durumPill = v => `<span class="pill ${v === 'Gecikmiş' ? 'crit' : v === 'Tamamlandı' ? 'good' : v === 'İptal' ? '' : 'info'}">${esc(durumL(v))}</span>`;
function selectBox(host, label, items, cur, onch) {
  const d = el('div', { class: 'sel' }); d.innerHTML = `<label class="mut" style="font-weight:600">${label}</label><select><option value="">— Tümü (liste görünümü) —</option>${items.map(([v, t]) => `<option value="${esc(v)}" ${v === cur ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select>`;
  d.querySelector('select').onchange = e => onch(e.target.value); host.appendChild(d); return d;
}
// ürün satırları (birim bilgisiyle)
const filtAktif = () => !!(ST.F.musteri.length || ST.F.musteriGrubu.length || ST.F.baglantiNo || (ST.F.satisTipi && ST.F.satisTipi !== 'Tümü'));
function urunList() {
  // Müşteri / satış tipi / bağlantı filtresi varken yalnızca o filtrede siparişi veya sevkiyatı olan ürünler gösterilir
  return R.urunAktif.filter(stokOK).filter(r => !filtAktif() || r.bagKg > 0 || r.satKg > 0)
    .map(r => withU(Object.assign({}, r, { uygunKg: r.fizKg - r.blokeKg, y90: r.yas['90+'] || 0, hacim: r.topSipKg }), r.UrunKodu))
    .sort((a, b) => (b.hacim - a.hacim) || (b.fizKg - a.fizKg));
}
function urunCols(extra) {
  return [{ k: 'UrunAdi', t: 'Ürün' }, { k: 'UrunGrubu', t: 'Grup' },
    { k: 'topSipKg', t: 'Alınan sipariş', q: true, sum: true, h: 'Bağlantı siparişleri + dönem spot siparişleri' }, { k: 'bagKg', t: '– bağlantı', q: true, sum: true, h: 'Bağlantı (sözleşme) miktarı, iptal düşülmüş, kümülatif' }, { k: 'spotKg', t: '– spot (dönem)', q: true, sum: true, h: 'Siparişle aynı anda sevk edilen spot satışlar' },
    { k: 'topSevkKg', t: 'Sevk edilen', q: true, sum: true, h: 'Bağlantıya karşı sevk (kümülatif) + spot sevk (dönem)' }, { k: 'acikKg', t: 'Kalan sipariş', q: true, sum: true, h: 'Yalnızca bağlantılardan kalan' }, { k: 'gerOran', t: 'Sevk %', f: 'pc' },
    { k: 'satBagKg', t: 'Dönem bağlantılı sevk', q: true, sum: true }, { k: 'satTL', t: 'Dönem sevk tutarı TL', f: 'n0', sum: true },
    { k: 'fizKg', t: 'Stok', q: true, sum: true, h: 'Pozisyon tarihi itibarıyla stok (müşteri filtresinden bağımsız)' }, { k: 'blokeKg', t: 'Bloke', q: true, sum: true },
    { k: 'tahsisKg', t: 'Siparişe ayrılan stok', q: true, sum: true }, { k: 'serbestKg', t: 'Serbest stok', q: true, sum: true, h: 'Siparişe bağlı olmayan, satılabilir stok' },
    { k: 'acigiKg', t: 'Stok eksiği', q: true, sum: true, cls: (v) => v > 0 ? 'neg' : '', h: 'Kalan siparişin stokla karşılanamayan kısmı' },
    { k: 'uretimKg', t: 'Üretim Tem–Eyl', q: true, sum: true }, { k: 'y90', t: 'Stok 90+ gün', q: true, sum: true }].concat(extra || []);
}
function vOzet(h) {
  const p = R.pos;
  h.appendChild(el('div', {}, `<h2>Genel Durum</h2><p class="sub"><b>Alınan sipariş = bağlantı siparişleri (${fmtD(R.P.RaporTarihi)} itibarıyla kümülatif) + spot siparişler (${fmtD(R.F.dStart)} – ${fmtD(R.F.dEnd)}).</b> Spot siparişler alındığı anda sevk edildiği için kalan sipariş yalnızca bağlantılardan oluşur. Kartlara ve tablo satırlarına tıklayarak ayrıntıya geçebilirsiniz.</p>`));
  const g = el('div', { class: 'grid g4' }); h.appendChild(g);
  g.appendChild(kpi('Alınan sipariş', BIG(p.topSip.kg), ' kg', `<b>${BIG(p.topSip.tl)} TL</b> · bağlantı ${BIG(p.bag.kg)} + spot ${BIG(p.spot.kg)} kg`, '', () => go('bag')));
  g.appendChild(kpi('Sevk edilen', BIG(p.topSevk.kg), ' kg', `siparişin <b>${PC(p.topOran)}</b>’i · bağlantıya karşı ${BIG(p.bagGer.kg)} + spot ${BIG(p.spot.kg)} kg`, '', () => go('sevk')));
  g.appendChild(kpi('Kalan sipariş', BIG(p.acik.kg), ' kg', `<b>${BIG(p.acik.tl)} TL</b> · bağlantılardan · eski (>${R.P.BaglantiSuresiGun} gün) ${BIG(p.gecik.kg)} kg`, '', () => { ST.bagDurum = 'Açık+'; go('bag'); }));
  g.appendChild(kpi('Dönem sevkiyatı', BIG(p.sat.kg), ' kg', `<b>${BIG(p.sat.tl)} TL</b> · bağlantılı ${BIG(p.bagSat.kg)} / spot ${BIG(p.spot.kg)} kg`, '', () => go('sevk')));
  g.appendChild(kpi('Mamul stok', BIG(p.stok.kg), ' kg', (filtAktif() ? '<b>tüm stok – müşteri/tip filtresinden bağımsız</b> · ' : '') + `pozisyon: ${fmtD(R.P.RaporTarihi)} · bloke ${BIG(p.bloke.kg)} kg`, '', () => go('urun')));
  g.appendChild(kpi('Siparişe ayrılan stok', BIG(p.tahsis.kg), ' kg', 'kalan siparişlerin stoktan karşılanan kısmı', '', () => go('urun'), css('--s1')));
  g.appendChild(kpi('Serbest stok', BIG(p.serbest.kg), ' kg', filtAktif() ? 'tüm ürünler – filtreden bağımsız' : 'siparişe bağlı olmayan, satılabilir', 'opp', () => { $('#fStok').value = 'serbest'; readFilters(); recompute(); go('urun'); }, css('--s3')));
  g.appendChild(kpi('Stok eksiği', BIG(p.acigi.kg), ' kg', 'kalan siparişin stokla karşılanamayan kısmı', p.acigi.kg > 0 ? 'risk' : '', () => { $('#fStok').value = 'acik'; readFilters(); recompute(); go('urun'); }, css('--crit')));
  // akış tablosu
  const t = el('div', { style: 'margin-top:14px' }); h.appendChild(t);
  DT(t, urunCols().filter(c => !['UrunGrubu', 'blokeKg', 'satBagKg', 'uretimKg', 'y90', 'satTL'].includes(c.k)), urunList(),
    { title: 'Ürün bazında: sipariş → sevkiyat → kalan → stok', note: filtAktif() ? 'yalnızca seçili filtrede siparişi veya sevkiyatı olan ürünler · stok sütunları filtreden bağımsız' : 'satıra tıklayın: ürün ayrıntısı', file: 'furisan_urun_durum', ps: 15, hideEmpty: filtAktif(), onRow: r => { ST.selUrun = r.UrunKodu; go('urun'); } });
  const g3 = el('div', { class: 'grid g2', style: 'margin-top:14px' }); h.appendChild(g3);
  g3.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Sipariş durumu ve stok – ilk 12 ürün</h3><span class="note">kg · çubuğa tıklayın: ürün ayrıntısı</span></div><div class="chart lg"><canvas id="cTop"></canvas></div>`));
  const right = el('div', { class: 'grid' }); g3.appendChild(right);
  right.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Aylık satış faturaları</h3><span class="note">TL, KDV dahil · cari ekstre (“-1” hesaplar = bağlantılı)</span></div><div class="chart sm"><canvas id="cTrend"></canvas></div>`));
  const c2 = el('div', { class: 'card' }, `<div class="hd"><h3>Dikkat edilecekler</h3><span class="note">kurala dayalı tespitler</span></div>` + (R.kurallar.slice(0, 4).map(r => `<div style="padding:7px 0;border-top:1px solid var(--line)"><span class="pill ${r.tur === 'Fırsat' ? 'good' : r.onem === 'Yüksek' ? 'crit' : 'warn'}">${r.tur === 'Fırsat' ? '▲' : '●'} ${r.onem}</span> <b style="font-size:13px">${esc(r.ilgili)}</b><div class="mut" style="font-size:12.5px">${esc(r.durum)}</div></div>`).join('') || '<div class="empty">Tespit yok</div>') + `<button class="btn" style="margin-top:8px" id="goDeg">Tümü (${R.kurallar.length}) →</button>`);
  right.appendChild(c2); c2.querySelector('#goDeg').onclick = () => go('deg');
  const top = urunList().sort((a, b) => (b.topSipKg + b.fizKg) - (a.topSipKg + a.fizKg)).slice(0, 12);
  chart('cTop', { type: 'bar', data: { labels: top.map(r => r.UrunAdi.slice(0, 26)), datasets: [
    { label: 'Sevk edilen (bağlantı)', data: top.map(r => r.gerKg), backgroundColor: css('--s1'), stack: 'sip' }, { label: 'Sevk edilen (spot)', data: top.map(r => r.spotKg), backgroundColor: css('--s2'), stack: 'sip' }, { label: 'Kalan sipariş', data: top.map(r => r.acikKg), backgroundColor: css('--s4'), stack: 'sip' },
    { label: 'Stok', data: top.map(r => r.fizKg), backgroundColor: css('--s3'), stack: 'stk' }] },
    options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${UQ(c.parsed.x, top[c.dataIndex].UrunKodu)}` } } }, onClick: (e, els) => { if (els[0]) { ST.selUrun = top[els[0].index].UrunKodu; go('urun'); } } } });
  const ft = R.fatTrend; chart('cTrend', { type: 'bar', data: { labels: ft.map(x => x.ay), datasets: [{ label: 'Bağlantılı', data: ft.map(x => x.bag), backgroundColor: css('--s1'), stack: 's' }, { label: 'Spot', data: ft.map(x => x.spot), backgroundColor: css('--s2'), stack: 's' }] },
    options: { scales: { y: { stacked: true, ticks: tickBig }, x: { stacked: true } }, plugins: { tooltip: tlTip }, interaction: { mode: 'index', intersect: false } } });
}
function vUrun(h) {
  h.appendChild(el('div', {}, `<h2>Ürün / Stok Bazında</h2><p class="sub">Her ürün için alınan sipariş, sevk edilen, kalan sipariş ve stok. Siparişe ayrılan stok: kalan siparişler bağlantı tarihi sırasıyla (eskiden yeniye) stoktan karşılanır. Serbest stok = uygun stok − siparişe ayrılan. Stok eksiği = kalan sipariş − uygun stok.</p>`));
  const rows = urunList();
  selectBox(h, 'Ürün', rows.slice().sort((a, b) => a.UrunAdi.localeCompare(b.UrunAdi, 'tr')).map(u => [u.UrunKodu, u.UrunAdi + ' · ' + u.UrunKodu]), ST.selUrun, v => { ST.selUrun = v; renderView(); });
  const u = R.urunRows.find(x => x.UrunKodu === ST.selUrun);
  if (!u) {
    const t = el('div'); h.appendChild(t);
    DT(t, urunCols(), rows, { title: filtAktif() ? 'Seçili filtredeki ürünler' : 'Tüm ürünler', note: filtAktif() ? 'stok sütunları filtreden bağımsız' : '', file: 'furisan_urun_stok', onRow: r => { ST.selUrun = r.UrunKodu; renderView(); } });
    const g = el('div', { class: 'grid g2', style: 'margin-top:14px' }); h.appendChild(g);
    g.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Ürün grubuna göre stok durumu</h3><span class="note">kg</span></div><div class="chart"><canvas id="cSG"></canvas></div>`));
    g.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Stok yaşı</h3><span class="note">kg · ürün grubu · üretim tarihlerinden (FIFO)</span></div><div class="chart"><canvas id="cSY"></canvas></div>`));
    const gg = {}; rows.forEach(r => { const o = gg[r.UrunGrubu] = gg[r.UrunGrubu] || { t: 0, s: 0, b: 0, e: 0, y: { '0-30': 0, '31-60': 0, '61-90': 0, '90+': 0 } }; o.t += r.tahsisKg; o.s += Math.max(0, r.serbestKg); o.b += r.blokeKg; o.e += r.acigiKg; Object.keys(o.y).forEach(k => o.y[k] += r.yas[k] || 0); });
    const gl = Object.keys(gg).sort((a, b) => (gg[b].t + gg[b].s) - (gg[a].t + gg[a].s));
    chart('cSG', { type: 'bar', data: { labels: gl, datasets: [{ label: 'Siparişe ayrılan', data: gl.map(k => gg[k].t), backgroundColor: css('--s1'), stack: 's' }, { label: 'Serbest', data: gl.map(k => gg[k].s), backgroundColor: css('--s3'), stack: 's' }, { label: 'Bloke', data: gl.map(k => gg[k].b), backgroundColor: css('--s5'), stack: 's' }, { label: 'Stok eksiği', data: gl.map(k => gg[k].e), backgroundColor: css('--crit'), stack: 'e' }] },
      options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${KG(c.parsed.x)}` } } }, onClick: (e, els) => { if (els[0]) { $('#fUrunGrp').value = gl[els[0].index]; readFilters(); recompute(); } } } });
    const ramp = ['#86b6ef', '#3987e5', '#1c5cab', '#0d366b'];
    chart('cSY', { type: 'bar', data: { labels: gl, datasets: ['0-30', '31-60', '61-90', '90+'].map((k, i) => ({ label: k + ' gün', data: gl.map(g0 => gg[g0].y[k]), backgroundColor: ramp[i], stack: 's' })) },
      options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${KG(c.parsed.x)}` } } } } });
    return;
  }
  const U0 = R.U[u.UrunKodu]; const Q = kg => UQ(kg, u.UrunKodu);
  h.appendChild(el('div', { class: 'sub', style: 'margin-top:-6px' }, `<b style="color:var(--ink);font-size:16px">${esc(u.UrunAdi)}</b> · ${esc(u.UrunKodu)} · ${esc(u.UrunGrubu)} · ERP birimi: ${esc(U0.ERPBirim)}${U0.birimAd === 'adet' ? ' (1 adet = ' + N2(U0.kgF) + ' kg)' : ''}`));
  const g = el('div', { class: 'grid g4' }); h.appendChild(g);
  g.appendChild(kpi('Alınan sipariş', Q(u.topSipKg), '', `bağlantı ${Q(u.bagKg)} + spot ${Q(u.spotKg)} · sevk edilen <b>${Q(u.topSevkKg)}</b> (${PC(u.gerOran)})`));
  g.appendChild(kpi('Kalan sipariş', Q(u.acikKg), '', `<b>${BIG(u.acikTL)} TL</b> sözleşme değeri`));
  g.appendChild(kpi('Stok', Q(u.fizKg), '', `bloke ${Q(u.blokeKg)} · 90+ gün ${Q(u.yas['90+'] || 0)}`));
  g.appendChild(kpi(u.acigiKg > 0 ? 'Stok eksiği' : 'Serbest stok', u.acigiKg > 0 ? Q(u.acigiKg) : Q(u.serbestKg), '', `siparişe ayrılan <b>${Q(u.tahsisKg)}</b>`, u.acigiKg > 0 ? 'risk' : 'opp'));
  g.appendChild(kpi('Dönem sevkiyatı', Q(u.satKg), '', `bağlantılı ${Q(u.satBagKg)} · spot ${Q(u.spotKg)} · <b>${BIG(u.satTL)} TL</b>`));
  g.appendChild(kpi('Üretim (Tem–Eyl 2026)', Q(u.uretimKg), '', 'üretim fişlerinden'));
  g.appendChild(kpi('Ortalama satış fiyatı', N2(u.satKg ? u.satTL / (ST.unit === 'kg' || U0.birimAd === 'kg' ? u.satKg : u.satKg / U0.kgF) : null), ST.unit === 'kg' || U0.birimAd === 'kg' ? ' TL/kg' : ' TL/adet', `bağlantılı ${N2(u.bagFiyat)} · spot ${N2(u.spotFiyat)} TL/kg`));
  g.appendChild(kpi('Spot satış hızına göre stok', u.stokAy === null ? '–' : nf1.format(u.stokAy), ' ay', 'serbest stok / aylık spot satış'));
  // müşteri kırılımı
  const cm = {}; const C0 = c => cm[c] = cm[c] || withU({ MusteriKodu: c, MusteriUnvani: (R.M[c] || {}).MusteriUnvani || c, bagKg: 0, bagTL: 0, gerKg: 0, acikKg: 0, tahsisKg: 0, acigiKg: 0, sbKg: 0, spKg: 0, satTL: 0, son: '' }, u.UrunKodu);
  R.bagF.filter(b => b.UrunKodu === u.UrunKodu).forEach(b => { const o = C0(b.MusteriKodu); o.bagKg += b.netKg; o.bagTL += b.tutar; o.gerKg += b.gerKg; o.acikKg += b.acikKg; o.tahsisKg += b.tahsisKg; o.acigiKg += b.acigiKg; });
  R.satD.filter(s => s.UrunKodu === u.UrunKodu).forEach(s => { const o = C0(s.MusteriKodu); if (s.SatisTipi === 'Spot') o.spKg += s.kg; else o.sbKg += s.kg; o.satTL += s.tutar; if (s.SevkTarihi > o.son) o.son = s.SevkTarihi; });
  const cr = Object.values(cm).map(o => Object.assign(o, { topSip: o.bagKg + o.spKg, topSevk: o.gerKg + o.spKg, sozF: o.bagKg ? o.bagTL / (ST.unit === 'kg' ? o.bagKg : o.bagKg / o.kgF) : null, ortF: (o.sbKg + o.spKg) ? o.satTL / (ST.unit === 'kg' ? (o.sbKg + o.spKg) : (o.sbKg + o.spKg) / o.kgF) : null }));
  const fu = ST.unit === 'kg' || U0.birimAd === 'kg' ? 'TL/kg' : 'TL/adet';
  const g2 = el('div', { class: 'grid g2', style: 'margin-top:14px' }); h.appendChild(g2);
  g2.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Müşterilere göre sipariş durumu</h3><span class="note">${ST.unit === 'kg' ? 'kg' : U0.birimAd} · tıklayın: müşteri</span></div><div class="chart"><canvas id="cUP"></canvas></div>`));
  g2.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Aylık sevkiyat</h3><span class="note">${ST.unit === 'kg' ? 'kg' : U0.birimAd} · Tem–Ağu yalnızca bağlantılı sevkiyat</span></div><div class="chart"><canvas id="cUT"></canvas></div>`));
  const cv = kg => ST.unit === 'kg' ? kg : kg / U0.kgF;
  const cp = cr.filter(x => x.bagKg > 0).sort((a, b) => b.bagKg - a.bagKg).slice(0, 15);
  chart('cUP', { type: 'bar', data: { labels: cp.map(x => x.MusteriUnvani.slice(0, 24)), datasets: [{ label: 'Sevk edilen', data: cp.map(x => cv(x.gerKg)), backgroundColor: css('--s1'), stack: 's' }, { label: 'Kalan – stoktan karşılanan', data: cp.map(x => cv(x.tahsisKg)), backgroundColor: css('--s3'), stack: 's' }, { label: 'Kalan – stok eksiği', data: cp.map(x => cv(x.acigiKg)), backgroundColor: css('--crit'), stack: 's' }] },
    options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${N0(c.parsed.x)}` } } }, onClick: (e, els) => { if (els[0]) { ST.selMus = cp[els[0].index].MusteriKodu; go('mus'); } } } });
  const mt = {}; R.satAll && 0; (R._D.Satislar || []).forEach(s => { if (s.UrunKodu !== u.UrunKodu || s.SevkTarihi > R.P.RaporTarihi) return; const a = s.SevkTarihi.slice(0, 7); const o = mt[a] = mt[a] || { b: 0, s: 0 }; const q = (s.SevkMiktari ?? s.NetMiktar) - (s.IadeMiktari || 0); const k = (s.Birim === 'KİLOGRAM' ? 1 : U0.kgF) * q; if (s.SatisTipi === 'Spot') o.s += cv(k); else o.b += cv(k); });
  const ml = Object.keys(mt).sort(); chart('cUT', { type: 'bar', data: { labels: ml, datasets: [{ label: 'Bağlantılı', data: ml.map(k => mt[k].b), backgroundColor: css('--s1'), stack: 's' }, { label: 'Spot', data: ml.map(k => mt[k].s), backgroundColor: css('--s2'), stack: 's' }] }, options: { scales: { x: { stacked: true }, y: { stacked: true, ticks: tickBig } }, interaction: { mode: 'index', intersect: false } } });
  const t = el('div', { style: 'margin-top:14px' }); h.appendChild(t);
  DT(t, [{ k: 'MusteriUnvani', t: 'Müşteri' }, { k: 'topSip', t: 'Alınan sipariş', q: true, sum: true }, { k: 'bagKg', t: '– bağlantı', q: true, sum: true }, { k: 'spKg', t: '– spot (dönem)', q: true, sum: true }, { k: 'topSevk', t: 'Sevk edilen', q: true, sum: true }, { k: 'acikKg', t: 'Kalan sipariş', q: true, sum: true }, { k: 'sozF', t: 'Sözleşme ' + fu, f: 'n2' },
    { k: 'tahsisKg', t: 'Stoktan karşılanan', q: true, sum: true }, { k: 'acigiKg', t: 'Stok eksiği', q: true, sum: true, cls: v => v > 0 ? 'neg' : '' }, { k: 'sbKg', t: 'Dönem bağlantılı sevk', q: true, sum: true },
    { k: 'satTL', t: 'Dönem sevk tutarı TL', f: 'n0', sum: true }, { k: 'ortF', t: 'Ort. ' + fu, f: 'n2' }, { k: 'son', t: 'Son sevk', f: 'd' }],
    cr.sort((a, b) => b.topSip - a.topSip), { title: 'Bu ürünü kime sattık / kime borçluyuz', file: 'furisan_urun_musteri', onRow: r => { ST.selMus = r.MusteriKodu; go('mus'); } });
  const t2 = el('div', { style: 'margin-top:14px' }); h.appendChild(t2);
  DT(t2, bagCols(), R.bagF.filter(b => b.UrunKodu === u.UrunKodu).map(b => withU(Object.assign({}, b), b.UrunKodu)), { title: 'Sipariş satırları', sortKey: 'BaglantiTarihi', file: 'furisan_urun_siparis', onRow: r => showBag(r) });
}
function vMus(h) {
  h.appendChild(el('div', {}, `<h2>Müşteri Bazında</h2><p class="sub">Müşteri seçin veya listedeki satıra tıklayın. Dönem filtreleri sevkiyat sütunlarına uygulanır; sipariş sütunları rapor tarihi itibarıyla kümülatiftir.</p>`));
  const items = R.musRows.slice().sort((a, b) => (b.satTL + b.acikTL) - (a.satTL + a.acikTL)).map(m => [m.MusteriKodu, m.MusteriUnvani + ' · ' + m.MusteriKodu]);
  selectBox(h, 'Müşteri', items, ST.selMus, v => { ST.selMus = v; renderView(); });
  const m = R.musRows.find(x => x.MusteriKodu === ST.selMus);
  if (!m) {
    const t = el('div'); h.appendChild(t);
    DT(t, [{ k: 'MusteriUnvani', t: 'Müşteri' }, { k: 'MusteriGrubu', t: 'Grup' }, { k: 'topSipKg', t: 'Alınan sipariş', q: true, sum: true }, { k: 'bagKg', t: '– bağlantı', q: true, sum: true }, { k: 'spotKg', t: '– spot (dönem)', q: true, sum: true },
      { k: 'topSevkKg', t: 'Sevk edilen', q: true, sum: true }, { k: 'acikKg', t: 'Kalan sipariş', q: true, sum: true },
      { k: 'acikTL', t: 'Kalan sipariş TL', f: 'n0', sum: true }, { k: 'gecikKg', t: 'Eski sipariş', q: true, sum: true, cls: v => v > 0 ? 'neg' : '' }, { k: 'tahsisKg', t: 'Stoktan karşılanan', q: true, sum: true }, { k: 'acigiKg', t: 'Stok eksiği', q: true, sum: true, cls: v => v > 0 ? 'neg' : '' },
      { k: 'satBagKg', t: 'Dönem bağlantılı sevk', q: true, sum: true }, { k: 'satTL', t: 'Dönem sevk tutarı TL', f: 'n0', sum: true }, { k: 'abc', t: 'ABC' },
      { k: 'fatD', t: 'Fatura dönem (KDV d.)', f: 'n0', sum: true }, { k: 'fatP', t: 'Fatura önceki dönem', f: 'n0', sum: true }, { k: 'degisim', t: 'Değişim', f: 'pc', cls: v => v < 0 ? 'neg' : v > 0 ? 'pos' : '' }],
      R.musRows.map(x => Object.assign({}, x, { kgF: 1, birimAd: 'kg' })), { title: 'Tüm müşteriler', note: 'Alınan sipariş = bağlantı + dönem spot · müşteri toplamları kg', sortKey: 'topSipKg', file: 'furisan_musteriler', onRow: r => { ST.selMus = r.MusteriKodu; renderView(); } });
    const g = el('div', { class: 'grid g2', style: 'margin-top:14px' }); h.appendChild(g);
    g.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Dönem satışları – ilk 15 müşteri</h3><span class="note">TL · tıklayın: müşteri ayrıntısı</span></div><div class="chart lg"><canvas id="cMusCiro"></canvas></div>`));
    g.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Kalan siparişler – ilk 15 müşteri</h3><span class="note">kg</span></div><div class="chart lg"><canvas id="cMusBag"></canvas></div>`));
    const t15 = R.musRows.filter(x => x.satTL > 0).sort((a, b) => b.satTL - a.satTL).slice(0, 15);
    chart('cMusCiro', { type: 'bar', data: { labels: t15.map(x => x.MusteriUnvani.slice(0, 26)), datasets: [{ label: 'Bağlantılı', data: t15.map(x => x.satBagTL), backgroundColor: css('--s1'), stack: 's' }, { label: 'Spot', data: t15.map(x => x.spotTL), backgroundColor: css('--s2'), stack: 's' }] },
      options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${TL(c.parsed.x)}` } } }, onClick: (e, els) => { if (els[0]) { ST.selMus = t15[els[0].index].MusteriKodu; renderView(); } } } });
    const b15 = R.musRows.filter(x => x.acikKg > 0).sort((a, b) => b.acikKg - a.acikKg).slice(0, 15);
    chart('cMusBag', { type: 'bar', data: { labels: b15.map(x => x.MusteriUnvani.slice(0, 26)), datasets: [{ label: 'Stoktan karşılanan', data: b15.map(x => x.tahsisKg), backgroundColor: css('--s3'), stack: 's' }, { label: 'Stok eksiği', data: b15.map(x => x.acigiKg), backgroundColor: css('--crit'), stack: 's' }] },
      options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${KG(c.parsed.x)}` } } }, onClick: (e, els) => { if (els[0]) { ST.selMus = b15[els[0].index].MusteriKodu; renderView(); } } } });
    return;
  }
  const bs = R.bagF.filter(b => b.MusteriKodu === m.MusteriKodu), sd = R.satD.filter(s => s.MusteriKodu === m.MusteriKodu);
  const noBag = bs.length === 0;
  h.appendChild(el('div', { class: 'sub', style: 'margin-top:-6px' }, `<b style="color:var(--ink);font-size:16px">${esc(m.MusteriUnvani)}</b> · ${esc(m.MusteriKodu)} · ${esc(m.MusteriGrubu)} · ABC: <b>${m.abc}</b>` + (noBag ? ' · <span class="pill warn">Spot müşteri – sipariş (bağlantı) kaydı yok</span>' : '')));
  const g = el('div', { class: 'grid g4' }); h.appendChild(g);
  const pm = {}; const P0 = c => pm[c] = pm[c] || withU({ UrunKodu: c, UrunAdi: (R.U[c] || {}).UrunAdi || c, bagKg: 0, bagTL: 0, gerKg: 0, acikKg: 0, tahsisKg: 0, acigiKg: 0, sbKg: 0, spKg: 0, satTL: 0, n: 0, son: '', stokKg: 0 }, c);
  bs.forEach(b => { const o = P0(b.UrunKodu); o.bagKg += b.netKg; o.bagTL += b.tutar; o.gerKg += b.gerKg; o.acikKg += b.acikKg; o.tahsisKg += b.tahsisKg; o.acigiKg += b.acigiKg; });
  sd.forEach(s => { const o = P0(s.UrunKodu); if (s.SatisTipi === 'Spot') o.spKg += s.kg; else o.sbKg += s.kg; o.satTL += s.tutar; o.n++; if (s.SevkTarihi > o.son) o.son = s.SevkTarihi; });
  const pr = Object.values(pm).map(o => Object.assign(o, { topKg: o.sbKg + o.spKg, topSip: o.bagKg + o.spKg, topSevk: o.gerKg + o.spKg, stokKg: ((R.stok[o.UrunKodu] || {}).serbest || 0), sozF: o.bagKg ? o.bagTL / (ST.unit === 'kg' ? o.bagKg : o.bagKg / o.kgF) : null, ortF: (o.sbKg + o.spKg) ? o.satTL / (ST.unit === 'kg' ? (o.sbKg + o.spKg) : (o.sbKg + o.spKg) / o.kgF) : null }));
  const fu = ST.unit === 'kg' ? 'TL/kg' : 'TL/birim';
  const son = sd.reduce((x, s) => s.SevkTarihi > x ? s.SevkTarihi : x, '');
  if (noBag) {
    g.appendChild(kpi('Alınan sipariş = sevk edilen', BIG(m.topSipKg), ' kg', `<b>${BIG(m.topSipTL)} TL</b> · tamamı spot, kalan sipariş yok · ort. ${N2(m.satKg ? m.satTL / m.satKg : null)} TL/kg`));
    g.appendChild(kpi('Ürün / sevkiyat', pr.filter(x => x.topKg > 0).length, ' ürün', `${sd.length} sevkiyat satırı · ${new Set(sd.map(s => s.SevkiyatNo)).size} irsaliye · son sevk ${fmtD(son)}`));
    g.appendChild(kpi('Fatura – dönem', BIG(m.fatD), ' TL', `önceki dönem ${BIG(m.fatP)} TL · değişim <b class="${m.degisim < 0 ? 'neg' : 'pos'}">${PC(m.degisim)}</b> (KDV dahil)`));
    g.appendChild(kpi('Bağlantı (sözleşme)', 'yok', '', 'Bu müşteri için ERP’de bağlantı kaydı bulunmuyor; siparişler spot olarak alınıp aynı anda sevk edilmiş'));
    const c1 = el('div', { class: 'card', style: 'margin-top:14px' }, `<div class="hd"><h3>Bu müşteriye dönemde ne sattık</h3><span class="note">${ST.unit === 'kg' ? 'kg' : 'ERP birimi'} · tıklayın: ürün ayrıntısı</span></div><div class="chart lg"><canvas id="cMs"></canvas></div>`); h.appendChild(c1);
  } else {
    g.appendChild(kpi('Alınan sipariş', BIG(m.topSipKg), ' kg', `<b>${BIG(m.topSipTL)} TL</b> · bağlantı ${BIG(m.bagKg)} + spot ${BIG(m.spotKg)} kg · sevk edilen ${BIG(m.topSevkKg)} kg (${PC(m.gerOran)})`));
    g.appendChild(kpi('Kalan sipariş', BIG(m.acikKg), ' kg', `<b>${BIG(m.acikTL)} TL</b> · eski ${BIG(m.gecikKg)} kg`, m.gecikKg > 0 ? 'risk' : ''));
    g.appendChild(kpi(m.acigiKg > 0 ? 'Stok eksiği' : 'Stoktan karşılanan', BIG(m.acigiKg > 0 ? m.acigiKg : m.tahsisKg), ' kg', `stoktan karşılanan <b>${BIG(m.tahsisKg)} kg</b>`, m.acigiKg > 0 ? 'risk' : ''));
    g.appendChild(kpi('Dönem sevkiyatı', BIG(m.satTL), ' TL', `${BIG(m.satKg)} kg · bağlantılı ${BIG(m.satBagKg)} / spot ${BIG(m.spotKg)} kg · fatura önceki dönem ${BIG(m.fatP)} TL`));
    const g2 = el('div', { class: 'grid g2', style: 'margin-top:14px' }); h.appendChild(g2);
    g2.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Ürün bazında sipariş durumu</h3><span class="note">kg · tıklayın: ürün ayrıntısı</span></div><div class="chart"><canvas id="cMp"></canvas></div>`));
    g2.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Dönem sevkiyatları – ürün</h3><span class="note">kg</span></div><div class="chart"><canvas id="cMs"></canvas></div>`));
    const prs = pr.filter(x => x.bagKg > 0).sort((a, b) => b.bagKg - a.bagKg);
    chart('cMp', { type: 'bar', data: { labels: prs.map(x => (x.UrunAdi || '').slice(0, 24)), datasets: [{ label: 'Sevk edilen', data: prs.map(x => x.gerKg), backgroundColor: css('--s1'), stack: 's' }, { label: 'Kalan – stoktan karşılanan', data: prs.map(x => x.tahsisKg), backgroundColor: css('--s3'), stack: 's' }, { label: 'Kalan – stok eksiği', data: prs.map(x => x.acigiKg), backgroundColor: css('--crit'), stack: 's' }] },
      options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${UQ(c.parsed.x, prs[c.dataIndex].UrunKodu)}` } } }, onClick: (e, els) => { if (els[0]) { ST.selUrun = prs[els[0].index].UrunKodu; go('urun'); } } } });
  }
  const ss = pr.filter(x => x.topKg > 0).sort((a, b) => b.topKg - a.topKg);
  const cvU = x => ST.unit === 'kg' ? 1 : x.kgF;
  chart('cMs', { type: 'bar', data: { labels: ss.map(x => (x.UrunAdi || '').slice(0, 30)), datasets: [{ label: 'Bağlantılı', data: ss.map(x => x.sbKg / cvU(x)), backgroundColor: css('--s1'), stack: 's' }, { label: 'Spot', data: ss.map(x => x.spKg / cvU(x)), backgroundColor: css('--s2'), stack: 's' }].filter(d => d.data.some(v => v > 0)) },
    options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${N0(c.parsed.x)} ${ST.unit === 'kg' ? 'kg' : ss[c.dataIndex].birimAd} · ${TL(ss[c.dataIndex].satTL)}` } } }, onClick: (e, els) => { if (els[0]) { ST.selUrun = ss[els[0].index].UrunKodu; go('urun'); } } } });
  const t1 = el('div', { style: 'margin-top:14px' }); h.appendChild(t1);
  DT(t1, [{ k: 'UrunAdi', t: 'Ürün' }, { k: 'topSip', t: 'Alınan sipariş', q: true, sum: true }, { k: 'bagKg', t: '– bağlantı', q: true, sum: true }, { k: 'spKg', t: '– spot (dönem)', q: true, sum: true },
    { k: 'topSevk', t: 'Sevk edilen', q: true, sum: true }, { k: 'acikKg', t: 'Kalan sipariş', q: true, sum: true }, { k: 'sbKg', t: 'Dönem bağlantılı sevk', q: true, sum: true },
    { k: 'satTL', t: 'Dönem tutar TL', f: 'n0', sum: true }, { k: 'ortF', t: 'Ort. ' + fu, f: 'n2' }, { k: 'n', t: 'Sevkiyat sayısı', f: 'n0', sum: true }, { k: 'son', t: 'Son sevk', f: 'd' },
    { k: 'sozF', t: 'Sözleşme ' + fu, f: 'n2' },
    { k: 'tahsisKg', t: 'Stoktan karşılanan', q: true, sum: true }, { k: 'acigiKg', t: 'Stok eksiği', q: true, sum: true, cls: v => v > 0 ? 'neg' : '' },
    { k: 'stokKg', t: 'Şu an serbest stok', q: true, h: 'Ürünün siparişe bağlı olmayan stoğu (tüm müşteriler için)' }],
    pr.sort((a, b) => b.topSip - a.topSip), { title: noBag ? 'Bu müşteriye dönemde ne sattık' : 'Bu müşteriye ne sattık / ne borçluyuz', note: 'tamamı sıfır olan sütunlar gizlenir', hideEmpty: true, file: 'furisan_musteri_urun', onRow: r => { ST.selUrun = r.UrunKodu; go('urun'); } });
  if (!noBag) { const t2 = el('div', { style: 'margin-top:14px' }); h.appendChild(t2);
  DT(t2, bagCols(), bs.map(b => withU(Object.assign({}, b), b.UrunKodu)), { title: 'Sipariş satırları', sortKey: 'BaglantiTarihi', file: 'furisan_musteri_siparis', onRow: r => showBag(r) }); }
  const t3 = el('div', { style: 'margin-top:14px' }); h.appendChild(t3);
  DT(t3, satCols(), sd.map(s => withU(Object.assign({}, s), s.UrunKodu)), { title: 'Dönem sevkiyatları', sortKey: 'SevkTarihi', file: 'furisan_musteri_sevkiyat' });
}
function bagCols() { return [{ k: 'BaglantiSatirID', t: 'Sipariş satırı' }, { k: 'BaglantiTarihi', t: 'Tarih', f: 'd' }, { k: 'MusteriKodu', t: 'Müşteri', f: (v) => esc(((R.M[v] || {}).MusteriUnvani || v).slice(0, 34)) }, { k: 'UrunKodu', t: 'Ürün', f: v => esc(((R.U[v] || {}).UrunAdi || v).slice(0, 34)) },
  { k: 'netKg', t: 'Sipariş', q: true, sum: true }, { k: 'gerKg', t: 'Sevk edilen', q: true, sum: true }, { k: 'acikKg', t: 'Kalan', q: true, sum: true }, { k: 'oran', t: 'Sevk %', f: 'pc' },
  { k: 'BirimFiyat', t: 'Fiyat (TL/' + 'ERP birimi)', f: 'n2' }, { k: 'acikTutar', t: 'Kalan TL', f: 'n0', sum: true }, { k: 'tahsisKg', t: 'Stoktan karşılanan', q: true, sum: true }, { k: 'acigiKg', t: 'Stok eksiği', q: true, sum: true, cls: v => v > 0 ? 'neg' : '' },
  { k: 'durum', t: 'Durum', f: v => durumPill(v) }, { k: 'yas', t: 'Yaş (gün)', f: (v, r) => N0((new Date(R.P.RaporTarihi) - new Date(r.BaglantiTarihi)) / 864e5), n: true }, { k: 'Kaynak', t: 'Kaynak' }]; }
function satCols() { return [{ k: 'SevkTarihi', t: 'Tarih', f: 'd' }, { k: 'SevkiyatNo', t: 'İrsaliye' }, { k: 'FaturaNo', t: 'Fatura' }, { k: 'MusteriKodu', t: 'Müşteri', f: v => esc(((R.M[v] || {}).MusteriUnvani || v).slice(0, 30)) }, { k: 'UrunKodu', t: 'Ürün', f: v => esc(((R.U[v] || {}).UrunAdi || v).slice(0, 34)) },
  { k: 'SatisTipi', t: 'Tip', f: v => `<span class="pill ${v === 'Spot' ? 'warn' : 'info'}">${esc(v)}</span>` }, { k: 'BaglantiSatirID', t: 'Sipariş satırı' }, { k: 'kg', t: 'Miktar', q: true, sum: true },
  { k: 'tutar', t: 'Net TL', f: 'n0', sum: true }, { k: 'fiyat', t: 'TL/kg', f: (v, r) => N2(r.kg ? r.tutar / r.kg : null), n: true }, { k: 'EslesmeYontemi', t: 'Tip belirleme' }]; }
function vBag(h) {
  h.appendChild(el('div', {}, `<h2>Siparişler (Bağlantılar)</h2><p class="sub">Her satır bir sipariş kalemidir (bir bağlantıda birden fazla ürün olabilir). Kalan = sipariş − iptal − sevk edilen. “Eski” = bağlantı tarihinden bu yana ${R.P.BaglantiSuresiGun} günden fazla geçmiş ve hâlâ kalan miktarı olan siparişler (süre Parametreler’den değiştirilebilir).</p>`));
  const b = R.bagF; const p = R.pos; const g = el('div', { class: 'grid g4' }); h.appendChild(g);
  g.appendChild(kpi('Sipariş satırı', b.length, '', `${b.filter(x => x.durum === 'Açık').length} açık · ${b.filter(x => x.durum === 'Tamamlandı').length} tamamlandı · ${b.filter(x => x.durum === 'Gecikmiş').length} eski`));
  g.appendChild(kpi('Alınan sipariş', BIG(p.bag.kg), ' kg', `<b>${BIG(p.bag.tl)} TL</b>`));
  g.appendChild(kpi('Sevk edilen', BIG(p.bagGer.kg), ' kg', `<b>${PC(p.oran)}</b> gerçekleşme`));
  g.appendChild(kpi('Kalan sipariş', BIG(p.acik.kg), ' kg', `<b>${BIG(p.acik.tl)} TL</b> · eski ${BIG(p.gecik.kg)} kg (${p.gecik.n} satır)`, p.gecik.n ? 'risk' : '', () => { ST.bagDurum = 'Gecikmiş'; renderView(); }));
  const g2 = el('div', { class: 'card', style: 'margin-top:14px' }); h.appendChild(g2);
  g2.innerHTML = `<div class="hd"><h3>Ürün bazında sipariş gerçekleşmesi</h3><span class="note">kg · tıklayın: ürün ayrıntısı</span></div><div class="chart"><canvas id="cBG"></canvas></div>`;
  const pu = {}; b.forEach(x => { const o = pu[x.UrunKodu] = pu[x.UrunKodu] || { g: 0, a: 0 }; o.g += x.gerKg; o.a += x.acikKg; });
  const pl = Object.keys(pu).sort((a, c) => (pu[c].g + pu[c].a) - (pu[a].g + pu[a].a)).slice(0, 12);
  chart('cBG', { type: 'bar', data: { labels: pl.map(k => (R.U[k] || {}).UrunAdi.slice(0, 26)), datasets: [{ label: 'Sevk edilen', data: pl.map(k => pu[k].g), backgroundColor: css('--s1'), stack: 's' }, { label: 'Kalan', data: pl.map(k => pu[k].a), backgroundColor: css('--s4'), stack: 's' }] },
    options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${UQ(c.parsed.x, pl[c.dataIndex])} (${PC(c.parsed.x / (pu[pl[c.dataIndex]].g + pu[pl[c.dataIndex]].a))})` } } }, onClick: (e, els) => { if (els[0]) { ST.selUrun = pl[els[0].index]; go('urun'); } } } });
  const fb = el('div', { class: 'sel', style: 'margin-top:14px' }, `<label class="mut" style="font-weight:600">Durum</label><select style="min-width:200px"><option value="">Tümü</option><option value="Açık+" ${ST.bagDurum === 'Açık+' ? 'selected' : ''}>Kalanı olanlar (açık + eski)</option>${['Açık', 'Gecikmiş', 'Tamamlandı', 'İptal'].map(s => `<option value="${s}" ${s === ST.bagDurum ? 'selected' : ''}>${durumL(s)}</option>`).join('')}</select>`); h.appendChild(fb);
  fb.querySelector('select').onchange = e => { ST.bagDurum = e.target.value; renderView(); };
  const t = el('div'); h.appendChild(t);
  const rows = b.filter(x => !ST.bagDurum || (ST.bagDurum === 'Açık+' ? x.acik > 0 : x.durum === ST.bagDurum)).map(x => withU(Object.assign({}, x), x.UrunKodu));
  DT(t, bagCols(), rows, { title: 'Sipariş satırları', note: 'satıra tıklayın: sevkiyat geçmişi', sortKey: 'acikKg', file: 'furisan_siparisler', onRow: r => showBag(r) });
}
function showBag(b) {
  const ss = R._D.Satislar.filter(s => s.BaglantiSatirID === b.BaglantiSatirID);
  $('#dlgT').textContent = b.BaglantiSatirID + ' · ' + ((R.M[b.MusteriKodu] || {}).MusteriUnvani || '');
  $('#dlgB').innerHTML = `<div class="kv"><div>Ürün</div><div>${esc((R.U[b.UrunKodu] || {}).UrunAdi)}</div><div>Sipariş tarihi</div><div>${fmtD(b.BaglantiTarihi)}</div><div>Sipariş</div><div>${N0(b.netMiktar)} ${b.Birim} × ${N2(b.BirimFiyat)} TL = ${TL(b.tutar)}${+b.IptalMiktari ? ' (iptal ' + N0(b.IptalMiktari) + ')' : ''}</div>
  <div>Sevk edilen</div><div>${N0(b.gerceklesen)} ${b.Birim}${+b.OncekiDonemSevk ? ' (önceki dönem ' + N0(b.OncekiDonemSevk) + ', kayıtlı sevkiyat ' + N0(b.sevkDonem) + ')' : ''}</div><div>Kalan</div><div>${N0(b.acik)} ${b.Birim} · ${KG(b.acikKg)} · ${TL(b.acikTutar)}</div><div>Stoktan karşılanan / eksik</div><div>${KG(b.tahsisKg)} / ${KG(b.acigiKg)}</div><div>Durum</div><div>${durumPill(b.durum)}</div><div>ERP 01.10 kalan</div><div>${b.ListeKalan === null || b.ListeKalan === undefined ? '–' : N0(b.ListeKalan)}</div><div>Kaynak</div><div>${esc(b.Kaynak)}</div></div>
  <h3 style="margin-top:14px">Sevkiyatlar (${ss.length})</h3><table class="dt"><thead><tr><th>Tarih</th><th>İrsaliye</th><th>Fatura</th><th class="n">Miktar</th><th class="n">Tutar TL</th><th>Not</th></tr></thead><tbody>${ss.map(s => `<tr><td>${fmtD(s.SevkTarihi)}</td><td>${esc(s.SevkiyatNo)}</td><td>${esc(s.FaturaNo)}</td><td class="n">${N0((s.SevkMiktari ?? s.NetMiktar) - (s.IadeMiktari || 0))}</td><td class="n">${N0(s.NetTutar * (s.Kur || 1))}</td><td>${s.SevkTarihi > R.P.RaporTarihi ? 'rapor tarihi sonrası' : esc(s.EslesmeYontemi)}</td></tr>`).join('') || '<tr><td colspan="6" class="empty">Kayıtlı sevkiyat yok</td></tr>'}</tbody></table>`;
  $('#dlg').showModal();
}
$('#dlgX').onclick = () => $('#dlg').close();
function vSevk(h) {
  const sd = R.satD; const p = R.pos;
  h.appendChild(el('div', {}, `<h2>Sevkiyatlar – Kime Ne Sattık</h2><p class="sub">${fmtD(R.F.dStart)} – ${fmtD(R.F.dEnd)} döneminde sevk edilen / faturalanan miktarlar (net, KDV hariç). Dönemi üstteki filtrelerden değiştirebilirsiniz. Temmuz–Ağustos için yalnızca bağlantılı sevkiyatlar mevcuttur.</p>`));
  const g = el('div', { class: 'grid g4' }); h.appendChild(g);
  g.appendChild(kpi('Toplam sevkiyat', BIG(p.sat.kg), ' kg', `<b>${BIG(p.sat.tl)} TL</b> · ${sd.length} satır`));
  g.appendChild(kpi('Bağlantılı (siparişe karşı)', BIG(p.bagSat.kg), ' kg', `<b>${BIG(p.bagSat.tl)} TL</b> · ${PC(p.sat.kg ? p.bagSat.kg / p.sat.kg : null)}`, '', null, css('--s1')));
  g.appendChild(kpi('Spot satış', BIG(p.spot.kg), ' kg', `<b>${BIG(p.spot.tl)} TL</b> · ${PC(p.sat.kg ? p.spot.kg / p.sat.kg : null)}`, '', null, css('--s2')));
  g.appendChild(kpi('Müşteri / ürün', new Set(sd.map(s => s.MusteriKodu)).size, ' müşteri', `${new Set(sd.map(s => s.UrunKodu)).size} farklı ürün sevk edildi`));
  // müşteri × ürün özet
  const pv = {}; sd.forEach(s => { const k = s.MusteriKodu + '|' + s.UrunKodu; const o = pv[k] = pv[k] || withU({ MusteriKodu: s.MusteriKodu, MusteriUnvani: (R.M[s.MusteriKodu] || {}).MusteriUnvani || s.MusteriKodu, UrunKodu: s.UrunKodu, UrunAdi: (R.U[s.UrunKodu] || {}).UrunAdi || s.UrunKodu, bKg: 0, sKg: 0, kg: 0, tl: 0, n: 0, son: '' }, s.UrunKodu);
    if (s.SatisTipi === 'Spot') o.sKg += s.kg; else o.bKg += s.kg; o.kg += s.kg; o.tl += s.tutar; o.n++; if (s.SevkTarihi > o.son) o.son = s.SevkTarihi; });
  const pr = Object.values(pv).map(o => Object.assign(o, { fiyat: o.kg ? o.tl / (ST.unit === 'kg' ? o.kg : o.kg / o.kgF) : null }));
  const g2 = el('div', { class: 'grid g2', style: 'margin-top:14px' }); h.appendChild(g2);
  g2.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Ürün bazında sevkiyat</h3><span class="note">kg · ilk 15</span></div><div class="chart lg"><canvas id="cSU"></canvas></div>`));
  g2.appendChild(el('div', { class: 'card' }, `<div class="hd"><h3>Müşteri bazında sevkiyat</h3><span class="note">kg · ilk 15 · tıklayın: müşteri</span></div><div class="chart lg"><canvas id="cSM"></canvas></div>`));
  const byU = {}, byM = {}; sd.forEach(s => { const a = byU[s.UrunKodu] = byU[s.UrunKodu] || { b: 0, s: 0 }; const c = byM[s.MusteriKodu] = byM[s.MusteriKodu] || { b: 0, s: 0 }; if (s.SatisTipi === 'Spot') { a.s += s.kg; c.s += s.kg; } else { a.b += s.kg; c.b += s.kg; } });
  const ul = Object.keys(byU).sort((a, b) => (byU[b].b + byU[b].s) - (byU[a].b + byU[a].s)).slice(0, 15), mlst = Object.keys(byM).sort((a, b) => (byM[b].b + byM[b].s) - (byM[a].b + byM[a].s)).slice(0, 15);
  chart('cSU', { type: 'bar', data: { labels: ul.map(k => ((R.U[k] || {}).UrunAdi || k).slice(0, 26)), datasets: [{ label: 'Bağlantılı', data: ul.map(k => byU[k].b), backgroundColor: css('--s1'), stack: 's' }, { label: 'Spot', data: ul.map(k => byU[k].s), backgroundColor: css('--s2'), stack: 's' }] },
    options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${UQ(c.parsed.x, ul[c.dataIndex])}` } } }, onClick: (e, els) => { if (els[0]) { ST.selUrun = ul[els[0].index]; go('urun'); } } } });
  chart('cSM', { type: 'bar', data: { labels: mlst.map(k => ((R.M[k] || {}).MusteriUnvani || k).slice(0, 26)), datasets: [{ label: 'Bağlantılı', data: mlst.map(k => byM[k].b), backgroundColor: css('--s1'), stack: 's' }, { label: 'Spot', data: mlst.map(k => byM[k].s), backgroundColor: css('--s2'), stack: 's' }] },
    options: { indexAxis: 'y', scales: { x: { stacked: true, ticks: tickBig }, y: { stacked: true } }, plugins: { tooltip: { callbacks: { label: c => ` ${c.dataset.label}: ${KG(c.parsed.x)}` } } }, onClick: (e, els) => { if (els[0]) { ST.selMus = mlst[els[0].index]; go('mus'); } } } });
  const t = el('div', { style: 'margin-top:14px' }); h.appendChild(t);
  DT(t, [{ k: 'MusteriUnvani', t: 'Müşteri' }, { k: 'UrunAdi', t: 'Ürün' }, { k: 'bKg', t: 'Bağlantılı', q: true, sum: true }, { k: 'sKg', t: 'Spot', q: true, sum: true }, { k: 'kg', t: 'Toplam', q: true, sum: true },
    { k: 'tl', t: 'Tutar TL', f: 'n0', sum: true }, { k: 'fiyat', t: ST.unit === 'kg' ? 'Ort. TL/kg' : 'Ort. TL/birim', f: 'n2' }, { k: 'n', t: 'Sevkiyat sayısı', f: 'n0', sum: true }, { k: 'son', t: 'Son sevk', f: 'd' }],
    pr, { title: 'Kime ne sattık (müşteri × ürün)', sortKey: 'tl', file: 'furisan_kime_ne_sattik', onRow: r => { ST.selMus = r.MusteriKodu; go('mus'); } });
  const t2 = el('div', { style: 'margin-top:14px' }); h.appendChild(t2);
  DT(t2, satCols(), sd.map(s => withU(Object.assign({}, s), s.UrunKodu)), { title: 'Sevkiyat satırları (irsaliye)', sortKey: 'SevkTarihi', file: 'furisan_sevkiyatlar' });
}
function vDeg(h) {
  h.appendChild(el('div', {}, `<h2>Dikkat Edilecekler</h2><p class="sub">Sipariş, sevkiyat ve stok verisinden kurala dayalı tespitler (eşikler: Parametreler). Öneriler kesin karar değildir; değerlendirmeye destek amaçlıdır.</p>`));
  const f = el('div', { class: 'sel' }, `<label class="mut" style="font-weight:600">Tür</label><select id="dT" style="min-width:140px"><option value="">Tümü</option><option ${ST.degTur === 'Risk' ? 'selected' : ''}>Risk</option><option ${ST.degTur === 'Fırsat' ? 'selected' : ''}>Fırsat</option></select><label class="mut" style="font-weight:600">Önem</label><select id="dO" style="min-width:140px"><option value="">Tümü</option>${['Yüksek', 'Orta', 'Düşük'].map(x => `<option ${ST.degOnem === x ? 'selected' : ''}>${x}</option>`).join('')}</select><button class="btn" id="dCsv">CSV indir</button>`); h.appendChild(f);
  const list = R.kurallar.filter(r => (!ST.degTur || r.tur === ST.degTur) && (!ST.degOnem || r.onem === ST.degOnem));
  f.querySelector('#dT').onchange = e => { ST.degTur = e.target.value; renderView(); }; f.querySelector('#dO').onchange = e => { ST.degOnem = e.target.value; renderView(); };
  f.querySelector('#dCsv').onclick = () => { const L = [['Önem', 'Tür', 'Tespit', 'İlgili', 'Dayanak', 'Önerilen aksiyon', 'Sorumlu', 'Kural']].concat(list.map(r => [r.onem, r.tur, r.durum, r.ilgili, r.dayanak, r.aksiyon, r.sorumlu, r.kural])); dl('furisan_dikkat_edilecekler.csv', new Blob(['﻿' + L.map(x => x.map(v => '"' + String(v).replace(/"/g, '""') + '"').join(';')).join('\r\n')], { type: 'text/csv' })); };
  const box = el('div', { class: 'rules' }); h.appendChild(box);
  box.innerHTML = list.map(r => `<div class="rule"><div class="lvl"><span class="pill ${r.tur === 'Fırsat' ? 'good' : r.onem === 'Yüksek' ? 'crit' : r.onem === 'Orta' ? 'warn' : ''}">${r.tur === 'Fırsat' ? '▲ Fırsat' : '● Risk'}</span><span class="pill">${r.onem} önem</span><span class="mut" style="font-size:11px">${r.kural}</span></div><div><div class="t">${esc(r.durum)}</div><div class="rel">${esc(r.ilgili)}</div><div class="dy">${esc(r.dayanak)}</div><div class="ak"><b>Önerilen aksiyon:</b> ${esc(r.aksiyon)}</div><div class="meta">Sorumlu: ${esc(r.sorumlu)}</div></div></div>`).join('') || '<div class="empty card">Seçili filtrelerle tespit yok.</div>';
}
function vKontrol(h) {
  h.appendChild(el('div', {}, `<h2>Veri Kontrol</h2><p class="sub">Kaynak: ${esc((D._meta || {}).Kaynak || '')} · Oluşturma: ${esc((D._meta || {}).Olusturma || '')}</p>`));
  const g = el('div', { class: 'grid g4' }); h.appendChild(g);
  const c = R.kontroller; const by = s => c.filter(x => x.Seviye === s).length;
  g.appendChild(kpi('Hata', by('Hata'), '', 'raporlamadan önce düzeltilmeli', by('Hata') ? 'risk' : ''));
  g.appendChild(kpi('Uyarı', by('Uyarı'), '', 'incelenmesi önerilir'));
  g.appendChild(kpi('Bilgi', by('Bilgi'), '', 'dönüştürme notları'));
  g.appendChild(kpi('Kayıt sayıları', (D.Satislar || []).length, ' sevkiyat', `${(D.Baglantilar || []).length} sipariş satırı · ${(D.StokSayim || []).length} sayım · ${(D.UretimKayitlari || []).length} üretim · ${(D.Musteriler || []).length} müşteri`));
  const t = el('div', { style: 'margin-top:14px' }); h.appendChild(t);
  DT(t, [{ k: 'Seviye', t: 'Seviye', f: v => `<span class="pill ${v === 'Hata' || v === 'Kritik' ? 'crit' : v === 'Uyarı' ? 'warn' : 'info'}">${esc(v)}</span>` }, { k: 'Kontrol', t: 'Kontrol' }, { k: 'Kayit', t: 'Kayıt' }, { k: 'Aciklama', t: 'Açıklama' }], c, { title: 'Kontrol sonuçları', file: 'furisan_veri_kontrol', ps: 50 });
  h.appendChild(el('div', { class: 'card', style: 'margin-top:14px' }, `<h3>Canlı veri</h3><p style="margin:4px 0 8px">Veriler doğrudan ERPNext'ten çekilir. <b>Dönem sonu</b> tarihini değiştirdiğinizde stok, kalan sipariş ve üretim o tarihe göre yeniden hesaplanır (bugün seçiliyse anlık durum). Üstteki <b>⟳ Yenile</b> güncel veriyi tekrar çeker.</p>
  <h3 style="margin-top:12px">Erişim</h3><p style="margin:4px 0">Bu sayfa ERPNext oturumu ve rol kontrolü ile korunur (System Manager, Genel Müdürlük, Sales Manager, Accounts Manager). Veri yalnızca yetkili kullanıcılara gösterilir.</p>`));
}

$('#btnExport').onclick = () => { dl('furisan_veri_' + (R.P.RaporTarihi || '') + '.json', new Blob([JSON.stringify(D)], { type: 'application/json' })); };
$('#btnPrint').onclick = () => window.print();
$('#btnFilt').onclick = () => $('#filters').classList.toggle('open');
$('#btnTheme').onclick = () => { const cur = document.documentElement.getAttribute('data-theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'); const nx = cur === 'dark' ? 'light' : 'dark'; document.documentElement.setAttribute('data-theme', nx); try { localStorage.setItem('furisan-theme', nx); } catch (e) { } renderView(); };
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => renderView());

/* ===================== başlat ===================== */
$('#btnReload').onclick = () => loadLive(false);
go('ozet');
loadLive(true);
