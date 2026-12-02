"""Layar Catatan akhir paket di shell Panel Guru v2 (P6a, mockup "Catatan akhir paket").

Mockup memuat tautan "Lihat Laporan Perkembangan"; guru belum punya rute untuk laporan itu, jadi tautan tidak
dirender (opsi teraman, dicatat di plan P6). Field form sama dengan versi lama: {token, teks}.
"""
from __future__ import annotations

import html
from typing import Mapping

import guru_v2_shell as S

P = S.P
ID_HITUNG = "catatan-akhir-hitung"


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def subjudul(data: Mapping) -> str:
    """"Private · 8 dari 8 sesi selesai, 2 Des" dari titik paket; bagian tanggal hilang bila belum ada sesi selesai."""
    jenis = "Mini Class" if data.get("mini") else "Private"
    titik = data.get("titik") or ()
    selesai = [t for t in titik if t.get("sudah_mulai")]
    teks = "%s · %d dari %d sesi selesai" % (jenis, len(selesai), len(titik))
    return teks + (", %s" % data["tanggal_akhir"] if data.get("tanggal_akhir") else "")


def isi(data: Mapping) -> str:
    form = (
        '<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
        '<label class="%slbl" for="catatan-akhir-teks">Catatan</label>'
        '<textarea class="%scatatan" id="catatan-akhir-teks" name="teks" maxlength="%d" rows="6" required '
        'data-hitung-karakter="%s">%s</textarea>'
        '<p class="%sbantu"><span id="%s">%d</span>/%d karakter · Catatan tampil di Laporan Perkembangan orang tua.</p>'
        '<div class="%sbaris-aksi"><button class="%st %st-teal" type="submit">Simpan catatan</button></div></form>'
        % (_e(data["aksi"]), _e(data["token"]), P, P, int(data["maks"]), ID_HITUNG, _e(data["teks"]),
           P, ID_HITUNG, len(data["teks"]), int(data["maks"]), P, P, P)
    )
    return (
        S.kembali("/guru", "Beranda")
        + S.judul("Catatan akhir paket: %s" % data["nama"], subjudul(data))
        + S.kartu('<h3>Catatan untuk orang tua</h3><p class="%ssub">Tulis satu catatan ringkas untuk orang tua: '
                  'kemajuan, kebiasaan belajar, dan saran berikutnya. Tanpa nomor telepon atau data pribadi. '
                  'Maks. %d karakter.</p>%s' % (P, int(data["maks"]), form))
    )


def halaman(data: Mapping, *, menu: list, nama_guru: str, wa: str = "") -> bytes:
    return S.halaman("/guru", menu, isi(data), judul="Catatan akhir paket", nama=nama_guru, wa=wa,
                     sub_profil="Guru matematika SD · 3–6")
