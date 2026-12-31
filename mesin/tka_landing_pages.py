"""Markup `/tka`: halaman depan singkat, kuis 5 soal, dan hasilnya dalam satu halaman.

Renderer murni: tanpa DB, tanpa data keluarga/anak, tanpa form. Harga Mini Class hanya dari argumen
`harga_kelas` (harga aktif admin yang dibaca pemanggil); tidak ada atau tidak sah = butir Guru tidak tampil.
Semua soal, gambar, dan tautan dirender server; `tka_landing_browser` hanya membuka layar dan menilai kuis.
Tautan tryout dan daftar berupa `href` statis supaya `?dari=` yang ditambahkan server ikut terbawa.
"""
from __future__ import annotations

import html
import urllib.parse
from typing import Optional

import brand
import design_tokens as T
import funnel_pages as P
import landing
import paket_belajar_katalog as katalog
import tka_asal
import tka_kuis
from pesanan_transfer_pages import rupiah
from tka_landing_browser import SKRIP_TKA
from tka_landing_style import GAYA_TKA

JALUR = "/tka"
JALUR_TRYOUT = "/tka/tryout/1"
JUDUL = "Tryout TKA Matematika gratis kelas 6"
DESKRIPSI = ("Tryout TKA Matematika gratis untuk kelas 6: 30 soal, hasil per materi, "
             "dan bahan latihan sampai April.")
ALAMAT_WA = "https://wa.me/?text="
AJAKAN_WA = "Coba 5 soal TKA Matematika kelas 6 ini, sekitar 7 menit: "
PANJANG_OPSI_PENDEK = 10  # pilihan lebih pendek dari ini disusun dua kolom

MASKOT_MENUNJUK = "/aset/maskot-menunjuk-v3-240.png"
MASKOT_BERPIKIR = "/aset/maskot-berpikir-v3-240.png"
MASKOT_MERAYAKAN = "/aset/maskot-merayakan-v3-240.png"
MASKOT_MENYEMANGATI = "/aset/maskot-menyemangati-v4-240.png"
MASKOT_MEDALI = "/aset/maskot-medali-v4-240.png"

# Ilustrasi satu anak; sebaran 30 soal mengikuti tryout: (kelompok, benar, jumlah, didahulukan).
CONTOH_HASIL = (("Bilangan", 9, 11, False), ("Geometri dan pengukuran", 9, 17, True), ("Data", 2, 2, False))

TIGA_LANGKAH = (
    ("5 soal dulu", "Anak langsung tahu benar atau salah, lengkap dengan caranya."),
    ("Tryout 30 soal, dicicil", "Dibagi 3 bagian. Boleh dikerjakan beda hari."),
    ("Latih yang masih sulit", "Dengan ringkasan materi dan dua tryout lagi."),
)

TANGGAL = (
    ("Pendaftaran lewat sekolah", "6 Jan sampai 7 Feb"),
    ("Ujian", "5 sampai 8 April"),
    ("Pengumuman", "10 Mei 2027"),
)

FAQ_DATA = "Data apa yang disimpan?"
FAQ_GURU = "Kalau butuh ditemani Guru?"
FAQ = (
    ("Apakah harus daftar dulu?",
     "Tidak, 5 soal dan tryout 1 bisa langsung dikerjakan. Tryout berikutnya dan ringkasan perlu akun gratis."),
    ("Apakah ini soal resmi TKA?", "Bukan. Semua soal dibuat Jagomat."),
    ("Apakah TKA wajib dan menentukan kelulusan?",
     "Tidak wajib dan tidak menentukan kelulusan, menurut penjelasan Mendikdasmen. Hasilnya dapat menjadi salah "
     "satu pertimbangan jalur prestasi masuk SMP, dan aturannya berbeda di tiap daerah, jadi cek di daerah Bunda."),
    (FAQ_DATA,
     "Jawaban hanya ada di HP yang dipakai dan tidak dikirim ke Jagomat. Saat mendaftar, yang disimpan data yang "
     "Bunda isi (untuk anak cukup nama panggilan), rinciannya ada di "),
)

_PETUNJUK = {tka_kuis.JENIS_BANYAK: "Jawaban benar lebih dari satu.", tka_kuis.JENIS_BS: "Tandai setiap pernyataan."}
_KATA_AWAL = "Santai, tidak ada batas waktu."
_KATA_JENIS = {tka_kuis.JENIS_BANYAK: "Yang benar lebih dari satu, ya.",
               tka_kuis.JENIS_BS: "Tandai satu per satu, ya."}
_KATA_TERAKHIR = "Soal terakhir!"

_KALIMAT_BUKAN = ("Jagomat adalah layanan belajar matematika SD. Jagomat bukan penyelenggara TKA dan "
                  "tidak berafiliasi dengan Kemendikdasmen. Contoh soal dan tryout dibuat oleh Jagomat.")


def _e(teks: str) -> str:
    return html.escape(teks)


def _maskot(sumber: str, kelas: str, tambahan: str = "") -> str:
    return f'<img class="{kelas}" src="{sumber}" alt="" width="240" height="240"{tambahan}>'


def _tautan_wa() -> str:
    pesan = AJAKAN_WA + brand.URL_SITUS + JALUR + "?dari=wa"
    return ALAMAT_WA + urllib.parse.quote(pesan, safe="")


def _kolom(opsi: tuple) -> str:
    pendek = all(len(o) < PANJANG_OPSI_PENDEK for o in opsi)
    return "tka-opsi tka-dua-kolom" if pendek else "tka-opsi"


def _pilihan(teks: str, atribut: str) -> str:
    return f'<button type="button" class="tka-op" {atribut} aria-pressed="false">{_e(teks)}</button>'


def _kartu_depan() -> str:
    soal = tka_kuis.KUIS[0]
    opsi = "".join(_pilihan(o, f'data-tka-depan="{n}"') for n, o in enumerate(soal.opsi))
    return (
        '<div class="tka-kartu">'
        f'<p class="tka-info">Soal 1 dari {len(tka_kuis.KUIS)}</p>'
        f'<p class="tka-tanya" id="tka-tanya-depan">{_e(soal.tanya)}</p>'
        f'<div class="{_kolom(soal.opsi)}" role="group" aria-labelledby="tka-tanya-depan">{opsi}</div>'
        f'<noscript><p class="tka-kecil">Kuis ini butuh JavaScript. <a href="{JALUR_TRYOUT}" data-tka-tryout>'
        "Buka tryout 1</a></p></noscript></div>"
    )


def _pembuka() -> str:
    return f"""<section class="tka-buka" aria-labelledby="tka-judul">
<div class="tka-atas"><a class="tka-merek" href="/">{brand.mark("topbar")}<span>{T.NAMA_PRODUK}</span></a><a href="/masuk">Masuk</a></div>
<h1 id="tka-judul" tabindex="-1" data-tka-judul>“Bun, yang ini aku nggak ngerti.”</h1>
<p class="tka-sapa">Coba 5 soal TKA Matematika dulu, supaya Bunda tahu mau mulai dari mana.</p>
<div class="tka-panggung">{_maskot(MASKOT_MENUNJUK, "tka-maskot")}{_kartu_depan()}</div>
<p class="tka-janji">Sekitar 7 menit. Gratis, tanpa daftar.</p>
<a class="tka-wa" href="{_tautan_wa()}" target="_blank" rel="noopener">Anak sedang tidak ada? Kirim ke WhatsApp</a>
</section>"""


def _batang_contoh(nama: str, benar: int, jumlah: int, dulu: bool) -> str:
    kelas = "tka-rel tka-dulu" if dulu else "tka-rel"
    persen = round(benar / jumlah * 100)
    return (
        f'<div class="tka-batang"><div><span>{_e(nama)}</span><span>{benar} dari {jumlah}</span></div>'
        f'<svg class="{kelas}" aria-hidden="true"><rect width="{persen}%" height="100%" rx="8"/></svg></div>'
    )


def _contoh_hasil() -> str:
    batang = "".join(_batang_contoh(*k) for k in CONTOH_HASIL)
    dulu = next(nama for nama, _, _, didahulukan in CONTOH_HASIL if didahulukan)
    return f"""<section class="tka-bag">
<h2>Ini yang Bunda dapat setelah tryout</h2>
<p>Selain nilai, kelihatan materi mana yang perlu ditemani dulu.</p>
{batang}
<div class="tka-saran"><span>Mulai dari sini</span><b>{_e(dulu)}</b></div>
<p class="tka-kecil">Contoh ilustrasi, bukan hasil anak sungguhan.</p>
</section>"""


def _tiga_langkah() -> str:
    butir = "".join(f"<li><h3>{_e(j)}</h3><p>{_e(t)}</p></li>" for j, t in TIGA_LANGKAH)
    return f"""<section class="tka-bag tka-toska">
<h2>Pelan-pelan sampai April</h2>
<ol class="tka-langkah">{butir}</ol>
</section>"""


def _harga_mini(harga_kelas) -> Optional[int]:
    """Harga bulanan Mini Class yang sah, atau None. Harga paket lain tidak ikut menentukan."""
    nilai = harga_kelas.get(katalog.KODE_MINI) if isinstance(harga_kelas, dict) else None
    return nilai if type(nilai) is int and nilai > 0 else None


def _butir_tanya(tanya: str, jawab_html: str) -> str:
    return f"<details><summary>{_e(tanya)}</summary><p>{jawab_html}</p></details>"


def _tanya(harga_kelas) -> str:
    privasi = '<a href="/kebijakan-privasi">Kebijakan Privasi</a>.'
    butir = [_butir_tanya(t, _e(j) + (privasi if t == FAQ_DATA else "")) for t, j in FAQ]
    harga = _harga_mini(harga_kelas)
    if harga is not None:
        mini = katalog.paket_dengan_harga(katalog.KODE_MINI, harga)
        jawab = (f"Ada {mini.nama} {rupiah(mini.harga)} per bulan, paling banyak {mini.kuota} anak. "
                 "Ini pilihan, yang gratis tetap gratis.")
        butir.append(_butir_tanya(FAQ_GURU, _e(jawab)))
    return "".join(butir)


def _tanggal_dan_tanya(harga_kelas) -> str:
    baris = "".join(f"<div><span>{_e(apa)}</span><b>{_e(kapan)}</b></div>" for apa, kapan in TANGGAL)
    return f"""<section class="tka-bag">
<h2>Tanggal TKA SD/MI 2027</h2>
<div class="tka-tanggal">{baris}</div>
<p class="tka-kecil">Tanggal bisa berubah. Pastikan lagi ke sekolah.</p>
<div class="tka-tanya-jawab">{_tanya(harga_kelas)}</div>
<button type="button" class="tka-tombol" data-tka-coba>Coba 5 soal</button>
</section>"""


def _opsi_soal(nomor: int, soal) -> str:
    if soal.jenis != tka_kuis.JENIS_BS:
        isi = "".join(_pilihan(o, f'data-tka-pilih="{n}"') for n, o in enumerate(soal.opsi))
        return f'<div class="{_kolom(soal.opsi)}" role="group" aria-label="Pilihan jawaban">{isi}</div>'
    baris = []
    for n, teks in enumerate(soal.opsi):
        kenal = f"tka-nyata-{nomor}-{n}"
        tombol = "".join(_pilihan(label, f'data-tka-pilih="{n}" data-nilai="{nilai}"')
                         for label, nilai in (("Benar", 1), ("Salah", 0)))
        baris.append(f'<div class="tka-nyata" role="group" aria-labelledby="{kenal}">'
                     f'<p id="{kenal}">{_e(teks)}</p><div class="tka-opsi tka-dua-kolom">{tombol}</div></div>')
    return "".join(baris)


def _kartu_soal(nomor: int, soal) -> str:
    jumlah = len(tka_kuis.KUIS)
    kata = _KATA_JENIS.get(soal.jenis, _KATA_TERAKHIR if nomor == jumlah - 1 else _KATA_AWAL)
    kunci = ",".join(str(k) for k in soal.kunci)
    gambar = f'<div class="tka-gbr">{soal.gambar}</div>' if soal.gambar else ""
    petunjuk = periksa = ""
    if soal.jenis != tka_kuis.JENIS_PG:
        petunjuk = f'<p class="tka-petunjuk">{_e(_PETUNJUK[soal.jenis])}</p>'
        periksa = '<button type="button" class="tka-tombol tka-teal" data-tka-periksa disabled>Periksa</button>'
    return (
        f'<div class="tka-kartu" data-tka-soal data-jenis="{soal.jenis}" data-kunci="{kunci}" '
        f'data-materi="{_e(soal.materi)}" data-kata="{_e(kata)}" hidden>'
        f'<div class="tka-info"><span>{_e(soal.materi)}</span>'
        f'<h2 tabindex="-1" data-tka-judul>Soal {nomor + 1} dari {jumlah}</h2></div>'
        f'<p class="tka-tanya">{_e(soal.tanya)}</p>{gambar}{petunjuk}{_opsi_soal(nomor, soal)}{periksa}</div>'
    )


def _lembar(nomor: int, soal) -> str:
    """Lembar bawah: judulnya diisi skrip, langkahnya sudah ada dari server."""
    salah = f"Jawabannya {soal.opsi[soal.kunci[0]]}" if soal.jenis == tka_kuis.JENIS_PG else "Belum tepat"
    langkah = "".join(f"<div><dt>{_e(k)}</dt><dd>{_e(h)}</dd></div>" for k, h in soal.langkah)
    label = "Lihat hasil" if nomor == len(tka_kuis.KUIS) - 1 else "Lanjut"
    return (
        f'<div class="tka-lembar" data-tka-lembar data-salah="{_e(salah)}" hidden>'
        f"<h3 data-tka-kabar></h3><dl>{langkah}</dl>"
        f'<button type="button" class="tka-tombol tka-teal" data-tka-lanjut>{label}</button></div>'
    )


def _layar_kuis() -> str:
    jumlah = len(tka_kuis.KUIS)
    ruas = "<i data-tka-ruas></i>" * jumlah
    kartu = "".join(_kartu_soal(n, s) for n, s in enumerate(tka_kuis.KUIS))
    lembar = "".join(_lembar(n, s) for n, s in enumerate(tka_kuis.KUIS))
    rupa = (
        _maskot(MASKOT_BERPIKIR, "tka-rupa", ' data-tka-rupa="pikir" loading="lazy"')
        + _maskot(MASKOT_MERAYAKAN, "tka-rupa tka-lompat", ' data-tka-rupa="hore" loading="lazy" hidden')
        + _maskot(MASKOT_MENYEMANGATI, "tka-rupa tka-lompat", ' data-tka-rupa="ayo" loading="lazy" hidden')
    )
    return f"""<section class="tka-main" id="tka-kuis" aria-label="Kuis 5 soal" hidden>
<div class="tka-isi-kuis">
<div class="tka-maju"><button type="button" data-tka-keluar aria-label="Keluar ke halaman depan">✕</button>
<div class="tka-ruas" role="img" aria-label="Soal 1 dari {jumlah}" data-tka-kemajuan>{ruas}</div></div>
<div class="tka-bicara">{rupa}<p class="tka-balon" data-tka-balon>{_e(_KATA_AWAL)}</p></div>
{kartu}
</div>
<div class="tka-bawah" role="status">{lembar}</div>
</section>"""


def _ajakan_daftar() -> str:
    return (
        '<div class="tka-ajak"><h3>Simpan bahan TKA-nya</h3>'
        "<p>Tryout 2 dan 3, 4 ringkasan materi, dan panduan untuk Bunda. Gratis.</p>"
        f'<a class="tka-tombol" href="{tka_asal.tandai("/daftar")}">Daftar gratis</a></div>'
    )


def _layar_hasil() -> str:
    jumlah = len(tka_kuis.KUIS)
    daftar = "".join(
        f'<li><span>{_e(s.materi)}</span><span class="tka-cap" data-tka-cap></span></li>' for s in tka_kuis.KUIS)
    rupa = (
        _maskot(MASKOT_MEDALI, "tka-piala", ' data-tka-rupa="medali" loading="lazy"')
        + _maskot(MASKOT_MENYEMANGATI, "tka-piala", ' data-tka-rupa="ayo" loading="lazy" hidden')
    )
    kertas = "<i></i>" * 16
    return f"""<section id="tka-hasil" aria-labelledby="tka-skor" hidden>
<div class="tka-puncak"><div class="tka-kertas" aria-hidden="true" data-tka-kertas>{kertas}</div>
{rupa}<h2 class="tka-skor" id="tka-skor" tabindex="-1" data-tka-judul data-tka-skor>0 dari {jumlah}</h2>
<p class="tka-pujian" data-tka-pujian></p></div>
<div class="tka-bag">
<div class="tka-saran"><span data-tka-saran-label>Bisa dilatih dulu</span><b data-tka-saran></b></div>
<ul class="tka-daftar-materi">{daftar}</ul>
<p class="tka-kecil">Baru 5 soal, jadi anggap ini gambaran awal.</p>
<a class="tka-tombol tka-teal" href="{JALUR_TRYOUT}" data-tka-tryout>Lanjut ke tryout, 10 soal dulu</a>
{_ajakan_daftar()}
<button type="button" class="tka-teks" data-tka-ulang>Ulangi 5 soal</button>
</div>
</section>"""


def _isi(dukungan, harga_kelas) -> str:
    return f"""<div class="tka-halaman" data-layar="depan">
<a class="landing-lewati-st" href="#konten">Lewati ke konten</a>
<main id="konten" tabindex="-1">
<div id="tka-depan">
{_pembuka()}
{_contoh_hasil()}
{_tiga_langkah()}
{_tanggal_dan_tanya(harga_kelas)}
</div>
{_layar_kuis()}
{_layar_hasil()}
</main>
<div class="tka-kaki">{P._footer(dukungan)}
<p class="tka-bukan">{_e(_KALIMAT_BUKAN)}</p></div>
</div>
<script>{SKRIP_TKA}</script>"""


def halaman(dukungan, harga_kelas) -> bytes:
    """Halaman `/tka`. `harga_kelas` = {kode paket: harga bulanan aktif} atau None."""
    og = {"judul": JUDUL, "deskripsi": DESKRIPSI, "jalur": JALUR}
    return landing._halaman_publik_stitch(
        JUDUL, _isi(dukungan, harga_kelas), og, kelas_badan="tka-badan", css_tambahan=GAYA_TKA,
    )
