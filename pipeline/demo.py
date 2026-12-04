"""DATA CONTOH untuk menguji tampilan sebelum sumber nyata terhubung.
Paket, nama dan angka acak (seed tetap), bukan data INAPROC. Dashboard menandainya dengan jelas."""
import random
from datetime import date, timedelta

from itkp import NUM

OPD = [
    "Dinas Pendidikan dan Kebudayaan", "Dinas Kesehatan", "Dinas Pekerjaan Umum dan Penataan Ruang",
    "RSUD dr. Soedarso", "Dinas Perumahan Rakyat dan Kawasan Permukiman", "Dinas Perhubungan",
    "Dinas Sosial", "Dinas Pertanian, Perkebunan dan Peternakan", "Dinas Kelautan dan Perikanan",
    "Dinas Lingkungan Hidup dan Kehutanan", "Dinas Komunikasi dan Informatika",
    "Dinas Pemuda, Olahraga dan Pariwisata", "Dinas Tenaga Kerja dan Transmigrasi",
    "Dinas Perindustrian dan Perdagangan", "Dinas Energi dan Sumber Daya Mineral",
    "Dinas Ketahanan Pangan", "Dinas Kependudukan dan Catatan Sipil",
    "Dinas Pemberdayaan Masyarakat dan Desa", "Dinas Koperasi dan UKM",
    "Dinas Perpustakaan dan Kearsipan", "Satuan Polisi Pamong Praja",
    "Badan Keuangan dan Aset Daerah", "Badan Pendapatan Daerah",
    "Badan Kepegawaian Daerah", "Badan Pengembangan Sumber Daya Manusia",
    "Badan Penanggulangan Bencana Daerah", "Badan Kesatuan Bangsa dan Politik",
    "Badan Penghubung Daerah", "Inspektorat", "Sekretariat DPRD", "Sekretariat Daerah",
    "RS Jiwa Daerah Sungai Bangkong", "Badan Perencanaan Pembangunan Daerah",
    "Dinas Pemberdayaan Perempuan dan Perlindungan Anak",
]
BESAR = {"Dinas Pendidikan dan Kebudayaan": 5, "Dinas Pekerjaan Umum dan Penataan Ruang": 4,
         "Dinas Kesehatan": 3, "RSUD dr. Soedarso": 3, "Sekretariat Daerah": 2}
NAMA = {
    "Tender": ["Pembangunan Gedung {x}", "Rehabilitasi Jalan Ruas {x}", "Pengadaan Alat Kesehatan {x}",
               "Pembangunan Jembatan {x}", "Jasa Konsultansi Pengawasan {x}"],
    "E-Purchasing": ["Belanja Alat Tulis Kantor {x}", "Pengadaan Laptop dan Printer {x}", "Belanja Bahan Cetak {x}",
                     "Pengadaan Mebel Kantor {x}", "Belanja Obat dan Bahan Habis Pakai {x}", "Pengadaan Kendaraan Dinas {x}"],
    "Pengadaan Langsung": ["Pemeliharaan Gedung Kantor {x}", "Belanja Makan Minum Rapat {x}",
                           "Jasa Kebersihan Kantor {x}", "Pemeliharaan Kendaraan Dinas {x}", "Belanja Konsumsi Kegiatan {x}"],
    "Penunjukan Langsung": ["Jasa Penanganan Darurat {x}", "Lanjutan Pekerjaan {x}"],
    "Swakelola": ["Sosialisasi dan Bimbingan Teknis {x}", "Monitoring dan Evaluasi {x}", "Penyusunan Dokumen Perencanaan {x}",
                  "Pelatihan Aparatur {x}", "Rapat Koordinasi {x}"],
}
X = ["Triwulan I", "Triwulan II", "Wilayah Pontianak", "Wilayah Sintang", "Wilayah Ketapang", "UPT", "Tahap 1",
     "Tahap 2", "Kantor Induk", "Bidang Program", "Bidang Umum", "Kab. Sambas", "Kab. Sanggau"]
METODE = [("Tender", 0.08, 3e9), ("E-Purchasing", 0.30, 2.5e8), ("Pengadaan Langsung", 0.34, 1.2e8),
          ("Penunjukan Langsung", 0.03, 4e8), ("Swakelola", 0.25, 2e8)]


def _paket(rnd):
    out = []
    for oi, opd in enumerate(OPD):
        n = int(rnd.uniform(14, 40) * BESAR.get(opd, 1))
        siap = rnd.uniform(0.35, 0.8)   # kedisiplinan OPD
        for i in range(n):
            u, acc = rnd.random(), 0
            for m, w, rata in METODE:
                acc += w
                if u <= acc:
                    break
            pagu = round(rnd.lognormvariate(0, 0.7) * rata / 1e5) * 1e5
            e = m == "E-Purchasing"
            r = 0.0
            if rnd.random() < siap:
                if m in ("E-Purchasing", "Swakelola"):
                    r = pagu * rnd.choice([rnd.uniform(0.2, 0.85), rnd.uniform(0.9, 1.0)])
                else:
                    r = pagu * rnd.uniform(0.82, 0.98)
            st = ""
            if m == "Swakelola" and r > 0:
                st = "BERLANGSUNG" if r < 0.9 * pagu else "KONTRAK SELESAI"
            out.append({"k": f"{56000000 + oi * 997 + i * 13}", "n": rnd.choice(NAMA[m]).format(x=rnd.choice(X)),
                        "o": opd, "m": m, "c": {"Tender": "tp", "E-Purchasing": "tp", "Pengadaan Langsung": "pl",
                                                "Penunjukan Langsung": "penl", "Swakelola": "swa"}[m],
                        "e": e, "p": pagu, "r": r, "st": st, "_toko": e and rnd.random() < 0.15})
    return out


def agregat(paket):
    out = {}
    for pk in paket:
        o = out.setdefault(pk["o"], {k: 0.0 for k in NUM})
        p, r = pk["p"], pk["r"]
        o["rup_total"] += p
        if pk["c"] == "swa":
            o["rup_swa"] += p
            o["r_swa"] += r
            continue
        o["rup_penyedia"] += p
        if pk["c"] == "tp":
            o["rup_tp"] += p
            o["r_toko" if pk.get("_toko") else "r_katalog" if pk["e"] else "r_etender"] += r
        elif pk["c"] == "pl":
            o["rup_pl"] += p
            o["r_pl"] += r
        elif pk["c"] == "penl":
            o["rup_penl"] += p
            o["r_penl"] += r
    return out


def riwayat(baseline: str, sampai: date):
    """Kembalikan (riwayat agregat per hari, paket hari terakhir, realisasi paket saat baseline)."""
    rnd = random.Random(61)
    akhir = _paket(rnd)
    hari = []
    d = date.fromisoformat(baseline)
    while d <= sampai:
        hari.append(d.isoformat())
        d += timedelta(days=1)
    # mundurkan sebagian realisasi agar ada paket yang "bergerak" sejak baseline
    mulai = {}
    for pk in akhir:
        if pk["r"] > 0 and rnd.random() < 0.18:
            mulai[pk["k"]] = rnd.randint(1, max(1, len(hari) - 1))
    riw, awal = {}, {}
    for i, t in enumerate(hari):
        snap = [dict(pk, r=0.0 if mulai.get(pk["k"], 0) > i else pk["r"]) for pk in akhir]
        riw[t] = agregat(snap)
        if i == 0:
            awal = {pk["k"]: pk["r"] for pk in snap}
    for pk in akhir:
        if mulai.get(pk["k"], 0) > len(hari) - 1:
            pk["r"] = 0.0
            pk["st"] = ""
    return riw, akhir, awal
