"""Pipeline: ambil data -> simpan riwayat harian -> hitung ITKP -> public/data/dashboard.json

  python pipeline/build.py            # mode normal (dipakai jadwal)
  python pipeline/build.py --probe /  # cetak struktur situs sumber, tidak menulis data
  python pipeline/build.py --demo     # paksa DATA CONTOH
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

import itkp
import demo
import paket as pkt
import sumber
import inaproc

AKAR = Path(__file__).resolve().parent.parent
RIWAYAT = AKAR / "data" / "riwayat.json"
KELUAR = AKAR / "public" / "data" / "dashboard.json"
PAKET_DIR = AKAR / "public" / "data" / "paket"
PAKET_AWAL = AKAR / "data" / "paket_awal.json"
WIB = timezone(timedelta(hours=7))


def baca(p, bawaan):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return bawaan


def tulis(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def r1(v):
    return None if v is None else round(v, 4)


def susun(riw, cfg, meta, ring_paket=None):
    tgl = sorted(riw)
    akhir = riw[tgl[-1]]
    base_tgl = cfg.get("baseline") if cfg.get("baseline") in riw else tgl[0]
    awal = riw[base_tgl]
    pem = itkp.jumlah(akhir.values())
    pem0 = itkp.jumlah(awal.values())
    sp, sp0 = itkp.skor(pem), itkp.skor(pem0)

    opd = []
    for nama, x in akhir.items():
        x = {k: float(x.get(k) or 0) for k in itkp.NUM}
        b = {k: float((awal.get(nama) or {}).get(k) or 0) for k in itkp.NUM}
        s, s0 = itkp.skor(x), itkp.skor(b)
        rt = itkp.r_tot(x)
        opd.append({
            "nama": nama,
            "nilai": s["total"], "nilai_awal": s0["total"],
            "naik": None if s["total"] is None or s0["total"] is None else round(s["total"] - s0["total"], 1),
            "optimal": s["optimal"], "dinilai": s["dinilai"], "belum": s["belum"],
            "komponen": [{"kode": k["kode"], "capaian": r1(k["capaian"]), "nilai": k["nilai"], "maks": k["maks"],
                          "berlaku": k["berlaku"], "kurang": k["kurang"]} for k in s["komponen"]],
            "rup": round(x["rup_total"]), "realisasi": round(rt),
            "persen": r1(rt / x["rup_total"]) if x["rup_total"] else None,
            "tambah": round(rt - itkp.r_tot(b)),
            "jalur": {k: round(x[k]) for k, _ in itkp.JALUR},
            "jalur_awal": {k: round(b[k]) for k, _ in itkp.JALUR},
            "sisa": {k: round(v) for k, v in itkp.sisa_rup(x).items()},
            "potensi": itkp.potensi(pem, x),
            "paket": (ring_paket or {}).get(nama),
        })
    opd.sort(key=lambda o: (-(o["nilai"] or -1), -o["realisasi"]))

    tren = []
    for t in tgl:
        h = riw[t]
        tren.append({"t": t, "p": itkp.skor(itkp.jumlah(h.values()))["total"],
                     "r": round(itkp.r_tot(itkp.jumlah(h.values()))),
                     "o": {n: [itkp.skor({k: float(v.get(k) or 0) for k in itkp.NUM})["total"],
                               round(itkp.r_tot({k: float(v.get(k) or 0) for k in itkp.NUM}))]
                           for n, v in h.items()}})

    return {
        "meta": {**meta, "tanggal": tgl[-1], "baseline": base_tgl, "target": cfg.get("target_pemprov", 26),
                 "tahun": cfg.get("tahun"), "label_komponen": {d["kode"]: d["nama"] for d in itkp.DEF},
                 "label_jalur": dict(itkp.JALUR),
                 "tangga": {d["kode"]: d.get("st", []) for d in itkp.DEF},
                 "jenis_rup": [d["kode"] for d in itkp.DEF if d.get("jenis") == "rup"]},
        "pemprov": {
            "nilai": sp["total"], "nilai_awal": sp0["total"], "optimal": sp["optimal"], "dinilai": sp["dinilai"],
            "komponen": [{"kode": k["kode"], "capaian": r1(k["capaian"]), "nilai": k["nilai"], "maks": k["maks"],
                          "berlaku": k["berlaku"], "kurang": k["kurang"]} for k in sp["komponen"]],
            "rup": round(pem["rup_total"]), "realisasi": round(itkp.r_tot(pem)),
            "awal_realisasi": round(itkp.r_tot(pem0)),
            "jalur": {k: round(pem[k]) for k, _ in itkp.JALUR},
            "jalur_awal": {k: round(pem0[k]) for k, _ in itkp.JALUR},
        },
        "opd": opd,
        "tren": tren,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", nargs="*")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load((AKAR / "pipeline" / "sumber.yml").read_text(encoding="utf-8"))

    if a.probe is not None:
        sumber.probe(a.probe)
        return

    sekarang = datetime.now(WIB)
    hari_ini = sekarang.date().isoformat()
    pakai_inaproc = cfg.get("mode") == "inaproc"
    siap = pakai_inaproc or bool(cfg["rup"].get("path") and cfg["realisasi"].get("path"))
    meta = {"diperbarui": sekarang.isoformat(timespec="minutes"), "status": "ok"}

    paket, awal = None, {}
    if a.demo or not siap:
        riw, paket, awal = demo.riwayat(cfg.get("baseline", "2026-12-01"), sekarang.date())
        meta.update(mode="contoh", sumber="Data contoh acak (sumber nyata belum dikonfigurasi)")
    else:
        riw = baca(RIWAYAT, {})
        meta.update(mode="langsung", sumber=f"Dataset INAPROC KLPD {cfg.get('klpd', '')} (RUP, e-Kontrak tender/non-tender, pencatatan, e-Katalog) melalui data.pbj.my.id")
        try:
            riw[hari_ini], paket = (inaproc if pakai_inaproc else sumber).ringkas(cfg)
            if inaproc.WAKTU:
                w = {k: datetime.fromisoformat(x).astimezone(WIB).isoformat(timespec="minutes") for k, x in inaproc.WAKTU.items()}
                meta["sumber_waktu"] = dict(sorted(w.items()))
                meta["sumber_terbaru"] = max(w.values())
                meta["sumber_terlama"] = min(w.values())
            tulis(RIWAYAT, riw)
            simpan = baca(PAKET_AWAL, None)
            if not simpan:  # realisasi tiap paket saat pertama kali tercatat = titik awal pemantauan
                simpan = {"tanggal": hari_ini, "r": {p["k"]: round(p["r"]) for p in paket}}
                tulis(PAKET_AWAL, simpan)
            awal = simpan["r"]
            meta["paket_awal"] = simpan["tanggal"]
        except Exception as e:  # noqa: BLE001
            print(f"Gagal menarik data: {e}", file=sys.stderr)
            if not riw:
                sys.exit(1)
            lama = baca(KELUAR, None)
            if lama:  # pertahankan tampilan lama, beri tanda
                lama["meta"]["status"] = "gagal"
                lama["meta"]["gagal_pada"] = meta["diperbarui"]
                tulis(KELUAR, lama)
                return
            meta["status"] = "gagal"

    ring_paket = pkt.tulis_per_opd(paket, awal, PAKET_DIR) if paket else None
    meta.setdefault("paket_awal", cfg.get("baseline"))
    tulis(KELUAR, susun(riw, cfg, meta, ring_paket))
    print(f"OK {meta['mode']}: {KELUAR.relative_to(AKAR)} · {len(riw)} hari")


if __name__ == "__main__":
    main()
