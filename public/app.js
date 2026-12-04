{
const $ = (s, el = document) => el.querySelector(s);
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const nf = (d) => new Intl.NumberFormat('id-ID', {minimumFractionDigits: d, maximumFractionDigits: d});
const dec = (v) => v == null ? '–' : nf(1).format(v);
const sdec = (v) => v == null ? '–' : (v > 0 ? '+' : v < 0 ? '−' : '') + nf(1).format(Math.abs(v));
const pct = (v) => v == null ? '–' : nf(1).format(v * 100) + '%';
const rp = (v) => {
  if (v == null) return '–';
  const a = Math.abs(v);
  if (a >= 1e12) return 'Rp' + nf(2).format(v / 1e12) + ' T';
  if (a >= 1e9) return 'Rp' + nf(2).format(v / 1e9) + ' M';
  if (a >= 1e6) return 'Rp' + nf(1).format(v / 1e6) + ' jt';
  return 'Rp' + nf(0).format(v);
};
const BLN = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
const tgl = (s, th = true) => { const [y, m, d] = String(s).split('-').map(Number); return d + ' ' + BLN[m - 1] + (th ? ' ' + y : ''); };
const slug = (s) => String(s).toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

let D = null, sel = null;

function banner() {
  const m = D.meta, b = $('#m-banner');
  if (m.mode === 'contoh') {
    b.hidden = false; b.className = 'banner';
    b.textContent = 'DATA CONTOH: angka di halaman ini acak untuk menguji tampilan. Sumber data nyata belum terhubung.';
  } else if (m.status === 'gagal') {
    b.hidden = false; b.className = 'banner bad';
    b.textContent = 'Penarikan data terakhir gagal' + (m.gagal_pada ? ' (' + m.gagal_pada.replace('T', ' ').slice(0, 16) + ' WIB)' : '') + '. Angka di bawah adalah posisi ' + tgl(m.tanggal) + '.';
  }
}

function hero() {
  const p = D.pemprov, m = D.meta;
  $('#m-tahun').textContent = m.tahun || '';
  $('#m-tgl').textContent = tgl(m.tanggal);
  $('#m-upd').textContent = m.diperbarui ? m.diperbarui.slice(11, 16) + ' WIB' : '–';
  $('#m-sumber').textContent = m.sumber;
  document.querySelectorAll('.m-base').forEach((e) => { e.textContent = tgl(m.baseline, false); });
  $('#h-nilai').textContent = dec(p.nilai);
  const d = p.nilai - p.nilai_awal;
  $('#h-delta').textContent = (d ? sdec(d) + ' poin' : 'Belum berubah') + ' sejak ' + tgl(m.baseline, false);
  $('#h-fill').style.width = Math.min(100, p.nilai / 30 * 100) + '%';
  $('#h-mark').style.left = m.target / 30 * 100 + '%';
  $('#h-tgt-lbl').textContent = 'Target ' + dec(m.target);
  const k = m.target - p.nilai;
  $('#h-kurang').textContent = k > 0 ? 'Masih kurang ' + dec(k) + ' poin dari target ' + dec(m.target) + '.' : 'Target ' + dec(m.target) + ' tercapai.';
  const tambah = p.realisasi - p.awal_realisasi;
  $('#kpis').innerHTML = [
    ['Rencana Umum Pengadaan', rp(p.rup), 'Total pagu RUP penyedia dan swakelola'],
    ['Realisasi tercatat', rp(p.realisasi), pct(p.rup ? p.realisasi / p.rup : null) + ' dari pagu RUP'],
    ['Tambahan sejak ' + tgl(m.baseline, false), rp(tambah), 'Kontrak dan serah terima baru'],
    ['Komponen sudah optimal', p.optimal + ' dari ' + p.dinilai, 'Komponen 1a tidak dihitung'],
  ].map(([l, v, s]) => `<div class="kpi"><div class="l">${esc(l)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join('');
}

function gapTeks(k, jenisRup) {
  if (!k.berlaku) return 'Tidak ada RUP, tidak dihitung';
  if (k.kode === '1a') return 'Nilai Pemprov, tetap';
  if (k.nilai === k.maks) return '<span class="ok">Optimal</span>';
  if (jenisRup.includes(k.kode)) return 'Perlu porsi ≥ ' + Math.round(k.kurang.ambang * 100) + '% untuk nilai ' + dec(k.kurang.nilai);
  return 'Kurang <b>' + esc(rp(k.kurang.rupiah)) + '</b> untuk nilai ' + dec(k.kurang.nilai);
}

function komponen() {
  const m = D.meta;
  $('#komp').innerHTML = D.pemprov.komponen.map((k) => {
    const st = m.tangga[k.kode] || [];
    const c = k.capaian == null ? 0 : Math.min(1, k.capaian);
    const ticks = st.map(([a]) => `<i style="left:${a * 100}%" class="${k.kurang && k.kurang.ambang === a ? 'nx' : ''}"></i>`).join('');
    return `<div class="kr ${k.berlaku ? '' : 'off'}">
      <div class="nm"><b>${esc(k.kode)}. ${esc(m.label_komponen[k.kode])}</b><span>Capaian ${esc(pct(k.capaian))}</span></div>
      <div class="rail" aria-hidden="true"><span style="width:${c * 100}%"></span>${ticks}</div>
      <div class="nv">${esc(dec(k.nilai))} <small>/ ${esc(dec(k.maks))}</small></div>
      <div class="gap">${gapTeks(k, m.jenis_rup)}</div></div>`;
  }).join('');
}

function bars(el, now, base) {
  const L = D.meta.label_jalur;
  const max = Math.max(1, ...Object.keys(L).map((k) => Math.max(now[k] || 0, base[k] || 0)));
  el.innerHTML = Object.keys(L).map((k) => `<div class="br"><div class="h"><span>${esc(L[k])}</span><span>${esc(rp(now[k]))}${now[k] > base[k] ? ' <span class="ok">(+' + esc(rp(now[k] - base[k]).replace('Rp', 'Rp')) + ')</span>' : ''}</span></div>
    <div class="tr"><span class="b0" style="width:${(base[k] || 0) / max * 100}%"></span><span class="b1" style="width:${(now[k] || 0) / max * 100}%"></span></div></div>`).join('');
}

function penentu() {
  const list = D.opd.filter((o) => o.potensi > 0).sort((a, b) => b.potensi - a.potensi || b.sisa.total - a.sisa.total).slice(0, 8);
  const pakai = list.length ? list : [...D.opd].sort((a, b) => b.sisa.total - a.sisa.total).slice(0, 8);
  $('#penentu').innerHTML = pakai.map((o) => `<li><button type="button" data-opd="${esc(slug(o.nama))}">${esc(o.nama)}</button>
    <span class="pt">${o.potensi > 0 ? '+' + esc(dec(o.potensi)) : esc(rp(o.sisa.total))}</span></li>`).join('')
    || '<li class="empty">Belum ada data.</li>';
}

function tabel() {
  const q = $('#q').value.trim().toLowerCase(), u = $('#urut').value;
  const f = {nilai: (a, b) => (b.nilai ?? -1) - (a.nilai ?? -1), rendah: (a, b) => (a.nilai ?? 99) - (b.nilai ?? 99),
    naik: (a, b) => (b.naik ?? -99) - (a.naik ?? -99), potensi: (a, b) => b.potensi - a.potensi || b.sisa.total - a.sisa.total,
    persen: (a, b) => (b.persen ?? -1) - (a.persen ?? -1), rup: (a, b) => b.rup - a.rup}[u];
  const rows = D.opd.filter((o) => !q || o.nama.toLowerCase().includes(q)).sort(f);
  $('#t-info').textContent = rows.length + ' dari ' + D.opd.length + ' perangkat daerah. Ketuk satu baris untuk melihat rinciannya.';
  $('#tabel tbody').innerHTML = rows.map((o, i) => `<tr tabindex="0" data-opd="${esc(slug(o.nama))}">
    <td class="n">${i + 1}</td><td>${esc(o.nama)}</td>
    <td class="n"><span class="mini"><i><b style="width:${(o.nilai || 0) / 30 * 100}%"></b></i><strong>${esc(dec(o.nilai))}</strong></span></td>
    <td class="n ${o.naik > 0 ? 'ok' : ''}">${esc(o.naik ? sdec(o.naik) : '0')}</td>
    <td class="n">${esc(rp(o.realisasi))}</td><td class="n">${esc(pct(o.persen))}</td>
    <td class="n">${o.potensi > 0 ? '+' + esc(dec(o.potensi)) : '–'}</td></tr>`).join('')
    || '<tr><td colspan="7" class="empty">Tidak ada perangkat daerah yang cocok.</td></tr>';
}

function line(svg, pts, target) {
  const W = svg.clientWidth, H = svg.clientHeight;
  if (!W || !H) return;
  const val = pts.filter((p) => p.v != null);
  if (val.length < 2) {
    svg.innerHTML = `<text x="${W / 2}" y="${H / 2}" text-anchor="middle">Tren terbaca mulai pembaruan hari kedua${val.length ? ' (kini ' + esc(dec(val[0].v)) + ')' : ''}.</text>`;
    return;
  }
  const pl = 30, pr = 44, pt = 14, pb = 26;
  const ys = val.map((p) => p.v).concat(target != null ? [target] : []);
  let lo = Math.floor(Math.min(...ys) - 1), hi = Math.ceil(Math.max(...ys) + 1);
  lo = Math.max(0, lo); hi = Math.min(30, hi);
  const x = (i) => pl + i / (val.length - 1) * (W - pl - pr), y = (v) => pt + (hi - v) / (hi - lo || 1) * (H - pt - pb);
  const step = Math.max(1, Math.ceil((hi - lo) / 4));
  let g = '';
  for (let v = lo; v <= hi; v += step) g += `<line x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${pl - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
  if (target != null) g += `<line x1="${pl}" x2="${W - pr}" y1="${y(target)}" y2="${y(target)}" stroke="var(--ink)" stroke-dasharray="5 4"/>`;
  const every = Math.ceil(val.length / (W < 520 ? 3 : 7));
  val.forEach((p, i) => { if (i % every === 0 || i === val.length - 1) g += `<text x="${x(i)}" y="${H - 6}" text-anchor="middle">${esc(tgl(p.t, false))}</text>`; });
  const d = val.map((p, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(p.v).toFixed(1)).join('');
  const l = val[val.length - 1];
  g += `<path d="${d}" fill="none" stroke="var(--g)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`;
  g += val.map((p, i) => `<circle cx="${x(i)}" cy="${y(p.v)}" r="${i === val.length - 1 ? 5 : 3}" fill="var(--g)"><title>${esc(tgl(p.t))}: ${esc(dec(p.v))}</title></circle>`).join('');
  g += `<text class="v" x="${x(val.length - 1) + 9}" y="${y(l.v) + 4}">${esc(dec(l.v))}</text>`;
  svg.innerHTML = g;
}

function grafik() {
  line($('#ch-tren svg'), D.tren.map((t) => ({t: t.t, v: t.p})), D.meta.target);
  if (sel) line($('#ch-opd svg'), D.tren.map((t) => ({t: t.t, v: t.o[sel.nama] ? t.o[sel.nama][0] : null})), null);
}

function detail(o) {
  sel = o;
  const sec = $('#detail');
  if (!o) { sec.hidden = true; return; }
  sec.hidden = false;
  const pk = D.pemprov.komponen, m = D.meta;
  $('#d-nama').textContent = o.nama;
  const beda = o.nilai == null || D.pemprov.nilai == null ? '' : o.nilai > D.pemprov.nilai ? 'di atas' : o.nilai < D.pemprov.nilai ? 'di bawah' : 'sama dengan';
  $('#d-lede').textContent = `Nilai simulasi ${o.nama} kini ${dec(o.nilai)} dari 30, ${beda} nilai Pemprov ${dec(D.pemprov.nilai)}. ` +
    (o.potensi > 0 ? `Bila seluruh RUP-nya terealisasi, nilai Pemprov naik ${dec(o.potensi)} poin.` : `Sisa RUP yang belum terealisasi ${rp(o.sisa.total)}.`);
  $('#d-kpis').innerHTML = [
    ['Nilai OPD', dec(o.nilai) + ' /30', (o.naik ? sdec(o.naik) : '0') + ' poin sejak ' + tgl(m.baseline, false)],
    ['Realisasi', rp(o.realisasi), pct(o.persen) + ' dari RUP ' + rp(o.rup)],
    ['Tambahan sejak ' + tgl(m.baseline, false), rp(o.tambah), 'Kontrak dan serah terima baru'],
    ['Komponen optimal', o.optimal + ' dari ' + o.dinilai, o.belum.length ? 'Belum: ' + o.belum.join(', ') : 'Semua optimal'],
  ].map(([l, v, s]) => `<div class="kpi"><div class="l">${esc(l)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join('');
  $('#d-komp tbody').innerHTML = o.komponen.map((k, i) => `<tr><td>${esc(k.kode)}. ${esc(m.label_komponen[k.kode])}</td>
    <td class="n">${esc(pct(k.capaian))}</td><td class="n ${k.berlaku && k.nilai === k.maks ? 'ok' : ''}">${k.berlaku ? esc(dec(k.nilai)) : '–'}</td>
    <td class="n">${esc(dec(pk[i].nilai))}</td><td class="n">${esc(dec(k.maks))}</td></tr>`).join('');
  const todo = o.komponen.filter((k) => k.berlaku && k.kurang && k.kode !== '1a').map((k) => m.jenis_rup.includes(k.kode)
    ? `<li>${esc(m.label_komponen[k.kode])}: porsi perlu ≥ ${Math.round(k.kurang.ambang * 100)}% untuk nilai ${esc(dec(k.kurang.nilai))} (kini ${esc(pct(k.capaian))}).</li>`
    : `<li>${esc(m.label_komponen[k.kode])}: tambah realisasi <b>${esc(rp(k.kurang.rupiah))}</b> untuk naik ke nilai ${esc(dec(k.kurang.nilai))}.</li>`);
  $('#d-todo').innerHTML = todo.length ? todo.join('') : '<li class="ok">Semua komponen yang dinilai sudah optimal.</li>';
  bars($('#d-jalur'), o.jalur, o.jalur_awal);
  grafik();
}

function route() {
  const h = decodeURIComponent((location.hash || '').slice(1));
  const o = h.startsWith('opd-') ? D.opd.find((x) => slug(x.nama) === h.slice(4)) : null;
  detail(o || null);
  if (o) $('#detail').scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
}
const buka = (s) => { location.hash = 'opd-' + s; };

fetch('data/dashboard.json', {cache: 'no-store'}).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((j) => {
  D = j;
  banner(); hero(); komponen(); bars($('#jalur'), D.pemprov.jalur, D.pemprov.jalur_awal); penentu(); tabel();
  $('#q').addEventListener('input', tabel);
  $('#urut').addEventListener('change', tabel);
  $('#tabel tbody').addEventListener('click', (e) => { const tr = e.target.closest('tr[data-opd]'); if (tr) buka(tr.dataset.opd); });
  $('#tabel tbody').addEventListener('keydown', (e) => { const tr = e.target.closest('tr[data-opd]'); if (tr && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); buka(tr.dataset.opd); } });
  $('#penentu').addEventListener('click', (e) => { const b = e.target.closest('button[data-opd]'); if (b) buka(b.dataset.opd); });
  $('#d-tutup').addEventListener('click', () => { history.replaceState(null, '', location.pathname); detail(null); $('#daftar').scrollIntoView(); });
  window.addEventListener('hashchange', route);
  const ro = new ResizeObserver(() => grafik());
  ro.observe($('#ch-tren')); ro.observe($('#ch-opd'));
  route(); grafik();
}).catch((e) => {
  const b = $('#m-banner'); b.hidden = false; b.className = 'banner bad';
  b.textContent = 'Data gagal dimuat (' + e.message + '). Coba muat ulang halaman.';
});

new MutationObserver(() => {
  for (const c of document.querySelectorAll('.stack td:not([data-l])')) {
    let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan;
    c.dataset.l = c.closest('table').tHead.rows[0].cells[i]?.textContent || '';
  }
}).observe(document.body, {childList: true, subtree: true});
}
