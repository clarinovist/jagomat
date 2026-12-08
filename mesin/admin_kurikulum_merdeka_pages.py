"""Renderer HTML murni halaman admin "Kurikulum" (papan P14: satu kelas per tab; tanpa JS, tanpa I/O).

Tiap bab satu baris ringkas (judul, jenis soal, variasi, dipakai, status, aksi sebaris; keputusan Pemilik 6 Des:
angka soal tampil, tidak lagi tersembunyi). Rincian (sub-bab, Soal Jagomat) ada di <details> "Rincian" di bawah judul bab; "Pemetaan CP" membuka baris
colspan di bawah bab (`:target`, tanpa JS). Data (status, jenis, variasi, pemakaian) dihitung `kurikulum_kelas_hitung` dan disuntikkan pemanggil.
Hanya bab kelas terpilih yang dirender, jadi halaman tidak lagi 8.700 px. Form CP dan cetakan merender N+1 baris
(terisi + satu baris kosong), bukan 12/4/5 slot kosong. Halaman hanya menampilkan agregat; tidak ada data atau
jawaban anak.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode

import admin_kurikulum_cetakan_ai_pages as ui_ai
import admin_kurikulum_cp_pages as cp_ui
import admin_kurikulum_pages as peta_ui
import admin_pola
from admin_komponen import e
import kurikulum_kelas as kk
import kurikulum_cp as kcp
import kurikulum_kelas_hitung as hitung
from template_labels import nama_tipe_soal

RUTE = "/admin/kurikulum"
RUTE_BUAT = "/admin/kurikulum/buat"
RUTE_CETAKAN = "/admin/kurikulum/cetakan"
RUTE_DETAIL_CP = "/admin/kurikulum/cp-detail"
TANPA_DATA = "–"
# Satu-satunya kurikulum yang ada di `kurikulum_katalog` saat ini (sumbu kurikulum, T6).
KURIKULUM_ADA = ("Merdeka",)
# Kurikulum dan jalur yang tampil di mockup tetapi belum dinyalakan (chip nonaktif "· nanti").
KURIKULUM_NANTI = ("Cambridge", "OSN (pengayaan)")
# Kolom ringkas: S2 + Variasi/Dipakai (Pemilik 6 Des); di HP tabel menjadi kartu (`admin-tabel-kartu`).
KOLOM = ("Bab", "Jenis soal", "Variasi", "Dipakai", "Status", "Aksi")
# Kelas CSS pil status (mockup): hijau sudah ada, amber perlu disempurnakan, netral belum ada.
KELAS_PIL_STATUS = {
    hitung.STATUS_ADA: "kur-pil-ada",
    hitung.STATUS_SEBAGIAN: "kur-pil-sebagian",
    hitung.STATUS_BELUM: "kur-pil-belum",
}
KETERANGAN_KOLOM = (
    ("Bab", 'Judul bab di buku siswa kelas itu. Rincian di bawahnya memuat pokok bahasan, jenis soal Jagomat '
            'yang melatihnya, dan cetakan berpola aktif buatan admin (baris "Cetakan").'),
    ("Jenis soal", "Berapa macam soal yang tersedia untuk bab itu di kelas tersebut."),
    ("Variasi", 'Berapa soal berbeda yang bisa dibuat generator untuk bab itu. Angka tanpa tanda itu tepat, "±" '
                'perkiraan dari %d contoh, "≥" berarti paling sedikit sebanyak itu (contohnya semua berbeda, '
                'jumlah pastinya tidak dihitung).' % hitung.JUMLAH_SAMPEL),
    ("Dipakai", "Soal yang sudah pernah dibuat untuk latihan anak di level kelas itu."),
    ("Status", "Sudah ada soal, perlu disempurnakan (soal ada tetapi belum pas), atau belum ada soal."),
    ("Aksi", "Pemetaan CP membuka form butir CP grup soal bab ini; Pratinjau soal membuat contoh soal dari bab itu, "
             "hanya untuk dilihat; Cetakan membuka cetakan berpola bab itu."),
)
CATATAN_TUTUP = (
    'Jenis soal bertanda "belum dinyalakan" sudah ada di kode tetapi sakelar rilisnya masih mati di server ini, '
    "jadi belum dihitung dalam variasi dan belum bisa dibuatkan contoh."
)
TokenCP = Mapping[Tuple[str, str], Tuple[str, str]]


def url_buat(kelas: int, bab: int) -> str:
    return "%s?%s" % (RUTE_BUAT, urlencode({"kelas": kelas, "bab": bab}))


def url_cetakan(kelas: int, bab: int) -> str:
    return "%s?%s" % (RUTE_CETAKAN, urlencode({"kelas": kelas, "bab": bab}))


def url_kelas(kelas: int) -> str:
    return "%s?%s" % (RUTE, urlencode({"kelas": kelas}))


def _nama_pelatih(p: hitung.PelatihKelas) -> str:
    isi = "%s · %s" % (e(p.nama_topik), e(p.nama_grup))
    if not p.tersedia:
        ada = ", ".join(str(k) for k in p.kelas_lain)
        return isi + ' <span class="admin-meta">(%s)</span>' % (
            "baru ada di kelas %s" % ada if ada else "belum ada di kelas mana pun")
    if p.kecocokan == "sebagian":
        isi += ' <span class="admin-meta">(sebagian)</span>'
    return isi


def _sel_soal(b: hitung.RingkasanBab) -> str:
    baris = [_nama_pelatih(p) for p in b.pelatih]
    baris += ["Cetakan: %s" % e(c.cetakan.judul) for c in b.cetakan]
    return "<br>".join(baris) or '<span class="admin-meta">-</span>'


def ribuan(n: int) -> str:
    """Bilangan bulat dengan titik ribuan (gaya Indonesia): 15179 -> "15.179"."""
    return "{:,}".format(n).replace(",", ".")


def teks_variasi(v: hitung.VariasiBab) -> str:
    """"≥N" bila ada template yang contohnya semua berbeda (batas bawah), "±N" perkiraan, "N" tepat."""
    awalan = {hitung.JENIS_BANYAK: "≥", hitung.JENIS_PERKIRAAN: "±"}.get(v.jenis, "")
    return awalan + ribuan(v.total)


def _variasi_kelas(bab: Sequence[hitung.RingkasanBab]) -> hitung.VariasiBab:
    """Gabungan variasi semua bab satu kelas (untuk baris kepala kartu kelas)."""
    return hitung.VariasiBab(sum(b.variasi.total for b in bab), any(b.variasi.ada_banyak for b in bab),
                             any(b.variasi.ada_perkiraan for b in bab), (), ())


def _teks_dipakai(nilai: Optional[int]) -> str:
    return TANPA_DATA if nilai is None else ribuan(nilai)


def _sel_variasi(b: hitung.RingkasanBab) -> str:
    v = b.variasi
    isi = e(teks_variasi(v))
    for label, daftar in ((hitung.CATATAN_TUTUP, v.tertutup), (hitung.CATATAN_GALAT, v.galat)):
        if daftar:
            isi += '<br><span class="admin-meta">%s: %s</span>' % (
                e(label), e(", ".join(nama_tipe_soal(t) for t in daftar)))
    return isi


def _pemetaan_cp(b: hitung.RingkasanBab, per_grup: Mapping[Tuple[str, str], object],
                 token_cp: Optional[TokenCP]) -> str:
    """Isi Pemetaan CP: form CP yang ADA untuk tiap grup soal yang melatih bab ini (di baris terbuka bawah bab)."""
    if not b.pelatih:
        return '<p class="admin-meta">Belum ada grup soal untuk dipetakan.</p>'
    bagian = []
    for p in b.pelatih:
        kunci = (p.topik_id, p.kode)
        item = per_grup.get(kunci)
        if item is None:
            continue
        if token_cp is None or kunci not in token_cp:
            isi = '<p class="admin-meta">%s</p>' % e(cp_ui.COPY_TANPA_SESI)
        else:
            isi = cp_ui._form_ubah(item, token_cp[kunci])
        bagian.append(
            '<li><p class="kurikulum-kepala">%s · %s <code>%s</code></p>%s'
            '<p class="admin-meta"><a href="%s">Riwayat &amp; kembalikan</a></p></li>' % (
                e(p.nama_topik), e(p.nama_grup), e(p.kode), isi,
                e(peta_ui.url_ubah(p.topik_id, p.kode))))
    if not bagian:
        return '<p class="admin-meta">Grup bab ini belum ada di katalog CP.</p>'
    return '<ul class="kurikulum-daftar" aria-label="Butir CP grup bab ini">%s</ul>' % "".join(bagian)


def _sel_aksi(kelas: int, b: hitung.RingkasanBab, draf_ai: bool, per_grup: Mapping[Tuple[str, str], object],
              token_cp: Optional[TokenCP]) -> str:
    """Aksi sebaris (mockup): Pemetaan CP, Pratinjau soal, lalu Cetakan (dan draf AI bila tersedia)."""
    aksi = []
    if b.jenis - len(b.variasi.tertutup) > 0:
        aksi.append(admin_pola.tombol_baris("Pratinjau soal", url_buat(kelas, b.nomor)))
    if draf_ai and b.status in (hitung.STATUS_BELUM, hitung.STATUS_SEBAGIAN):
        # Tautan GET ke halaman cetakan bab itu; tombol POST (dengan sandi ulang) hanya ada di sana.
        aksi.append(admin_pola.tombol_baris(ui_ai.LABEL_TAUTAN_TABEL, url_cetakan(kelas, b.nomor)))
    aksi.append(admin_pola.tombol_baris("Cetakan", url_cetakan(kelas, b.nomor)))
    pemetaan = admin_pola.tombol_baris("Pemetaan CP", "#" + _id_cp(kelas, b.nomor))
    return '<div class="kur-aksi">%s%s</div>' % (pemetaan, "".join(aksi))


def _rincian(b: hitung.RingkasanBab) -> str:
    """`<details>` "Rincian" kecil di bawah judul bab: sub-bab dan Soal Jagomat (Variasi/Dipakai jadi kolom)."""
    sub = "".join('<p>• %s</p>' % e(x) for x in b.sub_materi)
    return (
        '<details class="kur-rincian"><summary>Rincian</summary><div class="kur-rincian-isi">%s'
        '<p><span class="admin-meta">Soal Jagomat: %s</span></p></div></details>'
    ) % (sub, _sel_soal(b))


def _sel_bab(b: hitung.RingkasanBab) -> str:
    return "<strong>%d. %s</strong>%s" % (b.nomor, e(b.judul), _rincian(b))


def _pil_status(status: str) -> str:
    return '<span class="kur-pil %s"><strong>%s</strong></span>' % (
        KELAS_PIL_STATUS[status], e(hitung.LABEL_STATUS[status]))


def _id_cp(kelas: int, nomor: int) -> str:
    return "cp-%d-%d" % (kelas, nomor)


def _baris_cp(kelas: int, b: hitung.RingkasanBab, per_grup: Mapping[Tuple[str, str], object],
              token_cp: Optional[TokenCP]) -> str:
    """Baris terbuka (colspan) di bawah bab berisi Pemetaan CP; tersembunyi sampai tautan di kolom Aksi dipilih."""
    return ('<tr id="%s" class="admin-ubah-baris"><td colspan="6">%s'
            '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="#kelas-%d">Tutup</a></td></tr>'
            % (_id_cp(kelas, b.nomor), _pemetaan_cp(b, per_grup, token_cp), kelas))


def _baris(kelas: int, b: hitung.RingkasanBab, draf_ai: bool, per_grup: Mapping[Tuple[str, str], object],
           token_cp: Optional[TokenCP]) -> str:
    baris = (
        '<tr><td data-l="Bab">%s</td><td data-l="Jenis soal" data-angka><strong data-angka>%d</strong></td>'
        '<td data-l="Variasi" data-angka>%s</td><td data-l="Dipakai" data-angka>%s</td>'
        '<td data-l="Status">%s</td><td data-l="Aksi">%s</td></tr>'
    ) % (_sel_bab(b), b.jenis, _sel_variasi(b), e(_teks_dipakai(b.terpakai)), _pil_status(b.status),
         _sel_aksi(kelas, b, draf_ai, per_grup, token_cp))
    return baris + _baris_cp(kelas, b, per_grup, token_cp)


def _kartu_kelas(kelas: int, bab: Sequence[hitung.RingkasanBab], draf_ai: bool,
                 per_grup: Mapping[Tuple[str, str], object], token_cp: Optional[TokenCP]) -> str:
    st = [b.status for b in bab]
    pakai = [b.terpakai for b in bab]
    total_pakai = None if any(x is None for x in pakai) else sum(pakai)
    kepala = "".join('<th scope="col">%s</th>' % e(k) for k in KOLOM)
    return (
        '<section class="admin-kartu admin-kartu-tabel" aria-labelledby="kelas-%d"><div class="admin-kartu-kepala">'
        '<h2 id="kelas-%d">Kelas %d</h2><span class="admin-meta">%d bab · %d sudah ada soal · '
        '%d perlu disempurnakan · %d belum ada soal · %s variasi · %s sudah dipakai</span></div>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-labelledby="kelas-%d">'
        '<table class="admin-tabel kur-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
        '</div></section>'
    ) % (kelas, kelas, kelas, len(st), st.count(hitung.STATUS_ADA), st.count(hitung.STATUS_SEBAGIAN),
         st.count(hitung.STATUS_BELUM), e(teks_variasi(_variasi_kelas(bab))), e(_teks_dipakai(total_pakai)),
         kelas, kepala,
         "".join(_baris(kelas, b, draf_ai, per_grup, token_cp) for b in bab))


def _tab_kelas(kelas_aktif: int) -> str:
    """Tab Kelas 1–6 sebagai tautan GET biasa (garis bawah seperti mockup); kelas aktif ditandai `aria-current`."""
    return '<div class="kur-tab-baris" role="tablist" aria-label="Kelas Kurikulum Merdeka">%s</div>' % "".join(
        '<a class="kur-tab" role="tab" href="%s" aria-selected="%s"%s>Kelas %d</a>' % (
            e(url_kelas(k.kelas)), "true" if k.kelas == kelas_aktif else "false",
            ' aria-current="true"' if k.kelas == kelas_aktif else "", k.kelas)
        for k in kk.KELAS)


def _chip_kurikulum() -> str:
    chip = "".join(
        '<span class="admin-chip" aria-current="true">%s</span>' % e(nama) for nama in KURIKULUM_ADA)
    nanti = "".join(
        '<span class="admin-chip admin-chip-nanti" aria-disabled="true">%s · nanti</span>' % e(nama)
        for nama in KURIKULUM_NANTI)
    return ('<div class="admin-chip-baris"><span class="admin-meta">Kurikulum</span>%s%s</div>'
            % (chip, nanti))


def _angka(judul: str, angka: str, catatan: str) -> str:
    return ('<div class="admin-ringkas-kartu"><span>%s</span><strong>%s</strong><span>%s</span></div>'
            % (e(judul), e(angka), e(catatan)))


JUDUL_GALAT_KATALOG = "Katalog kurikulum tidak bisa dimuat"
COPY_GALAT_KATALOG = "Data kurikulum belum bisa dibaca dari server ini."


def galat_halaman() -> str:
    """Kartu galat bila katalog tak bisa dibangun (mockup galatKartu), bukan papan kosong."""
    return admin_pola.galat_kartu(JUDUL_GALAT_KATALOG, COPY_GALAT_KATALOG)


def _kepala(semua: Sequence[hitung.RingkasanBab], pemakaian_terbaca: bool,
            celah_sd: Optional[int] = None, total_soal: Optional[int] = None) -> str:
    """Tiga kartu angka lepas di bawah judul (mockup); keterangan dan sumber dipindah ke `_keterangan`.
    Kartu ketiga = butir CP SD tanpa soal (sumber sama dengan Detail CP)."""
    st = [b.status for b in semua]
    kartu = '<div class="admin-ringkas">%s%s%s%s</div>' % (
        _angka("Bab Kurikulum Merdeka", str(len(st)), "kelas 1–6"),
        _angka("Sudah ada soal", str(st.count(hitung.STATUS_ADA)),
               "%d perlu disempurnakan" % st.count(hitung.STATUS_SEBAGIAN)),
        _angka("Butir CP SD tanpa soal", "—" if celah_sd is None else str(celah_sd),
               "Fase D (%s) di luar pilot" % kcp.FASE["D"]),
        _angka("Soal sudah dibuat", _teks_dipakai(total_soal), "untuk latihan, semua kelas dan level"),
    )
    catatan = "" if pemakaian_terbaca else (
        '<p class="admin-meta">Data pemakaian belum bisa dibaca saat ini, jadi angka "Dipakai" di Rincian bab '
        "dan Dipakai kosong (%s).</p>" % TANPA_DATA)
    return kartu + catatan


def _keterangan(semua: Sequence[hitung.RingkasanBab]) -> str:
    """Sumber bab, arti kolom, catatan sakelar, dan tautan Detail CP, dilipat di bawah tabel."""
    keterangan = "".join("<dt>%s</dt><dd>%s</dd>" % (e(k), e(v)) for k, v in KETERANGAN_KOLOM)
    tutup = any(b.variasi.tertutup for b in semua)
    catatan_tutup = '<p class="admin-meta">%s</p>' % e(CATATAN_TUTUP) if tutup else ""
    return (
        '<details class="kur-keterangan"><summary>Keterangan</summary>'
        '<p class="admin-meta">Sumber bab: %s.</p>%s'
        '<dl class="admin-rincian">%s</dl>'
        '<p class="admin-meta">Butir CP tiap fase dibaca di <a class="admin-tautan" href="%s">Detail CP</a>.</p>'
        '</details>'
    ) % (e(kk.SUMBER_BAB), catatan_tutup, keterangan, RUTE_DETAIL_CP)


def _pengayaan() -> str:
    daftar = hitung.grup_pengayaan()
    isi = "".join(
        '<li><p class="kurikulum-kepala">%s</p><p class="admin-meta">%s</p></li>' % (e(t), e(", ".join(n)))
        for t, n in daftar)
    return (
        '<details class="admin-kartu"><summary>Pengayaan di luar buku <span class="admin-meta">%d grup soal</span>'
        '</summary><ul class="kurikulum-daftar">%s</ul></details>'
    ) % (sum(len(n) for _t, n in daftar), isi)


def halaman(per_kelas: Sequence[Tuple[int, Sequence[hitung.RingkasanBab]]], pemakaian_terbaca: bool,
            draf_ai: bool = False, *, kelas_aktif: int = 1, cp: Sequence[object] = (),
            token_cp: Optional[TokenCP] = None, celah_sd: Optional[int] = None,
            total_soal: Optional[int] = None) -> str:
    """Isi halaman; `per_kelas` = ((kelas, ringkasan bab), ...) urut kelas.

    `kelas_aktif` menentukan satu-satunya kartu kelas yang dirender. `cp` = ItemCP efektif per grup
    (dari `kurikulum_override.daftar_cp()`), `token_cp` = token form CP per grup (None = baca-saja).
    `celah_sd` = butir CP SD tanpa soal
    (None = belum dihitung, tampil "—"); `total_soal` = jumlah baris tabel soal (None = tak terbaca, tampil "–").
    `draf_ai` (diputuskan pemanggil sekali per render) menambah tautan "Buatkan draf cetakan"."""
    semua = [b for _k, bab in per_kelas for b in bab]
    per_grup = {(i.topik_id, i.grup_kode): i for i in cp}
    bab_aktif = next((bab for k, bab in per_kelas if k == kelas_aktif), ())
    return (
        _kepala(semua, pemakaian_terbaca, celah_sd, total_soal)
        + _chip_kurikulum() + _tab_kelas(kelas_aktif)
        + _kartu_kelas(kelas_aktif, bab_aktif, draf_ai, per_grup, token_cp)
        + _keterangan(semua) + _pengayaan()
    )
