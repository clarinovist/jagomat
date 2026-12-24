# Referensi workflow Jagomat

Sumber kebijakan jalur/approval/gate adalah `CLAUDE.md`. Baca bagian
relevan saat menyentuh soal, test, visual, atau klaim produk; tidak perlu membaca
seluruh riwayat untuk typo. Dokumen ini tidak menambah gate universal.

## Plan & verifikasi sesuai risiko

Ringan dan Normal kecil cukup rencana di chat. File plan di `docs/plan/` untuk Kritis,
pekerjaan panjang/multitahap, atau handoff. Gunakan hanya bagian yang relevan:

```text
Masalah / dugaan sebab:
Scope file + di luar scope:
Acceptance criteria:
Rencana fix + regression test:
Delegasi (Claude Code): per blok → fast-explorer / implementer / inline + alasan
Review: acceptance criteria, invariant, regresi, dan blocker patch
Verifikasi: command, hasil, alasan tidak dijalankan
Follow-up:
```

Kritis tambahkan invariant, failure path, risiko data/runtime, dan rollback/recovery.
Prompt sesi baru (`docs/plan/*-prompt-*.md`) memuat bagian `## Delegasi` yang sama:
pemetaan kode lintas berkas → `fast-explorer`; kode mekanis/terisolasi (helper murni,
encoder, perbaikan test massal) → `implementer` dengan daftar test scoped; edit invariant
Kritis boleh inline. Sesi utama tidak membaca ulang target yang sedang dipetakan
explorer dan tetap me-review diff `implementer` sendiri.
Kritis kecil cukup satu catatan ringkas; tidak perlu checklist Residual Gap atau laporan
pendamping. Plan rutin tetap lokal/gitignored, bukan dokumen permanen yang di-commit.
Cek read-only tidak otomatis memerlukan plan implementasi. Untuk operasi data/tooling
existing tanpa perubahan artifact, gunakan bukti gate identik sesuai ketentuan root;
verifikasi target, backup/recovery, provenance dan hasil operasi tetap wajib.

Semua contoh berikut dijalankan dari root Jagomat (repo Git hanya satu).
Alias `Documents/osn` sudah dihapus; lihat [panduan penamaan](repository-naming.md).

```bash
cd /Users/nugroho/Documents/jagomat/aplikasi && mesin/.venv/bin/python scripts/check_repo.py
cd /Users/nugroho/Documents/jagomat/aplikasi && mesin/.venv/bin/python -m pytest mesin/__tests__/test_students.py -q -W error -p no:cacheprovider
```

Pilih file test sesuai perubahan; contoh murid di atas bukan scope wajib untuk semua task.
Untuk compile-only file Python terkait (ganti daftar sesuai patch):

```bash
cd /Users/nugroho/Documents/jagomat/aplikasi && mesin/.venv/bin/python -W error -B -c 'from pathlib import Path; berkas = [Path("mesin/student_pages.py")]; [compile(p.read_text(), str(p), "exec") for p in berkas]; print("Kompilasi lulus:", len(berkas), "berkas")'
```

Ini tidak mengimpor aplikasi, membuka DB, atau menulis bytecode. Kompilasi bukan pengganti
test runtime/branch. `.project-gate.json` menyediakan gate lengkap dengan pytest serial,
bukan kewajiban mengulang full suite lokal yang sudah dipenuhi CI pada input identik.
Jangan melewati gate yang diwajibkan harness. CI memakai runner terisolasi untuk paralelisme,
bukan xdist pada socket bersama. Push aplikasi mendapat smoke + test langsung terdampak;
full kandidat berjalan mingguan, sedangkan full kandidat+recovery dan build/probe wajib
melalui dispatch pada SHA yang akan dirilis. Detail dan batas buktinya ada di
[CI hybrid](ci-selective.md). Tidak ada gate coverage global atau dependency lint baru.

Jika test sudah gagal sebelum patch, laporkan bukti baseline terpisah dari regresi dan
selidiki scope-nya; jangan langsung menyebut aman karena “bukan perubahan saya”. Hasil
verifikasi hanya boleh dipakai ulang untuk input relevan identik, dengan command/output/
exit status nyata. Gagal/terblokir bukan lolos.

## Dokumentasi dan status

[Spec](spec.md)/[context](context.md) adalah ringkasan; rincian ada di
[referensi produk](product-reference.md)/[arsitektur](architecture-reference.md).
[Status proyek](status-proyek.md) membedakan selesai, eksperimen, usulan dan
dibatalkan; [runbook](production-release.md) menyimpan bukti deployment exact.
Saat merapikan dokumen, jangan mengubah harga/guard/izin manusia atau menghapus
keterbatasan pengujian. Catatan historis diberi tanggal/supersesi, bukan dipakai
sebagai instruksi deploy/backfill baru. Periksa tautan lokal dan anchor yang diubah.

## Peta modul tambahan

| Modul di `mesin/` | Peran |
| --- | --- |
| `templates.py` | `Soal`, `Malrule`, `saring_malrule`, `LEVEL` P3–P6 |
| `topics.py`, `topic_*.py` | `Topik`, registry `PAKET`, `gabungan()`, paket per topik |
| `generator.py` | `buat_lembar`, `PROFIL_LEVEL`, parameter/pola |
| `render.py`, `worksheets.py` | Struktur HTML lembar tanpa CSS |
| `screen_style.py`, `print_style.py`, `teacher_style.py`, `style_stitch.py`, `account_style.py` | Gaya layar/cetak (`account_style` = `/akun`) |
| `design_tokens.py` | Sumber tunggal nilai visual |
| `design_roles.py` | Peta peran → token per permukaan + pasangan kontras; rujukan dan guard test, bukan runtime |
| `teacher_pages.py`, `student_pages.py`, `account_pages.py`, `reports.py`, `landing.py` | Halaman per permukaan |
| `rumus.py` | Kartu rumus per konsep |
| `attachments.py` | Foto lembar → bacaan vision atau isi-manual tanpa kunci vision → penerapan guru; konfirmasi bukti tetap terpisah, test memakai data sintetis |
| `learning_cycle.py`, `interventions.py` | Siklus/rekomendasi dan intervensi; kontrak di spesifikasi siklus |

Ketersediaan fitur dibuktikan dari kode/test atau container untuk klaim live, bukan dari
label “direncanakan”/angka baseline yang bisa basi dalam dokumentasi.

## Soal — baca sebelum mengubah topik/generator/template

**Satuan yang diminta dibaca dari kalimat soal.** Kunci tetap angka polos; anak boleh menulis "220 cm" bila soalnya
meminta cm (`satuan_jawaban`, keputusan 24 Des 2026). Template baru bersatuan sebaiknya menyebutnya tersurat:
`Berapa cm ...?`, `Berapa ... (cm)?`, atau `= ... cm`. Satuan yang tidak bisa dipastikan tidak pernah ditebak.
Titik diikuti tiga angka pada jawaban dibaca ribuan di semua jenis soal ("47.000" = 47000), kecuali kuncinya sendiri
desimal tiga angka pada pembanding ketat ("16,875" menerima "16.875").
Soal yang kalimatnya memuat "pukul berapa" menerima "5.33", "05:33", dan "pukul 5.33" untuk kunci "05.33"
(`jam_jawaban`); menit wajib dua angka. Soal jam baru wajib memakai kata itu. "1 : 5000" sama dengan "1:5000".

**Malrule bisa runtuh diam-diam.** `saring_malrule` membuang nilai sama dengan kunci
atau malrule lain. Jalur diagnosis K bisa hilang walau test biasa hijau.

1. Filter legacy menyimpan yang pertama; panduan legacy menaruh **H dulu** bila
   K bisa sama dengan H. Urutan historis/bank tanpa marker tetap dipertahankan.
   Itu bukan bukti dua prosedur ambigu bisa didiagnosis pasti; revisi penilaian1
   mempunyai filter berbeda (lihat bawah).
2. Bentrok identitas aritmetika (`N//d == N%d`, `d == 2*sisa`, siklus satuan 1 pada `a^b`)
   diperbaiki di `_parameter` dengan while-loop reject, bukan urutan saja.
3. Pada generator legacy yang memang memakai nudge, loop **while** (bukan `if`
   sekali) mencegah benturan berulang. Ini tidak berlaku pada revisi penilaian1
   yang membuang collision tanpa nudge. Pertahankan histori/identitas versinya.
   Jangan memakai nudge untuk menyamarkan malrule yang tidak berlaku: "data pertama"
   harus tetap menjawab data pertama, atau dibuang bila sama dengan kunci. Sampler modus
   menolak semua-data-sama agar kandidat K berasal dari data, bukan angka rekaan.
   H modus terbatas selisih satu; bila kedua tetangga dipakai K, H dihilangkan.
4. Kunci desimal (π=3,14): kunci/malrule memakai format koma desimal yang sama;
   H desimal = kunci−0,1, bukan kunci−1.
5. Nama variabel malrule konsisten di semua branch (`k1`/`k2`/`h`); nama berbeda per
   varian bisa menghasilkan `UnboundLocalError` di cabang jarang.
6. Key dict `_parameter` harus sama dengan argumen fungsi template. Untuk `unexpected
   keyword argument`, periksa key dict dulu.
7. Kalau `_parameter` sudah menghitung jawaban, template membaca saja, bukan hitung ulang.
8. **Jangan `hash()` untuk randomisasi.** `PYTHONHASHSEED` berbeda per proses; seed sama
   bisa menghasilkan soal berbeda. Hitung via `rng` di `_parameter`, kirim parameter
   eksplisit; determinisme satu-proses saja tidak cukup.

**Revisi penilaian eksperimen:** `assessment_revision.saring_eksak` membuang seluruh
kandidat collision serta kandidat setara kunci; tidak mengejar jumlah rule dengan
nudge. Default0, bukan mengganti perilaku legacy atau izin aktivasi produksi.
[Kontrak pilot](catalog-pilot.md) mengatur review/reader recovery/pair exact.
Draf [revisi2 katalog lanjutan](catalog-followup.md) memakai sakelar terpisah
`OSN_KATALOG_LANJUTAN=0`; tidak memperluas revisi1, tidak mengubah histori, dan
belum boleh diaktifkan sebelum review manusia/recovery reader/pair exact.

**Posisi dan riwayat.** Keterbagian diuji 600 seed per level dengan solver modulo
serta distribusi tiga posisi; modus dibandingkan dengan ekspektasi frekuensi m/n,
bukan batas universal. Cetak guru memakai kunci/malrule bank tersimpan, sedangkan
pembahasan masih dari template. Bank idempoten tidak mengoreksi malrule lama saat
identitas dipakai ulang. Tes `test_question_position.py` dan `test_question_history.py`
mengunci kontrak ini tanpa mengubah snapshot atau diagnosis historis. Recovery
wajib mempertahankan reader cetak bank: rollback template saja, bukan seluruh
patch. Image recovery exact harus membuktikan pembacaan bank baru sebelum deploy.
[Koreksi katalog](catalog-corrections.md) menyiapkan marker `versi_katalog` untuk
memisahkan konten baru dari bank lama. Reader harus memilih dari parameter, bukan
flag writer; kunci/malrule/pembahasan lama tidak ditulis ulang. Writer katalog2
sudah aktif setelah review konten dan gate exact; recoveryedd323c tetap writer1
namun membaca katalog2 termasuk kontrak pilot. Perubahan berikutnya tetap perlu gate.

**Baseline generik.** `test_kualitas_soal_generik.py` mengunci 204 pasangan existing
pada writer v2 (seed 0..299) dan komposisi lembar (seed 0..99), dengan mutation
in-memory yang dipulihkan. Pasangan/varian baru perlu registrasi dan alasan;
lantai bentuk/parameter adalah pengunci regresi, bukan target pedagogis universal.
Hitung murni tidak wajib empat kalimat; sampel tanda tangan bukan ukuran seluruh
support atau keterampilan. G1 memakai dua tes distribusi yang sudah ada; struktur
posisi template lain masih pending audit, bukan dianggap lulus secara semantik.

**Penambahan jenis dengan bantuan AI.** Pilih jenis/keterampilan lebih dulu;
AI menulis dan meninjau offline, tidak menentukan kunci runtime. Setiap jenis
memerlukan solver terpisah dari implementasi, domain/edge case, arti malrule,
rejection terbatas, tes PG, kartu rumus, label, inventaris visual dan katalog
materi. Review AI atas contoh sintetis bukan bukti kebenaran atau pengganti
pemeriksaan manusia. Batch teori-bilangan ada di `number_theory_expansion.py`;
P4/P5 memakai empat jenis tambahan, P6 tetap. Recovery harus mengenali ID baru.

**Topik manual-saja (`Topik.hanya_manual`).** Topik P3+ yang belum punya grup mastery, kartu
intervensi, dan playbook wajib bertanda `hanya_manual=True`; tanpa tanda itu ia otomatis ikut
Campuran dan siklus. Penyebut topik di jalur otomatis (pemetaan, probe, pembanding, ubah fokus,
katalog mastery, Pendamping) memakai `topics.daftar_topik_siklus()` dan
`topics.template_hanya_manual()`, bukan `daftar_topik()`. Tiap penyebut baru wajib punya tes
kebocoran dan mutation (lepas tanda → tes merah). Contoh: `bilangan-sekolah`
(`test_hanya_manual_palang.py`). Remedial/latihan serupa guru tetap boleh menyebutnya karena
berbasis sesi yang guru buat sendiri.
Pengecualian sempit `test_parameter_variants`: `bilangan-sekolah/kali_bagi_sekolah/P3` wajib
≥90% domain enumerator (161); pasangan lain tetap ≥200 kombinasi unik. Topik manual-saja kedua,
`matematika-awal` (25 jenis P1–P6; `test_matematika_awal_*`), memakai aturan
≥ min(90% domain, 200) dan semua sampel di domain; empat pasang lebih sempit karena sampler memilih
varian seragam sedangkan domainnya condong ke varian besar: `ukur_konversi_awal`/P3 (domain 198) ≥50%,
`bilang_benda_awal`/P1 (166) ≥70%, `ciri_komposisi_bangun`/P4 (234) ≥60%, `baca_jam_awal`/P2 (244) ≥60%. Domain kecil dicatat di
`ALASAN_RUANG` (juga `bilang_benda_awal`, `unsur_bangun_datar`, `ciri_komposisi_bangun`), dan lembar yang
berkerangka teks sejenis (kini hanya P6, 2,25) di `UTANG_LEMBAR` dengan alasan; ambang global tidak
dilonggarkan dan angka tidak diperlebar demi hitungan. Status bab dihitung `kurikulum_kelas_hitung` dari
kecocokan pelatih dan komposisi level; tes `test_matematika_awal_integrasi` mengunci 40 ada, 0 sebagian, 0
belum (K3 B5 dan K4 B6 "ada" selama tiap template pelatihnya `wajib_visual` dan terproyeksi statistika; tes juga
mengunci bahwa tanpa `OSN_VISUAL_KELUARGA` soalnya teks). Flag visual menyala di produksi per `/opt/osn/visual.conf` (dibaca read-only 21 Nov 2026, berkas bertanggal 19 Nov): `OSN_VISUAL_KELUARGA=statistika,geometri-datar,geometri-ruang,pengukuran,kombinatorik,pola-bilangan`. Topik `hanya_manual` dengan level P3+ juga bukan "topik dasar"
(`question_context.topik_dasar`).

**Scope verifikasi wajib bila modul topik berubah:**

- Jalankan generator/template lintas topik terkait × level × seed, bukan membaca kode
  saja. Untuk tiap template di komposisi tiap level, exercise minimal seed `0..24` lewat
  `parameter_untuk` dan `REGISTRI`, lalu render output. Cabang jarang bisa `NameError`,
  `KeyError`, atau gagal format meski seed default hijau. Perubahan registry/shared
  generator harus menyapu seluruh topik, bukan hanya paket baru.
- `mesin/__tests__/test_level.py`: ≤2% soal tanpa jalur K per template.
- `mesin/__tests__/test_parameter_variants.py`: 500 seed; template di luar 19 template
  asli wajib ≥200 kombinasi parameter unik. Pengecualian keputusan 30 Okt 2026:
  `bilangan-dasar` P1/P2 wajib ≥90% domain enumerator eksplisit dan semua sampel
  tetap di domain; domain >200 cukup ≥200 unik (tambah 45/145, kurang 55/100, hilang
  180/580, nilai tempat 20/237, bandingkan 218/695 untuk P1/P2). Tidak memperlebar
  angka/nama demi hitungan. Lembar P1/P2 selalu berisi dua soal per jenis
  (sakelar writer `OSN_DASAR_LENGKAP` dipensiunkan 15 Des 2026). Malrule masih hipotesis untuk review guru.
- `test_rumus.py::test_semua_template_punya_kartu` dan
  `test_pembahasan_semua.py::test_pembahasan_tidak_generik` menyapu semua template.
  Template baru harus dilengkapi kartu rumus/pembahasan, bukan melonggarkan guard.
- Kontrak registry **superset**, bukan daftar tertutup: `in` / `<=` / `>=`, bukan
  `== [...]` atau `== 19`.
- Baca hasil render/cetak soal + kunci + pembahasan. Fakta salah, latar mustahil, dan
  bahasa janggal pernah lolos test. **Pembahasan dibaca anak**, bukan tempat istilah
  guru, malrule, atau kode diagnosis.
- **Jenis soal/kurikulum harus diputuskan user**, bukan otomatis dipilih agent.

## Test, mutation & fixture

- Bug logika membutuhkan bukti regression test merah pada kondisi rusak lalu hijau
  setelah fix. Untuk guard baru keamanan, privasi/integritas data, atau kebenaran
  pedagogis, mutation tetap wajib; jangan memperluasnya menjadi ritual semua edit CSS.
  Satu bukti regression merah→hijau dapat sekaligus memenuhi mutation hanya jika kondisi
  merah menonaktifkan guard/invariant yang sama melalui jalur test yang sama, lalu pulih
  dan hijau. Jangan membuat pembuktian kedua yang identik; jika belum tercakup, uji mutasi
  terarah untuk guard tersebut tetap diperlukan.
- Mutasi harus lewat jalur yang benar-benar dipanggil test. Gunakan salinan kerja
  terisolasi dengan data sintetis dan backup temp unik; jangan memutasi repo sesi lain,
  backup produksi, atau DB nyata. Jika memakai file asli, pastikan ownership eksklusif,
  simpan snapshot tepat sebelum mutasi, dan pulihkan hanya jika tidak ada edit baru.
  Jangan `git checkout --` atau reset repo untuk memulihkan karena menghapus WIP.
- Catat test/bug yang dinonaktifkan, kegagalan yang diharapkan, hasil merah, pemulihan,
  dan hasil hijau. Test merah karena import/fixture rusak bukan bukti guard menggigit.
- Fixture `db` (guru) dan `db_terjaga` (palang murid) lokal per file, bukan di conftest;
  berkas test baru perlu definisi masing-masing. Jangan menggabungkannya.
  `conftest.py` menurunkan PBKDF2 melalui `OSN_PBKDF2_ITERASI`.
- `test_students.py` memasang `sqlite3.Row` terjaga: akses `kunci`, `malrule_id`,
  `kode_usulan`, `kode_final`, atau `alasan` harus gagal di sisi anak.
- 404 tidak cukup: assert body identik dan tidak ada efek samping untuk resource orang lain.
- Sebelum mengubah tag/class, cari assertion markup terkait. Pola refresh yang disetujui:
  pertahankan marker HTML lama sebagai elemen anak, matikan tampilan lewat CSS override.
  Jangan menghapus marker kontrak hanya agar desain/test mudah.
- CSS dapat membuat assertion `"X not in html"` false-positive. Assert marker/kode yang
  benar, bukan nilai kunci; jawaban anak sendiri bisa muncul di `<input value=...>`.
- Refactor murni: kunci perilaku dengan `test_golden_identity.py`; golden harus identik
  byte-per-byte. Merah → cari perubahan perilaku, bukan update angka golden.

## Visual sintetis & desain

Ikuti token di `design_tokens.py` dan [design system](design-system.md). Tidak ada hex
hardcoded di modul lain. Halaman murid memakai `GAYA_STITCH`, bukan `CSS_SESI`.

- Jangan diagnosis keluhan tampilan hanya dari CSS. Render halaman yang benar dan lihat.
- Untuk meninjau token/komponen tanpa server, jalankan katalog hidup
  `scripts/design_catalog.py --output <folder-baru>` (luring, tanpa DB/JS); bukan pengganti
  render halaman nyata untuk alur berdata.
- `serve.py` bisa menempel DB/sandi asli. Untuk preview berdata, server sekali-pakai
  mengarahkan `database.BAWAAN` dan berkas sandi ke temp serta seed sintetis minimal.
  Jangan salin profil/sesi akun asli. Matikan server sesudah selesai.
- Headless Chrome wajib `--user-data-dir` terisolasi; profil default bisa membawa sesi
  user sehingga `/` menampilkan dashboard, bukan landing publik.
- Halaman auth dengan **akun sintetis saja**: simpan HTML via `curl -u <akun-sintetis>`
  ke temp lalu screenshot `file://`; Chrome membuang kredensial URL. Jangan masukkan
  credential nyata dalam command/log. Gunakan browser terisolasi bila perlu memverifikasi
  perilaku HTTP, form, atau font—snapshot file bukan bukti perilaku server.
- `file://` tidak memuat font CDN: ikon Material Symbols bisa tampil teks (`login`,
  `school`), bukan otomatis bug. Cek elemen dan verifikasi served page bila perlu.
- Breakpoint pill dua kolom Stitch `24rem`, bukan `36rem`.
- `@import` font harus satu baris utuh, atau gunakan `<link>` di `<head>`.
- Tombol destruktif menyebut konsekuensi persis: misalnya akun login dihapus, bukan data
  anak. Handler POST tetap menegakkan invariant, jangan percaya modal konfirmasi.

## Konteks kurikulum & batas klaim produk

Sumber: audit 1.237 soal OSN asli 2016–2026, arsip lokal
`../../riset/referensi/docs/riset-soal-osn-10-tahun.md`. Ini angka audit historis, bukan
ukuran otomatis cakupan kode terbaru. Jika arsip tidak tersedia, jangan mengarang data baru.

- 85 template menutup **74,7%** konsep soal nyata; NAS-eksplorasi **24,4%**.
- Bobot nyata: Aritmatika 24,2% ≈ Geometri 23,2% > Bilangan 21,5% >
  Statistika-Pengukuran 16,2% > Kombinatorik 14,9%. “Geometri paling besar” salah;
  pie silabus 25/25/12/38% dekoratif, bukan bobot untuk dikutip.
- Non-rutin per tahap: kecamatan 10,6% → OSN-K 26,4% → OSN-P 33,3% → nasional ~47%
  → eksplorasi 100%.
- Klaim aman: **fondasi + pola soal OSN-S/K/P**, bukan “siap juara nasional”. Soal
  eksplorasi meminta konstruksi tanpa kunci tunggal; bukan gap yang otomatis selesai
  dengan menambah template diagnosis/malrule.
- `dua_besaran_selisih` dan `piktogram` jangan dihapus hanya karena belum muncul di audit;
  piktogram ada di silabus resmi. P3 tidak dibatasi pola-bilangan saja (SASMO band P1–4).
- **Jenjang sasaran (keputusan pemilik 28 Okt 2026): kelas 1 SD–kelas 9 (3 SMP), dibuka
  bertahap.** Komunikasi publik boleh menyebut rentang sasaran ini hanya bersama
  ketersediaan saat ini di dekatnya; sekarang latihan P3–P6 untuk kelas 3–6 SD, dan profil
  anak baru menyimpan kelas 1–6. Deskripsi share/meta yang tampil tanpa konteks tidak
  menyebut rentang. Menyebut jenjang lain sebagai sudah tersedia tetap memerlukan bukti
  kode/test (profil, kurikulum, soal/diagnosis), dan perluasan itu mengikuti persetujuan
  kurikulum/jalur Kritis biasa.
  **Keputusan pemilik 12 Nov 2026:** pilot bimbel hanya SD kelas 1–6, jadi beranda menyebut
  "Kelas 1–6 SD" dan SMP hanya sebagai "menyusul" sampai soal kelas 7–9 ada.

## Pelajaran insiden, bukan ritual universal

| Insiden / risiko | Pengaman yang dipertahankan |
| --- | --- |
| Git dalam `mesin/` memakai repo basi | Semua git `-C /Users/nugroho/Documents/jagomat/aplikasi`; tidak reset otomatis |
| Test hijau tetapi malrule K hilang | Uji seed/level, collision, baca output soal |
| Modul/aset baru tidak masuk image | COPY wildcard Python + COPY aset, guard image/aset, build CI |
| Mutasi tidak melalui jalur test | Buktikan kegagalan tepat, data sintetis, pulihkan lalu hijau |
| Preview membawa sesi/DB asli | Server temp + profil browser terisolasi |
| Build VPS gagal setelah container lama dihapus | Build CI, deploy digest, healthcheck + rollback |
| Konfigurasi hilang di jalur rollback | Periksa kedua jalur deploy utama/rollback saat script diubah |

Detail akses produksi tetap mengikuti root dan izin user; referensi ini bukan izin
mengeksekusi migrasi, membuka data anak, atau mengubah layanan live.
