# Monitoring ITKP Pemprov Kalimantan Barat

Dashboard publik nilai ITKP komponen Pemanfaatan Sistem Pengadaan (skala 30) per perangkat daerah. Datanya ditarik otomatis oleh GitHub Actions dan ditayangkan lewat GitHub Pages, tanpa server dan tanpa unduh manual.

```
jadwal (tiap 3 jam) → pipeline/build.py
   ├─ sumber.py : tarik RUP + realisasi dari data.pbj.my.id (basic auth dari Secrets)
   ├─ itkp.py   : tangga nilai Kepka LKPP 74/2026, nilai per OPD dan Pemprov
   └─ tulis data/riwayat.json (riwayat harian) + public/data/dashboard.json
→ commit → GitHub Pages menayangkan public/
```

## Pemasangan sekali saja

1. **Settings → Secrets and variables → Actions → New repository secret**, buat tiga secret:
   - `PBJ_URL` = `https://data.pbj.my.id`
   - `PBJ_USER`, `PBJ_PASS` = akun basic auth (pakai password baru)
2. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
3. **Actions → Perbarui data ITKP → Run workflow → mode `probe`.** Log-nya mencetak struktur situs sumber: tautan, header tabel, endpoint JSON/CSV, dan nama kolom. Isi datanya tidak dicetak.
4. Isi `path`, `format`, dan nama kolom di `pipeline/sumber.yml` sesuai hasil probe, lalu commit. Selama `path` masih kosong, dashboard tampil dengan **DATA CONTOH** berlabel jelas.

## Menjalankan di laptop

```bash
pip install -r requirements.txt
python pipeline/build.py --demo                       # data contoh
PBJ_URL=... PBJ_USER=... PBJ_PASS=... python pipeline/build.py --probe / /api
python -m http.server -d public 8000                  # buka http://localhost:8000
```

## Catatan

- Nilai per OPD adalah **simulasi**, bukan nilai resmi LKPP.
- Jalur realisasi dikenali dari kata kunci (tender, katalog, toko daring, pengadaan langsung, penunjukan langsung, pencatatan, swakelola). Jalur yang tidak dikenali dicetak sebagai peringatan di log.
- Nama OPD yang berbeda ejaan, atau UPT yang perlu digabung ke induknya, disatukan lewat `alias_opd` di `sumber.yml`.
- Daftar paket per OPD ada di `public/data/paket/<opd>.json`. Status: Belum terealisasi, Sedang berjalan (e-Purchasing < 90% pagu atau swakelola berlangsung), Tuntas. Realisasi tiap paket pada run pertama disimpan di `data/paket_awal.json` sebagai titik awal penanda "bergerak".
- Bila penarikan gagal, halaman tetap menampilkan data terakhir dengan tanda peringatan.
