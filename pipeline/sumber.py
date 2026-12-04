"""Ambil RUP dan realisasi dari data.pbj.my.id (basic auth), lalu ringkas per OPD."""
import csv
import io
import json
import os
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser

import requests

from itkp import NUM

UA = {"User-Agent": "itkp-kalbar-monitor/1.0 (+GitHub Actions)"}


def sesi():
    s = requests.Session()
    s.headers.update(UA)
    u, p = os.environ.get("PBJ_USER"), os.environ.get("PBJ_PASS")
    if u and p:
        s.auth = (u, p)
    return s


def dasar():
    return os.environ.get("PBJ_URL", "https://data.pbj.my.id").rstrip("/")


# ---------- mode probe: cetak struktur saja, tanpa isi data ----------
class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.th, self.forms, self._in_th, self.scripts = set(), [], [], False, set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.add(a["href"])
        if tag == "form":
            self.forms.append(a.get("action", ""))
        if tag == "script" and a.get("src"):
            self.scripts.add(a["src"])
        self._in_th = tag == "th"

    def handle_data(self, data):
        if self._in_th and data.strip():
            self.th.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "th":
            self._in_th = False


def _kunci(obj, depth=0):
    if depth > 3:
        return "…"
    if isinstance(obj, dict):
        return {k: _kunci(v, depth + 1) for k, v in list(obj.items())[:40]}
    if isinstance(obj, list):
        return [f"list[{len(obj)}]", _kunci(obj[0], depth + 1)] if obj else "list[0]"
    return type(obj).__name__


def probe(paths):
    s, base = sesi(), dasar()
    print(f"# Probe {base}  (auth: {'ya' if s.auth else 'TIDAK ADA'})")
    antre, sudah = list(paths) or ["/"], set()
    while antre and len(sudah) < 25:
        p = antre.pop(0)
        if p in sudah:
            continue
        sudah.add(p)
        url = p if p.startswith("http") else base + p
        try:
            r = s.get(url, timeout=40)
        except Exception as e:  # noqa: BLE001
            print(f"\n## {p}\n  GAGAL: {e}")
            continue
        ct = r.headers.get("content-type", "")
        print(f"\n## {p}\n  status {r.status_code} · {ct} · {len(r.content):,} byte")
        if "json" in ct:
            try:
                print("  struktur JSON:", json.dumps(_kunci(r.json()), ensure_ascii=False)[:1500])
            except ValueError:
                pass
        elif "csv" in ct or p.endswith(".csv"):
            print("  kolom CSV:", r.text.splitlines()[0][:600] if r.text else "-")
        elif "html" in ct:
            html = r.content.decode("utf-8", "replace")
            h = _Links()
            h.feed(html)
            judul = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
            print("  judul:", judul.group(1).strip() if judul else "-")
            print("  header tabel:", h.th[:40])
            print("  form:", h.forms[:10], " script:", sorted(h.scripts)[:15])
            api = sorted(set(re.findall(r"""["']((?:/|\./)?(?:api|data|json|export|download)[^"'\s]*)["']""", html)))
            print("  kemungkinan endpoint:", api[:30])
            from urllib.parse import urljoin, urlparse
            teks = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", "", r.text))).strip()
            print("  teks halaman (awal):", teks[:900])
            dalam = []
            for l in sorted(h.links):
                u = urljoin(url if url.endswith("/") or "." in url.rsplit("/", 1)[-1] else url + "/", l)
                if urlparse(u).netloc == urlparse(base).netloc and not l.startswith(("#", "?", "mailto:")):
                    dalam.append(urlparse(u).path or "/")
            dalam = sorted(set(dalam))
            print(f"  tautan internal ({len(dalam)}):", dalam[:80])
            for l in dalam:
                if len(antre) < 40 and l.count("/") <= 4:
                    antre.append(l)


# ---------- mode data ----------
def _baris(teks, fmt, kunci):
    if fmt == "csv":
        dialect = csv.Sniffer().sniff(teks[:4000], delimiters=",;\t")
        return list(csv.DictReader(io.StringIO(teks), dialect=dialect))
    data = json.loads(teks)
    for k in [x for x in (kunci or "").split(".") if x]:
        data = data[k]
    if isinstance(data, dict):
        data = next((v for v in data.values() if isinstance(v, list)), [])
    return data


def ambil(bagian):
    s = sesi()
    url = dasar() + bagian["path"]
    r = s.get(url, timeout=120)
    r.raise_for_status()
    if bagian.get("format") == "xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(r.content), read_only=True, data_only=True)
        it = wb.active.iter_rows(values_only=True)
        kepala = [str(c) for c in next(it)]
        return [dict(zip(kepala, row)) for row in it]
    r.encoding = r.encoding or "utf-8"
    return _baris(r.text, bagian.get("format", "json"), bagian.get("baris"))


def angka(v):
    if v is None or v == "":
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    if re.fullmatch(r"\s*-?\d+(\.\d+)?[eE][+-]?\d+\s*", str(v)):
        return float(v)
    t = re.sub(r"[^\d,.\-]", "", str(v))
    ribuan = r"-?\d{1,3}(?:[.,]\d{3})+"
    if "," in t and "." in t:                    # pemisah terakhir = desimal
        if t.rfind(",") > t.rfind("."):
            t = t.replace(".", "").replace(",", ".")   # 1.234,5
        else:
            t = t.replace(",", "")                     # 1,234.5
    elif re.fullmatch(ribuan, t):                 # 1.000.000 atau 1,000,000
        t = t.replace(".", "").replace(",", "")
    else:
        t = t.replace(",", ".")                   # 1234,5
    try:
        return float(t)
    except ValueError:
        return 0.0


def nama_opd(teks, alias):
    t = re.sub(r"\s+", " ", str(teks or "Tanpa nama")).strip()
    low = t.lower()
    for kunci, nama in alias.items():
        if kunci in low:
            return nama
    return t


def kelas_metode(m):
    m = str(m or "").lower()
    if "penunjukan" in m:
        return "penl"
    if "langsung" in m:
        return "pl"
    if any(k in m for k in ("tender", "seleksi", "purchasing", "katalog", "toko")):
        return "tp"
    if "swakelola" in m:
        return "swa"
    return "lain"


def kelas_jalur(j):
    j = str(j or "").lower()
    if "swakelola" in j:
        return "r_swa"
    if "pencatatan" in j or "non tender" in j or "nontender" in j:
        return "r_pnt"
    if "toko" in j or "daring" in j:
        return "r_toko"
    if "katalog" in j or "purchasing" in j:
        return "r_katalog"
    if "penunjukan" in j:
        return "r_penl"
    if "langsung" in j:
        return "r_pl"
    if "tender" in j or "seleksi" in j:
        return "r_etender"
    return None


def ringkas(cfg):
    """Kembalikan (agregat, paket).
    agregat: {nama_opd: {kolom NUM: rupiah}}
    paket:   daftar paket RUP dengan realisasi yang terhubung lewat kode RUP."""
    alias = {k.lower(): v for k, v in (cfg.get("alias_opd") or {}).items()}
    out = defaultdict(lambda: {k: 0.0 for k in NUM})
    paket = {}

    kr = cfg["rup"]["kolom"]
    for i, b in enumerate(ambil(cfg["rup"])):
        opd = nama_opd(b.get(kr["opd"]), alias)
        o = out[opd]
        pagu = angka(b.get(kr["pagu"]))
        jenis = str(b.get(kr.get("jenis") or "", "") or "").lower()
        metode = str(b.get(kr["metode"]) or "")
        k = kelas_metode(metode)
        swa = "swakelola" in jenis or k == "swa"
        kode = str(b.get(kr.get("kode_rup") or "", "") or "").strip() or f"tanpa-kode-{i}"
        paket[kode] = {"k": kode, "n": str(b.get(kr.get("nama_paket") or "", "") or "(tanpa nama)").strip(),
                       "o": opd, "m": metode or ("Swakelola" if swa else "-"), "c": "swa" if swa else k,
                       "e": any(x in metode.lower() for x in ("purchasing", "katalog", "toko")),
                       "p": pagu, "r": 0.0, "st": ""}
        o["rup_total"] += pagu
        if swa:
            o["rup_swa"] += pagu
            continue
        o["rup_penyedia"] += pagu
        if k == "tp":
            o["rup_tp"] += pagu
        elif k == "pl":
            o["rup_pl"] += pagu
        elif k == "penl":
            o["rup_penl"] += pagu

    ks = cfg["realisasi"]["kolom"]
    dihitung = [s.lower() for s in cfg["realisasi"].get("status_dihitung") or []]
    tak_kenal = defaultdict(int)
    for b in ambil(cfg["realisasi"]):
        st = str(b.get(ks.get("status") or "", "") or "")
        if ks.get("status") and dihitung and not any(d in st.lower() for d in dihitung):
            continue
        kol = kelas_jalur(b.get(ks["jalur"]))
        if not kol:
            tak_kenal[str(b.get(ks["jalur"]))] += 1
            continue
        nilai = angka(b.get(ks["nilai"]))
        out[nama_opd(b.get(ks["opd"]), alias)][kol] += nilai
        kode = str(b.get(ks.get("kode_rup") or "", "") or "").strip()
        if kode in paket:
            paket[kode]["r"] += nilai
            if st:
                paket[kode]["st"] = st
    if tak_kenal:
        print("Peringatan: jalur realisasi tak dikenali:", dict(tak_kenal), file=sys.stderr)
    return dict(out), list(paket.values())
