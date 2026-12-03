"""Renderer kartu Unggah contoh soal di tab Bank soal (P7g-2): tanpa warna hex; satu skrip kecil `SKRIP_UNGGAH` untuk zona seret.

Pemanggil (`admin_lomba_contoh_http`) hanya merender bila sakelar `lomba_unggah_aktif` hidup. Tampilan Basic (tanpa
cookie) menerima `token_*` None: tabel tampil, form tidak. Semua nilai dinamis di-escape dengan `admin_komponen.e`.
"""
from __future__ import annotations

from typing import Callable, Mapping, Optional, Sequence, Tuple

import contest_bank as BANK
import lomba_contoh_bentuk as B
from admin_komponen import e
from admin_pola import chip, tanggal_wib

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
COPY_BERKAS = "PDF, JPG, atau PNG · beberapa berkas sekaligus · maks. 20 MB per berkas"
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
TOMBOL_UNGGAH = "Unggah dan mulai pemetaan"
ZONA_TEKS = "Pilih atau seret berkas soal"
JUDUL_TENTANG = "Tentang contoh soal"
COPY_FORMAT_LABEL = "Format lomba"
PLACEHOLDER_FORMAT = "25 soal · 90 menit · ada isian"
TEKS_DISUSUN = "Disusun"
SKRIP_UNGGAH = (
    "(function(){var z=document.querySelector('[data-zona-berkas]');if(!z){return;}"
    "var i=z.querySelector('input[type=file]');"
    "function aktif(e,nyala){e.preventDefault();z.classList.toggle('admin-zona-aktif',nyala);}"
    "z.addEventListener('dragenter',function(e){aktif(e,true);});"
    "z.addEventListener('dragover',function(e){aktif(e,true);});"
    "z.addEventListener('dragleave',function(e){aktif(e,false);});"
    "z.addEventListener('drop',function(e){aktif(e,false);"
    "if(i&&e.dataTransfer&&e.dataTransfer.files.length){i.files=e.dataTransfer.files;}});})();"
)
TOMBOL_HAPUS = "Hapus"
JENIS = {"application/pdf": "PDF", "image/png": "PNG", "image/jpeg": "JPG"}
KELAS = {"3-4": "SD kelas 3–4", "5-6": "SD kelas 5–6"}
MEGABYTE = 1024 * 1024
KILOBYTE = 1024
JUDUL_TABEL = "Contoh yang sudah diunggah"
KODE_BANK_BARU = "baru"
COPY_BANK_BARU_PILIH = "Bank baru…"
COPY_BANK_BARU = "Isi nama hanya bila memilih Bank baru. Bank draf tidak tampil sebagai pilihan event."
TEKS_BELUM = "Belum"


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in KODE_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _hidden(nama: str, nilai: str) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (e(nama), e(nilai))


def _pilih_bank(draf: Sequence[Mapping] = ()) -> str:
    bank = (list(BANK.BANK_LOMBA.items()) + [(d["id"], d["nama"]) for d in draf]
            + [(KODE_BANK_BARU, COPY_BANK_BARU_PILIH)])
    return "".join('<option value="%s">%s</option>' % (e(kode), e(nama)) for kode, nama in bank)


def _pilih_kelas() -> str:
    return "".join('<option value="%s">%s</option>' % (e(kode), e(nama)) for kode, nama in KELAS.items())


def _zona_berkas() -> str:
    return ('<label class="admin-zona-berkas" data-zona-berkas>%s<input type="file" name="berkas" multiple required '
            'accept="%s"></label><p class="admin-meta">%s</p>' % (e(ZONA_TEKS), ACCEPT_BERKAS, e(COPY_BERKAS)))


def _bagian_format() -> str:
    return ('<label>%s<input type="text" name="format_lomba" maxlength="%d" placeholder="%s"></label>'
            '<p class="admin-meta">%s</p>'
            % (e(COPY_FORMAT_LABEL), B.MAKS_FORMAT_LOMBA, e(PLACEHOLDER_FORMAT), e(COPY_FORMAT_BEDA_KET)))


def _form_unggah(token: str, draf: Sequence[Mapping]) -> str:
    return (
        '<form method="post" enctype="multipart/form-data" action="%s">%s%s'
        '<h3>%s</h3>'
        '<label>Sumber<input type="text" name="sumber" maxlength="80" required></label>'
        '<label>Kelas sasaran<select name="kelas" required>%s</select></label>'
        '<label>Masuk ke bank<select name="bank" required>%s</select></label>'
        '<label>Nama bank baru<input type="text" name="bank_baru" maxlength="%d"></label>'
        '<p class="admin-meta">%s</p>%s'
        '<p class="admin-meta">%s</p><p class="admin-meta">%s</p><p class="admin-meta">%s</p>'
        '<button class="admin-tombol" type="submit">%s</button></form>'
        % (RUTE_UNGGAH, _hidden("token", token), _zona_berkas(), e(JUDUL_TENTANG), _pilih_kelas(), _pilih_bank(draf),
           B.MAKS_NAMA_DRAF, COPY_BANK_BARU, _bagian_format(), COPY_REFERENSI, COPY_PRIVAT, COPY_ANAK, TOMBOL_UNGGAH)
    )


def kartu_unggah(token_unggah: Optional[str], draf: Sequence[Mapping] = ()) -> str:
    """Kartu langkah 1-4 dan form unggah; tanpa token (Basic) hanya teks baca-saja."""
    langkah = "".join("<li>%s</li>" % e(teks) for teks in LANGKAH)
    isi = COPY_TANPA_SESI if token_unggah is None else _form_unggah(token_unggah, draf)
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


def _baris_berkas(baris: Mapping, token_hapus: Optional[Callable[[str], str]], status_teks: str = "") -> str:
    unduh = '<a class="admin-tautan" href="%s/%s/unduh">%s</a>' % (RUTE, e(baris["id"]), "Unduh")
    petakan = '<a class="admin-tautan" href="%s/%s">%s</a>' % (RUTE, e(baris["id"]), "Petakan")
    hapus = "" if token_hapus is None else _form_hapus(baris["id"], token_hapus(baris["id"]))
    return ('<tr><td data-l="Nama">%s</td><td data-l="Jenis">%s</td><td data-l="Ukuran" data-angka>%s</td>'
            '<td data-l="Sumber">%s</td><td data-l="Kelas">%s</td><td data-l="Diunggah">%s</td>'
            '<td data-l="Status">%s</td><td data-l="Aksi">%s %s %s</td></tr>'
            % (e(baris["nama_tampil"]), e(JENIS.get(baris["mime"], "?")), ukuran_teks(baris["ukuran"]),
               e(baris["sumber"]), e(KELAS.get(baris["kelas_sasaran"], baris["kelas_sasaran"])),
               e(tanggal_wib(baris["diunggah"])), e(status_teks), unduh, petakan, hapus))


def _kartu_tabel(isi: str) -> str:
    return '<section class="admin-kartu" id="contoh-berkas"><h2>%s</h2>%s</section>' % (e(JUDUL_TABEL), isi)


def tabel_berkas(daftar: Sequence[Mapping], token_hapus: Optional[Callable[[str], str]],
                 status_per_berkas: Optional[Mapping[str, str]] = None) -> str:
    if not daftar:
        return _kartu_tabel('<p class="admin-meta">%s</p>' % e(COPY_KOSONG))
    status_map = status_per_berkas or {}
    baris = "".join(_baris_berkas(satu, token_hapus, status_map.get(satu["id"], "")) for satu in daftar)
    return _kartu_tabel('<div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu"><thead><tr>'
            '<th>Nama</th><th>Jenis</th><th data-angka>Ukuran</th><th>Sumber</th><th>Kelas</th><th>Diunggah</th>'
            '<th>Status</th><th>Aksi</th></tr></thead><tbody>%s</tbody></table></div>' % baris)


def baris_draf(pasangan: Sequence[Tuple[Mapping, Mapping]]) -> str:
    """Baris tabel Bank soal untuk tiap bank draf: (draf, angka dari lomba_contoh_status.ringkas_bank)."""
    return "".join(_baris_draf(draf, angka) for draf, angka in pasangan)


def _baris_draf(draf: Mapping, angka: Mapping) -> str:
    keterangan = " · ".join((
        "Disusun dari %d unggahan contoh" % angka["unggahan"],
        "%d tercakup dari %d contoh soal" % (angka["tercakup"], angka["total"]),
        "%d jenis baru atau varian menunggu keputusan Pemilik" % angka["menunggu"],
    ))
    return ('<tr><td data-l="Bank soal"><b>%s</b><br><small class="admin-meta">%s</small></td>'
            '<td data-l="Jenis soal">—</td><td data-l="Sebaran topik">—</td><td data-l="Dipakai">%s</td>'
            '<td data-l="Status">%s</td></tr>' % (e(draf["nama"]), e(keterangan), e(TEKS_BELUM), chip(TEKS_DISUSUN)))


def bagian_unggah(daftar: Optional[Sequence[Mapping]], token_unggah: Optional[str],
                  token_hapus: Optional[Callable[[str], str]], hasil: Optional[str], *,
                  draf: Sequence[Mapping] = (), status_per_berkas: Optional[Mapping[str, str]] = None) -> str:
    """Seluruh isi tab Bank soal untuk unggahan: umpan balik, kartu unggah, dan tabel berkas (None = tak terbaca, tanpa tabel)."""
    tabel = "" if daftar is None else tabel_berkas(daftar, token_hapus, status_per_berkas)
    return _umpan_balik(hasil) + kartu_unggah(token_unggah, draf) + tabel
