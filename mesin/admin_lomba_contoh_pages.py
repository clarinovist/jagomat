"""Renderer kartu Unggah contoh soal di tab Bank soal (P7g-2): murni, tanpa JavaScript dan tanpa warna hex.

Pemanggil (`admin_lomba_contoh_http`) hanya merender bila sakelar `lomba_unggah_aktif` hidup. Tampilan Basic (tanpa
cookie) menerima `token_*` None: tabel tampil, form tidak. Semua nilai dinamis di-escape dengan `admin_komponen.e`.
"""
from __future__ import annotations

from typing import Callable, Mapping, Optional, Sequence

import contest_bank as BANK
from admin_komponen import e
from admin_pola import tanggal_wib

RUTE = "/admin/lomba/contoh"
RUTE_UNGGAH = RUTE + "/unggah"
KUNCI_HASIL = "hasil"
HASIL_UNGGAH, HASIL_HAPUS = "unggah", "hapus"
KODE_HASIL = frozenset((HASIL_UNGGAH, HASIL_HAPUS))
COPY_HASIL = {
    HASIL_UNGGAH: "Contoh soal tersimpan sebagai privat admin. Tidak tampil ke guru atau anak.",
    HASIL_HAPUS: "Berkas contoh dihapus permanen.",
}
JUDUL_KARTU = "Unggah contoh soal"
LANGKAH = ("Unggah", "Tim memetakan", "Pemilik memilih", "Template dibuat dan diuji, lalu masuk bank soal")
ACCEPT_BERKAS = ".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
COPY_BERKAS = "PDF, JPG, atau PNG · beberapa berkas sekaligus (maks. 5) · maks. 20 MB per berkas"
COPY_REFERENSI = ("Berkas ini hanya dipakai sebagai referensi gaya dan topik. "
                  "Soal dibuat ulang dengan angka dan cerita baru, tidak disalin.")
COPY_PRIVAT = "Berkas contoh disimpan privat untuk admin. Tidak tampil ke guru atau anak."
COPY_ANAK = "Jangan unggah lembar jawab yang memuat nama anak."
COPY_FORMAT_BEDA = "Format lomba berbeda dari 35 soal"
COPY_FORMAT_BEDA_KET = "Bila berbeda dari 35 soal, format event perlu kode baru (lihat tab Event)."
COPY_HAPUS = ("Hapus berkas ini permanen? Berkas tidak bisa dipulihkan; "
              "catatan pemetaan nanti tetap tersimpan sebagai riwayat.")
COPY_KOSONG = "Belum ada contoh soal yang diunggah."
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengunggah atau menghapus."
TOMBOL_UNGGAH = "Unggah"
TOMBOL_HAPUS = "Hapus"
JENIS = {"application/pdf": "PDF", "image/png": "PNG", "image/jpeg": "JPG"}
KELAS = {"3-4": "SD kelas 3–4", "5-6": "SD kelas 5–6"}
MEGABYTE = 1024 * 1024
KILOBYTE = 1024
JUDUL_TABEL = "Contoh yang sudah diunggah"


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in KODE_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _hidden(nama: str, nilai: str) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (e(nama), e(nilai))


def _pilih_bank() -> str:
    return "".join('<option value="%s">%s</option>' % (e(bank_id), e(nama))
                   for bank_id, nama in BANK.BANK_LOMBA.items())


def _pilih_kelas() -> str:
    return "".join('<option value="%s">%s</option>' % (e(kode), e(nama)) for kode, nama in KELAS.items())


def _form_unggah(token: str) -> str:
    return (
        '<form method="post" enctype="multipart/form-data" action="%s">%s'
        '<label>Berkas contoh<input type="file" name="berkas" multiple required accept="%s"></label>'
        '<p class="admin-meta">%s</p>'
        '<label>Sumber<input type="text" name="sumber" maxlength="80" required></label>'
        '<label>Kelas sasaran<select name="kelas" required>%s</select></label>'
        '<label>Masuk ke bank<select name="bank" required>%s</select></label>'
        '<label class="admin-pilihan"><input type="checkbox" name="format_beda" value="1"> %s</label>'
        '<p class="admin-meta">%s</p>'
        '<p class="admin-meta">%s</p><p class="admin-meta">%s</p><p class="admin-meta">%s</p>'
        '<button class="admin-tombol" type="submit">%s</button></form>'
        % (RUTE_UNGGAH, _hidden("token", token), ACCEPT_BERKAS, COPY_BERKAS, _pilih_kelas(), _pilih_bank(),
           COPY_FORMAT_BEDA, COPY_FORMAT_BEDA_KET, COPY_REFERENSI, COPY_PRIVAT, COPY_ANAK, TOMBOL_UNGGAH)
    )


def kartu_unggah(token_unggah: Optional[str]) -> str:
    """Kartu langkah 1-4 dan form unggah; tanpa token (Basic) hanya teks baca-saja."""
    langkah = "".join("<li>%s</li>" % e(teks) for teks in LANGKAH)
    isi = COPY_TANPA_SESI if token_unggah is None else _form_unggah(token_unggah)
    return ('<section class="admin-kartu" id="unggah-contoh"><h2>%s</h2><ol class="admin-meta">%s</ol>%s</section>'
            % (e(JUDUL_KARTU), langkah, isi))


def _form_hapus(berkas_id: str, token: str) -> str:
    return ('<form method="post" action="%s/%s/hapus" data-konfirmasi="%s">%s<button class="admin-tombol" type="submit">'
            '%s</button></form>' % (RUTE, e(berkas_id), e(COPY_HAPUS), _hidden("token", token), TOMBOL_HAPUS))


def ukuran_teks(ukuran: int) -> str:
    """Ukuran berkas ringkas: di bawah 1 MB dalam KB (dibulatkan ke atas), selain itu MB satu desimal."""
    if ukuran < MEGABYTE:
        return "%d KB" % max(1, -(-ukuran // KILOBYTE))
    return "%.1f MB" % (ukuran / MEGABYTE)


def _baris_berkas(baris: Mapping, token_hapus: Optional[Callable[[str], str]]) -> str:
    unduh = '<a class="admin-tautan" href="%s/%s/unduh">%s</a>' % (RUTE, e(baris["id"]), "Unduh")
    hapus = "" if token_hapus is None else _form_hapus(baris["id"], token_hapus(baris["id"]))
    return ('<tr><td data-l="Nama">%s</td><td data-l="Jenis">%s</td><td data-l="Ukuran" data-angka>%s</td>'
            '<td data-l="Sumber">%s</td><td data-l="Kelas">%s</td><td data-l="Diunggah">%s</td>'
            '<td data-l="Aksi">%s %s</td></tr>'
            % (e(baris["nama_tampil"]), e(JENIS.get(baris["mime"], "?")), ukuran_teks(baris["ukuran"]),
               e(baris["sumber"]), e(KELAS.get(baris["kelas_sasaran"], baris["kelas_sasaran"])),
               e(tanggal_wib(baris["diunggah"])), unduh, hapus))


def _kartu_tabel(isi: str) -> str:
    return '<section class="admin-kartu" id="contoh-berkas"><h2>%s</h2>%s</section>' % (e(JUDUL_TABEL), isi)


def tabel_berkas(daftar: Sequence[Mapping], token_hapus: Optional[Callable[[str], str]]) -> str:
    if not daftar:
        return _kartu_tabel('<p class="admin-meta">%s</p>' % e(COPY_KOSONG))
    baris = "".join(_baris_berkas(satu, token_hapus) for satu in daftar)
    return _kartu_tabel('<div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu"><thead><tr>'
            '<th>Nama</th><th>Jenis</th><th data-angka>Ukuran</th><th>Sumber</th><th>Kelas</th><th>Diunggah</th>'
            '<th>Aksi</th></tr></thead><tbody>%s</tbody></table></div>' % baris)


def bagian_unggah(daftar: Optional[Sequence[Mapping]], token_unggah: Optional[str],
                  token_hapus: Optional[Callable[[str], str]], hasil: Optional[str]) -> str:
    """Seluruh isi tab Bank soal untuk unggahan: umpan balik, kartu unggah, dan tabel berkas (None = tak terbaca, tanpa tabel)."""
    tabel = "" if daftar is None else tabel_berkas(daftar, token_hapus)
    return _umpan_balik(hasil) + kartu_unggah(token_unggah) + tabel
