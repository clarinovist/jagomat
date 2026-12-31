"""Markup landing `/tka` (Tryout TKA Matematika kelas 6); desain dan teks disetujui Pemilik 30 Des 2026.

Renderer murni: tanpa DB, tanpa data keluarga/anak, tanpa form. Harga kelas hanya dari argumen
`harga_kelas` (harga aktif admin yang dibaca pemanggil); tidak lengkap = seluruh bagian kelas tidak tampil.
Semua tombol tryout menuju `/tka/tryout/1` sebagai `href` statis; isi dan tombol berguna tanpa JS. Kuis 3 soal
(`tka_landing_browser`) adalah peningkatan dan bukan bagian dari soal tryout.
"""
from __future__ import annotations

import html
import json
import math

import brand
import design_tokens as T
import funnel_landing_pages as FL
import funnel_pages as P
import landing
import paket_belajar_katalog as katalog
from pesanan_transfer_pages import rupiah
from tka_landing_browser import SKRIP_TKA
from tka_landing_style import GAYA_TKA

JALUR = "/tka"
JALUR_TRYOUT = "/tka/tryout/1"
JUDUL = "Tryout TKA Matematika gratis kelas 6"
DESKRIPSI = ("Tryout TKA Matematika gratis untuk kelas 6: 30 soal, hasil per materi, "
             "dan bahan latihan sampai April.")
COPY_TOMBOL = "Mulai tryout gratis"
MASKOT_MENUNJUK = "/aset/maskot-menunjuk-v3-240.png"
MASKOT_MEMBACA = "/aset/maskot-membaca-v3-240.png"
MASKOT_SEMANGAT = "/aset/maskot-semangat-v4-240.png"

KUIS = (
    {"materi": "Persen", "jenis": "radio", "petunjuk": "Pilih satu jawaban.",
     "tanya": "Harga sebuah tas Rp150.000. Toko memberi potongan 20%. Berapa yang harus dibayar?",
     "opsi": ("Rp30.000", "Rp120.000", "Rp130.000", "Rp148.000"), "kunci": (1,),
     "bahas": "20% dari Rp150.000 adalah Rp30.000. Yang dibayar Rp150.000 − Rp30.000 = Rp120.000."},
    {"materi": "Pecahan senilai", "jenis": "checkbox", "petunjuk": "Jawaban benar lebih dari satu.",
     "tanya": "Mana saja yang nilainya sama dengan ¾?",
     "opsi": ("0,75", "34%", "6/8", "75%"), "kunci": (0, 2, 3),
     "bahas": "¾ = 6/8 = 0,75 = 75%. Angka 34% hanya mirip karena memakai 3 dan 4."},
    {"materi": "Membaca data", "jenis": "bs", "petunjuk": "Tandai setiap pernyataan.",
     "tanya": "Diagram buku yang dipinjam dari perpustakaan. Benar atau salah?",
     "data": (("Sen", 12), ("Sel", 18), ("Rab", 9), ("Kam", 21)),
     "opsi": ("Rata-ratanya 15 buku sehari", "Pinjaman Selasa dua kali Senin",
              "Kamis lebih banyak 12 buku dari Rabu"),
     "kunci": (1, 0, 1),
     "bahas": "Jumlahnya 60 buku, dibagi 4 hari = 15. Dua kali Senin adalah 24, sedangkan Selasa 18. "
              "Kamis dikurangi Rabu: 21 − 9 = 12."},
)

CERITA = (
    "Anak menatap soal pecahan yang sama sejak tadi. Kemarin bisa, malam ini lupa lagi.",
    "Bunda menjelaskan sekali lagi. Suara mulai naik sedikit, lalu Bunda menyesal.",
    "Anak akhirnya tidur. Bunda masih memikirkan besok harus mengajari yang mana.",
)

# Ilustrasi dua anak; sebaran 30 soal mengikuti tryout: Bilangan 11, Geometri dan pengukuran 17, Data 2.
# (nama, ((kelompok, benar, jumlah, didahulukan), ...), saran)
ANAK = (
    ("Anak pertama",
     (("Bilangan", 4, 11, True), ("Geometri dan pengukuran", 13, 17, False), ("Data", 1, 2, False)),
     "Mulai dari bilangan: pecahan, desimal, dan persen."),
    ("Anak kedua",
     (("Bilangan", 10, 11, False), ("Geometri dan pengukuran", 6, 17, True), ("Data", 2, 2, False)),
     "Mulai dari geometri: keliling, luas, dan volume."),
)

ISI_PAKET = (
    ("30", "Soal tryout dengan hasil per materi",
     "Bentuk soalnya beragam seperti contoh di atas. Hasil dan pembahasannya keluar begitu anak selesai."),
    ("2", "Tryout lagi untuk latihan",
     "Masing-masing 30 soal dengan pembahasan. Guru mengerjakan ulang setiap soal tanpa melihat kunci "
     "sebelum tryout dibagikan."),
    ("4", "Lembar ringkasan materi tersulit",
     "Satu lembar untuk satu kelompok materi, dengan contoh soal yang dikerjakan langkah demi langkah."),
    ("1", "Halaman panduan untuk orang tua",
     "Cara menemani anak belajar tanpa berakhir saling kesal, termasuk saat ia salah terus di materi "
     "yang sama."),
)

CARA = (
    ("Anak mengerjakan tryout", "Kerjakan 30 soal di HP. Kalau terputus, lanjutkan lagi di HP yang sama."),
    ("Lihat hasil per materi", "Terlihat mana yang sudah lancar dan mana yang perlu ditemani dulu."),
    ("Daftar untuk melanjutkan",
     "Buat akun gratis untuk mengambil 2 tryout berikutnya, lembar ringkasan, dan panduan orang tua."),
)

AGENDA = (
    ("6 Jan sampai 7 Feb", "Pendaftaran",
     "Tanyakan pendaftarannya ke sekolah. Di rumah, kerjakan tryout 1 dan pilih dua materi pertama."),
    ("1 sampai 4 Feb", "Simulasi",
     "Anak mengenal cara menjawab di komputer. Di rumah, lanjutkan melatih dua materi pilihan."),
    ("22 sampai 25 Feb", "Gladi bersih",
     "Kerjakan tryout 2, lalu lihat apakah materi yang dilatih sudah lebih lancar."),
    ("5 sampai 8 April", "Ujian TKA",
     "Tryout 3 selesai di bulan Maret. Pekan ujian cukup mengulang ringkasan dan tidur cukup."),
    ("Mei 2027", "Pengumuman hasil",
     "Hasilnya bisa menjadi salah satu pertimbangan jalur prestasi masuk SMP. Aturannya mengikuti daerah."),
)

FAQ_DATA = "Data apa yang disimpan?"
FAQ = (
    ("Apakah TKA wajib dan menentukan kelulusan?",
     "Tidak wajib dan tidak menentukan kelulusan, menurut penjelasan Mendikdasmen. Hasilnya dapat "
     "menjadi salah satu pertimbangan jalur prestasi masuk SMP. Tiap daerah punya aturan sendiri, jadi "
     "cek ketentuan penerimaan murid baru di daerah Bunda."),
    ("Simulasi resmi juga gratis. Kenapa pakai Jagomat?",
     "Pakai keduanya. Simulasi resmi membuat anak terbiasa dengan tampilan ujian. Jagomat membantu Bunda "
     "melihat materi mana yang perlu dilatih dulu dan memberi bahan latihannya."),
    ("Apakah ini soal resmi TKA?",
     "Bukan. Semua soal dibuat Jagomat dengan jumlah soal dan waktu yang sama dengan informasi TKA SD "
     "2027 di media, yaitu 30 soal untuk 75 menit."),
    ("Apakah harus daftar dulu?",
     "Tidak untuk tryout pertama. Bunda baru membuat akun kalau ingin mengambil tryout berikutnya dan "
     "ringkasannya."),
    ("Bagaimana dengan Bahasa Indonesia?",
     "TKA SD menguji Matematika dan Bahasa Indonesia. Tryout ini hanya untuk Matematika."),
    ("Anak saya sudah ikut les. Masih berguna?",
     "Ya. Tunjukkan hasilnya ke guru les supaya latihan berikutnya langsung ke materi yang masih sulit."),
    ("Apakah nilai TKA anak pasti naik?",
     "Kami tidak bisa menjaminnya. Tryout ini membantu latihan anak lebih tepat sasaran. Hasilnya hanya "
     "membaca soal yang dikerjakan, jadi materi di luar itu belum terlihat."),
    (FAQ_DATA,
     "Jawaban tryout hanya tersimpan di HP yang dipakai dan tidak dikirim ke Jagomat. Saat mendaftar, "
     "yang disimpan adalah data yang Bunda isi. Cukup tulis nama panggilan anak. Rinciannya ada di "),
)

_KALIMAT_BUKAN = ("Jagomat adalah layanan belajar matematika SD. Jagomat bukan penyelenggara TKA dan "
                  "tidak berafiliasi dengan Kemendikdasmen. Contoh soal dan tryout dibuat oleh Jagomat.")


def _e(teks: str) -> str:
    return html.escape(teks)


def _tombol() -> str:
    return f'<a class="tka-tombol" href="{JALUR_TRYOUT}" data-tka-tryout>{_e(COPY_TOMBOL)}</a>'


def _kuis_cadangan() -> str:
    """Isi kartu kuis sebelum (atau tanpa) JS: contoh soal pertama dan pintu ke tryout."""
    soal = KUIS[0]
    opsi = "".join(f"<li>{_e(o)}</li>" for o in soal["opsi"])
    return (
        '<div class="tka-kepala"><span>Contoh soal</span></div>'
        f'<p class="tka-soal">{_e(soal["tanya"])}</p>'
        f'<p class="tka-petunjuk">{_e(soal["petunjuk"])}</p><ul class="tka-contoh">{opsi}</ul>'
        f'<div class="tka-bawah"><a class="tka-tombol" href="{JALUR_TRYOUT}">{_e(COPY_TOMBOL)}</a></div>'
    )


def _pembuka() -> str:
    return f"""<section class="tka-buka" id="tka-buka" aria-labelledby="tka-judul">
<div class="tka-atas"><a class="tka-merek" href="/">{brand.mark("topbar")}<span>{T.NAMA_PRODUK}</span></a><a href="/masuk">Masuk</a></div>
<div class="tka-kata">
<h1 id="tka-judul">“Bun, yang ini aku nggak ngerti.”</h1>
<p class="tka-sapa">TKA kelas 6 tinggal April. Bunda ingin membantu, tapi mulainya dari mana?</p>
<p class="tka-lanjutan">Mulai dari tryout TKA Matematika gratis. Begitu anak selesai, Bunda langsung tahu materi mana yang perlu dilatih dulu.</p>
{_tombol()}
<p class="tka-kecil">30 soal untuk 75 menit, dikerjakan di HP. Untuk kelas 6 SD/MI.</p>
</div>
<div class="tka-coba"><div class="tka-wadah-kuis">
<img class="tka-maskot" src="{MASKOT_MENUNJUK}" alt="" width="176" height="176">
<div class="tka-lembar" id="tka-lembar" aria-live="polite">{_kuis_cadangan()}</div>
</div></div>
</section>"""


def _adegan_kamar() -> str:
    return f"""<div class="tka-kamar"><svg viewBox="0 0 460 420" aria-hidden="true">
<defs><linearGradient id="tka-cahaya" x1="0" y1="0" x2="0" y2="1"><stop offset="0" class="tka-sorot-atas"/><stop offset="1" class="tka-sorot-bawah"/></linearGradient></defs>
<rect class="tka-dinding" width="460" height="420" rx="22"/><rect class="tka-jendela" x="34" y="34" width="132" height="150" rx="8"/>
<circle class="tka-bulan" cx="118" cy="82" r="24"/><circle class="tka-jendela" cx="108" cy="76" r="21"/>
<circle class="tka-bintang" cx="62" cy="70" r="2.5"/><circle class="tka-bintang" cx="76" cy="132" r="2.5"/><circle class="tka-bintang" cx="138" cy="148" r="2"/>
<path class="tka-kusen" d="M100 34v150M34 109h132"/><rect class="tka-ambang" x="26" y="180" width="148" height="12" rx="4"/>
<path fill="url(#tka-cahaya)" d="M318 132 L120 352 H452 L384 132Z"/>
<rect class="tka-meja" y="352" width="460" height="68"/><rect class="tka-meja-tepi" y="352" width="460" height="10"/>
<path class="tka-meja-bawah" d="M0 420h460v-22a22 22 0 0 1-22 22H22A22 22 0 0 1 0 398z"/>
<path class="tka-lampu-tiang" d="M404 352V170L352 112"/><path class="tka-lampu-kap" d="M312 134l24-46a14 14 0 0 1 19-6l26 14a14 14 0 0 1 6 19l-4 19z"/>
<rect class="tka-lampu-alas" x="370" y="342" width="68" height="12" rx="6"/>
<g transform="translate(318 316)"><path class="tka-buku-bawah" d="M-6 36h52v-9H-6z"/><path class="tka-buku-atas" d="M-2 27h44v-9H-2z"/></g>
</svg><img src="{MASKOT_MEMBACA}" alt="" width="220" height="220" loading="lazy"></div>"""


def _malam() -> str:
    butir = "".join(f"<li>{_e(t)}</li>" for t in CERITA)
    return f"""<section class="tka-pita tka-malam">
<div><h2>Jam delapan malam, buku masih terbuka</h2>
<ul>{butir}</ul>
<p class="tka-peluk">Kalau malam seperti itu pernah terjadi di rumah, tidak apa-apa. Anak sudah berusaha, Bunda juga. Kalian hanya butuh tahu bagian mana yang didahulukan.</p></div>
{_adegan_kamar()}
</section>"""


def _baris_kelompok(nama: str, benar: int, jumlah: int, dulu: bool) -> str:
    kelas = "tka-rel tka-dulu" if dulu else "tka-rel"
    persen = round(benar / jumlah * 100)
    return (
        f'<div class="tka-baris"><div><span>{_e(nama)}</span><span>{benar} dari {jumlah}</span></div>'
        f'<svg class="{kelas}" aria-hidden="true"><rect width="{persen}%" height="100%"/></svg></div>'
    )


def _kartu_anak(nama: str, kelompok: tuple, saran: str) -> str:
    benar = sum(k[1] for k in kelompok)
    jumlah = sum(k[2] for k in kelompok)
    baris = "".join(_baris_kelompok(*k) for k in kelompok)
    return (
        f'<article class="tka-anak"><header><h3>{_e(nama)}</h3><strong>{benar} dari {jumlah}</strong></header>'
        f'{baris}<p class="tka-mulai">{_e(saran)}</p></article>'
    )


def _dua_anak() -> str:
    kartu = "".join(_kartu_anak(*a) for a in ANAK)
    return f"""<section class="tka-pita">
<h2>Dua anak sama-sama benar 18 dari 30. Yang perlu dilatih berbeda.</h2>
<p class="tka-antar">Kalau hanya melihat skor, keduanya akan disuruh mengulang semuanya. Setelah dilihat per materi, masing-masing cukup mulai dari satu bagian.</p>
<div class="tka-dua">{kartu}</div>
<p class="tka-kecil">Contoh ilustrasi, bukan hasil anak sungguhan.</p>
</section>"""


def _paket() -> str:
    butir = "".join(
        f"<li><strong>{_e(n)}</strong><div><h3>{_e(j)}</h3><p>{_e(t)}</p></div></li>"
        for n, j, t in ISI_PAKET
    )
    return f"""<section class="tka-pita tka-paket">
<div><h2>Yang menemani Bunda dan anak sampai April</h2><p class="tka-nol">Rp0</p>
<p class="tka-antar">Tryout pertama langsung dikerjakan di HP. Sisanya untuk berlatih setelah Bunda tahu materi yang perlu didahulukan.</p>
{_tombol()}</div>
<ul class="tka-daftar-isi">{butir}</ul>
</section>"""


def _cara() -> str:
    butir = "".join(f"<li><h3>{_e(j)}</h3><p>{_e(t)}</p></li>" for j, t in CARA)
    return f"""<section class="tka-pita">
<h2>Bunda bisa mulai hari ini</h2>
<ol class="tka-cara">{butir}</ol>
</section>"""


def _garis_ombak() -> str:
    """Garis yang makin tenang ke kanan; dihitung di server supaya tampil tanpa JS."""
    titik = []
    for x in range(12, 1195, 6):
        reda = max(0.0, 1 - x / 900)
        titik.append(f"L{x} {37 - math.sin(x / 34) * 28 * reda:.1f}")
    return "M6 37 " + " ".join(titik)


def _agenda() -> str:
    butir = "".join(
        f"<li><time>{_e(w)}</time><b>{_e(j)}</b><p>{_e(t)}</p></li>" for w, j, t in AGENDA
    )
    return f"""<section class="tka-pita tka-kal">
<h2>Dari pendaftaran sampai ujian ada sekitar 12 minggu</h2>
<p class="tka-antar">Cukup untuk melatih satu atau dua materi setiap minggu. Ini tanggal penting TKA SD/MI 2027 dan yang bisa dilakukan di rumah.</p>
<svg class="tka-ombak" viewBox="0 0 1200 74" preserveAspectRatio="none" aria-hidden="true"><path vector-effect="non-scaling-stroke" d="{_garis_ombak()}"/></svg>
<ol class="tka-jalur">{butir}</ol>
<p class="tka-kecil">Jadwal dari paparan Kemendikdasmen yang dikutip media pada November 2026. Tanggal bisa berubah, jadi ikuti informasi dari sekolah.</p>
</section>"""


def _kartu_kelas(paket, butir: tuple) -> str:
    per_pertemuan, sisa = divmod(paket.harga, paket.pertemuan)
    setara = "setara sekitar" if sisa else "setara"
    daftar = "".join(f"<li>{_e(b)}</li>" for b in butir)
    return (
        f'<article><h3>{_e(paket.nama)}</h3><p class="tka-rp">{_e(rupiah(paket.harga))}</p>'
        f"<small>per bulan, {setara} {_e(rupiah(per_pertemuan))} per pertemuan</small>"
        f"<ul>{daftar}</ul></article>"
    )


def _harga(harga_kelas) -> str:
    """Bagian kelas; string kosong bila harga aktif tidak lengkap."""
    if not FL._harga_kelas_sah(harga_kelas):
        return ""
    mini, private = (katalog.paket_dengan_harga(kode, harga_kelas[kode]) for kode in FL.KODE_KELAS_TAMPIL)
    jadwal = "{0.pertemuan} pertemuan, masing-masing {0.menit} menit"
    kartu = _kartu_kelas(mini, (
        f"Paling banyak {mini.kuota} anak", jadwal.format(mini), "Online lewat Zoom atau Google Meet",
    )) + _kartu_kelas(private, ("Satu anak dengan satu Guru", jadwal.format(private), "Online"))
    return f"""<section class="tka-pita tka-harga">
<h2>Kalau anak lebih nyaman ditemani Guru</h2>
<p class="tka-antar">Semua yang gratis bisa dipakai sendiri di rumah. Kelas ini pilihan untuk anak yang butuh teman belajar.</p>
<div class="tka-tangga">{kartu}</div>
<p class="tka-kecil">Biaya kelas tidak dapat dikembalikan. Bunda bisa pindah dari Mini Class ke Private dengan membayar biaya Private penuh.</p>
</section>"""


def _butir_tanya(nomor: int, tanya: str, jawab: str) -> str:
    isi = _e(jawab)
    if tanya == FAQ_DATA:
        isi += '<a href="/kebijakan-privasi">Kebijakan Privasi</a>.'
    buka = " open" if nomor == 0 else ""
    return f"<details{buka}><summary>{_e(tanya)}</summary><p>{isi}</p></details>"


def _tanya() -> str:
    butir = "".join(_butir_tanya(n, t, j) for n, (t, j) in enumerate(FAQ))
    return f"""<section class="tka-pita tka-tanya">
<h2>Yang biasanya ditanyakan Bunda</h2>
<div>{butir}</div>
</section>"""


def _penutup() -> str:
    return f"""<section class="tka-pita tka-tutup" id="tka-tutup">
<div><h2>“Bun, yang ini aku bisa.”</h2><p>Kami tidak bisa menjanjikan nilai TKA anak. Yang bisa dimulai hari ini adalah satu materi yang tadinya membuat ia bingung, ditemani sampai ia sendiri yang bilang begitu.</p>
{_tombol()}<p class="tka-kecil">Tanpa daftar dan tanpa kewajiban membeli.</p></div>
<img src="{MASKOT_SEMANGAT}" alt="" width="260" height="260" loading="lazy">
</section>"""


def _data_kuis() -> str:
    """Soal kuis sebagai blok data; tanda "<" di-escape JSON supaya tidak bisa menutup blok."""
    escape_kurung = chr(92) + "u003c"
    teks = json.dumps(KUIS, ensure_ascii=False).replace("<", escape_kurung)
    return f'<script type="application/json" id="tka-kuis">{teks}</script>'


def _isi(dukungan, harga_kelas) -> str:
    return f"""<div class="tka-halaman">
<a class="landing-lewati-st" href="#konten">Lewati ke konten</a>
<main id="konten" tabindex="-1">
{_pembuka()}
{_malam()}
{_dua_anak()}
{_paket()}
{_cara()}
{_agenda()}
{_harga(harga_kelas)}
{_tanya()}
{_penutup()}
</main>
<div class="tka-kaki">{P._footer(dukungan)}
<p class="tka-bukan">{_e(_KALIMAT_BUKAN)}</p></div>
<div class="tka-lekat">{_tombol()}</div>
</div>
{_data_kuis()}
<script>{SKRIP_TKA}</script>"""


def halaman(dukungan, harga_kelas) -> bytes:
    """Halaman `/tka`. `harga_kelas` = {kode paket: harga bulanan aktif} atau None."""
    og = {"judul": JUDUL, "deskripsi": DESKRIPSI, "jalur": JALUR}
    return landing._halaman_publik_stitch(
        JUDUL, _isi(dukungan, harga_kelas), og, kelas_badan="tka-badan", css_tambahan=GAYA_TKA,
    )
