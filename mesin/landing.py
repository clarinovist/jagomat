"""Halaman landing publik — permukaan pertama pengunjung yang belum masuk.

Dibuka tanpa kredensial (200). Guru/murid yang sudah punya sesi diarahkan
ke /masuk. Konten marketing: apa yang dilakukan produk, untuk siapa, dan
rujukan kompetisi (OSN/SASMO). Data anak TIDAK pernah muncul di sini.
Renderer murni hanya menerima proyeksi konfigurasi dukungan minimum dari router.

Brand dari design_tokens (sumber tunggal) — jangan hardcode nama di sini.

Sejak S8-S11 (1 Sep 2026): semua halaman publik diadopsi ke Stitch.
_halaman_publik lama dihapus (cleanup). Kontrak markup test dipertahankan.
"""
from __future__ import annotations

import html

import brand
import design_tokens as T
import funnel_flag
from font_lokal import tag_font_lokal, tanpa_impor_font_cdn
from offline_browser import SKRIP_OFFLINE
from teacher_style import SKRIP_MATA_SANDI, SKRIP_CEGAH_KIRIM_GANDA


def _font_link() -> str:
    """Font merek same-origin (`font_lokal`) untuk semua halaman publik Stitch; tanpa host Google."""
    return tag_font_lokal()


def _halaman_publik_stitch(
    judul: str, isi: str, og: dict[str, str] | None = None,
    *, kelas_badan: str = "publik-badan-st", css_tambahan: str = "",
) -> bytes:
    """Kerangka halaman publik versi Stitch — GAYA_STITCH, body.st.

    Dipakai oleh halaman_daftar, halaman_kebijakan, halaman_lupa_sandi
    (S8-S10). Kontrak markup yang diuji test (a.brand href=/, tombol-putih
    href=/masuk, href=/masuk tepat 1) dipertahankan di markup isi.

    og = metadata share (WhatsApp/Facebook) untuk halaman yang memang
    dibagikan; None berarti favicon + manifest saja.
    kelas_badan memisahkan kanvas landing dari padding halaman form.
    """
    from style_stitch import gaya_stitch

    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(judul))}</title>
{brand.tag_kepala(og)}
{_font_link()}
<style>{tanpa_impor_font_cdn(gaya_stitch())}{css_tambahan}</style></head>
<body class="st"><div class="{html.escape(kelas_badan, quote=True)}">{isi}</div>
<script>{SKRIP_MATA_SANDI}</script><script>{SKRIP_CEGAH_KIRIM_GANDA}</script><script>{SKRIP_OFFLINE}</script></body></html>""".encode()


def _topbar_publik_st() -> str:
    """Topbar publik Stitch: brand owl + nama (link /), tombol Masuk."""
    n = html.escape(T.NAMA_PRODUK)
    return (
        '<div class="publik-topbar-st">'
        f'<a class="brand" href="/">'
        f'{brand.mark("topbar")}'
        f'<span>{n}</span></a>'
        '<nav class="topbar-navigasi">'
        f'<a class="tombol-putih" href="/masuk">Masuk</a></nav></div>'
    )


def halaman_daftar(
    pesan: str = "", galat: bool = False, nama: str = "", *,
    pendaftaran_dibuka: bool = True, token_form: str = "", belum_tersedia: bool = False,
    analitik: str = "", kesepakatan: str = "", nama_anak: str = "", kelas_sekolah=None,
    profil_parameter: str = "", jalur_cek: bool = False, wa: str = "",
    mode_anak: bool = False, nama_lengkap: str = "", mode_guru: bool = False,
    mode_ortu: bool = False, nomor_terdaftar: bool = False, tujuan=None, sumber: str = "langsung",
    email: str = "", untuk_tka: bool = False,
) -> bytes:
    """Form pendaftaran mandiri pendamping (orang tua / guru / les).

    pesan = teks feedback; galat=True membuatnya dirender sebagai galat.
    nama = nama yang diketik pengguna (dikembalikan supaya tidak mengetik ulang).
    jalur_cek = form funnel: renderer terpisah (`daftar_cek_pages`) dengan WhatsApp wajib,
    kelas wajib, dan tab "Sudah punya akun". False (bawaan) = form lama persis.
    mode_anak = form akun anak (`daftar_anak_pages`; sakelar DAFTAR_AKUN_ANAK + lembaga antrean siap): nama
    login anak, sandi, nama lengkap, kelas, WA orang tua, persetujuan, PIN tirai. Tidak memakai analitik atau
    kesepakatan lama.
    mode_ortu = form akun orang tua (`daftar_ortu_pages`; sakelar akun orang tua): nomor WhatsApp, email, sandi,
    nama lengkap anak, kelas, persetujuan. `nomor_terdaftar` menolak dengan tautan masuk; `untuk_tka` = dari Tryout TKA.
    """
    import learning_profile_ui
    from templates import tingkat_valid
    kotak = ""
    if pesan:
        kelas = "masuk-galat-st" if galat else "pesan-st"
        peran = "alert" if galat else "status"
        judul_pesan = "Periksa kembali" if galat else "Catatan untukmu"
        kotak = (
            f'<div class="{kelas}" id="pesan-daftar" role="{peran}" aria-atomic="true">'
            f'<b>{judul_pesan}</b><p>{html.escape(pesan)}</p></div>'
        )
    deskripsi = ' aria-describedby="pesan-daftar"' if pesan else ""
    if not pendaftaran_dibuka:
        judul_status = 'Pendaftaran sementara belum tersedia' if belum_tersedia else 'Pendaftaran baru sedang ditutup'
        isi = f"""
<main class="daftar-editorial-st" aria-labelledby="judul-daftar">
{_topbar_publik_st()}<div class="daftar-panel-st">
<section class="publik-kartu-st daftar-kartu-st" aria-labelledby="judul-daftar">
<p class="daftar-alis-st">PENDAFTARAN</p><h1 id="judul-daftar">{judul_status}</h1>
<p class="publik-sub-st">Akun yang sudah terdaftar tetap bisa masuk.</p>{kotak}
</section></div></main>"""
        return _halaman_publik_stitch(f"Daftar — {T.NAMA_PRODUK}", isi)

    token = (
        f'<input type="hidden" name="token_form" value="{html.escape(token_form, quote=True)}">'
        if token_form else ""
    )
    # Form lama yang sedang retry tetap mengirim pilihan exact, tanpa meminta
    # pengguna baru memilih konfigurasi sebelum melihat latihan.
    profil_lama = (
        f'<input type="hidden" name="profil_parameter" value="{html.escape(profil_parameter, quote=True)}">'
        if tingkat_valid(profil_parameter) else ''
    )
    if mode_guru:
        import guru_daftar_pages

        return _halaman_publik_stitch(f"Daftar guru — {T.NAMA_PRODUK}", guru_daftar_pages.isi_daftar_guru(
            kotak=kotak, deskripsi=deskripsi, token=token, nama=nama,
        ))
    if mode_ortu:
        import daftar_ortu_pages

        return _halaman_publik_stitch(f"Daftar — {T.NAMA_PRODUK}", daftar_ortu_pages.isi_daftar_ortu(
            kotak=kotak, deskripsi=deskripsi, token=token, nama_lengkap=nama_lengkap,
            kelas_sekolah=kelas_sekolah, wa=wa, jalur_cek=jalur_cek, nomor_terdaftar=nomor_terdaftar,
            tujuan=tujuan, sumber=sumber, email=email, untuk_tka=untuk_tka,
        ))
    if mode_anak:
        import daftar_anak_pages

        return _halaman_publik_stitch(f"Daftar — {T.NAMA_PRODUK}", daftar_anak_pages.isi_daftar_anak(
            kotak=kotak, deskripsi=deskripsi, token=token, nama=nama, nama_lengkap=nama_lengkap,
            kelas_sekolah=kelas_sekolah, wa=wa, jalur_cek=jalur_cek,
        ))
    if jalur_cek:
        import daftar_cek_pages

        return _halaman_publik_stitch(f"Daftar — {T.NAMA_PRODUK}", daftar_cek_pages.isi_daftar_cek(
            kotak=kotak, deskripsi=deskripsi, token=token, profil_lama=profil_lama,
            nama=nama, nama_anak=nama_anak, kelas_sekolah=kelas_sekolah, wa=wa,
            analitik=analitik, kesepakatan=kesepakatan,
        ))
    petunjuk_nama = (
        "Pilih nama pengguna tanpa spasi (3–40 karakter): huruf, angka, titik, garis bawah, "
        "atau tanda hubung. Tidak perlu email atau nomor telepon."
    )
    field_wa = ""
    tombol_daftar = '' if kesepakatan else '<button class="masuk-tombol-st" type="submit">Buat akun <span aria-hidden="true">→</span></button>'
    isi = f"""
<main class="daftar-editorial-st" aria-labelledby="judul-daftar">
{_topbar_publik_st()}
<div class="daftar-panel-st">
<aside class="daftar-catatan-st" aria-labelledby="judul-pendamping">
<p class="daftar-alis-st">MULAI DARI MENEMANI</p>
<h2 id="judul-pendamping">Belajar anak,<br><span>didampingi kamu.</span></h2>
<p class="daftar-pengantar-st">Bukan hanya mengumpulkan jawaban benar.<br>Temani anak memahami caranya.</p>
<div class="daftar-buku-st" aria-hidden="true">
<img class="daftar-maskot-st" src="/aset/maskot-menyapa-v3-240.png" width="240" height="240" alt="">
<span>Satu langkah, bersama.</span>
</div>
<ol class="daftar-langkah-st">
<li><span>01</span><div><b>Buat akunmu</b><p>Akun untuk orang tua, guru, atau pendamping les.</p></div></li>
<li><span>02</span><div><b>Siapkan profil anak</b><p>Isi nama panggilan anak di form ini.</p></div></li>
<li><span>03</span><div><b>Mulai mendampingi</b><p>Siapkan latihan, lalu tinjau cara anak menjawab.</p></div></li>
</ol>
</aside>
<section class="publik-kartu-st daftar-kartu-st" aria-labelledby="judul-daftar">
<div class="daftar-sapaan-st">
<p class="daftar-alis-st">AKUN PENDAMPING</p>
<h1 class="publik-judul-st" id="judul-daftar">Buat akun orang tua</h1>
<p class="publik-sub-st">Untuk orang tua, guru, atau pendamping les.
Profil anak pertama dibuat bersama akunmu. Akun login anak bisa dibuat nanti.</p>
</div>
{kotak}
<form class="masuk-form-st" method="post" action="/daftar"{deskripsi}>
  {token}
  <div class="masuk-field-st">
    <label for="nama">Nama pengguna</label>
    <input type="text" id="nama" name="nama" autocomplete="username" required
     aria-describedby="petunjuk-nama-daftar" value="{html.escape(nama)}">
    <p class="daftar-petunjuk-st" id="petunjuk-nama-daftar">{petunjuk_nama}</p>
  </div>
  <div class="masuk-field-st">
    <label for="sandi">Kata sandi</label>
    <input type="password" id="sandi" name="sandi" autocomplete="new-password" required minlength="8"
     aria-describedby="petunjuk-sandi-daftar">
    <p class="daftar-petunjuk-st" id="petunjuk-sandi-daftar">Minimal 8 karakter. Simpan nama pengguna dan sandimu di tempat aman.</p>
  </div>
  <div class="masuk-field-st">
    <label for="nama-anak-daftar">Nama panggilan anak</label>
    <input type="text" id="nama-anak-daftar" name="nama_anak" required maxlength="40"
     autocomplete="off" value="{html.escape(nama_anak, quote=True)}" aria-describedby="petunjuk-anak-daftar">
    <p class="daftar-petunjuk-st" id="petunjuk-anak-daftar">Gunakan nama panggilan atau inisial, bukan nama lengkap.</p>
  </div>
  <div class="masuk-field-st">
    <label for="kelas-anak-daftar">Kelas sekolah (opsional)</label>
    <select id="kelas-anak-daftar" name="kelas_sekolah" aria-describedby="petunjuk-kelas-daftar">
    {learning_profile_ui.opsi_kelas(kelas_sekolah)}</select>
    <p class="daftar-petunjuk-st" id="petunjuk-kelas-daftar">Kelas sekolah hanya informasi profil, bukan penentu kemampuan.</p>
  </div>
  {field_wa}{profil_lama}
  <div class="daftar-persetujuan-st">
   <label class="koreksi-centang-st" for="setuju">
    <input type="checkbox" id="setuju" name="setuju" value="1" required>
    <span>Saya orang tua/wali atau pendidik yang bertanggung jawab, dan saya
    menyetujui <a href="/syarat-penggunaan">Syarat Penggunaan</a> dan
    memahami <a href="/kebijakan-privasi">Kebijakan Privasi</a>.</span>
   </label>
  </div>
  {analitik}
  {kesepakatan}
  {tombol_daftar}
</form>
<p class="daftar-bawah-st">Setelah mendaftar, kamu langsung melihat langkah pertama bersama anak.</p>
</section>
</div>
<p class="daftar-kaki-st">{html.escape(T.TAGLINE)}</p>
</main>
"""
    if kesepakatan:
        # Tombol agree adalah afirmasi Terms/wali; tidak perlu checkbox wajib kedua.
        mulai = isi.index('  <div class="daftar-persetujuan-st">')
        akhir = isi.index('  </div>', mulai) + len('  </div>')
        isi = isi[:mulai] + '<input type="hidden" name="setuju" value="1">' + isi[akhir:]
    return _halaman_publik_stitch(f"Daftar — {T.NAMA_PRODUK}", isi)


def _kontak_dukungan(dukungan, *, konteks: str) -> str:
    """Proyeksi publik minimum; tidak menerima nama akun/anak atau URL bebas."""
    if dukungan is None:
        return ('<p class="dukungan-status-st"><strong>Dukungan pengguna belum tersedia.</strong> '
                'Kontak dan janji layanan tidak ditampilkan sampai konfigurasi operasional valid.</p>')
    if konteks not in ("umum", "reset", "penghapusan"):
        raise ValueError("konteks dukungan tidak sah")
    tujuan = {
        "umum": "Hubungi dukungan",
        "reset": "Hubungi dukungan untuk meminta peninjauan reset",
        "penghapusan": "Hubungi dukungan untuk memulai permintaan penghapusan",
    }[konteks]
    catatan = {
        "umum": "Jangan kirim sandi atau data pribadi anak.",
        "reset": ("WhatsApp bukan bukti kepemilikan akun. Reset hanya dilakukan setelah verifikasi "
                  "independen; bila verifikasi tidak tersedia, reset ditahan."),
        "penghapusan": ("Pesan WhatsApp hanya memulai permintaan. Penghapusan memerlukan verifikasi "
                        "independen dan proses terjaga; jangan kirim data pribadi anak."),
    }[konteks]
    return ('<div class="dukungan-status-st"><p><a href="%s" rel="nofollow">%s · %s</a></p>'
            '<p>%s · %s; %s. %s</p></div>') % (
                html.escape(dukungan.whatsapp_url, quote=True), html.escape(tujuan),
                html.escape(dukungan.whatsapp_label), html.escape(dukungan.jam_layanan_label),
                html.escape(dukungan.sla_respons_label), html.escape(dukungan.sla_status_label),
                html.escape(catatan),
            )


def halaman_kebijakan(dukungan=None, *, akun_ortu: bool = False) -> bytes:
    """Kebijakan privasi publik — tujuan tiga tautan persetujuan
    (footer landing, checkbox /daftar, checkbox anak-baru di web.py).

    Renderer tidak membaca basis data dan identik untuk semua pengunjung yang
    menerima proyeksi dukungan sama. Isinya mengikuti perilaku aplikasi SEBENARNYA —
    termasuk pengiriman foto lembar ke layanan AI — bukan janji yang
    belum diimplementasi. `akun_ortu` = akun orang tua sudah dikenal (`akun_ortu_gate.dikenal`).
    """
    import akun_ortu_teks as teks
    isi = f"""
<main class="dukungan-editorial-st privasi-editorial-st" aria-labelledby="judul-privasi">
{_topbar_publik_st()}
<div class="publik-bungkus-st">
<section class="publik-kartu-st lebar">
<p class="dukungan-alis-st">CATATAN TENTANG DATAMU</p>
<div id="judul-privasi"><h1>Kebijakan Privasi</h1></div>
<p class="publik-sub-st">Ringkas dan jujur, tanpa bahasa hukum.
Versi jagomat-2026-10-18-v2 · {teks.TANGGAL_KEBIJAKAN}</p>

<div class="publik-isi-st">
<h2>Data yang dikumpulkan</h2>
<ul>
<li>Nama akun orang tua/guru dan kata sandinya (disimpan sebagai hash).</li>
<li>Nama panggilan anak dan kelas sekolah opsional (kelas 1–6; akses awal
berfokus pada pendampingan kelas 3–6).</li>
{teks.NOMOR[akun_ortu]}
<li>Alamat email orang tua, diisi saat mendaftar atau di halaman orang tua, dipakai untuk mengirim kabar layanan:
tagihan, masa paket, dan jadwal les. Kabar baru dikirim setelah alamatnya dikonfirmasi dan bisa dihentikan kapan saja
lewat tautan di setiap kabar atau di halaman orang tua. Alamat ini tidak tampil di akun anak dan tidak dipakai untuk
iklan. Email dikirim lewat
layanan Resend, yang memproses alamat dan isi email di luar Indonesia; isinya tidak memuat nama, nilai, atau jawaban
anak. Alamat dihapus bersama akun orang tua, atau setelah 365 hari tanpa aktivitas.</li>
<li>Hasil latihan: jawaban/cara anak, catatan tinjauan, diagnosis kerja
(K/B/H/E/T/N), laporan, dan bukti belajar yang dikonfirmasi.</li>
<li>Foto lembar jawaban — hanya jika pengguna sengaja mengunggahnya sebagai
lampiran.</li>
<li>Catatan operasi minimum, seperti audit tindakan pengelola, status permintaan,
dan ledger layanan. Catatan ini tidak memuat isi chat atau jawaban anak kecuali
memang merupakan bagian data belajar di penyimpanan belajar.</li>
</ul>

<h2>Data anak</h2>
{teks.DATA_ANAK[akun_ortu]} sesi latihannya
sendiri di halaman murid; tidak ada obrolan atau kontak antar-anak.</p>

<h2>Tryout TKA</h2>
<p>Jawaban tryout hanya tersimpan di peramban HP atau komputer yang dipakai mengerjakan, tidak dikirim ke Jagomat.
Jawaban itu bisa dihapus lewat tombol <b>Ulangi dari awal</b>.</p>

<h2>Video cara mengerjakan</h2>
<p>Di beberapa jenis soal Latihan Lomba ada tombol <b>Tonton caranya</b>. Video baru dimuat dari
YouTube atau penyimpanan video Jagomat di Cloudflare setelah tombol itu ditekan; sebelum itu halaman tidak menghubungi YouTube,
Google, atau penyimpanan video itu. Setelah ditekan, penyedia yang dipakai video tersebut (YouTube/Google atau Cloudflare)
menerima data teknis perangkat, seperti alamat IP, sesuai kebijakannya sendiri.
Jagomat tidak mengirim nama, jawaban, atau data belajar anak ke sana. Video YouTube diputar lewat alamat
youtube-nocookie.com, dan tombolnya hanya tampil bila admin sudah menempelkan video untuk jenis soal itu.</p>

<h2>Layanan AI pihak ketiga</h2>
<p>Fitur <b>variasi cerita</b> mengirim kalimat soal (tanpa nama anak,
tanpa kunci jawaban) ke layanan AI untuk ditulis ulang menjadi soal
bercerita. Fitur <b>lampiran foto</b> mengirim foto lembar yang sudah
diisi anak ke layanan AI agar jawabannya bisa dibaca otomatis — foto itu
bisa memuat tulisan tangan anak. Pengiriman terjadi saat guru atau anak
sengaja mengunggah foto. Pastikan izin orang tua/wali sudah ada sebelum
memakai fitur ini; aplikasi belum memiliki gerbang persetujuan khusus pada
setiap upload. Hasil AI hanya berupa usulan dan harus diperiksa guru.</p>
<p>Tombol <b>Bantu jelaskan dengan AI</b> di halaman orang tua hanya menyalin
sebuah pertanyaan ke papan klip perangkat; lewat tombol ini Jagomat
tidak mengirim apa pun ke layanan AI. Pertanyaan itu memuat satu contoh soal
beserta langkah dan jawabannya, kelas anak bila diisi, dan keterangan bahwa
anak sering salah di jenis soal itu; nama dan jawaban anak tidak ikut. Tombol
serupa, <b>Salin pertanyaan untuk AI</b>, ada di hasil Latihan Lomba anak pada soal
yang salah atau belum dijawab; pertanyaannya memuat soal itu, pilihan jawaban,
jawaban benar, dan langkah pembahasannya, tanpa nama dan tanpa jawaban anak. Jika
pertanyaan itu ditempel ke aplikasi AI pilihan orang tua, yang berlaku adalah
kebijakan privasi aplikasi tersebut. Jawaban AI bisa keliru; pegangannya
tetap langkah yang tertulis di contoh.</p>
<p>Fitur <b>Pendamping</b>, bila diaktifkan dan setelah persetujuan terpisah,
mengirim isi chat ke DeepSeek. Jangan menulis email, sandi, token, atau data
pribadi anak; nomor telepon yang ditulis ikut terkirim ke layanan AI. Bantuan kontekstual hanya memakai sumber belajar
minimum yang dipilih dan disetujui; jawaban/cara anak tidak dikirim otomatis.
Ringkasan profil mencakup tahap, konteks variasi latihan, jumlah target belajar,
waktu latihan berikutnya, serta maksimal tiga sesi perlu ditinjau memakai alias,
jumlah soal dan urutan aplikasi. Nama, nomor sesi asli dan catatan anak tidak masuk
ringkasan otomatis ini. Perubahan ringkasan memerlukan peninjauan izin baru. Isi
chat dapat dilihat kembali oleh pemilik akun, tetapi panel pengelola tidak menyediakan
pembacaan isi chat atau memori keluarga. Riwayat chat
disimpan sampai 180 hari sejak aktivitas terakhir; operasi gagal disimpan paling
lama 7 hari. Penghapusan data aktif dilakukan segera, sedangkan salinan cadangan
dapat bertahan paling lama 30 hari. Admin tidak dapat membuka isi chat atau
memori keluarga.</p>
<p>Selain penyedia AI untuk fitur tersebut, penyedia font tampilan, dan Meta seperti dijelaskan di bagian
"Iklan Jagomat", tidak ada pihak ketiga untuk iklan, pelacakan, atau analitik.</p>

<h2>Iklan Jagomat</h2>
<p>Bila orang tua datang lewat tautan iklan Jagomat di Facebook atau Instagram, halaman depan dan halaman sesudah
pendaftaran berhasil dapat memuat Meta Pixel. Bila Meta Pixel dimuat, Meta menerima data teknis seperti alamat IP,
jenis peramban, cookie, alamat halaman, dan tanda bahwa pendaftaran berhasil, untuk mengukur dan menayangkan iklan,
sesuai kebijakan Meta. Jagomat tidak mengirim nama, nomor WhatsApp, kelas, jawaban, atau data belajar anak. Pixel tidak
dipasang di formulir pendaftaran, halaman PIN, dan halaman belajar anak. Pengunjung yang tidak datang dari tautan iklan
tidak dimuati Pixel.</p>
<p>Halaman Tryout TKA (alamat /tka) juga dapat memuat Meta Pixel untuk pengunjung dari iklan yang belum masuk. Halaman
tempat mengerjakan tryout, kunci jawabannya, dan bahan TKA tidak memuat Pixel.</p>

<h2>Siapa yang bisa melihat</h2>
<ul>
<li>Selain akses pengelola untuk dukungan operasional di bawah, data satu
keluarga tidak terlihat oleh akun keluarga lain.</li>
<li>Akun pengelola server dapat melihat dan mengelola data murid semua
keluarga untuk dukungan operasional, termasuk profil, sesi, jawaban, koreksi,
laporan, lampiran, dan akun login murid. Pengelola dapat mengelola akun orang
tua, tetapi tidak dapat mengubah akun atau sandi sesama pengelola. Akses ini
terbatas pada panel privat dan tindakan sensitif dicatat dalam audit.</li>
<li>Tidak ada pihak ketiga lain yang dapat melihat data anak untuk iklan,
pelacakan, atau analitik.</li>
</ul>

<h2>Data yang tidak dikumpulkan</h2>
<ul>
<li>Aplikasi tidak meminta alamat rumah. Nomor telepon lain hanya tersimpan bila
Anda menuliskannya sendiri di chat Pendamping.</li>
<li>Tidak ada cookie pelacak atau analitik pihak ketiga selain Meta Pixel untuk pengunjung dari iklan;
tidak pernah dipasang di halaman belajar anak.</li>
<li>Cukup tulis nama panggilan anak — jangan nama lengkap atau data
pribadi lainnya.</li>
</ul>

<h2>Hitungan kunjungan dan hasil cek</h2>
<p>Untuk mengetahui apakah halaman depan dan halaman daftar membantu, Jagomat menghitung kunjungan kedua halaman itu
per hari dan per sumber tautan (misalnya Instagram atau WhatsApp). Hitungan ini tidak memakai cookie dan tidak memuat
alamat IP atau jenis perangkat. Log teknis server web, yang terpisah, mencatat alamat IP, jenis peramban, dan halaman
yang dibuka untuk keamanan, dan terhapus otomatis setelah sekitar 15 hari. Jumlah hasil Cek Kemampuan per materi, kelas, dan bulan, tanpa nama atau pengenal akun, tetap disimpan
setelah bahan cek dihapus. Hitungan ini terpisah dari analitik opsional di bawah dan tidak dikirim ke pihak ketiga.</p>
<p>Dengan cara yang sama, Jagomat juga menghitung kunjungan halaman TKA, berapa kali tryout 1 dibuka, dan berapa kali
tryout 1 diselesaikan. Yang dihitung hanya jumlahnya, bukan jawabannya.</p>
{teks.PANTAUAN[akun_ortu]}
<h2>Kesepakatan awal dan sensor perbaikan</h2>
<p>Pada pendaftaran atau kunjungan awal setelah perubahan kebijakan, Anda dapat menyetujui
syarat dan memilih penggunaan tambahan dalam satu layar. Tombol Setuju dan lanjut hanya
menyimpan pilihan yang dicentang (untuk akun baru tidak ada yang dicentang). Tombol Setuju dan aktifkan
semua pilihan menyetujui analitik internal alur serta ringkasan jawaban/hasil/pola kesalahan
pada konfirmasi pertama. Pilihan opsional dapat diubah kemudian melalui Akun; menolak tidak
mengurangi fitur belajar inti.</p>
<p>Sensor tidak menyalin jawaban atau chat mentah, tidak memproses histori sebelum izin,
tidak untuk iklan/pelatihan model pihak ketiga, dan tidak mengirim data ke penyedia AI
untuk analitik. Token sumber dipseudonimkan; laporan merinci minimal 5 keluarga per sel.
Detail maksimal 30 hari dan izin sensor maksimal 90 hari. Penerimaan syarat disimpan
berversi dengan pilihan dan waktu; pencabutan tidak menghapus catatan pilihan OFF.
Restart biasa mempertahankan persetujuan. Restore backup memakai generasi izin baru
sehingga izin lama tidak otomatis hidup kembali. Izin provider Pendamping tetap terpisah.</p>
<h2>KPI uji coba opsional — kontrak terpisah</h2>
<p>Jika eksperimen evaluasi diaktifkan, orang tua dapat memilih persetujuan terpisah.
Jagomat mencatat keberadaan aktivitas latihan harian, sumber informasi berkategori,
dan survei singkat—bukan jawaban, nilai, diagnosis, foto, chat, atau kontak.
Menolak atau mencabut tidak mengurangi hak akses. Data terkait akun dihapus paling
lama 90 hari sejak pendaftaran; agregat kelompok tanpa mapping disimpan paling lama
12 bulan setelah rekrutmen. Cabut dan hapus analitik aktif melalui pengaturan akun.
Setelah restart atau pemulihan, pengiriman aktivitas memerlukan persetujuan ulang;
data lama tidak otomatis menjadi izin baru.</p>
<h2>Penyimpanan &amp; penghapusan data</h2>
<p>Data disimpan pada beberapa penyimpanan aplikasi privat di server pengelola:
data belajar/lampiran, autentikasi, operasi admin dan layanan, pengaturan AI,
serta Pendamping. Penyedia AI hanya menerima data pada alur AI yang dijelaskan
di atas; penyedia font menerima permintaan aset tampilan, bukan data latihan.</p>
<p>Dari aplikasi, pengguna dapat menghapus sesi latihan yang belum menjadi bukti
terlindungi, akun login anak, chat, memori, dan persetujuan sesuai permukaannya.
Analitik opsional dapat dicabut dari pengaturan akun. Penghapusan aktif tidak
langsung menghapus salinan cadangan; backup privat dapat bertahan maksimal 30 hari.</p>
{teks.SIMPAN[akun_ortu]}<p>Untuk Cek Kemampuan gratis, bahan mentah (soal dan jawaban anak) dihapus otomatis
30 hari setelah cek selesai. Ringkasan hasil cek dan laporan Peta Kemampuan yang
sudah diterbitkan Guru tetap tersimpan selama akun aktif, dan ikut terhapus saat
keluarga dihapus.</p>
<p>Untuk penghapusan seluruh keluarga, gunakan jalur dukungan di bawah. Pesan awal
tidak menghapus data dan tidak boleh memuat data pribadi anak. Setelah verifikasi
independen dan backup pemulihan terkonfirmasi, data akun, profil, sesi yang tidak
terlindungi, lampiran, chat, memori, dan mapping analitik dihapus. Bukti belajar
append-only, receipt/journal operasi, ledger layanan atau finansial minimum, dan
catatan yang wajib dijaga integritasnya dipertahankan tanpa nama pengguna aktif;
identitas keluarga diputus dengan pengenal acak yang tidak dipakai untuk login.
Ledger finansial minimum mengikuti kebijakan pembukuan hingga 10 tahun yang masih
akan ditinjau setelah konfirmasi profesional.</p>
{_kontak_dukungan(dukungan, konteks="penghapusan")}
</div>
</section>
</div>
</main>
"""
    return _halaman_publik_stitch(f"Kebijakan Privasi — {T.NAMA_PRODUK}", isi)


def halaman_lupa_sandi(dukungan=None, *, akun_ortu: bool = False) -> bytes:
    """Panduan publik "Lupa sandi?" — murni teks, tanpa form apa pun.

    Sandi SENGAJA tidak pernah dikirim lewat email (email orang tua hanya untuk kabar layanan; nomor WhatsApp hanya
    untuk masuk, penagihan, dan dukungan), jadi reset mandiri via email tidak ada: tidak ada jalur kirim-ulang sandi
    otomatis dan tidak boleh diarang seolah ada. Sandi hanya bisa disetel ulang oleh manusia
    yang tepat: admin Jagomat setelah mencocokkan nomor WhatsApp tercatat (anak/guru),
    Pemilik untuk sesama admin.
    Halaman ini menunjukkan jalurnya supaya yang terkunci tidak buntu di
    halaman masuk.
    """
    import akun_ortu_teks as teks
    n = html.escape(T.NAMA_PRODUK)
    isi = f"""
<main class="dukungan-editorial-st lupa-editorial-st" aria-labelledby="judul-lupa">
<div class="dukungan-topbar-st">
<a class="brand" href="/">{brand.mark("topbar")}<span>{n}</span></a>
<span class="dukungan-topbar-catatan-st">Ruang bantuan</span>
</div>
<div class="publik-bungkus-st">
<section class="publik-kartu-st">
<p class="dukungan-alis-st">KITA CARI JALANNYA</p>
<h1 class="publik-judul-st" id="judul-lupa">Lupa sandi?</h1>
<p class="publik-sub-st">Tidak apa-apa. Sandi bisa disetel ulang oleh admin Jagomat,
tidak lewat email.</p>
<div class="publik-isi-st">
<p>Sandi tidak pernah dikirim lewat email. Yang menyetel ulang
selalu manusia, setelah mencocokkan dulu.</p>
{teks.LUPA_SANDI[akun_ortu]}<section class="lupa-jalur-st" aria-labelledby="lupa-anak">
<h2 id="lupa-anak">Untuk akun anak</h2>
<ol>
<li><b>Bunda/Ayah chat admin</b> Kirim dari nomor WhatsApp yang diisi waktu mendaftar, lalu sebutkan nama login anak.</li>
<li><b>Admin mencocokkan nomornya</b> Nomor pengirim dicocokkan dengan yang tercatat. Kalau tidak cocok, reset ditahan dulu.</li>
<li><b>Admin membuat sandi baru</b> Anak masuk lagi dengan nama login yang sama.</li>
</ol>
</section>
<section class="lupa-jalur-st" aria-labelledby="lupa-guru">
<h2 id="lupa-guru">Untuk guru</h2>
<ol>
<li><b>Chat admin Jagomat</b> Sebutkan nama penggunamu.</li>
<li><b>Admin memastikan itu kamu</b> Setelah cocok, admin menyetel sandi baru.</li>
<li><b>Masuk lagi</b> Lalu ganti sandinya sendiri di Akun.</li>
</ol>
</section>
<section class="lupa-jalur-st" aria-labelledby="lupa-admin">
<h2 id="lupa-admin">Untuk admin</h2>
<p>Sesama admin tidak bisa mengubah sandi admin lain. Hubungi Pemilik Jagomat untuk menyetel ulang sandimu.</p>
</section>
<p>Pesan WhatsApp saja belum bukti pemilik akun. Admin selalu mencocokkan dulu sebelum menyetel ulang,
dan tidak mengonfirmasi ada atau tidaknya sebuah akun sebelum verifikasi selesai. Lupa PIN halaman
Ayah/Bunda? Admin bisa menghapus PIN-nya lewat jalur yang sama.</p>
{_kontak_dukungan(dukungan, konteks="reset")}
<p class="dukungan-kembali-st"><a href="/masuk">Kembali ke halaman masuk <span aria-hidden="true">→</span></a></p>
</div>
</section>
</div>
</main>
"""
    return _halaman_publik_stitch(f"Lupa sandi? — {T.NAMA_PRODUK}", isi)


def _status_akses_awal() -> str:
    """Status penawaran publik; tidak membaca atau mengaktifkan domain paket."""
    return f'''
<section class="landing-harga-st" id="akses-awal" aria-labelledby="judul-akses-awal">
<div class="landing-bagian-kepala-st">
<p class="landing-alis-st">AKSES AWAL NONKOMERSIAL</p>
<h2 id="judul-akses-awal">Jago/Jago Pro sedang disiapkan.</h2>
<p>Gunakan fitur belajar yang tersedia untuk mendampingi anak. Pendaftaran saat ini
<strong>tidak mengaktifkan paket, masa coba, promo, atau pembayaran</strong>.</p>
<p>Informasi paket akan ditampilkan setelah penawaran dan operasinya benar-benar siap.
Tidak ada pilihan paket atau transaksi yang perlu dilakukan saat membuat akun.</p>
</div>
</section>'''


def halaman_landing(dukungan=None) -> bytes:
    """Landing editorial bertema buku latihan, tanpa membaca data anak.

    Kanvas lebar terpisah dari form publik. Contoh tetap statis, maskot
    hanya dekorasi, dan setiap aksi punya satu pintu. Narasi mengikuti
    siklus belajar; tidak mengaktifkan langganan atau layanan AI.
    """
    n = html.escape(T.NAMA_PRODUK)
    tag = html.escape(T.TAGLINE)
    mark_topbar = brand.mark("topbar")
    # Tautan funnel hanya saat sakelar hidup; mati = markup landing tak berubah.
    nav_cek = (
        '<a class="landing-nav-st" href="/cek-kemampuan">Cek kemampuan</a>\n'
        if funnel_flag.funnel_aktif() else ""
    )
    isi = f"""
<a class="landing-lewati-st" href="#konten">Lewati ke konten</a>
<header class="landing-topbar-st"><div class="landing-topbar-isi-st">
<a class="brand" href="/">{mark_topbar}<span>{n}</span></a>
<nav class="topbar-navigasi" aria-label="Navigasi utama">
<a class="landing-nav-st" href="#cara-kerja">Kenali {n}</a>
<a class="landing-nav-st" href="#contoh">Contoh latihan</a>
{nav_cek}<a class="tombol-putih" href="/masuk">Masuk</a></nav>
</div></header>

<main class="landing-bungkus-st" id="konten" tabindex="-1">
<section class="landing-hero-st" aria-labelledby="judul-landing">
<div class="landing-hero-teks-st">
  <p class="landing-alis-st"><span aria-hidden="true">✳</span> <span>Pendampingan matematika · <span class="landing-jenjang-st">Kelas 1–6 SD</span></span></p>
  <h1 class="landing-judul-st" id="judul-landing">Pahami cara berpikir anak.
  <span>Dampingi langkah berikutnya.</span></h1>
  <p class="landing-tagline-st">{tag}</p>
  <p class="landing-sub-st">Untuk orang tua yang ingin membantu anak kelas 1–6&nbsp;SD
  memahami matematika lewat latihan, <b>tinjauan cara berpikir</b>, dan rencana
  belajar terpandu. Guru dan pendamping les juga dapat memakai alur yang sama.</p>
  <p class="landing-cta-baris-st"><a class="tombol-coral" href="/daftar">
  Buat akun pendamping. <span aria-hidden="true">↗</span></a></p>
  <p class="landing-penawaran-st"><b>Akses awal nonkomersial</b> · rencana terpandu kelas 3–6 SD,
  latihan manual kelas 1–2 SD; kelas 7–9 SMP menyusul. Pendaftaran tidak mengaktifkan paket atau
  pembayaran.</p>
</div>

<div class="landing-panggung-st">
  <span class="landing-coret-st" aria-hidden="true">✳</span>
  <p class="landing-catatan-kertas-st">Di balik jawaban,<br><b>ada cara berpikir.</b></p>
<div class="landing-demo-st">
  <div class="landing-demo-kepala-st"><span>Soal 4/15</span><span>Contoh</span></div>
  <p class="landing-demo-soal-st">Berapa hasil dari 345 + 128?</p>
  <div class="landing-demo-cara-st">  345
+ 128
─────
  463</div>
  <div class="landing-demo-hasil-st">
    <p class="landing-demo-label-st">Dugaan awal · perlu ditinjau</p>
    <div class="landing-kode-grup-st">
      <span class="landing-kode-st aktif">H · Salah hitung</span>
      <span class="landing-kode-st">K · Salah konsep</span>
      <span class="landing-kode-st">B · Salah baca</span>
    </div>
    <p class="landing-demo-catatan-st"><b>Ajak anak menjelaskan langkahnya.</b>
    Hasil yang tepat 473, bukan 463. Periksa bersama: 5 + 8 = 13,
    tulis 3 dan simpan 1 ke puluhan. Pastikan penyebabnya dari cara anak
    mengerjakan, bukan diagnosis dari jawaban akhir saja.</p>
  </div>
</div>
  <img class="landing-maskot-st" src="/aset/maskot-menunjuk-v3-240.png"
       width="240" height="240" alt="" aria-hidden="true">
  <p class="landing-demo-keterangan-st">Ilustrasi latihan · bukan data anak</p>
</div>
</section>

<section class="landing-manfaat-st" aria-labelledby="judul-manfaat">
  <h2 id="judul-manfaat">Kenali kebutuhan. Dampingi latihan. Cek pemahaman.</h2>
</section>

<section class="landing-kenali-st" id="cara-kerja" aria-labelledby="judul-kenali">
<div class="landing-bagian-kepala-st">
  <p class="landing-alis-st">BELAJAR DENGAN ARAH</p>
  <h2 id="judul-kenali">Tidak berhenti di nilai.<br>Ada langkah berikutnya.</h2>
  <p>Untuk orang tua, guru, dan pendamping les yang ingin menemani anak memahami caranya.</p>
</div>
<div class="landing-grid-st landing-info-st">
<section class="landing-kartu-st landing-untuk-st">
  <h3 class="landing-kartu-judul-st">
  <span class="landing-nomor-st" aria-hidden="true">01</span>Langkah belajar terpandu</h3>
  <div class="landing-kartu-isi-st">
  <p>Mulai dengan <b>latihan awal</b>, periksa hasil bersama, lalu ikuti
  satu langkah berikutnya yang ditampilkan Jagomat.</p>
  <p>Catatan awal pertama bisa didapat dalam <b>1–2 hari</b>. Beberapa latihan
  tetap dilakukan pada hari berbeda agar gambaran tidak diambil dari satu kejadian.</p>
  </div>
</section>

<section class="landing-kartu-st landing-cara-st">
  <h3 class="landing-kartu-judul-st">
  <span class="landing-nomor-st" aria-hidden="true">↗</span>Cara kerja</h3>
  <div class="landing-kartu-isi-st">
  <ol>
    <li>Mulai latihan awal dan biarkan anak menunjukkan caranya.</li>
    <li>Periksa hasil bersama setelah latihan selesai.</li>
    <li>Ikuti satu langkah berikutnya yang ditampilkan Jagomat.</li>
  </ol>
  <p>Latihan pertama berisi 15 soal dengan perkiraan sekitar 45 menit.
  Catatan awal dapat terlihat dalam 1–2 hari, bukan diagnosis atau kesimpulan akhir.</p>
  </div>
</section>

<section class="landing-kartu-st landing-topik-st">
  <h3 class="landing-kartu-judul-st">
  <span class="landing-nomor-st" aria-hidden="true">02</span>Peta penguasaan materi</h3>
  <div class="landing-kartu-isi-st">
  <p>Lihat materi yang menunjukkan pemahaman, masih dipelajari, belum
  dinilai, atau perlu dicek kembali. Jawaban benar saja belum cukup:
  anak juga perlu <b>bisa menjelaskan</b>.</p>
  <p>Peta mengikuti target materi pada konteks latihan internal {n} —
  bukan nilai rapor atau ukuran seluruh kurikulum.</p>
  </div>
</section>

<section class="landing-kartu-st landing-kompetisi-st">
  <h3 class="landing-kartu-judul-st">
  <span class="landing-nomor-st" aria-hidden="true">03</span>Latihan yang fleksibel</h3>
  <div class="landing-kartu-isi-st">
  <p><b>Latihan manual</b> tetap bisa dipilih tanpa menuntaskan latihan awal.
  Pilih materi; {n} mengatur angka dan model soalnya secara otomatis. Kerjakan
  di halaman murid atau cetak lembar latihan.</p>
  <p>Dari bilangan dan aritmetika hingga geometri, statistika,
  pengukuran, dan kombinatorik — untuk membangun fondasi dan berlatih
  pola soal bergaya OSN/SASMO.</p>
  </div>
</section>
</div>
</section>

<section class="landing-contoh-st" id="contoh" aria-labelledby="judul-contoh">
<div class="landing-bagian-kepala-st">
<p class="landing-alis-st">LEBIH DARI BENAR ATAU SALAH</p>
<h2 class="landing-contoh-judul-st" id="judul-contoh">Salahnya berbeda. Bantuannya juga.</h2>
<p class="landing-contoh-sub-st">Contoh tertulis — bukan data anak mana pun.
Penyebab diperiksa bersama anak sebelum menentukan bantuan.</p>
</div>
<div class="landing-grid-st">
<section class="landing-kartu-st">
  <div class="landing-contoh-kode-st">
  <span class="landing-contoh-dot-st" style="background:{T.STATUS_SALAH}"></span>
  K · Salah konsep</div>
  <div class="landing-kartu-isi-st">
  <p>2/3 + 3/4 dijawab <b>5/7</b>. Jika penjelasan anak menunjukkan
  pembilang dan penyebut dijumlahkan sendiri-sendiri, periksa konsep
  pecahannya.</p>
  <div class="landing-resep-st"><b>Dampingi:</b> gunakan gambar bagian
  yang sama besar, lanjutkan dengan contoh terbimbing, lalu cek
  pemahaman lewat soal berbeda.</div>
  </div>
</section>

<section class="landing-kartu-st">
  <div class="landing-contoh-kode-st">
  <span class="landing-contoh-dot-st" style="background:{T.STATUS_LEMAH}"></span>
  B · Salah baca soal</div>
  <div class="landing-kartu-isi-st">
  <p>Anak menghitung hal lain dari yang ditanyakan. Ajak ia
  menceritakan ulang soal untuk memeriksa pemahamannya.</p>
  <div class="landing-resep-st"><b>Dampingi:</b> tandai informasi
  penting dan yang ditanya. Minta anak mengucapkannya kembali
  sebelum memilih perhitungan.</div>
  </div>
</section>

<section class="landing-kartu-st">
  <div class="landing-contoh-kode-st">
  <span class="landing-contoh-dot-st" style="background:{T.STATUS_KUAT}"></span>
  H · Salah hitung</div>
  <div class="landing-kartu-isi-st">
  <p>Jika anak bisa menjelaskan konsep dan langkahnya, tetapi
  perhitungannya meleset, bantu periksa langkah yang keliru.</p>
  <div class="landing-resep-st"><b>Dampingi:</b> tulis langkah satu
  per satu, periksa ulang hasilnya, lalu coba mandiri. Tidak semua
  kesalahan hitung memerlukan materi baru.</div>
  </div>
</section>
</div>
</section>

<section class="landing-pilot-st" aria-labelledby="judul-pendamping-landing">
<div>
<p class="landing-alis-st">PENDAMPING AI</p>
<h2 class="landing-contoh-judul-st" id="judul-pendamping-landing">Teman belajar.</h2>
</div>
<p class="landing-contoh-sub-st">Butuh bantuan memahami materi atau
menyiapkan latihan? Pendamping membantu lewat percakapan, bila fitur
aktif dan kamu menyetujui penggunaan AI. Bukan penentu diagnosis atau
pengganti tinjauanmu; kamu tetap memilih dan memeriksa bantuannya.</p>
</section>

{_status_akses_awal()}

<section class="landing-faq-st" aria-labelledby="judul-faq">
<div class="landing-bagian-kepala-st">
<p class="landing-alis-st">SEBELUM MULAI</p>
<h2 class="landing-contoh-judul-st" id="judul-faq">Sering ditanya</h2>
</div>
<div class="landing-faq-daftar-st">
<details><summary>Siapa yang paling cocok memakai Jagomat?</summary>
<p>{n} ditujukan untuk orang tua yang mendampingi anak kelas 1–6 SD.
Pada akses awal, rencana terpandu tersedia untuk kelas 3–6 SD dan latihan manual untuk
kelas 1–2 SD; kelas 7–9 SMP menyusul. Guru atau pendamping les dapat menjadi pengguna tambahan. Kelas sekolah hanya
informasi profil, bukan ukuran kemampuan anak.</p></details>
<details><summary>Bagaimana memulai latihan pertama?</summary>
<p>Buat akun pendamping dan profil anak. Setelah mendaftar, Jagomat membuka
<b>Langkah berikutnya</b>: siapkan latihan awal, dampingi anak mengerjakan sekitar
45 menit, lalu periksa hasil bersama. Setelah dikonfirmasi, catatan awal dan
waktu kembali untuk latihan berikutnya akan ditampilkan.</p></details>
<details><summary>Anak mengerjakan di HP atau kertas?</summary>
<p>Keduanya bisa. Gunakan halaman murid, atau cetak lembar untuk dikerjakan
di kertas. Hasil kertas dapat dicatat oleh orang tua/guru. Jika pembacaan
foto dengan AI tersedia, hasil baca tetap perlu diperiksa.</p></details>
<details><summary>Apakah ini khusus olimpiade?</summary>
<p>Tidak. {n} membantu membangun fondasi matematika dan menyediakan cakupan
soal bergaya OSN/SASMO. Itu bukan pengganti seluruh pelajaran sekolah, ukuran
kemampuan global, atau janji prestasi kompetisi.</p></details>
<details><summary>Apakah paket atau pembayaran sudah aktif?</summary>
<p>Belum. Jago/Jago Pro sedang disiapkan. Akses saat ini bersifat nonkomersial;
pendaftaran tidak mengaktifkan paket, masa coba, promo, atau pembayaran.</p></details>
<details><summary>Bagaimana Jagomat memakai data dan AI?</summary>
<p>Data belajar disimpan di penyimpanan aplikasi pada server pengelola. Tidak
ada pelacak pihak ketiga selain Meta Pixel untuk pengunjung dari iklan Jagomat; pendaftaran meminta nomor
WhatsApp dan email orang tua, dan keduanya tidak tampil ke anak. Fitur AI memakai layanan AI pihak ketiga hanya pada alur yang
dijelaskan, hasilnya perlu pemeriksaan manusia, dan penggunaan foto memerlukan
izin orang tua/wali. Pendamping memerlukan persetujuan terpisah. Rinciannya
ada di <a href="/kebijakan-privasi">Kebijakan Privasi</a>.</p></details>
<details><summary>Lupa sandi bagaimana?</summary>
<p>Tidak ada reset via email. Anak minta ke orang tua/gurunya; orang tua
yang daftar sendiri memakai jalur dukungan. WhatsApp bukan bukti kepemilikan
akun; reset ditahan bila verifikasi independen tidak tersedia. Detailnya ada di
<a href="/lupa-sandi">Lupa sandi</a>.</p>
{_kontak_dukungan(dukungan, konteks="reset")}</details>
<details><summary>Bagaimana meminta penghapusan data keluarga?</summary>
<p>Mulai permintaan melalui jalur dukungan. Pesan awal tidak langsung menghapus
data. Pengelola memverifikasi pemohon secara independen, meninjau inventaris,
dan memberi tahu bagian yang dihapus, dianonimkan, atau wajib dipertahankan
sebagai bukti append-only.</p>
{_kontak_dukungan(dukungan, konteks="penghapusan")}</details>
</div>
</section>
</main>

<footer class="landing-footer-st"><div class="landing-footer-isi-st">
  <div><a href="/syarat-penggunaan">Syarat Penggunaan</a> · <a href="/kebijakan-privasi">Kebijakan Privasi</a>
  {_kontak_dukungan(dukungan, konteks="umum")}</div>
  <div>{n} — {tag}</div>
</div></footer>
"""
    return _halaman_publik_stitch(
        T.NAMA_PRODUK,
        isi,
        og={
            "judul": f"{T.NAMA_PRODUK} — {T.TAGLINE}",
            "deskripsi": (
                "Pendampingan matematika untuk memahami cara berpikir "
                "anak, meninjau hasil, dan menentukan langkah belajar berikutnya."
            ),
            "jalur": "/",
        },
        kelas_badan="landing-halaman-st",
    )
