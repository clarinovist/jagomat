# Alur status

Per 3 Des 2026, kode = rilis live 93b21f35 (sejak itu `mesin/` hanya berubah di test/skrip rilis).

Hampir semua status di Jagomat **diturunkan dari fakta**, bukan disimpan di satu kolom. Ledger mencatat kejadian
(bukti, putusan, receipt, refund) secara append-only, lalu fungsi turunan menghitung status. Menambah status berarti
mengubah fungsi turunan **dan** dokumen ini. Versi diagram ada juga di artifact Ruang Kerja (halaman Alur status).

| Mesin | Disimpan? | Fungsi turunan / tabel |
| --- | --- | --- |
| Pesanan Peta Kemampuan (QRIS + transfer) | turunan | `pesanan_status.turunkan_status`; ledger `pesanan_*`, `transfer_*` |
| Tagihan Paket Belajar | turunan | `kelas_status.status_dari`; ledger `kelas_*`, `tagihan_catatan` |
| Masa paket kelas | turunan | `kelas_masa` dari `kelas_akses.berakhir` |
| Paket selesai, cek ulang | turunan | `lencana_les` (pertemuan ke-8), `cek_ulang` |
| Tugas guru | turunan | `guru_tugas_penilaian_http._status_tugas` |
| Izin guru | putusan disimpan | `guru_izin` (`COALESCE(putusan, 'menunggu')`) |
| Tawaran guru pengganti | kolom status | `guru_pengganti_tawar` (tabel `pengganti_tawaran`) |
| Pengajuan jadwal Private / pola | kolom status | `jadwal_private`, `jadwal_private_pola` |
| Cetakan kurikulum | kolom status + audit | `cetakan_store` |

## Bukti ditolak sesudah waktu bayar lewat (Peta, Paket Belajar, Latihan Harian, Paket Lomba)

Batas bayar tetap 72 jam. Bila admin menolak bukti sesudah batas itu lewat, penolakan yang sama membuka **lanjutan 24 jam**
untuk unggah ulang (keputusan Pemilik 24 Des 2026; `pembayaran_lanjutan`, `pembayaran_lanjutan_buka`; tanpa skema baru):

- Paket Belajar, Latihan Harian, Paket Lomba: order lama `kedaluwarsa`, order baru bernominal dan berkode unik sama. Peta: jendela bayar berikutnya.
- Lanjutan berstatus `ditolak` dengan alasan pendahulunya sampai ada bukti baru, lalu `kedaluwarsa` sesudah 24 jam. Asal-usulnya
  dibuktikan lewat id turunan (order + keputusan), bukan waktu yang kebetulan sama.
- Tidak dibuka (penolakan tetap tercatat, admin diberi tahu): jatah jendela atau bukti Peta habis, deposit tidak lagi tersedia,
  paket lomba berubah, atau tanggal lombanya lewat.

**Deposit Peta dipegang sejak tagihan dibuat** (keputusan Pemilik 24 Des 2026): untuk menyetujui atau melanjutkan tagihan Paket
Belajar yang memotong deposit, masa 90 hari dinilai saat tagihan itu dibuat (lanjutan: order pertama di rantainya), bukan saat admin
memutuskan. Refund, sudah dipakai, belum lunas, dan ditahan tetap dinilai saat itu juga dan menolak. Tagihan baru dan pemulihan
tagihan batal tetap menuntut deposit yang masih berlaku. Zona refund Peta memberi peringatan bila depositnya sedang dipotongkan di
tagihan terbuka.

## 1. Pesanan Peta Kemampuan

Konstanta di `pesanan_dasar.py`. Jendela bayar 72 jam, paling banyak 5 jendela per order. Refund hanya dari
`sudah_dibayar` atau `perlu_diperiksa` dan bila voucher belum dipakai.

```mermaid
stateDiagram-v2
    [*] --> belum_bayar : buat order
    belum_bayar --> sudah_dibayar : receipt QRIS lunas
    belum_bayar --> perlu_diperiksa : receipt bermasalah
    belum_bayar --> menunggu_verifikasi : unggah bukti transfer
    ditolak --> menunggu_verifikasi : unggah ulang
    menunggu_verifikasi --> ditolak : admin tolak
    menunggu_verifikasi --> sudah_dibayar : admin setujui
    belum_bayar --> kedaluwarsa : jendela habis
    ditolak --> kedaluwarsa : jendela habis
    kedaluwarsa --> belum_bayar : buka jendela ulang
    sudah_dibayar --> perlu_diperiksa : dua jalur bayar teramati
    sudah_dibayar --> direfund : admin refund
    perlu_diperiksa --> direfund : admin refund
    direfund --> [*]
```

| Transisi | Pemicu | Peran |
| --- | --- | --- |
| → `belum_bayar` | `POST /murid/pesanan/buat` (akun anak) atau `/pesanan/buat` | orang tua |
| `belum_bayar` → `menunggu_verifikasi` | `POST …/bukti` (`pesanan_transfer.catat_bukti`) | orang tua |
| `menunggu_verifikasi` → `sudah_dibayar` / `ditolak` | `/admin/pesanan/setujui` / `…/tolak` (alasan wajib) | admin |
| `kedaluwarsa` → `belum_bayar` | `POST …/tagihan/ulang` atau `…/ulang` | orang tua |
| → `direfund` | `/admin/pesanan/refund` | admin |

Callback penyedia hanya mencatat petunjuk; status lunas QRIS datang dari pemeriksaan receipt.

## 2. Tagihan Paket Belajar

Konstanta di `paket_belajar_katalog.py` (`kelas_dasar` mengimpor ulang). Urutan turunan: aktif > menunggu >
kedaluwarsa > dibatalkan > ditolak > belum_bayar. Tidak ada refund otomatis.

```mermaid
stateDiagram-v2
    [*] --> belum_bayar : pilih paket
    belum_bayar --> menunggu : unggah bukti
    ditolak --> menunggu : unggah ulang
    menunggu --> aktif : admin setujui
    menunggu --> ditolak : admin tolak
    belum_bayar --> dibatalkan : orang tua hapus tagihan
    dibatalkan --> belum_bayar : pilih paket lagi
    belum_bayar --> kedaluwarsa : 72 jam lewat
    ditolak --> kedaluwarsa : 72 jam lewat
    dibatalkan --> kedaluwarsa : 72 jam lewat
    aktif --> [*]
    kedaluwarsa --> [*]
```

Setujui menulis verifikasi, pemakaian potongan Peta (bila ada), dan `kelas_akses` dalam satu transaksi
(`kelas_putusan.setujui`). Langganan Latihan Harian memakai pola ledger yang sama (`harian_order`, `harian_tagihan`,
`harian_bukti`, `harian_verifikasi`, `harian_akses`), begitu juga Paket Lomba (`lombapaket_*`; haknya dihitung
dari verifikasi setuju yang belum direfund atau akses gratis admin di `lomba_akses_manual` yang belum dicabut, event aktif, dan hari H).

## 3. Paket kelas berjalan

Tiga lapis yang terpisah:

```mermaid
stateDiagram-v2
    [*] --> aktif : bukti pertama disetujui
    aktif --> segera : sisa 3 hari atau kurang
    segera --> habis : sisa 0 hari
    habis --> aktif : perpanjangan disetujui
```

```mermaid
stateDiagram-v2
    [*] --> paket_berjalan
    paket_berjalan --> paket_selesai : pertemuan ke 8 berakhir
    paket_selesai --> cek_ulang_berjalan : anak mulai cek ulang
    cek_ulang_berjalan --> cek_ulang_selesai : sesi dikumpulkan
    cek_ulang_selesai --> [*]
```

- **Masa akses** (`kelas_masa`): `aktif` → `segera` ("hampir selesai", sisa ≤ 3 hari) → `habis`.
  **Paket lanjutan** = order baru untuk paket yang pernah aktif (`kelas_masa.pernah_aktif`).
- **Paket selesai** (`lencana_les`): pertemuan ke-8 sudah berakhir; membuka layar Paket selesai, lencana, dan
  catatan akhir paket guru.
- **Cek ulang** (`cek_ulang`): `belum` → `berjalan` → `selesai`; butuh `PAKET_BELAJAR`, `FUNNEL_AKTIF`, dan cek pembanding.
  Hasilnya jadi Laporan Perkembangan.

## 4. Tugas guru

Tidak ada draf: tugas langsung jadi sesi saat dibuat. Konstanta label di `guru_tugas_penilaian_http.py`.

```mermaid
stateDiagram-v2
    [*] --> dikirim : guru buat tugas
    dikirim --> dikerjakan : anak mulai menjawab
    dikirim --> terlambat : tenggat lewat
    dikerjakan --> terlambat : tenggat lewat
    dikirim --> dikumpulkan : anak kirim
    dikerjakan --> dikumpulkan : anak kirim
    terlambat --> dikumpulkan : anak kirim
    dikumpulkan --> dinilai : guru selesai memeriksa
    dinilai --> [*]
```

Hati-hati dua arti: di sisi guru **"Dikirim"** = sudah dikirim ke anak tetapi belum dikerjakan; di sisi anak
**"Terkirim"** = anak sudah mengumpulkan. Per soal saat diperiksa: `benar`, `salah`, `belum_dinilai`,
`tidak_dikerjakan` (`guru_periksa_aturan`).

## 5. Izin guru dan guru pengganti

```mermaid
stateDiagram-v2
    [*] --> menunggu : guru ajukan izin
    menunggu --> disetujui : admin setujui
    menunggu --> ditolak : admin tolak
    menunggu --> dibatalkan : guru batalkan
    disetujui --> [*]
    ditolak --> [*]
    dibatalkan --> [*]
```

Izin paling lambat H-`izin_hari_minimal` (bawaan 2), paling jauh 90 hari. Setelah disetujui, admin memilih per sesi:
`pengganti`, `jadwal_ulang`, atau `ganti_guru` (`guru_izin.CARA_SAH`).

```mermaid
stateDiagram-v2
    [*] --> ditawarkan : admin tawarkan
    ditawarkan --> diterima : guru terima
    ditawarkan --> ditolak : guru tolak
    diterima --> dikonfirmasi : otomatis atau admin
    ditawarkan --> batal : admin batal / tawaran lain terkonfirmasi
    diterima --> batal : admin batal
    dikonfirmasi --> batal : admin batal, guru asal dipulihkan
    ditolak --> [*]
    batal --> [*]
```

Tawaran pengganti hidup hanya bila `pengganti_tawar_aktif` hidup (produksi 3 Des: mati).

## 6. Jadwal Private

Pengajuan slot dan pola dua hari + jam memakai bentuk yang sama (`jadwal_private_dasar`):

```mermaid
stateDiagram-v2
    [*] --> diajukan : orang tua ajukan
    diajukan --> disetujui : admin setujui (8 pertemuan ditempatkan)
    diajukan --> ditolak : admin tolak
    diajukan --> dibatalkan : orang tua batal / pengajuan baru
    disetujui --> [*]
    ditolak --> [*]
    dibatalkan --> [*]
```

Status slot (terbuka, diajukan, terisi, lewat, dibatalkan) diturunkan di `jadwal_private_baca`.

## 7. Cetakan kurikulum

```mermaid
stateDiagram-v2
    [*] --> draf : admin buat
    draf --> aktif : setujui, lolos uji kelayakan
    aktif --> nonaktif : nonaktifkan
    nonaktif --> aktif : aktifkan, lolos uji ulang
```

Tidak ada hapus. Hanya cetakan `aktif` dipakai di luar admin. Setiap transisi menaikkan `revisi` dan menulis
`audit_cetakan`.

## Status turunan lain

- **Voucher Peta** (`purna`): `belum_lunas`, `aktif`, `dipakai`, `kedaluwarsa`, `batal`, `ditahan`.
- **Tunggakan kelas** (`kelas_tunggakan`): 30–120 hari lewat tanpa order terbuka, masuk antrean admin.
- **Siklus belajar** punya status dan reducer sendiri: lihat [siklus-belajar-terpandu.md](siklus-belajar-terpandu.md)
  (`learning_cycle.py` sumber tunggal).
