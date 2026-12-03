"""Layar Catatan akhir paket di shell Panel Guru v2 (P6a, mockup "Catatan akhir paket").

Baris aksi memuat "Simpan catatan" dan "Lihat Laporan Perkembangan" (mockup). Tautan itu menaut ke kartu di bawah kartu
catatan: laporan yang sama seperti dilihat orang tua, dibaca saja dan tanpa tombol cetak. Field form sama dengan versi
lama: {token, teks}.
"""
from __future__ import annotations

import html
from typing import Mapping

import guru_v2_shell as S
import laporan_perkembangan as lp
from orang_tua_style import GAYA_ORTU
from peta_browser import SKRIP_CETAK

P = S.P
ID_HITUNG = "catatan-akhir-hitung"
ID_LAPORAN = "laporan-perkembangan"
LABEL_LAPORAN = "Lihat Laporan Perkembangan"
COPY_LAPORAN_KOSONG = "Laporan Perkembangan muncul di halaman orang tua setelah anak menyelesaikan cek ulang."


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def subjudul(data: Mapping) -> str:
    """"Private · 8 dari 8 sesi selesai, 2 Des" dari titik paket; bagian tanggal hilang bila belum ada sesi selesai."""
    jenis = "Mini Class" if data.get("mini") else "Private"
    titik = data.get("titik") or ()
    selesai = [t for t in titik if t.get("sudah_mulai")]
    teks = "%s · %d dari %d sesi selesai" % (jenis, len(selesai), len(titik))
    return teks + (", %s" % data["tanggal_akhir"] if data.get("tanggal_akhir") else "")


def _baris_aksi() -> str:
    return ('<div class="%sbaris-aksi"><button class="%st %st-teal" type="submit">Simpan catatan</button>'
            '<a class="%st %st-garis" href="#%s">%s</a></div>'
            % (P, P, P, P, P, ID_LAPORAN, _e(LABEL_LAPORAN)))


def _form(data: Mapping) -> str:
    return (
        '<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
        '<label class="%slbl" for="catatan-akhir-teks">Catatan</label>'
        '<textarea class="%scatatan" id="catatan-akhir-teks" name="teks" maxlength="%d" rows="6" required '
        'data-hitung-karakter="%s">%s</textarea>'
        '<p class="%sbantu"><span id="%s">%d</span>/%d karakter · Catatan tampil di Laporan Perkembangan orang tua.</p>'
        '%s</form>'
        % (_e(data["aksi"]), _e(data["token"]), P, P, int(data["maks"]), ID_HITUNG, _e(data["teks"]),
           P, ID_HITUNG, len(data["teks"]), int(data["maks"]), _baris_aksi())
    )


def _tanpa_cetak(kartu: str) -> str:
    """Buang tombol cetak dan skriptanya persis seperti dirender `laporan_perkembangan`: `window.print()` di shell guru
    ikut mencetak sidebar Panel Guru."""
    return kartu.replace(lp._tombol_cetak(), "").replace("<script>%s</script>" % SKRIP_CETAK, "")


def _kartu_laporan(data: Mapping) -> str:
    """Kartu "Laporan Perkembangan" di bawah catatan; isinya teks kosong bila belum ada cek ulang berskor."""
    kartu = lp.kartu_html(data.get("perkembangan"), data["nama"])
    if kartu:
        # Kartu laporan sudah membawa judul h2 "Laporan Perkembangan"; jangan diulang.
        kepala, badan = "", "<style>%s</style>%s" % (GAYA_ORTU, _tanpa_cetak(kartu))
    else:
        kepala, badan = "<h3>Laporan Perkembangan</h3>", '<p class="%ssub">%s</p>' % (P, _e(COPY_LAPORAN_KOSONG))
    return ('<section class="%sk" id="%s">%s<p class="%ssub">Seperti dilihat orang tua.</p>%s</section>'
            % (P, ID_LAPORAN, kepala, P, badan))


def isi(data: Mapping) -> str:
    return (
        S.kembali("/guru", "Beranda")
        + S.judul("Catatan akhir paket: %s" % data["nama"], subjudul(data))
        + S.kartu('<h3>Catatan untuk orang tua</h3><p class="%ssub">Tulis satu catatan ringkas untuk orang tua: '
                  'kemajuan, kebiasaan belajar, dan saran berikutnya. Tanpa nomor telepon atau data pribadi. '
                  'Maks. %d karakter.</p>%s' % (P, int(data["maks"]), _form(data)))
        + _kartu_laporan(data)
    )


def halaman(data: Mapping, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    return S.halaman("/guru", menu, isi(data), judul="Catatan akhir paket", nama=nama_guru, wa=wa,
                     sub_profil="Guru matematika SD · 3–6")
