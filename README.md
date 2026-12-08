# Resto Terpadu

Aplikasi kasir dan manajemen restoran/kafe berbasis **Python (OOP)** dengan antarmuka **Tkinter** dan versi terminal. Satu aplikasi mencakup pemesanan, dapur (KDS), denah meja, stok bahan baku, pembayaran, kas shift, laporan owner, dan prediksi belanja. Data disimpan sebagai file JSON lokal, tanpa database server. Proyek Kelompok 7.

## Daftar Isi

1. [Fitur](#fitur)
2. [Arsitektur](#arsitektur)
3. [Alur Aplikasi](#alur-aplikasi)
4. [Struktur Proyek](#struktur-proyek)
5. [Instalasi dan Menjalankan](#instalasi-dan-menjalankan)
6. [Konfigurasi (.env)](#konfigurasi-env)
7. [Data JSON](#data-json)
8. [Aturan Perhitungan](#aturan-perhitungan)
9. [Tampilan (Tab GUI)](#tampilan-tab-gui)
10. [Pengujian dan Demo](#pengujian-dan-demo)
11. [Batasan](#batasan)
12. [Keamanan Data](#keamanan-data)

## Fitur

| Modul | Fitur |
|---|---|
| Kasir dan Pemesanan | Pilih meja, satu pesanan per meja, **catatan/modifier menu** (mis. tanpa pedas), service 5% + pajak 10%, **Live Order Tracking** (Diterima, Dimasak, Siap Diantar), QR meja (simulasi) |
| Dapur (KDS) | Antrean per station (Dapur Utama / Bar), **timer berwarna**, **Smart Prep Grouping** (menu sama dari meja berbeda dimasak sekaligus) |
| Stok dan Prediksi | **Resep digital (BOM)**, **Auto-Deduct** stok bahan saat pesanan lunas, restock, wastage, stock opname, **prediksi kebutuhan bahan besok**, **draft Purchase Order** per supplier, notifikasi WhatsApp ke owner |
| Denah Meja | Status Kosong / Terisi / Dimasak / Belum Bayar, **gabung meja**, **pindah meja** (tanpa reservasi) |
| Pembayaran dan Kas | Tunai, **QRIS dinamis** (nominal terkunci, simulasi), E-Wallet, Debit; **kas shift**: modal awal, kas masuk/keluar, selisih kas saat tutup shift |
| Laporan Owner | Omzet, **Food Cost (HPP)**, laba kotor, **Menu Engineering Matrix** (Star / Plowhorse / Puzzle / Dog), **laporan tutup toko** otomatis pukul 22.00 |

Fitur yang **tidak** ada: split bill, split payment, dan take away.

## Arsitektur

Aplikasi dibagi menjadi tiga lapisan agar tanggung jawab terpisah (Separation of Concerns).

![Diagram kelas Resto Terpadu](Diagram/diagram_kelas.jpg)

| Lapisan | Isi | Tugas |
|---|---|---|
| Atas (GUI dan Entry) | `main.py` (`RestoApp`) dan `gui/` | Menyusun backend, membuka jendela, menampilkan layar. Tidak berisi logika bisnis |
| Tengah (Services) | `services/`, dipusatkan oleh `DataHarian` | Seluruh logika bisnis: pesanan, pembayaran, dapur, meja, stok, laporan, prediksi, notifikasi, penyimpanan JSON |
| Bawah (Models) | `models/` | Entitas domain: `MenuItem` (turunan `Makanan`, `Minuman`), `Pesanan`, `ItemPesanan`, `Transaksi`, `Meja`, `Bahan`, `Supplier`, `PurchaseOrder`, `ShiftKasir` |

Pola penting:

- **`DataHarian`** merakit semua service, memuat data JSON sesuai tanggal hari ini, dan menyimpan setiap ada perubahan.
- **Loose coupling notifikasi**: `PredictorService` hanya bergantung pada antarmuka `INotificationService`. Implementasinya bisa ditukar tanpa mengubah kode lain: `ConsoleMockNotifier` (simulasi terminal), `WhatsAppService` (gateway HTTP), dan `PyWhatKitNotifier` (WhatsApp Web).
- **Snapshot harga**: harga, nama, dan modal (HPP) disalin ke `ItemPesanan` saat dipesan, sehingga mengubah menu tidak mengubah pesanan lama.

Catatan membaca diagram: gambar di atas adalah gambaran konseptual. Nama pada kode memakai `snake_case`, dan beberapa nama sedikit berbeda.

| Pada diagram | Pada kode |
|---|---|
| `RestoApp.run()` | `main.jalankan_gui()` memanggil `RestoApp(data).mainloop()` |
| `DataHarian.load_data()` / `save_data()` | `DataHarian._muat()` / `DataHarian.simpan()` |
| `PesananService.buatPesanan()` | `PesananService.buat_pesanan()` |
| `PembayaranService.prosesPembayaran()` / `generateStruk()` | `PembayaranService.bayar()` / `Transaksi.struk()` |
| `KasirService.tutupShift()` | `ShiftService.tutup_shift()` (`KasirService` mengurus alur pesanan per meja, gabung, dan pindah meja) |
| `MejaService.reservasiMeja()` | Tidak ada reservasi; yang ada `gabung`, `pindah`, `kosongkan`, `tandai_terisi` |
| `DapurService.monitorPesanan()` / `updateStatusMenu()` | `DapurService.antrean_aktif()` / `ubah_status_item()` |
| `PredictorService.prediksiStokHarian()` | `PredictorService.prediksi_semua()` dan `evaluasi_malam()` |
| `LaporanService.generateLaporanPenjualan()` | `LaporanService.susun_laporan()` dan `simpan_laporan()` |
| `ShiftService.mulaiShift()` / `akhiriShift()` | `ShiftService.buka_shift()` / `tutup_shift()` |
| `INotificationService.kirimNotifikasi(pesan)` | `kirim_pesan(telepon, teks, tombol=None)` |
| `Meja.kapasitas` | Tidak dipakai |

## Alur Aplikasi

![Alur aplikasi Resto Terpadu](Diagram/diagram_alur.jpg)

1. **Mulai aplikasi**: `main.py` membaca `.env`, memilih notifier, dan memuat data JSON sesuai tanggal hari ini.
2. **Kasir dan pemesanan**: kasir memilih meja, menambah menu beserta catatan, lalu sistem menghitung tagihan (subtotal + service 5% + pajak 10%).
3. **Pembayaran**: metode dan uang divalidasi. Bila valid, secara bersamaan:
   - stok bahan baku dipotong otomatis sesuai resep (Auto-Deduct) dan status meja menjadi **Dimasak**;
   - pesanan dikirim ke layar dapur (KDS).
4. **Dapur**: koki memproses, menandai item **Siap Diantar**, lalu staf **mengosongkan meja**.
5. **Evaluasi malam (22.00 / tutup toko)**: `PredictorService` memprediksi kebutuhan bahan besok.
   - **Stok kritis**: dibuat draft Purchase Order per supplier dan alert WhatsApp dikirim ke owner. Owner menekan *Pesan ke Supplier* untuk mengirim PO.
   - **Stok aman**: laporan dan arsip data harian disimpan.
   - Laporan tutup toko selalu disimpan ke `laporan.json` dan dikirim ke WhatsApp owner.

Status yang dipakai:

| Objek | Status |
|---|---|
| Pesanan | `BARU`, `LUNAS`, `BATAL` |
| Item di dapur | `Diterima`, `Dimasak`, `Siap` (pesanan: `Siap Diantar`) |
| Meja | `Kosong`, `Terisi`, `Dimasak`, `Belum Bayar` |
| Purchase Order | `draft`, `disetujui`, `terkirim` |

Siklus meja: Kosong, Belum Bayar (ada pesanan), Dimasak (sudah bayar), Terisi (siap diantar, tamu makan), lalu Kosong lagi saat dikosongkan.

## Struktur Proyek

```
resto_app_oop/
├── main.py                 Inti aplikasi: konfigurasi .env, backend, RestoApp (GUI), versi terminal
├── data_awal.py            Data awal (seed): 5 menu, 12 bahan baku, 2 supplier
├── gui/                    Hanya tampilan Tkinter, satu file per layar
│   ├── kasir_view.py  meja_view.py  dapur_view.py  daftar_view.py
│   ├── bahan_view.py  kas_view.py  laporan_view.py  evaluasi_view.py
│   └── pengaturan_view.py  dialog.py  tema.py
├── models/                 Entitas domain
├── services/               Logika bisnis (lihat tabel Arsitektur)
├── utils/                  validasi, kalender, prediksi, qris, qr_generator, formatter
├── data/                   File data JSON (lihat bagian Data JSON)
├── docs/                   Diagram arsitektur dan alur
├── tests/                  Unit test (unittest)
├── demo_package.py  demo_coupling.py  demo_prediksi.py  laporan_penjualan.py
├── requirements.txt
└── .gitignore
```

## Instalasi dan Menjalankan

Kebutuhan: **Python 3** (diuji pada 3.12) dengan Tkinter (sudah termasuk di instalasi Python standar Windows/macOS; di Linux: `sudo apt install python3-tk`). Aplikasi inti tidak butuh pustaka tambahan.

```bash
# (opsional) lingkungan virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux / macOS

# (opsional) pustaka tambahan
pip install -r requirements.txt
```

| Perintah | Fungsi |
|---|---|
| `python main.py` | Aplikasi GUI (Tkinter) |
| `python main.py --cli` | Versi terminal (13 menu: pesanan, bayar, denah, dapur, stok, prediksi, evaluasi, laporan) |
| `python -m unittest discover -s tests` | Menjalankan seluruh unit test |
| `python demo_prediksi.py` | Demo riwayat 4 minggu, prediksi, dan PO (memakai folder sementara) |
| `python demo_coupling.py` / `demo_package.py` | Demo pertukaran notifier dan antar package |
| `python laporan_penjualan.py` | Contoh laporan penjualan sederhana |

Pustaka opsional (aplikasi tetap berjalan tanpanya):

| Pustaka | Dipakai untuk |
|---|---|
| `qrcode[pil]` | Membuat gambar QR meja dan QRIS ke folder `qr_output/` |
| `pywhatkit` | Mengirim WhatsApp lewat WhatsApp Web (`NOTIFIER=pywhatkit`) |

Jika Tkinter tidak terpasang, `python main.py` menampilkan pesan dan menyarankan `--cli`.

## Konfigurasi (.env)

Buat file `.env` di folder proyek (satu folder dengan `main.py`). File ini dibaca otomatis saat aplikasi dimulai.

```ini
NOTIFIER=mock               # mock | whatsapp | pywhatkit
OWNER_WA=08xxxxxxxxxx       # nomor WhatsApp owner (laporan dan alert stok)

# Hanya untuk NOTIFIER=whatsapp (gateway HTTP)
WA_API_URL=https://example-gateway/api/send
WA_API_KEY=isi_api_key_anda

# Hanya untuk NOTIFIER=pywhatkit
WA_WAIT_TIME=15             # detik menunggu WhatsApp Web terbuka
WA_CLOSE_TIME=3             # detik sebelum tab ditutup
WA_THREAD=1                 # 1 = kirim di thread terpisah (GUI tidak membeku), 0 = sinkron
```

| Mode `NOTIFIER` | Perilaku |
|---|---|
| `mock` (default) | Pesan dicetak di terminal. Cocok untuk demo dan pengujian |
| `whatsapp` | POST JSON `{target, message, buttons}` ke `WA_API_URL`. Sesuaikan payload dengan provider yang dipakai |
| `pywhatkit` | Lewat WhatsApp Web tanpa API berbayar |

Catatan `pywhatkit`:

- Browser default harus sudah login ke web.whatsapp.com, komputer menyala, dan layar tidak terkunci.
- Selama mengirim (sekitar 20 detik) mouse dan keyboard dikuasai program.
- Dengan `WA_THREAD=1`, pesan diantrekan dan dikirim satu per satu. Hasil `True` hanya berarti **masuk antrean**, bukan sudah terkirim. Pesan yang gagal dicatat di `PyWhatKitNotifier.gagal`.
- WhatsApp Web tidak mendukung tombol balasan, jadi tombol dijadikan teks. Persetujuan PO tetap dilakukan di tab **Stok Bahan & PO**.
- Bila `OWNER_WA` tidak diisi, aplikasi memakai nomor bawaan di `main.py`. Isi `OWNER_WA` dengan nomor milik owner.

## Data JSON

Semua data ada di folder `data/`. File yang belum ada dibuat otomatis dari `data_awal.py`.

| File | Isi |
|---|---|
| `menu.json` | Satu menu untuk semua hari: harga, station, resep (BOM), sisa stok porsi |
| `bahan.json`, `supplier.json` | Bahan baku (sisa stok, harga beli, supplier) dan kontak WhatsApp supplier |
| `meja.json` | Denah 50 meja dan statusnya |
| `hari_ini.json` | Pesanan dan transaksi hari berjalan, plus pelacak stok hari itu |
| `arsip/<tanggal>.json` | Data mentah hari yang sudah lewat (dibuat otomatis saat hari berganti) |
| `hari_biasa.json`, `hari_libur.json` | **Riwayat harian untuk prediksi** per jenis hari: penjualan per menu, pemakaian bahan, jam ramai. `hari_libur.json` juga memuat **daftar tanggal merah** |
| `laporan.json` | **Laporan harian owner**: omzet, HPP, laba kotor, food cost %, metode bayar, menu terlaris |
| `log_stok.json` | Mutasi stok bahan manual (restock, wastage, opname) |
| `purchase_order.json` | Draft dan status PO ke supplier |
| `shift_kasir.json` | Shift kasir, kas masuk/keluar, selisih kas |

**Jenis hari** ditentukan dari tanggal saat aplikasi dibuka:

| Hari | File riwayat |
|---|---|
| Senin sampai Jumat | `hari_biasa.json` |
| Sabtu, Minggu, atau tanggal merah | `hari_libur.json` |

- Daftar tanggal merah ada di kunci `daftar` pada `hari_libur.json` (isi 2027 mengikuti SKB 3 Menteri, untuk 2026 hanya Natal). Tambahkan tanggal baru untuk tahun berikutnya dengan format `YYYY-MM-DD`.
- Atur `cuti_bersama_ikut_holiday` ke `false` bila cuti bersama tidak dianggap hari libur.
- Data format lama (`senin.json` sampai `sabtu.json`) digabung otomatis ke dua file di atas saat aplikasi dibuka.

**Stok realistis**: stok porsi dan stok bahan adalah sisa nyata dan tidak di-reset tiap hari. Bertambah lewat Tambah Stok / Restock, berkurang karena penjualan (bahan: otomatis dari resep saat lunas), dan bisa dikoreksi dengan Opname. Stok tidak pernah negatif.

**Pergantian hari**: pesanan `BARU` yang tidak dibayar dibatalkan (stok porsi dikembalikan), denah meja dikosongkan, laporan dan riwayat hari lama disimpan, lalu data mentahnya diarsipkan.

## Aturan Perhitungan

| Hal | Aturan |
|---|---|
| Tagihan | `total = subtotal + service 5% + pajak 10%` (keduanya dari subtotal). Konstanta `SERVICE` dan `PAJAK` di `services/pembayaran_service.py` |
| Metode bayar | `TUNAI`, `QRIS`, `E-WALLET`, `DEBIT`. Non-tunai harus **pas** sesuai total (nominal terkunci); tunai boleh lebih dan dihitung kembaliannya |
| QRIS | Payload EMV dinamis + CRC16 (simulasi, lihat `utils/qris.py`) |
| Omzet | Penjualan bersih (subtotal, sebelum service dan pajak) |
| HPP per porsi | `jumlah bahan per porsi x harga beli bahan`, dijumlahkan sesuai resep |
| Laba kotor, food cost | `omzet - HPP`; `HPP / omzet x 100%` |
| Menu Engineering | Popularitas (terjual) dan margin per porsi dibandingkan dengan rata-ratanya: Star, Plowhorse, Puzzle, Dog |
| Timer dapur | Hijau di bawah 5 menit, kuning di bawah 10 menit, merah 10 menit atau lebih sejak dibayar |
| Prediksi bahan | Rata-rata pemakaian pada jenis hari yang sama (maksimal 8 hari terakhir) **+ safety stock 20%**. Bila belum ada riwayat jenis hari itu: rata-rata semua hari x pengali (hari libur 1,4). Hari ini tidak dihitung karena belum selesai |
| Stok kritis | Sisa stok bahan lebih kecil dari prediksi kebutuhan besok, lalu dibuat draft PO sebesar kekurangannya |
| Evaluasi malam | Pukul 22.00 aplikasi memeriksa tiap menit; bisa juga dijalankan manual dari tab Stok Bahan & PO |

Prediksi memakai statistik sederhana, **bukan machine learning**. Makin banyak riwayat, makin akurat.

## Tampilan (Tab GUI)

| Tab | Fungsi |
|---|---|
| Kasir | Pilih meja, tambah menu dan catatan, bayar, batalkan, QR meja |
| Denah Meja | Status meja, tandai terisi, kosongkan, pindah, gabung |
| Dapur (KDS) | Antrean per station, timer berwarna, mulai masak dan selesai |
| Semua Pesanan | Pesanan hari ini dan status dapurnya |
| Stok Bahan & PO | Stok bahan, restock/wastage/opname, bahan baru, evaluasi tutup toko, kirim PO ke supplier |
| Kas & Shift | Buka shift, kas masuk/keluar, tutup shift dan selisih kas |
| Laporan Owner | Omzet, HPP, laba kotor, transaksi hari ini, Menu Engineering Matrix, kirim laporan ke WhatsApp |
| Evaluasi & Prediksi | Rata-rata per jenis hari, riwayat harian, prediksi bahan dan menu untuk besok |
| Pengaturan Menu | Tambah, ubah, hapus menu, harga, station, resep, dan stok porsi (untuk owner) |

## Pengujian dan Demo

Terdapat **90 unit test** (`unittest`) yang mencakup model, service, penyimpanan JSON, pergantian hari, dapur, meja, kas shift, prediksi dan PO, laporan, notifier `pywhatkit`, serta alur terminal.

```bash
python -m unittest discover -s tests
```

Tes memakai folder data sementara, jadi folder `data/` tidak berubah. Lapisan GUI diuji secara manual.

## Batasan

- QRIS dinamis adalah simulasi; produksi membutuhkan payment gateway/PJP berlisensi.
- Pemesanan real-time lewat QR dari banyak HP membutuhkan server web. Di sini satu meja memakai satu keranjang bersama.
- Prediksi adalah statistik sederhana dan baru bermakna setelah beberapa hari riwayat terkumpul.
- Aplikasi dirancang untuk satu outlet dan satu perangkat kasir. Data JSON ditulis oleh satu proses pada satu waktu.
- Aplikasi harus dibuka ulang setelah lewat tengah malam agar pergantian hari terdeteksi.

## Keamanan Data

- **Jangan commit `.env`** (sudah ada di `.gitignore`); berisi nomor owner dan kunci API.
- `pywhatkit` membuat file log `PyWhatKit_DB.txt` di folder kerja yang berisi nomor tujuan dan isi pesan. Tambahkan `PyWhatKit_DB.txt` ke `.gitignore` sebelum mengunggah ke repositori publik.
- Folder `data/` berisi data transaksi; jangan unggah data nyata ke repositori publik.
