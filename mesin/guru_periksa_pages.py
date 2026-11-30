"""Render halaman antrean periksa guru (D2a): murni render, tanpa DB, HTTP, atau berkas.

`halaman_antrean(ident, daftar)`: tiap item `nama`, `jenis`, `pertemuan_ke`, `benar`, `total`, dan `sesi_id` (hanya
untuk href). `halaman_detail(ident, tampilan)`: `nama`, `jenis`, `pertemuan_ke`, `selesai`, `benar`, `total`,
`soal` (nomor dan status teks), `tinjauan` (versi terkini per nomor), `sudah_diperiksa`, `aksi_form` dan `token`
(None = baca-saja), dan `pesan` (banner dari kode tetap). Tanpa kunci jawaban, malrule, diagnosis, atau id internal
di badan halaman. Semua nilai di-escape. Form native tanpa JS. Status selalu berupa teks.
"""
from __future__ import annotations

import html
from typing import Optional

import design_tokens as T
from teacher_shell import _halaman_stitch

KELAS_BUNGKUS = "periksa-guru-st"
RUTE_PERIKSA = "/guru/periksa"
RUTE_JADWAL = "/guru/jadwal"
JUDUL_ANTREAN = "Periksa tugas"
COPY_ANTREAN_KOSONG = "Belum ada tugas yang perlu diperiksa. Tugas muncul di sini setelah anak selesai mengerjakannya."
COPY_ANTREAN_TIDAK_TERBACA = "Antrean belum bisa dibaca sekarang. Muat ulang halaman nanti."
COPY_KEMBALI = "Kembali ke Jadwal saya"
COPY_KEMBALI_ANTREAN = "Kembali ke antrean periksa"
COPY_BELUM_SELESAI = "Anak belum selesai mengerjakan tugas ini. Penilaian dibuka setelah selesai."
COPY_SKOR = "{benar} dari {total} benar"
COPY_PERTEMUAN = "Tugas pertemuan {ke}"
COPY_TANPA_PERTEMUAN = "Tugas tanpa pertemuan"
COPY_CORETAN = "Coretan belum tersedia. Foto kertas dan papan coret belum bisa dilihat dari sini."
COPY_BAHAS = "Bahas di kelas"
COPY_KOMENTAR = "Komentar untuk soal {nomor}"
COPY_SIMPAN = "Simpan tanda"
COPY_SELESAI = "Selesai diperiksa"
COPY_SUDAH_DIPERIKSA = "Sudah ditandai selesai diperiksa."
COPY_BELUM_DIPERIKSA = "Belum ditandai selesai."
LABEL_STATUS = {
    "benar": "Benar",
    "salah": "Salah",
    "belum_dinilai": "Belum dinilai",
    "tidak_dikerjakan": "Tidak dikerjakan",
}

GAYA = f"""<style>
.periksa-st {{ display: grid; gap: {T.SP_4}; }}
.periksa-st h1 {{ margin: 0 0 {T.SP_2}; }}
.periksa-alis-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; letter-spacing: .04em; margin: 0; }}
.periksa-meta-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; margin: 0; }}
.periksa-kartu-st {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  border-radius: {T.RADIUS_SEDANG}; padding: {T.SP_4}; display: grid; gap: {T.SP_3}; }}
.periksa-kartu-st h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.periksa-soal-st {{ border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; border-radius: {T.RADIUS_KECIL};
  padding: {T.SP_3}; display: grid; gap: {T.SP_2}; margin: 0; }}
.periksa-soal-st h3 {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; }}
.periksa-banner-st {{ background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN};
  border: {T.TEBAL_GARIS} solid {T.BORDER_TERSIMPAN}; border-radius: {T.RADIUS_KECIL}; padding: {T.SP_3}; margin: 0; }}
.periksa-area-st {{ width: 100%; box-sizing: border-box; padding: {T.SP_2}; border: {T.TEBAL_GARIS} solid {T.BORDER_INTERAKTIF};
  border-radius: {T.RADIUS_KECIL}; font: inherit; }}
.periksa-aksi-st {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; }}
.periksa-tombol-st {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; border: 0;
  border-radius: {T.RADIUS_KECIL}; padding: {T.SP_3} {T.SP_5}; font: inherit; font-weight: 600; cursor: pointer; }}
.periksa-tombol-lunak-st {{ background: transparent; color: {T.AKSEN_TEAL_TUA}; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA};
  border-radius: {T.RADIUS_KECIL}; padding: {T.SP_3} {T.SP_5}; font: inherit; font-weight: 600; cursor: pointer; }}
.periksa-daftar-st {{ margin: 0; padding-left: {T.SP_5}; display: grid; gap: {T.SP_2}; }}
.periksa-tautan-st {{ color: {T.AKSEN_TEAL_TUA}; }}
.periksa-st :focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _banner(pesan: Optional[str]) -> str:
    if not pesan:
        return ""
    return f'<p class="periksa-banner-st" role="status">{_e(pesan)}</p>'


def _baris_antrean(item: dict) -> str:
    tautan = f"{RUTE_PERIKSA}/{int(item['sesi_id'])}"
    pertemuan = COPY_PERTEMUAN.format(ke=int(item["pertemuan_ke"])) if item["pertemuan_ke"] else COPY_TANPA_PERTEMUAN
    skor = COPY_SKOR.format(benar=int(item["benar"]), total=int(item["total"]))
    return (f'<li><a class="periksa-tautan-st" href="{_e(tautan)}">{_e(item["nama"])}</a> · {_e(item["jenis"])} · '
            f"{_e(pertemuan)} · {_e(skor)}</li>")


def halaman_antrean(ident, daftar: list, pesan: Optional[str] = None, menu_html: str = "") -> bytes:
    """Antrean periksa. `daftar` kosong = copy kosong; `pesan` banner tambahan (kode tetap dari pemanggil)."""
    if daftar:
        isi_daftar = f'<ol class="periksa-daftar-st">{"".join(_baris_antrean(i) for i in daftar)}</ol>'
    else:
        isi_daftar = f'<p class="periksa-meta-st">{_e(COPY_ANTREAN_KOSONG)}</p>'
    badan = (f'<section class="periksa-kartu-st" aria-label="Antrean periksa">'
             f"<h2>Antrean periksa {len(daftar)}</h2>{isi_daftar}</section>")
    return _bungkus(JUDUL_ANTREAN, ident, pesan, badan, menu_html)


def _bungkus(judul: str, ident, pesan: Optional[str], badan: str, menu_html: str = "") -> bytes:
    isi = ('<main aria-labelledby="judul-periksa" class="periksa-st">'
           '<header><p class="periksa-alis-st">RUANG GURU</p>'
           f'<h1 id="judul-periksa">{_e(judul)}</h1></header>'
           f"{_banner(pesan)}{badan}"
           f'<p><a class="periksa-tautan-st" href="{RUTE_JADWAL}">{_e(COPY_KEMBALI)}</a></p></main>')
    if menu_html:
        isi = f'<div class="pg-tata">{menu_html}{isi}</div>'
    return _halaman_stitch(judul, GAYA + isi, ident=ident, kelas_bungkus=KELAS_BUNGKUS, privat=True)


def _area_tinjauan(nomor: int, tinjauan: dict, aktif: bool) -> str:
    """Kotak bahas dan komentar per soal. Baca-saja bila `aktif` False (anak belum selesai)."""
    bahas = bool(tinjauan.get("bahas"))
    komentar = tinjauan.get("komentar", "")
    if not aktif:
        bahas_teks = COPY_BAHAS + (" · ditandai" if bahas else "")
        return f'<p class="periksa-meta-st">{_e(bahas_teks)}</p>' + (
            f'<p class="periksa-meta-st">{_e(komentar)}</p>' if komentar else "")
    centang = " checked" if bahas else ""
    return (f'<label><input type="checkbox" name="bahas_{nomor}" value="1"{centang}> {_e(COPY_BAHAS)}</label>'
            f'<label for="komentar_{nomor}">{_e(COPY_KOMENTAR.format(nomor=nomor))}</label>'
            f'<textarea id="komentar_{nomor}" name="komentar_{nomor}" rows="2" class="periksa-area-st">'
            f"{_e(komentar)}</textarea>")


def _soal_html(soal: dict, tinjauan: dict, aktif: bool) -> str:
    nomor = int(soal["nomor"])
    status = LABEL_STATUS.get(soal["status"], LABEL_STATUS["belum_dinilai"])
    return (f'<fieldset class="periksa-soal-st"><legend>Soal {nomor}</legend>'
            f'<p class="periksa-meta-st">{_e(status)}</p>'
            f"{_area_tinjauan(nomor, tinjauan.get(nomor, {}), aktif)}</fieldset>")


def _ringkasan(tampilan: dict) -> str:
    if not tampilan["selesai"]:
        return f'<p class="periksa-meta-st">{_e(COPY_BELUM_SELESAI)}</p>'
    skor = COPY_SKOR.format(benar=int(tampilan["benar"]), total=int(tampilan["total"]))
    return f'<p class="periksa-meta-st">{_e(skor)}</p>'


def _tombol(aktif: bool) -> str:
    if not aktif:
        return ""
    return ('<div class="periksa-aksi-st">'
            '<button class="periksa-tombol-lunak-st" type="submit" name="aksi" value="simpan">'
            f"{_e(COPY_SIMPAN)}</button>"
            '<button class="periksa-tombol-st" type="submit" name="aksi" value="selesai">'
            f"{_e(COPY_SELESAI)}</button></div>")


def _form(tampilan: dict, aktif: bool) -> str:
    soal = "".join(_soal_html(s, tampilan["tinjauan"], aktif) for s in tampilan["soal"])
    awal = (f'<form class="periksa-kartu-st" method="post" action="{_e(tampilan["aksi_form"])}">'
            f'<input type="hidden" name="token" value="{_e(tampilan["token"])}">') if aktif else (
        '<div class="periksa-kartu-st">')
    akhir = _tombol(aktif) + ("</form>" if aktif else "</div>")
    return awal + soal + akhir


def _catatan_status(tampilan: dict) -> str:
    if tampilan["sudah_diperiksa"]:
        return f'<p class="periksa-meta-st">{_e(COPY_SUDAH_DIPERIKSA)}</p>'
    return f'<p class="periksa-meta-st">{_e(COPY_BELUM_DIPERIKSA)}</p>'


COPY_JUDUL_LAMPIRAN = "Cara mengerjakan dari anak"
COPY_TANPA_LAMPIRAN = "Anak belum melampirkan coretan atau foto untuk tugas ini."


def _lampiran_html(tampilan: dict) -> str:
    """Coretan papan coret per soal dan foto kertas (Ruang Anak les 1c). Gambar lewat rute periksa berkunci."""
    lampiran = tampilan.get("lampiran") or {"foto": [], "coretan": {}}
    sesi = int(tampilan["sesi_id"])
    gambar = [(f"Coretan soal {int(n)}", lid) for n, lid in sorted(lampiran["coretan"].items())]
    gambar += [(f"Foto kertas {i}", lid) for i, lid in enumerate(lampiran["foto"], 1)]
    if not gambar:
        return f'<p class="periksa-meta-st">{_e(COPY_TANPA_LAMPIRAN)}</p>'
    isi = "".join(f'<figure><img src="{RUTE_PERIKSA}/{sesi}/lampiran/{int(lid)}" alt="{_e(label)}" loading="lazy" '
                  f'style="max-width:100%;height:auto"><figcaption>{_e(label)}</figcaption></figure>'
                  for label, lid in gambar)
    return f'<h2>{_e(COPY_JUDUL_LAMPIRAN)}</h2>{isi}'


def _judul_detail(tampilan: dict) -> str:
    return "Periksa tugas · " + tampilan["nama"]


def halaman_detail(ident, tampilan: dict, pesan: Optional[str] = None, menu_html: str = "") -> bytes:
    """Halaman satu tugas. `token` None atau anak belum selesai = baca-saja tanpa form dan tanpa token."""
    aktif = tampilan["token"] is not None and tampilan["selesai"]
    pertemuan = (COPY_PERTEMUAN.format(ke=int(tampilan["pertemuan_ke"])) if tampilan["pertemuan_ke"]
                 else COPY_TANPA_PERTEMUAN)
    jenis = f" · {tampilan['jenis']}" if tampilan["jenis"] else ""
    badan = (f'<section class="periksa-kartu-st" aria-label="Ringkasan tugas">'
             f'<p class="periksa-meta-st">{_e(pertemuan)}{_e(jenis)}</p>'
             f"{_ringkasan(tampilan)}{_catatan_status(tampilan)}</section>"
             f'<section aria-label="Soal dan penilaian">{_form(tampilan, aktif)}'
             f'{_lampiran_html(tampilan)}</section>'
             f'<p><a class="periksa-tautan-st" href="{RUTE_PERIKSA}">{_e(COPY_KEMBALI_ANTREAN)}</a></p>')
    return _bungkus(_judul_detail(tampilan), ident, pesan, badan, menu_html)
