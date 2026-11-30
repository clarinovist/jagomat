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

GAYA_PANEL = f"""<style>
/* Panel Guru (menu samping): skor besar, kartu soal bernomor dengan coretan di kanan, antrean + akibat di samping. */
.pg-tata .periksa-alis-st {{ display: none; }}
.periksa-dua-st {{ display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
.periksa-utama-st, .periksa-samping-st {{ display: grid; gap: {T.SP_4}; min-width: 0; align-content: start; }}
.pg-tata .periksa-kartu-st {{ border-color: {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.periksa-skor-st {{ display: flex; gap: {T.SP_4}; align-items: center; }}
.periksa-skor-st strong {{ font: 800 2rem/1 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.periksa-skor-st p {{ margin: 0; }}
.periksa-soal-kartu-st {{ display: grid; grid-template-columns: minmax(0, 1fr) 9rem; gap: {T.SP_3}; align-items: start;
  background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR};
  padding: {T.SP_3}; margin: 0; min-width: 0; }}
.periksa-soal-kartu-st legend {{ padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_AKSEN_LATAR};
  color: {T.AKSEN_TEAL_TUA}; font-weight: 800; }}
.periksa-soal-salah-st {{ border-color: {T.AKSEN_MURID_KORAL}; background: {T.LATAR_UBIN_KORAL}; }}
.periksa-soal-salah-st legend {{ background: {T.LATAR_UBIN_KORAL}; color: {T.AKSEN_KORAL_TUA}; }}
.periksa-soal-isi-st {{ display: grid; gap: {T.SP_2}; min-width: 0; }}
.periksa-soal-isi-st .periksa-meta-st {{ margin: 0; }}
.periksa-chip-st {{ display: inline-block; width: fit-content; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL};
  background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; font-weight: 700; font-size: {T.UKURAN_TEKS_LABEL}; }}
.periksa-chip-benar-st {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; }}
.periksa-chip-salah-st {{ background: {T.LATAR_UBIN_KORAL}; color: {T.AKSEN_KORAL_TUA}; }}
.periksa-coret-st {{ margin: 0; display: grid; gap: {T.SP_1}; justify-items: center; padding: {T.SP_2};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_SEDANG}; background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.periksa-coret-st img {{ max-width: 100%; height: auto; }}
.periksa-coret-st figcaption, .periksa-tanpa-coret-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_META}; }}
.periksa-tanpa-coret-st {{ margin: 0; padding: {T.SP_3}; text-align: center; border: {T.TEBAL_GARIS} dashed {T.ANAK_BORDER};
  border-radius: {T.RADIUS_SEDANG}; }}
.pg-tata .periksa-tombol-st {{ background: {T.AKSEN_KORAL_TUA}; border-radius: {T.RADIUS_SEDANG};
  box-shadow: 0 3px 0 {T.AKSEN_KORAL_TEPI}; }}
.pg-tata .periksa-tombol-lunak-st {{ border-radius: {T.RADIUS_SEDANG}; background: {T.LATAR_KARTU}; }}
.periksa-antre-st {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_1}; }}
.periksa-antre-st li a {{ display: grid; grid-template-columns: 2rem minmax(0, 1fr) auto; gap: {T.SP_3}; align-items: center;
  padding: {T.SP_2}; border-radius: {T.RADIUS_SEDANG}; color: {T.TEKS_JUDUL}; text-decoration: none; }}
.periksa-antre-st li a:hover, .periksa-antre-st li a[aria-current="page"] {{ background: {T.ANAK_AKSEN_LATAR}; }}
.periksa-avatar-st {{ width: 2rem; height: 2rem; border-radius: 50%; display: grid; place-items: center; font-weight: 800;
  background: {T.ANAK_HEADER_AVATAR_LATAR}; color: {T.ANAK_HEADER_AVATAR_TEKS}; }}
.periksa-antre-st small {{ display: block; color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_META}; }}
.periksa-akibat-st {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_2}; }}
.periksa-akibat-st li {{ padding-bottom: {T.SP_2}; border-bottom: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; }}
.periksa-akibat-st li:last-child {{ border-bottom: 0; padding-bottom: 0; }}
@media (max-width: 62rem) {{ .periksa-dua-st {{ grid-template-columns: minmax(0, 1fr); }}
  .periksa-soal-kartu-st {{ grid-template-columns: minmax(0, 1fr); }} }}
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
    if menu_html:
        return _bungkus(JUDUL_ANTREAN, ident, pesan, _kartu_antrean(daftar), menu_html)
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
    return _halaman_stitch(judul, GAYA + (GAYA_PANEL if menu_html else "") + isi, ident=ident,
                           kelas_bungkus=KELAS_BUNGKUS, privat=True)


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
    if menu_html:
        return _bungkus(_judul_detail(tampilan), ident, pesan, _badan_panel(tampilan, aktif), menu_html)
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


# --- Panel Guru (menu samping): tata letak mockup 28 Nov; markup form/id/nama field sama dengan halaman lama ---------

COPY_ANTREAN_JUDUL = "Antrean periksa"
COPY_AKIBAT_JUDUL = "Setelah selesai diperiksa"
COPY_AKIBAT = (
    ("Akun anak", 'Soal yang ditandai "Bahas di kelas" beserta komentar Anda tampil di layar Terkirim anak.'),
    ("Halaman orang tua", "Kartu Tugas menampilkan skor benar dari total."),
)
# Hanya Private: materi Mini tampil ke semua orang tua kelompok, jadi tidak diisi otomatis (guru_panel_sesi).
COPY_AKIBAT_PRIVATE = ("Catatan sesi berikutnya", 'Soal bertanda diisikan ke "Materi yang dibahas" bila belum terisi.')
COPY_SKOR_PENJELAS = ("Benar dan salah dinilai otomatis. Anda cukup melihat coretan, menandai soal yang perlu dibahas di "
                      "kelas, dan menulis komentar bila perlu.")
COPY_TANPA_CORETAN = "Tanpa coretan"


def _inisial(nama: str) -> str:
    return (nama.strip()[:1] or "?").upper()


def _kartu_antrean(daftar, aktif_sesi=None) -> str:
    """Kartu samping/utama: satu baris per tugas (avatar, nama, jenis + pertemuan + skor)."""
    if not daftar:
        isi = f'<p class="periksa-meta-st">{_e(COPY_ANTREAN_KOSONG)}</p>'
    else:
        baris = []
        for i in daftar:
            sesi = int(i["sesi_id"])
            pertemuan = COPY_PERTEMUAN.format(ke=int(i["pertemuan_ke"])).lower() if i["pertemuan_ke"] else COPY_TANPA_PERTEMUAN.lower()
            skor = f'{int(i["benar"])}/{int(i["total"])}'
            tanda = ' aria-current="page"' if aktif_sesi is not None and sesi == int(aktif_sesi) else ""
            baris.append(f'<li><a href="{RUTE_PERIKSA}/{sesi}"{tanda}><span class="periksa-avatar-st">{_e(_inisial(i["nama"]))}</span>'
                         f'<span><strong>{_e(i["nama"])}</strong><small>{_e(i["jenis"])} · {_e(pertemuan)} · {_e(skor)}</small></span></a></li>')
        isi = f'<ul class="periksa-antre-st">{"".join(baris)}</ul>'
    return (f'<section class="periksa-kartu-st" aria-label="Antrean periksa"><h2>{_e(COPY_ANTREAN_JUDUL)} {len(daftar)}</h2>'
            f"{isi}</section>")


def _kartu_akibat(jenis: str = "") -> str:
    akibat = COPY_AKIBAT + ((COPY_AKIBAT_PRIVATE,) if jenis == "Private" else ())
    baris = "".join(f"<li><strong>{_e(a)}</strong><br><span class=\"periksa-meta-st\">{_e(b)}</span></li>" for a, b in akibat)
    return (f'<section class="periksa-kartu-st" aria-label="Setelah selesai diperiksa"><h2>{_e(COPY_AKIBAT_JUDUL)}</h2>'
            f'<ul class="periksa-akibat-st">{baris}</ul></section>')


def _kelas_status(status: str) -> str:
    return {"benar": " periksa-chip-benar-st", "salah": " periksa-chip-salah-st"}.get(status, "")


def _coretan_soal(tampilan: dict, nomor: int) -> str:
    lampiran = tampilan.get("lampiran") or {"coretan": {}}
    lid = lampiran["coretan"].get(nomor)
    if lid is None:
        return f'<p class="periksa-tanpa-coret-st">{_e(COPY_TANPA_CORETAN)}</p>'
    label = f"Coretan soal {nomor}"
    return (f'<figure class="periksa-coret-st"><img src="{RUTE_PERIKSA}/{int(tampilan["sesi_id"])}/lampiran/{int(lid)}" '
            f'alt="{_e(label)}" loading="lazy"><figcaption>{_e(label)}</figcaption></figure>')


def _soal_kartu(soal: dict, tampilan: dict, aktif: bool) -> str:
    nomor = int(soal["nomor"])
    status = LABEL_STATUS.get(soal["status"], LABEL_STATUS["belum_dinilai"])
    salah = " periksa-soal-salah-st" if soal["status"] == "salah" else ""
    return (f'<fieldset class="periksa-soal-st periksa-soal-kartu-st{salah}"><legend>Soal {nomor}</legend>'
            f'<div class="periksa-soal-isi-st"><p class="periksa-meta-st"><span class="periksa-chip-st{_kelas_status(soal["status"])}">'
            f'{_e(status)}</span></p>{_area_tinjauan(nomor, tampilan["tinjauan"].get(nomor, {}), aktif)}</div>'
            f"{_coretan_soal(tampilan, nomor)}</fieldset>")


def _skor_besar(tampilan: dict) -> str:
    if not tampilan["selesai"]:
        return f'<section class="periksa-kartu-st"><p class="periksa-meta-st">{_e(COPY_BELUM_SELESAI)}</p></section>'
    return (f'<section class="periksa-kartu-st periksa-skor-st" aria-label="Skor tugas">'
            f'<strong>{int(tampilan["benar"])}/{int(tampilan["total"])}</strong><p>{_e(COPY_SKOR_PENJELAS)}</p></section>')


def _form_panel(tampilan: dict, aktif: bool) -> str:
    soal = "".join(_soal_kartu(s, tampilan, aktif) for s in tampilan["soal"])
    awal = (f'<form class="periksa-utama-st" method="post" action="{_e(tampilan["aksi_form"])}">'
            f'<input type="hidden" name="token" value="{_e(tampilan["token"])}">') if aktif else '<div class="periksa-utama-st">'
    return awal + soal + _tombol(aktif) + ("</form>" if aktif else "</div>")


def _foto_kertas(tampilan: dict) -> str:
    """Foto kertas anak (tanpa coretan per soal, yang sudah ada di kartu soal)."""
    lampiran = tampilan.get("lampiran") or {"foto": []}
    sesi = int(tampilan["sesi_id"])
    isi = "".join(f'<figure class="periksa-coret-st"><img src="{RUTE_PERIKSA}/{sesi}/lampiran/{int(lid)}" '
                  f'alt="Foto kertas {i}" loading="lazy"><figcaption>Foto kertas {i}</figcaption></figure>'
                  for i, lid in enumerate(lampiran["foto"], 1))
    return f'<section class="periksa-kartu-st" aria-label="Foto kertas"><h2>{_e(COPY_JUDUL_LAMPIRAN)}</h2>{isi}</section>' if isi else ""


def _badan_panel(tampilan: dict, aktif: bool) -> str:
    pertemuan = (COPY_PERTEMUAN.format(ke=int(tampilan["pertemuan_ke"])) if tampilan["pertemuan_ke"] else COPY_TANPA_PERTEMUAN)
    jenis = f" · {tampilan['jenis']}" if tampilan["jenis"] else ""
    return (f'<p class="periksa-meta-st">{_e(pertemuan)}{_e(jenis)} · {_e(COPY_SUDAH_DIPERIKSA if tampilan["sudah_diperiksa"] else COPY_BELUM_DIPERIKSA)}</p>'
            '<div class="periksa-dua-st"><div class="periksa-utama-st">'
            f'{_skor_besar(tampilan)}{_form_panel(tampilan, aktif)}{_foto_kertas(tampilan)}</div>'
            f'<aside class="periksa-samping-st" aria-label="Antrean dan akibat">'
            f'{_kartu_antrean(tampilan.get("antrean") or [], tampilan["sesi_id"])}{_kartu_akibat(tampilan["jenis"])}</aside></div>'
            f'<p><a class="periksa-tautan-st" href="{RUTE_PERIKSA}">{_e(COPY_KEMBALI_ANTREAN)}</a></p>')
