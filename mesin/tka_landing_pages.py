"""Markup `/tka`: halaman depan untuk orang tua, kuis 5 soal, dan hasilnya dalam satu halaman.

Tombol utama halaman depan ialah daftar (keputusan Pemilik 31 Des 2026); kuis hanya tautan kecil untuk anak.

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
import tka_mapel
import tka_soal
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
JANGKAR_KUIS = "#kuis"  # skrip langsung membuka kuis, karena tautan ini untuk anak
PANJANG_OPSI_PENDEK = 10  # pilihan lebih pendek dari ini disusun dua kolom

MASKOT_MENUNJUK = "/aset/maskot-menunjuk-v3-240.png"
MASKOT_BERPIKIR = "/aset/maskot-berpikir-v3-240.png"
MASKOT_MERAYAKAN = "/aset/maskot-merayakan-v3-240.png"
MASKOT_MENYEMANGATI = "/aset/maskot-menyemangati-v4-240.png"
MASKOT_MEDALI = "/aset/maskot-medali-v4-240.png"

# Ilustrasi satu anak; sebaran 30 soal mengikuti tryout: (kelompok, benar, jumlah, didahulukan, bahan ringkasannya).
CONTOH_HASIL = (
    ("Bilangan", 9, 11, False, "Pecahan dan persen"),
    ("Geometri dan pengukuran", 9, 17, True, "Keliling, luas, satuan, volume"),
    ("Data", 2, 2, False, "Membaca data"),
)

TIGA_LANGKAH = ("Bunda daftar gratis", "Anak coba 10 soal dulu", "Latih yang masih sulit")

YANG_DIDAPAT = (("3", "tryout"), ("4", "ringkasan"), ("1", "panduan Bunda"))

TANGGAL = (
    ("Pendaftaran lewat sekolah", "6 Jan sampai 7 Feb"),
    ("Ujian", "5 sampai 8 April"),
    ("Pengumuman", "10 Mei 2027"),
)

FAQ_DATA = "Data apa yang disimpan?"
FAQ_GURU = "Kalau butuh ditemani Guru?"
FAQ = (
    ("Apakah harus daftar dulu?",
     "Tidak harus. 5 soal dan tryout 1 bisa dicoba tanpa daftar. Tryout 2 dan 3, ringkasan, dan panduan perlu akun gratis."),
    ("Apakah ini soal resmi TKA?", "Bukan. Semua soal dibuat Jagomat."),
    ("Apakah TKA wajib dan menentukan kelulusan?",
     "Tidak wajib dan tidak menentukan kelulusan, menurut penjelasan Mendikdasmen. Hasilnya dapat menjadi salah "
     "satu pertimbangan jalur prestasi masuk SMP, dan aturannya berbeda di tiap daerah, jadi cek di daerah Bunda."),
    (FAQ_DATA,
     "Jawaban hanya ada di perangkat yang dipakai dan tidak dikirim ke Jagomat. Saat mendaftar, yang disimpan data yang "
     "Bunda isi (untuk anak cukup nama panggilan), rinciannya ada di "),
)

_PETUNJUK = {tka_kuis.JENIS_BANYAK: "Jawaban benar lebih dari satu.", tka_kuis.JENIS_BS: "Tandai setiap pernyataan."}
_KATA_AWAL = "Santai, tidak ada batas waktu."
_KATA_JENIS = {tka_kuis.JENIS_BANYAK: "Yang benar lebih dari satu, ya.",
               tka_kuis.JENIS_BS: "Tandai satu per satu, ya."}
_KATA_TERAKHIR = "Soal terakhir!"

_KALIMAT_BUKAN = (f"Jagomat adalah layanan belajar matematika SD. {tka_soal.BUKAN_PENYELENGGARA} "
                  "Contoh soal dan tryout dibuat oleh Jagomat.")


def _e(teks: str) -> str:
    return html.escape(teks)


def _maskot(sumber: str, kelas: str, tambahan: str = "") -> str:
    return f'<img class="{kelas}" src="{sumber}" alt="" width="240" height="240"{tambahan}>'


def _tautan_wa() -> str:
    pesan = AJAKAN_WA + brand.URL_SITUS + JALUR + "?dari=wa" + JANGKAR_KUIS
    return ALAMAT_WA + urllib.parse.quote(pesan, safe="")


def _kolom(opsi: tuple) -> str:
    pendek = all(len(o) < PANJANG_OPSI_PENDEK for o in opsi)
    return "tka-opsi tka-dua-kolom" if pendek else "tka-opsi"


def _pilihan(teks: str, atribut: str) -> str:
    """Sesudah dinilai, skrip mengisi keterangan (misalnya "Terlewat") di bawah teks pilihan."""
    return (f'<button type="button" class="tka-op" {atribut} aria-pressed="false">'
            f"<span>{_e(teks)}</span><small data-tka-tanda></small></button>")


def _tombol_daftar() -> str:
    return f'<a class="tka-tombol" href="{tka_asal.tandai("/daftar")}" data-tka-daftar>Daftar gratis</a>'


def _tautan_kuis() -> str:
    jumlah = len(tka_kuis.KUIS)
    return (
        f'<button type="button" class="tka-teks" data-tka-coba>Mau anak coba dulu? {jumlah} soal, tanpa daftar</button>'
        f'<noscript><p class="tka-kecil"><a href="{JALUR_TRYOUT}" data-tka-tryout>Buka tryout 1 tanpa daftar</a></p></noscript>'
    )


def _pintu_bindo() -> str:
    """Tautan ke tryout 1 Bahasa Indonesia; kosong selama belum tayang."""
    mapel = tka_mapel.BAHASA_INDONESIA
    if not mapel.terbuka():
        return ""
    # style di tempat (bukan di stylesheet) supaya halaman saat tertutup tidak berubah sama sekali
    return (f'\n<a class="tka-teks" style="box-sizing:border-box;text-align:center" href="{mapel.alamat_tryout(1)}">'
            f"Tryout {mapel.nama}, {mapel.bagian[0]} soal dulu juga boleh</a>")


def _pembuka() -> str:
    """Layar pertama: ajakan untuk orang tua, disambung contoh hasil anak."""
    return f"""<section class="tka-buka" aria-labelledby="tka-judul">
<div class="tka-atas"><a class="tka-merek" href="/">{brand.mark("topbar")}<span>{T.NAMA_PRODUK}</span></a><a href="/masuk">Masuk</a></div>
<div class="tka-sapaan">
<p class="tka-label">TKA Matematika kelas 6</p>
<h1 id="tka-judul" tabindex="-1" data-tka-judul>“Bun, yang ini aku nggak ngerti.”</h1>
<p class="tka-kecil"><b>{_e(tka_soal.KALIMAT_JUAL)}</b><br>{_e(tka_mapel.catatan())}</p>
<p class="tka-sapa">Bunda ingin bantu, tapi bingung mulai dari mana. Di sini kelihatan.</p>
{_tombol_daftar()}
{_tautan_kuis()}{_pintu_bindo()}
</div>
<div class="tka-panggung">{_maskot(MASKOT_MENUNJUK, "tka-maskot")}{_contoh_hasil()}</div>
</section>"""


def _batang_contoh(urutan: int, nama: str, benar: int, jumlah: int, dulu: bool) -> str:
    kelas = "tka-rel tka-dulu" if dulu else "tka-rel"
    persen = round(benar / jumlah * 100)
    return (
        f'<button type="button" class="tka-batang" data-tka-kelompok="{urutan}" aria-pressed="{str(dulu).lower()}">'
        f'<span class="tka-baris"><span>{_e(nama)}</span><span>{benar} dari {jumlah}</span></span>'
        f'<svg class="{kelas}" aria-hidden="true"><rect width="{persen}%" height="100%" rx="8"/></svg></button>'
    )


def _bahan_contoh(urutan: int, dulu: bool, bahan: str) -> str:
    label = "Mulai dari sini" if dulu else "Ringkasannya sudah ada"
    sembunyi = "" if dulu else " hidden"
    return f'<div class="tka-saran" data-tka-bahan="{urutan}"{sembunyi}><span>{label}</span><b>{_e(bahan)}</b></div>'


def _contoh_hasil() -> str:
    batang = "".join(_batang_contoh(n, *k[:4]) for n, k in enumerate(CONTOH_HASIL))
    bahan = "".join(_bahan_contoh(n, k[3], k[4]) for n, k in enumerate(CONTOH_HASIL))
    benar, jumlah = (sum(k[n] for k in CONTOH_HASIL) for n in (1, 2))
    return f"""<div class="tka-kartu tka-contoh">
<h2>Hasil yang Bunda lihat</h2>
<p class="tka-nilai"><b>{benar}</b> dari {jumlah} soal tepat</p>
<p class="tka-kecil">Contoh. Coba tekan materinya.</p>
{batang}
<div role="status">{bahan}</div>
</div>
<p class="tka-lega">Malam ini cukup satu materi dulu.</p>"""


def _contoh_pembahasan() -> str:
    """Bisa dibuka tanpa JS: langkah dan balasan judul ada di dalam `details`."""
    soal = tka_kuis.CONTOH
    langkah = "".join(f"<li><span>{_e(k)}</span><b>{_e(h)}</b></li>" for k, h in soal.langkah)
    return f"""<section class="tka-bag">
<h2>Bunda tinggal buka caranya</h2>
<div class="tka-kartu tka-bahas">
<p class="tka-tanya">{_e(soal.tanya)}</p>
<div class="tka-banding"><div class="tka-belum"><span>Jawaban anak</span><b>{_e(soal.opsi[tka_kuis.CONTOH_JAWABAN_ANAK])}</b></div>
<div><span>Yang tepat</span><b>{_e(soal.opsi[soal.kunci[0]])}</b></div></div>
<details class="tka-buka-cara"><summary class="tka-tombol tka-teal">Lihat caranya</summary>
<ol class="tka-cara">{langkah}</ol>
<div class="tka-oh">{_maskot(MASKOT_MERAYAKAN, "tka-oh-maskot", ' loading="lazy"')}<b>“Oh, gitu caranya, Bun.”</b></div>
</details>
</div>
</section>"""


def _yang_didapat() -> str:
    butir = "".join(f"<li><b>{_e(j)}</b><span>{_e(t)}</span></li>" for j, t in YANG_DIDAPAT)
    return f"""<section class="tka-bag tka-dapat">
<h2>Semuanya gratis</h2>
<ul>{butir}</ul>
{_tombol_daftar()}
</section>"""


def _tiga_langkah() -> str:
    butir = "".join(f"<li><h3>{_e(j)}</h3></li>" for j in TIGA_LANGKAH)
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
    return f"""<section class="tka-bag tka-akhir">
<div><h2>Tanggal TKA SD/MI 2027</h2>
<div class="tka-tanggal">{baris}</div>
<p class="tka-kecil">Tanggal bisa berubah. Pastikan lagi ke sekolah.</p></div>
<div class="tka-tanya-jawab">{_tanya(harga_kelas)}</div>
<div>{_tombol_daftar()}
<a class="tka-wa" href="{_tautan_wa()}" target="_blank" rel="noopener">Kirim 5 soal ke WhatsApp anak</a></div>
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
<div class="tka-dua">{_contoh_pembahasan()}
{_yang_didapat()}</div>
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
