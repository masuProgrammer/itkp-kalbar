"""Perhitungan nilai ITKP komponen Pemanfaatan Sistem Pengadaan (skala 30).

Tangga nilai mengikuti Kepka LKPP 74/2026, sama dengan dashboard Pendampingan
ITKP Biro PBJ Kalbar. Nilai OPD adalah simulasi, bukan nilai resmi LKPP.
"""

NUM = ["rup_total", "rup_penyedia", "rup_tp", "rup_pl", "rup_penl", "rup_swa",
       "r_etender", "r_katalog", "r_toko", "r_pl", "r_penl", "r_pnt", "r_swa"]
JALUR = [("r_etender", "e-Tendering"), ("r_katalog", "e-Katalog"), ("r_toko", "Toko Daring"),
         ("r_pl", "Pengadaan Langsung"), ("r_penl", "Penunjukan Langsung"),
         ("r_pnt", "Pencatatan Non Tender"), ("r_swa", "Pencatatan Swakelola")]


def r_tot(x):
    return sum(x[k] for k, _ in JALUR)


DEF = [
    {"kode": "1a", "nama": "Pengumuman RUP (31 Maret)", "tetap": True, "maks": 5},
    {"kode": "1b", "nama": "RUP Penyedia", "jenis": "rup",
     "num": lambda x: x["rup_penyedia"], "den": lambda x: x["rup_total"],
     "st": [(0.8, 2.5), (0.7, 2), (0.6, 1.5), (0.5, 1), (0.4, 0.5)], "maks": 2.5},
    {"kode": "1c", "nama": "RUP e-Tendering + e-Purchasing", "jenis": "rup",
     "num": lambda x: x["rup_tp"], "den": lambda x: x["rup_penyedia"],
     "st": [(0.6, 2.5), (0.5, 2), (0.4, 1.5), (0.3, 1), (0.2, 0.5)], "maks": 2.5},
    {"kode": "2a", "nama": "Realisasi e-Tendering dan e-Purchasing",
     "num": lambda x: x["r_etender"] + x["r_katalog"] + x["r_toko"], "den": lambda x: x["rup_penyedia"],
     "st": [(0.6, 10), (0.5, 8), (0.4, 6), (0.3, 4), (0.2, 2)], "maks": 10},
    {"kode": "2b", "nama": "Realisasi Pengadaan Langsung",
     "num": lambda x: x["r_pl"], "den": lambda x: x["rup_pl"],
     "st": [(0.5, 2.5), (0.4, 2), (0.3, 1.5), (0.2, 1), (0.1, 0.5)], "maks": 2.5},
    {"kode": "2c", "nama": "Realisasi Penunjukan Langsung",
     "num": lambda x: x["r_penl"], "den": lambda x: x["rup_penl"],
     "st": [(0.5, 2.5), (0.4, 2), (0.3, 1.5), (0.2, 1), (0.1, 0.5)], "maks": 2.5},
    {"kode": "2d", "nama": "Realisasi Digitalisasi PBJ",
     "num": r_tot, "den": lambda x: x["rup_total"],
     "st": [(0.8, 5), (0.7, 4), (0.6, 3), (0.5, 2), (0.4, 1)], "maks": 5},
]


def jumlah(rows):
    return {k: sum(float(r.get(k) or 0) for r in rows) for k in NUM}


def skor(x):
    komp = []
    for d in DEF:
        if d.get("tetap"):
            komp.append({"kode": d["kode"], "nama": d["nama"], "capaian": 1.0, "nilai": 5,
                         "maks": d["maks"], "berlaku": True, "kurang": None})
            continue
        den, num = d["den"](x), d["num"](x)
        if not den > 0:
            komp.append({"kode": d["kode"], "nama": d["nama"], "capaian": None, "nilai": None,
                         "maks": d["maks"], "berlaku": False, "kurang": None})
            continue
        c = num / den
        nilai = next((n for a, n in d["st"] if c >= a), 0)
        kurang = None
        if nilai < d["maks"]:
            a, n = next(s for s in reversed(d["st"]) if c < s[0])
            kurang = {"ambang": a, "nilai": n,
                      "rupiah": None if d.get("jenis") == "rup" else max(0.0, a * den - num)}
        komp.append({"kode": d["kode"], "nama": d["nama"], "capaian": c, "nilai": nilai,
                     "maks": d["maks"], "berlaku": True, "kurang": kurang})
    ber = [k for k in komp if k["berlaku"]]
    maks = sum(k["maks"] for k in ber)
    total = round(sum(k["nilai"] for k in ber) / maks * 30, 1) if maks else None
    opt = [k["kode"] for k in ber if k["kode"] != "1a" and k["nilai"] == k["maks"]]
    blm = [k["kode"] for k in ber if k["kode"] != "1a" and k["nilai"] < k["maks"]]
    return {"komponen": komp, "total": total, "optimal": len(opt), "dinilai": len(opt) + len(blm), "belum": blm}


def sisa_rup(x):
    """RUP yang belum terealisasi per jalur (rupiah)."""
    ep = max(0.0, x["rup_tp"] - (x["r_etender"] + x["r_katalog"] + x["r_toko"]))
    pl = max(0.0, x["rup_pl"] - x["r_pl"])
    pn = max(0.0, x["rup_penl"] - x["r_penl"])
    sw = max(0.0, x["rup_swa"] - x["r_swa"])
    return {"ep": ep, "pl": pl, "pn": pn, "sw": sw, "total": ep + pl + pn + sw}


def potensi(pem, opd):
    """Kenaikan nilai Pemprov bila seluruh RUP OPD ini terealisasi, OPD lain tetap."""
    s = sisa_rup(opd)
    y = dict(pem)
    y["r_katalog"] += s["ep"]
    y["r_pl"] += s["pl"]
    y["r_penl"] += s["pn"]
    y["r_swa"] += s["sw"]
    return round(skor(y)["total"] - skor(pem)["total"], 1)
