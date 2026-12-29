"""Halaman tugas guru untuk anak: layar Kirim tugas (ringkasan sebelum kirim) dan layar Terkirim (hasil + bintang).

Data dari `tugas_anak_baca` untuk `siswa_id` sesi murid; pemanggil (`student_http`) menegakkan gerbang dan memberi
404 identik bila halaman ini mengembalikan None. Kirim memakai aksi `selesai` yang sudah ada di
`POST /murid/kerjakan/<sesi>` (bukan jalur kirim paralel), lengkap dengan `revisi_pekerjaan` dan `flow_kosong` supaya
pemeriksaan versi dan halaman refleksi soal kosong tetap berlaku. Tanpa JS.

Palang murid: layar Kirim hanya tahu soal mana yang sudah diisi. Layar Terkirim menampilkan skor benar/total, bintang,
dan nomor soal yang dibahas guru (keputusan Pemilik O1, 29 Nov 2026); kunci, jawaban benar, malrule, kode diagnosis, dan
pembahasan tidak tampil.
"""
from __future__ import annotations

import html
from typing import List, Optional

import brand
import guru_tugas_kartu as kartu
import les_anak_style
import les_anak_teks as teks
import student_submissions
import tugas_anak_baca as tab
import tugas_lampiran
import tugas_ragu
from murid_shell import PANAH_KEMBALI, aksi_topbar, ikon_murid, kepala_murid, topbar_murid

JALUR_KERJAKAN = "/murid/kerjakan/{}"
TEKS_TIDAK_BISA_DIUBAH = "Setelah dikirim, jawaban tidak bisa diubah lagi."
BINTANG = "★"
BATAS_RIWAYAT = 8


def _e(nilai) -> str:
    return html.escape(str(nilai))


def _halaman(judul: str, isi: str, *, kembali: str, label_kembali: str, topbar_kanan: Optional[str] = None) -> bytes:
    import les_anak_style_r6
    from style_stitch import gaya_stitch
    from tugas_gelap import GAYA_TUGAS_GELAP
    kanan = topbar_kanan if topbar_kanan is not None else aksi_topbar(kembali, label_kembali, PANAH_KEMBALI)
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{brand.judul(judul)}</title>{brand.tag_kepala()}
{kepala_murid(gaya_stitch() + les_anak_style.GAYA_HALAMAN + les_anak_style_r6.GAYA + GAYA_TUGAS_GELAP)}</head><body class="st">
<div class="murid-wadah-st">
{topbar_murid(kanan)}
<main id="utama" class="murid-kanvas-st la-isi" aria-labelledby="judul-tugas">
{isi}
</main></div></body></html>""".encode()


bungkus_halaman = _halaman   # dipakai layar les anak lain (Paket selesai)


# --- Kirim tugas ------------------------------------------------------------------------

def _label_nomor(diisi: bool, ragu: bool) -> tuple:
    if not diisi:
        return " kosong", "belum"
    return (" ragu", "ragu") if ragu else ("", "dijawab")


def _nomor_html(status: List[tuple], ragu=frozenset()) -> str:
    sel = "".join(
        f'<li class="la-nomor{_label_nomor(diisi, nomor in ragu)[0]}"><b>{nomor}</b>'
        f'<span>{_label_nomor(diisi, nomor in ragu)[1]}</span></li>'
        for nomor, diisi in status)
    return f'<ol class="la-nomor-baris" aria-label="Soal">{sel}</ol>'


def _ajakan_kosong(sesi_id: int, kosong: List[int]) -> str:
    if not kosong:
        return ""
    nomor = ", ".join(str(n) for n in kosong)
    tautan = f'{JALUR_KERJAKAN.format(sesi_id)}#soal-{kosong[0]}'
    return (f'<div class="la-info kuning"><p>Soal nomor <b>{_e(nomor)}</b> masih kosong. '
            'Mau diisi dulu sebelum dikirim?</p>'
            f'<p><a class="la-btn garis" href="{tautan}">Isi soal nomor {kosong[0]}</a></p></div>')


def _ajakan_cara(sesi_id: int, tanpa_cara: List[int]) -> str:
    """Jawaban tanpa Caraku belum bisa dinilai (ditanyakan guru di kelas), jadi anak diingatkan sebelum kirim."""
    if not tanpa_cara:
        return ""
    nomor = ", ".join(str(n) for n in tanpa_cara)
    tautan = f'{JALUR_KERJAKAN.format(sesi_id)}#soal-{tanpa_cara[0]}'
    return (f'<div class="la-info"><p>Soal nomor <b>{_e(nomor)}</b> belum ada caranya. '
            'Pilih caramu supaya jawabannya bisa dinilai.</p>'
            f'<p><a class="la-btn garis" href="{tautan}">Pilih cara soal nomor {tanpa_cara[0]}</a></p></div>')


def _form_kirim(kon, sesi_id: int, sapaan: str) -> str:
    revisi = student_submissions.revisi(kon, sesi_id)
    return (f'<form method="post" action="{JALUR_KERJAKAN.format(sesi_id)}">'
            '<input type="hidden" name="flow_kosong" value="1">'
            f'<input type="hidden" name="revisi_pekerjaan" value="{_e(revisi)}">'
            f'<button type="submit" name="aksi" value="selesai" class="la-btn koral">Kirim ke {_e(sapaan)}</button>'
            '</form>')


def _ajakan_ragu(sesi_id: int, ragu: List[int]) -> str:
    if not ragu:
        return ""
    nomor = ", ".join(str(n) for n in ragu)
    return (f'<div class="la-info"><p>Soal nomor {_e(nomor)} kamu tandai <b>ragu</b>. '
            'Mau periksa lagi sebelum dikirim?</p></div>')


def _tombol_ragu(sesi_id: int, ragu: List[int]) -> str:
    if not ragu:
        return ""
    tautan = f'{JALUR_KERJAKAN.format(sesi_id)}#soal-{ragu[0]}'
    return f'<a class="la-btn garis" href="{tautan}">Periksa soal nomor {ragu[0]}</a>'


# Foto kertas langsung terunggah begitu dipilih (aturan "JS bebas", keputusan Pemilik 2 Des 2026). Tombol Unggah
# disembunyikan oleh skrip; bila skrip tidak jalan, tombol itu tetap tampil dan form native tetap bekerja.
SKRIP_FOTO_LANGSUNG = """<script>
(function () {
  var isian = document.getElementById('foto-tugas');
  if (!isian || !isian.form) { return; }
  var tombol = isian.form.querySelector('.la-foto-unggah');
  if (tombol) { tombol.style.display = 'none'; }
  isian.addEventListener('change', function () {
    if (isian.files && isian.files.length) { isian.form.submit(); }
  });
})();
</script>"""


def _cara_mengerjakan(sesi_id: int, lampiran: dict, pesan_foto: Optional[str], sapaan: str = "gurumu",
                     foto_tersimpan: bool = False) -> str:
    """Coretan yang tersimpan + form foto kertas (multipart, terunggah saat dipilih, tanpa AI). Boleh dilewati."""
    coretan = sorted(lampiran["coretan"].items())
    daftar = "".join(
        f'<li class="la-thumb-ubin"><figure>'
        f'<span class="la-thumb-gb">'
        f'<img src="/murid/tugas/{sesi_id}/lampiran/{lid}" alt="Coretan soal {n}" '
        f'width="72" height="60" loading="lazy"></span>'
        f'<figcaption>Soal {n} · papan coret</figcaption></figure></li>'
        for n, lid in coretan
    )
    daftar += "".join(
        f'<li class="la-thumb-ubin"><figure>'
        f'<span class="la-thumb-gb kertas">'
        f'<img src="/murid/tugas/{sesi_id}/lampiran/{lid}" alt="Foto kertas {i}" '
        f'width="72" height="60" loading="lazy"></span>'
        f'<figcaption>Foto kertas</figcaption></figure></li>'
        for i, lid in enumerate(lampiran["foto"], 1)
    )
    isi_daftar = f'<ul class="la-thumb">{daftar}</ul>' if daftar else '<p class="la-redup">Belum ada lampiran.</p>'
    kelas_kabar, ikon_kabar = ("la-baik-foto", "centang") if foto_tersimpan else ("la-galat-foto", "tutup")
    kabar = (f'<p class="{kelas_kabar}" role="status">{ikon_murid(ikon_kabar)}<b>{_e(pesan_foto)}</b></p>'
             if pesan_foto else "")
    form = (f'<form class="la-foto-form" method="post" action="/murid/tugas/{sesi_id}/foto" '
            'enctype="multipart/form-data">'
            f'<label class="la-foto" for="foto-tugas">{ikon_murid("kamera")}'
            '<span>Foto kertas coretan</span>'
            '<input class="la-sr" type="file" id="foto-tugas" name="foto" '
            'accept="image/jpeg,image/png" capture="environment"></label>'
            '<button type="submit" class="la-btn garis la-foto-unggah">Unggah foto</button></form>'
            + SKRIP_FOTO_LANGSUNG)
    if len(lampiran["foto"]) >= tugas_lampiran.MAKS_FOTO_PER_SESI:
        form = '<p class="la-redup">Fotonya sudah cukup untuk tugas ini.</p>'
    return (f'<section class="la-lampir" id="cara-mengerjakan" aria-labelledby="judul-cara">'
            '<div class="la-lampir-atas"><h2 id="judul-cara">Cara mengerjakan</h2>'
            '<span class="la-ch netral">Boleh dilewati</span></div>'
            f'<p class="la-meta2">Coretan membantu {_e(sapaan)} melihat cara kamu berpikir, '
            'bukan cuma jawabannya.</p>'
            f'{kabar}{isi_daftar}'
            '<p class="la-meta2">Coretan di papan coret ikut tersimpan saat kamu menekan Simpan atau Lanjut ke kirim. '
            'Kalau kamu menghitung di kertas, foto saja kertasnya.</p>'
            f'{form}</section>')


def halaman_kirim(kon, siswa_id: int, sesi_id: int, pesan_foto: Optional[str] = None,
                  foto_tersimpan: bool = False) -> Optional[bytes]:
    """Layar Kirim tugas, atau None bila sesi bukan tugas anak ini atau sudah dikirim (pemanggil memberi 404/303)."""
    item = tab.tugas_satu(kon, siswa_id, sesi_id)
    if item is None or item["selesai"]:
        return None
    status = tab.status_nomor(kon, siswa_id, sesi_id)
    kosong = [n for n, diisi in status if not diisi]
    ragu = tugas_ragu.nomor_ragu(kon, siswa_id, sesi_id)
    sapaan = teks.PenamaGuru()(item["guru_akun"])
    judul = "Semua soal sudah dijawab!" if not kosong else f"{len(kosong)} soal masih kosong"
    judul_tugas = kartu.judul_tugas(item)
    topbar_kanan = f'<span class="la-topbar-anak"><b>{_e(judul_tugas)}</b><span>Siap dikirim</span></span>'
    isi = (f'<header class="la-sapa">{brand.maskot("menyapa", 96, kelas="la-sapa-maskot")}'
           f'<div><h1 id="judul-tugas">{_e(judul)}</h1>'
           f'<p class="la-sapa-meta">{_e(item["label"])} · {int(item["jumlah"])} soal</p></div></header>'
           f'<section class="la-kartu" aria-label="Ringkasan soal">{_nomor_html(status, frozenset(ragu))}'
           f'{_ajakan_kosong(sesi_id, kosong)}{_ajakan_cara(sesi_id, tab.nomor_tanpa_cara(kon, siswa_id, sesi_id))}'
           f'{_ajakan_ragu(sesi_id, ragu)}'
           '</section>'
           f'{_cara_mengerjakan(sesi_id, tugas_lampiran.daftar(kon, sesi_id), pesan_foto, sapaan, foto_tersimpan)}'
           f'<section class="la-aksi-kirim" aria-label="Kirim">{_tombol_ragu(sesi_id, ragu)}'
           f'{_form_kirim(kon, sesi_id, sapaan)}'
           f'<p class="la-catatan-tengah">{TEKS_TIDAK_BISA_DIUBAH}</p>'
           f'<p class="la-catatan-tengah"><a class="la-tautan-redup" href="{JALUR_KERJAKAN.format(sesi_id)}">Kembali ke soal</a></p>'
           '</section>')
    return _halaman("Kirim tugas", isi, kembali=JALUR_KERJAKAN.format(sesi_id), label_kembali="Soal",
                    topbar_kanan=topbar_kanan)


# --- Terkirim ---------------------------------------------------------------------------

_PATH_BINTANG = (
    '<path d="M12 2.5l2.9 6 6.6.8-4.9 4.5 1.3 6.5L12 17l-5.9 3.3 1.3-6.5L2.5 9.3l6.6-.8z"'
    ' stroke-width="1"/>'
)


def _bintang(jumlah: int) -> str:
    return (f'<span class="la-bintang" aria-label="{jumlah} bintang">'
            f'{BINTANG * jumlah}</span>')


def _bintang_besar(jumlah: int, maks: int = 3) -> str:
    terisi = max(0, min(jumlah, maks))
    bintang = "".join(
        f'<svg class="{"la-bintang-isi" if i < terisi else "la-bintang-kosong"}" '
        f'viewBox="0 0 24 24" aria-hidden="true">{_PATH_BINTANG}</svg>'
        for i in range(maks)
    )
    return f'<div class="la-bintang-besar" role="img" aria-label="{terisi} dari {maks} bintang">{bintang}</div>'


def _pita_beruntun(daftar: List[dict]) -> str:
    try:
        import lencana_les
        beruntun = lencana_les.beruntun_tepat(daftar)
    except (ImportError, ValueError, TypeError, KeyError, AttributeError):
        return ""
    if beruntun < 2:
        return ""
    return (f'<div class="la-pita"><span class="la-medali" aria-hidden="true">{beruntun}</span>'
            f'<span><b>Tepat waktu {beruntun} kali berturut-turut!</b>'
            'Pertahankan sampai pertemuan 8.</span></div>')


def _riwayat(daftar: List[dict], sesi_id_kini: Optional[int] = None) -> str:
    terkirim = [t for t in daftar if t["selesai"]][:BATAS_RIWAYAT]
    if not terkirim:
        return ""
    baris = "".join(
        f'<li><span><b>{_e(kartu.judul_tugas(t))}</b><small>{_e(t["label"])}</small></span>'
        f'<b class="{"baru" if t["sesi_id"] == sesi_id_kini else "skor-riwayat"}">'
        f'{int(t["benar"])}/{int(t["jumlah"])} {_bintang(t["bintang"])}</b></li>'
        for t in terkirim)
    return (f'<section class="la-riwayat-kartu" aria-label="Riwayat tugas">'
            f'<ul class="la-riwayat">{baris}</ul></section>')


def _komentar_guru(siswa_id: int, sesi_id: int, sapaan: str) -> str:
    """Soal yang ditandai dibahas + komentar guru (keputusan Pemilik 30 Nov 2026).

    Hanya setelah guru menandai selesai diperiksa (`guru_periksa_baca.tinjauan_untuk_anak`: milik anak ini dari sesi
    murid, tertutup saat galat). Tanpa kunci, jawaban benar, malrule, atau kode diagnosis; komentar di-escape.
    """
    import guru_periksa_baca
    tinjauan = guru_periksa_baca.tinjauan_untuk_anak(siswa_id, sesi_id)
    if not tinjauan:
        return ""
    baris = "".join(
        f'<li><b>Soal {int(t["nomor"])}</b>: dibahas {_e(sapaan)} di les'
        + (f'<small>{_e(t["komentar"])}</small>' if t["komentar"] else "") + "</li>" for t in tinjauan)
    return (f'<section class="la-panel" aria-labelledby="judul-komentar"><h2 id="judul-komentar">Catatan dari {_e(sapaan)}'
            f'</h2><ul class="la-komentar">{baris}</ul></section>')


def halaman_terkirim(kon, siswa_id: int, sesi_id: int) -> Optional[bytes]:
    """Layar Terkirim, atau None bila sesi bukan tugas anak ini atau BELUM dikirim (skor hanya setelah kirim)."""
    daftar = tab.tugas_anak(kon, siswa_id)
    item = next((t for t in daftar if t["sesi_id"] == sesi_id), None)
    if item is None or not item["selesai"]:
        return None
    sapaan = teks.PenamaGuru()(item["guru_akun"])
    judul_tugas = kartu.judul_tugas(item)
    topbar_kanan = f'<span class="la-topbar-anak"><b>{_e(judul_tugas)}</b><span>Terkirim</span></span>'
    dibahas = kartu.teks_dibahas(item["belum_tepat"], sapaan)
    isi = (f'<header class="la-rayakan"><span class="la-konfeti" aria-hidden="true"></span>'
           f'{brand.maskot("merayakan", 240, kelas="la-rayakan-maskot")}'
           f'<h1 id="judul-tugas">Mantap, Jagoan!</h1>'
           f'<p>{_e(judul_tugas)} sudah sampai ke {_e(sapaan)}.</p></header>'
           f'<section class="la-skor-kartu" aria-label="Hasil">{_bintang_besar(item["bintang"])}'
           f'<div class="la-skor-angka"><b>{int(item["benar"])}/{int(item["jumlah"])}</b>'
           f'<small>soal benar</small></div></section>'
           f'{_pita_beruntun(daftar)}'
           + (f'<div class="la-info">{_e(dibahas)}</div>' if dibahas else '')
           + f'{_komentar_guru(siswa_id, sesi_id, sapaan)}'
           f'{_riwayat(daftar, sesi_id)}'
           '<a class="la-btn teal" href="/murid">Kembali ke beranda</a>')
    return _halaman("Tugas terkirim", isi, kembali="/murid", label_kembali="Beranda", topbar_kanan=topbar_kanan)
