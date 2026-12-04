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
const jam = (iso) => { if (!iso) return '–'; const [d, t] = String(iso).split('T'); return tgl(d) + ', ' + t.slice(0, 5).replace(':', '.') + ' WIB'; };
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
  $('#m-upd').textContent = jam(m.diperbarui);
  const src = $('#m-src');
  if (m.sumber_terbaru) {
    src.textContent = jam(m.sumber_terbaru);
    const umur = (Date.now() - Date.parse(m.sumber_terbaru)) / 864e5;
    if (umur > 2) { src.classList.add('lama'); src.textContent += ' (' + Math.floor(umur) + ' hari lalu)'; }
    const W = m.sumber_waktu || {};
    $('#m-waktu').innerHTML = Object.keys(W).map((k) => `<li>${esc(k.split('/')[1].replace(/-/g, ' '))}: ${esc(jam(W[k]))}</li>`).join('');
    $('#li-waktu').hidden = !Object.keys(W).length;
  } else {
    src.textContent = m.mode === 'contoh' ? 'belum terhubung (data contoh)' : jam(m.diperbarui);
  }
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
    persen: (a, b) => (b.persen ?? -1) - (a.persen ?? -1), rup: (a, b) => b.rup - a.rup,
    belum: (a, b) => (b.paket?.belum ?? -1) - (a.paket?.belum ?? -1)}[u];
  const rows = D.opd.filter((o) => !q || o.nama.toLowerCase().includes(q)).sort(f);
  $('#t-info').textContent = rows.length + ' dari ' + D.opd.length + ' perangkat daerah. Ketuk satu baris untuk melihat rinciannya.';
  $('#tabel tbody').innerHTML = rows.map((o, i) => `<tr tabindex="0" data-opd="${esc(slug(o.nama))}">
    <td class="n">${i + 1}</td><td><a class="opd" href="#opd-${esc(slug(o.nama))}">${esc(o.nama)}</a>${o.paket ? `<span class="kode"> · ${esc(nf(0).format(o.paket.n))} paket</span>` : ''}</td>
    <td class="n"><span class="mini"><i><b style="width:${(o.nilai || 0) / 30 * 100}%"></b></i><strong>${esc(dec(o.nilai))}</strong></span></td>
    <td class="n ${o.naik > 0 ? 'ok' : ''}">${esc(o.naik ? sdec(o.naik) : '0')}</td>
    <td class="n">${esc(rp(o.realisasi))}</td><td class="n">${esc(pct(o.persen))}</td>
    <td class="n">${o.potensi > 0 ? '+' + esc(dec(o.potensi)) : '–'}</td>
    <td class="n ${o.paket?.belum ? 'bad' : ''}">${o.paket ? esc(nf(0).format(o.paket.belum)) + ' <span class="kode">/ ' + esc(nf(0).format(o.paket.n)) + '</span>' : '–'}</td></tr>`).join('')
    || '<tr><td colspan="8" class="empty">Tidak ada perangkat daerah yang cocok.</td></tr>';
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
  $('#d-lompat').hidden = !o.paket;
  const beda = o.nilai == null || D.pemprov.nilai == null ? '' : o.nilai > D.pemprov.nilai ? 'di atas' : o.nilai < D.pemprov.nilai ? 'di bawah' : 'sama dengan';
  $('#d-lede').textContent = `Nilai simulasi ${o.nama} kini ${dec(o.nilai)} dari 30, ${beda} nilai Pemprov ${dec(D.pemprov.nilai)}. ` +
    (o.potensi > 0 ? `Bila seluruh RUP-nya terealisasi, nilai Pemprov naik ${dec(o.potensi)} poin.` : `Sisa RUP yang belum terealisasi ${rp(o.sisa.total)}.`);
  $('#d-kpis').innerHTML = [
    ['Nilai OPD', dec(o.nilai) + ' /30', (o.naik ? sdec(o.naik) : '0') + ' poin sejak ' + tgl(m.baseline, false)],
    ['Realisasi', rp(o.realisasi), pct(o.persen) + ' dari RUP ' + rp(o.rup)],
    ['Tambahan sejak ' + tgl(m.baseline, false), rp(o.tambah), 'Kontrak dan serah terima baru'],
    ['Komponen optimal', o.optimal + ' dari ' + o.dinilai, o.belum.length ? 'Belum: ' + o.belum.join(', ') : 'Semua optimal'],
  ].concat(o.paket ? [['Paket belum terealisasi', nf(0).format(o.paket.belum) + ' dari ' + nf(0).format(o.paket.n),
    nf(0).format(o.paket.sebagian) + ' berjalan · ' + nf(0).format(o.paket.tuntas) + ' tuntas · sisa ' + rp(o.paket.sisa_paket)]] : []).map(([l, v, s]) => `<div class="kpi"><div class="l">${esc(l)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join('');
  $('#d-komp tbody').innerHTML = o.komponen.map((k, i) => `<tr><td>${esc(k.kode)}. ${esc(m.label_komponen[k.kode])}</td>
    <td class="n">${esc(pct(k.capaian))}</td><td class="n ${k.berlaku && k.nilai === k.maks ? 'ok' : ''}">${k.berlaku ? esc(dec(k.nilai)) : '–'}</td>
    <td class="n">${esc(dec(pk[i].nilai))}</td><td class="n">${esc(dec(k.maks))}</td></tr>`).join('');
  const todo = o.komponen.filter((k) => k.berlaku && k.kurang && k.kode !== '1a').map((k) => m.jenis_rup.includes(k.kode)
    ? `<li>${esc(m.label_komponen[k.kode])}: porsi perlu ≥ ${Math.round(k.kurang.ambang * 100)}% untuk nilai ${esc(dec(k.kurang.nilai))} (kini ${esc(pct(k.capaian))}).</li>`
    : `<li>${esc(m.label_komponen[k.kode])}: tambah realisasi <b>${esc(rp(k.kurang.rupiah))}</b> untuk naik ke nilai ${esc(dec(k.kurang.nilai))}.</li>`);
  $('#d-todo').innerHTML = todo.length ? todo.join('') : '<li class="ok">Semua komponen yang dinilai sudah optimal.</li>';
  bars($('#d-jalur'), o.jalur, o.jalur_awal);
  grafik();
  muatPaket(o);
}

// ---------- daftar paket per OPD ----------
const PK = {o: null, rows: [], f: 'B', page: 0, per: 25, cache: new Map()};
const STL = {B: 'Belum terealisasi', S: 'Sedang berjalan', T: 'Tuntas', G: 'Bergerak sejak '};
function muatPaket(o) {
  PK.o = o; PK.rows = []; PK.page = 0; $('#pk-q').value = '';
  const box = $('#pk');
  if (!o.paket) { box.hidden = true; return; }
  box.hidden = false;
  $('#pk-info').textContent = 'Memuat daftar paket…';
  $('#pk-tabel tbody').innerHTML = '';
  const go = (j) => {
    if (PK.o !== o) return;
    PK.rows = j.baris.map((b) => Object.fromEntries(j.kolom.map((k, i) => [k, b[i]])));
    PK.f = PK.rows.some((r) => r.status === 'B') ? 'B' : 'semua';
    paket();
  };
  if (PK.cache.has(o.paket.berkas)) return go(PK.cache.get(o.paket.berkas));
  fetch('data/paket/' + encodeURIComponent(o.paket.berkas) + '.json', {cache: 'no-store'})
    .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((j) => { PK.cache.set(o.paket.berkas, j); go(j); })
    .catch((e) => { $('#pk-info').textContent = 'Daftar paket gagal dimuat (' + e.message + ').'; });
}
function pkSaring() {
  const q = $('#pk-q').value.trim().toLowerCase(), u = $('#pk-urut').value;
  let r = PK.rows.filter((x) => PK.f === 'semua' || (PK.f === 'G' ? x.naik > 0 : x.status === PK.f));
  if (q) r = r.filter((x) => x.nama.toLowerCase().includes(q) || String(x.kode).includes(q));
  const f = {sisa: (a, b) => b.sisa - a.sisa || b.pagu - a.pagu, pagu: (a, b) => b.pagu - a.pagu,
    naik: (a, b) => b.naik - a.naik || b.sisa - a.sisa, nama: (a, b) => a.nama.localeCompare(b.nama, 'id')}[u];
  return r.sort(f);
}
function paket() {
  const n = {semua: PK.rows.length, B: 0, S: 0, T: 0, G: 0};
  for (const x of PK.rows) { n[x.status]++; if (x.naik > 0) n.G++; }
  const lab = {semua: 'Semua', B: STL.B, S: STL.S, T: STL.T, G: STL.G + tgl(D.meta.paket_awal || D.meta.baseline, false)};
  $('#pk-chips').innerHTML = ['B', 'S', 'T', 'G', 'semua'].map((k) => `<button type="button" role="tab" class="chip" data-f="${k}" aria-selected="${PK.f === k}">${k !== 'semua' ? `<i class="dot ${k}"></i>` : ''}${esc(lab[k])} <b>${esc(nf(0).format(n[k]))}</b></button>`).join('');
  const r = pkSaring(), pages = Math.max(1, Math.ceil(r.length / PK.per));
  PK.page = Math.min(PK.page, pages - 1);
  const sisa = r.reduce((t, x) => t + x.sisa, 0), pagu = r.reduce((t, x) => t + x.pagu, 0);
  $('#pk-info').textContent = nf(0).format(r.length) + ' paket · pagu ' + rp(pagu) + (sisa ? ' · sisa belum terealisasi ' + rp(sisa) : '');
  $('#pk-tabel tbody').innerHTML = r.slice(PK.page * PK.per, (PK.page + 1) * PK.per).map((x) => `<tr>
    <td><span class="bdg ${esc(x.status)}"><i class="dot ${esc(x.status)}"></i>${esc(STL[x.status])}</span>${x.naik > 0 ? `<span class="gerak">▲ ${esc(rp(x.naik))} sejak ${esc(tgl(D.meta.paket_awal || D.meta.baseline, false))}</span>` : ''}</td>
    <td class="kode">${esc(x.kode)}</td><td>${esc(x.nama)}${x.ket ? ` <span class="kode">· ${esc(x.ket)}</span>` : ''}</td><td>${esc(x.metode)}</td>
    <td class="n">${esc(rp(x.pagu))}</td><td class="n">${x.realisasi ? esc(rp(x.realisasi)) : '–'}</td><td class="n ${x.sisa ? 'bad' : ''}">${x.sisa ? esc(rp(x.sisa)) : '–'}</td></tr>`).join('')
    || '<tr><td colspan="7" class="empty">Tidak ada paket untuk saringan ini.</td></tr>';
  $('#pk-pager').innerHTML = pages > 1 ? `<button type="button" class="btn" data-p="-1" ${PK.page ? '' : 'disabled'} aria-label="Halaman sebelumnya">‹</button>
    <span>Halaman ${PK.page + 1} dari ${pages}</span><button type="button" class="btn" data-p="1" ${PK.page < pages - 1 ? '' : 'disabled'} aria-label="Halaman berikutnya">›</button>` : '';
}
function csv() {
  const r = pkSaring(), q = (v) => '"' + String(v ?? '').replace(/"/g, '""') + '"';
  const isi = [['Status', 'Kode RUP', 'Nama paket', 'Metode', 'Pagu', 'Realisasi', 'Sisa', 'Bertambah sejak awal pemantauan', 'Keterangan']]
    .concat(r.map((x) => [STL[x.status], x.kode, x.nama, x.metode, x.pagu, x.realisasi, x.sisa, x.naik, x.ket]))
    .map((b) => b.map(q).join(';')).join('\r\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['\ufeff' + isi], {type: 'text/csv;charset=utf-8'}));
  a.download = 'paket-' + PK.o.paket.berkas + '-' + D.meta.tanggal + (PK.f !== 'semua' ? '-' + {B: 'belum', S: 'berjalan', T: 'tuntas', G: 'bergerak'}[PK.f] : '') + '.csv';
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

function route() {
  const h = decodeURIComponent((location.hash || '').slice(1));
  const o = h.startsWith('opd-') ? D.opd.find((x) => slug(x.nama) === h.slice(4)) : null;
  detail(o || null);
  if (o) $('#detail').scrollIntoView({block: 'start'});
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
  $('#pk-chips').addEventListener('click', (e) => { const b = e.target.closest('[data-f]'); if (b) { PK.f = b.dataset.f; PK.page = 0; paket(); } });
  $('#pk-q').addEventListener('input', () => { PK.page = 0; paket(); });
  $('#pk-urut').addEventListener('change', () => { PK.page = 0; paket(); });
  $('#pk-pager').addEventListener('click', (e) => { const b = e.target.closest('[data-p]'); if (b) { PK.page += +b.dataset.p; paket(); $('#pk').scrollIntoView(); } });
  $('#d-lompat').addEventListener('click', (e) => { e.preventDefault(); $('#pk').scrollIntoView(); });
  $('#pk-csv').addEventListener('click', () => { if (PK.rows.length) csv(); });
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
