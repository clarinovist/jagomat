"""Bagian "Pindahkan murid dan kelompok" di konfirmasi Nonaktifkan guru (admin); murni, tanpa I/O dan tanpa JavaScript.

Semua nilai di-escape. Tanpa kontak orang tua, kredensial, atau kode diagnosis. Private: pilih guru tujuan (bawaan = saran sistem)
lalu Pindahkan, atau "Pindahkan semua ke saran sistem". Mini: hanya butir dengan tautan ke Ubah kelompok (tidak dipindah otomatis).
"""
from __future__ import annotations

from typing import List, Mapping, Optional

from admin_komponen import e

RUTE_PINDAH = "/admin/guru/nonaktifkan/pindah"
RUTE_PINDAH_SEMUA = "/admin/guru/nonaktifkan/pindah-semua"
RUTE_KELOMPOK = "/admin/kelas/kelompok"
RUTE_KAPASITAS = "/admin/jadwal/kapasitas"
AKSI_PINDAH = "guru_serah_pindah"
AKSI_PINDAH_SEMUA = "guru_serah_pindah_semua"
FIELD_ID, FIELD_TUJUAN = "id", "guru_id"
MAKS_TAMPIL = 60
COPY_JUDUL = "1. Pindahkan murid dan kelompok"
COPY_PENJELAS = (
    "Hanya jadwal yang belum mulai yang dipindah. Riwayat, honor, dan pertemuan yang sudah lewat tetap atas nama guru ini. "
    "Nonaktifkan baru bisa setelah semua butir di bawah selesai.")
COPY_BERES = "Tidak ada murid atau kelompok yang masih dipegang guru ini."
COPY_TANPA_CALON = "Belum ada guru kosong di semua jam murid ini."
COPY_MINI = "Ganti guru kelompok di halaman kelompok (Ubah kelompok); berlaku untuk seluruh pertemuan kelompok."
COPY_SISA = ("Ada %d pertemuan belum mulai yang masih atas nama guru ini di luar daftar di atas (misalnya pengganti satu kali). "
             "Alihkan lewat Ketersediaan guru.")
COPY_TERTAHAN = "Nonaktifkan terbuka setelah semua butir dipindahkan, supaya tidak ada anak yang tertinggal tanpa guru."
COPY_TERPOTONG = "Menampilkan %d butir pertama; selesaikan dulu, lalu buka halaman ini lagi untuk sisanya."
Token = Mapping[str, str]


def _hidden(nama: str, nilai: str) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (nama, e(nilai))


def _token(token: Token) -> str:
    return _hidden("csrf", token["csrf"]) + _hidden("tinjauan", token["tinjauan"])


def _form_pindah(id_akun: str, row: dict) -> str:
    opsi = "".join('<option value="%s"%s>%s</option>' % (e(g), " selected" if g == row["saran"] else "", e(nama))
                   for g, nama in row["calon"])
    return (
        '<form class="admin-form-bagian" method="post" action="%s">%s%s'
        '<label>Guru tujuan<select name="%s" required>%s</select></label>'
        '<button class="admin-tombol admin-tombol-sekunder" type="submit">Pindahkan</button></form>'
        % (RUTE_PINDAH, _token(row["token"]), _hidden(FIELD_ID, id_akun), FIELD_TUJUAN, opsi))


def _baris_private(id_akun: str, row: dict) -> str:
    aksi = _form_pindah(id_akun, row) if row["calon"] else '<p class="admin-meta">%s</p>' % e(COPY_TANPA_CALON)
    return ('<li class="admin-entri"><b>%s</b><br><span class="admin-meta">Private · %s</span>%s</li>'
            % (e(row["label"]), e(row["sub"]), aksi))


def _baris_mini(row: dict) -> str:
    return ('<li class="admin-entri"><b>%s</b><br><span class="admin-meta">Kelompok Mini · %s</span>'
            '<p class="admin-meta">%s <a href="%s?id=%s">Buka kelompok</a></p></li>'
            % (e(row["label"]), e(row["sub"]), e(COPY_MINI), RUTE_KELOMPOK, e(row["ref"])))


def bagian_serah(id_akun: str, baris: List[dict], sisa_sesi: int, token_semua: Optional[Token], *,
                 jumlah_private: int) -> str:
    """Kartu serah-terima. `baris` = view-model per butir (Private lalu Mini); kosong dan sisa 0 = beres."""
    if not baris and not sisa_sesi:
        return '<section class="admin-kartu"><h3>%s</h3><p class="admin-meta">%s</p></section>' % (e(COPY_JUDUL), e(COPY_BERES))
    tampil = baris[:MAKS_TAMPIL]
    daftar = "".join(_baris_private(id_akun, r) if r["jenis"] == "private" else _baris_mini(r) for r in tampil)
    semua = ""
    if token_semua and any(r["jenis"] == "private" and r["calon"] for r in baris):
        semua = ('<form class="admin-form-bagian" method="post" action="%s">%s%s'
                 '<button class="admin-tombol" type="submit">Pindahkan semua murid Private ke saran sistem</button></form>'
                 % (RUTE_PINDAH_SEMUA, _token(token_semua), _hidden(FIELD_ID, id_akun)))
    catatan = ""
    if len(baris) > MAKS_TAMPIL:
        catatan += '<p class="admin-meta">%s</p>' % e(COPY_TERPOTONG % MAKS_TAMPIL)
    if sisa_sesi:
        catatan += '<p class="admin-meta">%s <a href="%s">Ketersediaan guru</a></p>' % (e(COPY_SISA % sisa_sesi), RUTE_KAPASITAS)
    return ('<section class="admin-kartu"><h3>%s (%d)</h3><p class="admin-meta">%s</p><ul class="admin-entri-daftar">%s</ul>%s%s'
            '<p class="admin-meta">%s</p></section>'
            % (e(COPY_JUDUL), len(baris), e(COPY_PENJELAS), daftar, semua, catatan, e(COPY_TERTAHAN)))
