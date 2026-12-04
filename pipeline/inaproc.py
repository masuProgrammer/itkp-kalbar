"""Adapter data.pbj.my.id: salinan dataset INAPROC per KLPD dalam berkas parquet.

Struktur: /inaproc/<grup>/<KLPD>/<Dataset>/<tahun>/data.parquet
Hasil: (agregat per OPD, daftar paket) dengan format yang sama seperti sumber.ringkas.
"""
import io
import re
import sys
from collections import Counter, defaultdict

from itkp import NUM
from sumber import angka, dasar, kelas_metode, sesi

WAKTU = {}   # dataset -> waktu berkas di server (ISO, UTC), diisi oleh baca()
KATALOG_DIHITUNG = {"COMPLETED", "ON_PROCESS", "ON_ADDENDUM", "PAYMENT_OUTSIDE_SYSTEM"}
KECIL = {"dan", "di", "dari", "ke", "serta", "pada", "untuk"}
BESAR = {"UPT", "RSUD", "DPRD", "UKM", "RS", "SMA", "SMK", "SLB", "PPID", "BLUD", "I", "II", "III", "IV", "V", "VI"}


def baca(s, grup, klpd, dataset, tahun):
    import pyarrow.parquet as pq
    url = f"{dasar()}/inaproc/{grup}/{klpd}/{dataset}/{tahun}/data.parquet"
    r = s.get(url, timeout=180)
    if r.status_code == 404 or len(r.content) < 8:
        print(f"  (kosong) {grup}/{dataset}", file=sys.stderr)
        return []
    r.raise_for_status()
    lm = r.headers.get("Last-Modified")
    if lm:
        from email.utils import parsedate_to_datetime
        WAKTU[f"{grup}/{dataset}"] = parsedate_to_datetime(lm).isoformat()
    rows = pq.read_table(io.BytesIO(r.content)).to_pylist()
    print(f"  {grup}/{dataset}: {len(rows):,} baris", file=sys.stderr)
    return rows


def v(row, *kol):
    for k in kol:
        x = row.get(k)
        if x not in (None, "", "None", "null"):
            return str(x).strip()
    return ""


def rapikan(nama):
    t = re.sub(r"\s+", " ", str(nama or "")).strip().upper()
    t = re.sub(r"\s*(PROVINSI KALIMANTAN BARAT|PROV\.? KALBAR|PROVINSI KALBAR)\s*$", "", t)
    out = []
    for i, w in enumerate(t.split(" ")):
        if w in BESAR or re.fullmatch(r"[IVX]+", w):
            out.append(w)
        elif i and w.lower() in KECIL:
            out.append(w.lower())
        else:
            out.append(w[:1] + w[1:].lower() if not w.startswith("(") else w[:2] + w[2:].lower())
    return " ".join(out) or "Tanpa nama"


def ringkas(cfg):
    klpd, th = cfg.get("klpd", "D197"), str(cfg.get("tahun", 2026))
    alias = {k.lower(): val for k, val in (cfg.get("alias_opd") or {}).items()}
    s = sesi()

    def opd(nama):
        n = rapikan(nama)
        low = n.lower()
        for k, val in alias.items():
            if k in low:
                return val
        return n

    satker = {}       # kd_satker -> nama OPD
    semua_rup = {}    # kd_rup -> status (termasuk yang tidak aktif/draf), untuk diagnosis
    contoh_lepas = defaultdict(list)
    paket = {}        # kd_rup -> paket
    out = defaultdict(lambda: {k: 0.0 for k in NUM})
    lepas = Counter()

    # ---------- RUP ----------
    def aktif(r):
        return v(r, "status_aktif_rup") != "false" and v(r, "status_delete_rup") != "true" \
            and v(r, "status_umumkan_rup") in ("Terumumkan", "")

    for r in baca(s, "rup", klpd, "RUP-Paket-Penyedia", th):
        semua_rup[v(r, "kd_rup")] = "penyedia:" + v(r, "status_umumkan_rup") + ("/hapus" if v(r, "status_delete_rup") == "true" else "") + ("/nonaktif" if v(r, "status_aktif_rup") == "false" else "")
        if not aktif(r):
            continue
        kode, ks = v(r, "kd_rup"), v(r, "kd_satker")
        o = opd(v(r, "nama_satker"))
        satker.setdefault(ks, o)
        metode = v(r, "metode_pengadaan") or "-"
        paket[kode] = {"k": kode, "n": v(r, "nama_paket") or "(tanpa nama)", "o": o, "m": metode,
                       "c": "lain" if metode in ("Dikecualikan", "-") else kelas_metode(metode),
                       "e": "purchasing" in metode.lower(), "p": angka(r.get("pagu")), "r": 0.0, "st": "", "ket": ""}
    for r in baca(s, "rup", klpd, "RUP-Paket-Swakelola", th):
        semua_rup[v(r, "kd_rup")] = "swakelola:" + v(r, "status_umumkan_rup")
        if not aktif(r):
            continue
        kode, ks = v(r, "kd_rup"), v(r, "kd_satker")
        o = opd(v(r, "nama_satker"))
        satker.setdefault(ks, o)
        paket[kode] = {"k": kode, "n": v(r, "nama_paket") or "(tanpa nama)", "o": o, "m": "Swakelola", "c": "swa",
                       "e": False, "p": angka(r.get("pagu")), "r": 0.0, "st": "", "ket": ""}

    for p in paket.values():
        o = out[p["o"]]
        o["rup_total"] += p["p"]
        if p["c"] == "swa":
            o["rup_swa"] += p["p"]
            continue
        o["rup_penyedia"] += p["p"]
        if p["c"] == "tp":
            o["rup_tp"] += p["p"]
        elif p["c"] == "pl":
            o["rup_pl"] += p["p"]
        elif p["c"] == "penl":
            o["rup_penl"] += p["p"]

    # ---------- revisi RUP: kode lama -> kode baru (ikuti rantai sampai paket aktif) ----------
    revisi = defaultdict(list)
    for r in baca(s, "rup", klpd, "RUP-History-Kaji-Ulang", th):
        if v(r, "jenis_revisi") in ("SATUKESATU", "SATUKEBANYAK") and v(r, "kd_rup_lama") and v(r, "kd_rup_baru"):
            revisi[v(r, "kd_rup_lama")].append((v(r, "tgl_kaji_ulang"), v(r, "kd_rup_baru")))
    dialihkan = Counter()

    def ikuti(kode):
        lihat = set()
        while kode and kode not in paket and kode in revisi and kode not in lihat:
            lihat.add(kode)
            tujuan = [b for _, b in sorted(revisi[kode])]
            aktif_ = [b for b in tujuan if b in paket]
            kode = aktif_[0] if aktif_ else tujuan[-1]
        return kode

    def catat(kode, nama_satker, kd_satker, jalur, nilai, st="", ket=""):
        asli = kode
        kode = ikuti(kode)
        if kode != asli and kode in paket:
            dialihkan[jalur] += nilai
        pk = paket.get(kode)
        o = pk["o"] if pk else satker.get(kd_satker) or opd(nama_satker)
        out[o][jalur] += nilai
        if pk:
            pk["r"] += nilai
            if st:
                pk["st"] = st
            if ket:
                pk["ket"] = ket
        else:
            lepas[jalur] += nilai
            alasan = semua_rup.get(kode, "tidak ada di RUP 2026" if kode else "tanpa kode RUP")
            contoh_lepas[(jalur, alasan)].append(nilai)

    def proses(kode, ket):
        pk = paket.get(ikuti(kode))
        if pk and not pk["ket"]:
            pk["ket"] = ket

    # ---------- Tender ----------
    tender = {}
    for r in baca(s, "tender", klpd, "Tender-Pengumuman", th):
        tender[v(r, "kd_tender")] = r
        st = v(r, "status_tender")
        proses(v(r, "kd_rup"), {"Selesai": "Tender selesai, kontrak belum tercatat",
                                "Gagal/Batal": "Tender gagal/batal"}.get(st, "Tender berlangsung"))
    kontrak = {}
    for r in baca(s, "tender", klpd, "Tender-eKontrak-Kontrak", th):
        k = v(r, "kd_tender")
        if k not in kontrak or angka(r.get("versi_addendum")) >= angka(kontrak[k].get("versi_addendum")):
            kontrak[k] = r
    for k, r in kontrak.items():
        t = tender.get(k, {})
        catat(v(t, "kd_rup"), v(r, "nama_satker"), v(r, "kd_satker"), "r_etender", angka(r.get("nilai_kontrak")))

    # ---------- Non tender ----------
    nt = {}
    for r in baca(s, "tender", klpd, "Tender-Non-Tender-Pengumuman", th):
        nt[v(r, "kd_nontender")] = r
        st = v(r, "status_nontender")
        proses(v(r, "kd_rup"), {"Selesai": "Pemilihan selesai, kontrak belum tercatat",
                                "Gagal/Batal": "Pemilihan gagal/batal"}.get(st, "Pemilihan langsung berlangsung"))
    kontrak = {}
    for r in baca(s, "tender", klpd, "Tender-Non-Tender-eKontrak-Kontrak", th):
        k = v(r, "kd_nontender")
        if k not in kontrak or angka(r.get("versi_addendum")) >= angka(kontrak[k].get("versi_addendum")):
            kontrak[k] = r
    for k, r in kontrak.items():
        t = nt.get(k, {})
        mtd = (v(r, "mtd_pengadaan") or v(t, "mtd_pemilihan")).lower()
        jalur = "r_penl" if "penunjukan" in mtd else "r_pl"
        catat(v(t, "kd_rup"), v(r, "nama_satker"), v(r, "kd_satker"), jalur, angka(r.get("nilai_kontrak")))

    # ---------- Pencatatan ----------
    for r in baca(s, "tender", klpd, "Tender-Pencatatan-Non-Tender-Realisasi", th):
        catat(v(r, "kd_rup_paket"), v(r, "nama_satker"), v(r, "kd_satker"), "r_pnt", angka(r.get("nilai_realisasi")))
    pct = {v(r, "kd_swakelola_pct"): r for r in baca(s, "tender", klpd, "Tender-Pencatatan-Swakelola", th)}
    for r in baca(s, "tender", klpd, "Tender-Pencatatan-Swakelola-Realisasi", th):
        h = pct.get(v(r, "kd_swakelola_pct"), {})
        ket = v(h, "status_swakelola_pct_ket")
        catat(v(h, "kd_rup"), v(h, "nama_satker"), v(r, "kd_satker"), "r_swa", angka(r.get("nilai_realisasi")),
              st="BERLANGSUNG" if "berjalan" in ket.lower() else "SELESAI" if ket else "")

    # ---------- e-Katalog (versi baru + legacy, tanpa duplikat pesanan) ----------
    pesanan, abaikan = {}, Counter()
    for ds in ("EKATALOG-Paket-E-Purchasing", "EKATALOG-Paket-E-Purchasing-Legacy"):
        for r in baca(s, "ekatalog", klpd, ds, th):
            pesanan.setdefault(v(r, "order_id") or id(r), r)
    for r in pesanan.values():
        st = v(r, "status")
        if st not in KATALOG_DIHITUNG:
            abaikan[st] += 1
            if st.startswith("ON_NEGO"):
                proses(v(r, "rup_code"), "Negosiasi e-Katalog")
            continue
        catat(v(r, "rup_code"), v(r, "nama_satker"), v(r, "kode_satker"), "r_katalog", angka(r.get("total")))

    if abaikan:
        print("  e-Katalog tidak dihitung (status):", dict(abaikan), file=sys.stderr)
    if dialihkan:
        print("  realisasi dialihkan dari kode RUP lama ke kode revisi (Rp):", {k: round(x) for k, x in dialihkan.items()}, file=sys.stderr)
    if lepas:
        print("  realisasi tanpa kode RUP yang cocok (Rp):", {k: round(x) for k, x in lepas.items()}, file=sys.stderr)
        for (j, a), xs in sorted(contoh_lepas.items(), key=lambda kv: -sum(kv[1])):
            print(f"    {j:10} {a:40} {len(xs):5} transaksi  Rp{sum(xs):,.0f}", file=sys.stderr)
        st = Counter(semua_rup.values())
        print("  status RUP:", dict(st.most_common(15)), file=sys.stderr)
    for p in paket.values():
        if p["r"] > 0 and "belum tercatat" in p["ket"]:
            p["ket"] = ""
        if p["c"] == "swa" and p["st"]:
            p["ket"] = "Swakelola " + ("berjalan" if p["st"] == "BERLANGSUNG" else "selesai")
    return dict(out), list(paket.values())
