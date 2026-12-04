"""DATA CONTOH untuk menguji tampilan sebelum sumber nyata terhubung.
Angka acak (seed tetap), bukan data INAPROC. Dashboard menandainya dengan jelas."""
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
BESAR = {"Dinas Pendidikan dan Kebudayaan": 9, "Dinas Pekerjaan Umum dan Penataan Ruang": 8,
         "Dinas Kesehatan": 5, "RSUD dr. Soedarso": 5, "Sekretariat Daerah": 3}


def riwayat(baseline: str, sampai: date):
    rnd = random.Random(61)
    dasar = {}
    for n in OPD:
        skala = BESAR.get(n, 1) * rnd.uniform(8e9, 45e9)
        swa = skala * rnd.uniform(0.15, 0.55)
        pen = skala - swa
        tp = pen * rnd.uniform(0.35, 0.8)
        pl = pen * rnd.uniform(0.1, 0.4)
        penl = max(0.0, pen - tp - pl) * rnd.uniform(0, 0.3)
        f = rnd.uniform(0.25, 0.85)
        dasar[n] = {
            "rup_total": skala, "rup_penyedia": pen, "rup_tp": tp, "rup_pl": pl, "rup_penl": penl, "rup_swa": swa,
            "r_etender": tp * f * rnd.uniform(0.4, 0.7), "r_katalog": tp * f * rnd.uniform(0.15, 0.4),
            "r_toko": tp * f * rnd.uniform(0, 0.08), "r_pl": pl * f * rnd.uniform(0.5, 1),
            "r_penl": penl * f * rnd.uniform(0.3, 1), "r_pnt": pen * rnd.uniform(0, 0.03),
            "r_swa": swa * f * rnd.uniform(0.3, 0.9),
        }
    out, d0, i = {}, date.fromisoformat(baseline), 0
    d = d0
    while d <= sampai:
        hari = {}
        for n, x in dasar.items():
            g = 1 + i * rnd.uniform(0.004, 0.03)
            y = dict(x)
            for k in NUM:
                if k.startswith("r_"):
                    lim = {"r_etender": "rup_tp", "r_katalog": "rup_tp", "r_toko": "rup_tp", "r_pl": "rup_pl",
                           "r_penl": "rup_penl", "r_swa": "rup_swa", "r_pnt": "rup_penyedia"}[k]
                    y[k] = min(x[k] * g, x[lim])
            hari[n] = y
        out[d.isoformat()] = hari
        d += timedelta(days=1)
        i += 1
    return out
