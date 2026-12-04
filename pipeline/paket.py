"""Status per paket RUP dan berkas daftar paket per OPD."""
import json
import re
from pathlib import Path

STATUS = {"B": "Belum terealisasi", "S": "Sedang berjalan", "T": "Tuntas"}


def slug(s):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "opd"


def status(pk):
    """B: belum ada realisasi; S: sebagian (e-Purchasing < 90% pagu, swakelola berlangsung); T: tuntas.
    Tender, Pengadaan Langsung dan Penunjukan Langsung tuntas begitu kontraknya tercatat."""
    r, p = pk["r"], pk["p"]
    if r <= 0:
        return "B"
    if pk["c"] == "swa":
        st = pk.get("st", "").lower()
        if "berlangsung" in st or "berjalan" in st:
            return "S"
        if st:
            return "T"
        return "S" if p and r < 0.9 * p else "T"
    if pk["e"]:
        return "S" if p and r < 0.9 * p else "T"
    return "T"


def tulis_per_opd(paket, awal, folder: Path):
    """Tulis satu berkas JSON per OPD; kembalikan ringkasan jumlah per OPD."""
    folder.mkdir(parents=True, exist_ok=True)
    for f in folder.glob("*.json"):
        f.unlink()
    per = {}
    for pk in paket:
        per.setdefault(pk["o"], []).append(pk)
    ringkas = {}
    for opd, daftar in per.items():
        baris = []
        n = {"B": 0, "S": 0, "T": 0, "gerak": 0, "sisa": 0.0}
        for pk in daftar:
            s = status(pk)
            r0 = awal.get(pk["k"], 0.0)
            naik = pk["r"] - r0
            sisa = 0.0 if s == "T" else max(0.0, pk["p"] - pk["r"])
            n[s] += 1
            n["gerak"] += naik > 0
            n["sisa"] += sisa
            baris.append([pk["k"], pk["n"], pk["m"], round(pk["p"]), round(pk["r"]), round(sisa), s,
                          round(naik) if naik > 0 else 0, pk.get("ket", pk.get("st", ""))])
        baris.sort(key=lambda b: ("BST".index(b[6]), -b[5], -b[3]))
        isi = {"opd": opd, "kolom": ["kode", "nama", "metode", "pagu", "realisasi", "sisa", "status", "naik", "ket"],
               "baris": baris}
        (folder / f"{slug(opd)}.json").write_text(json.dumps(isi, ensure_ascii=False, separators=(",", ":")),
                                                 encoding="utf-8")
        ringkas[opd] = {"n": len(daftar), "belum": n["B"], "sebagian": n["S"], "tuntas": n["T"],
                        "gerak": n["gerak"], "sisa_paket": round(n["sisa"]), "berkas": slug(opd)}
    return ringkas
