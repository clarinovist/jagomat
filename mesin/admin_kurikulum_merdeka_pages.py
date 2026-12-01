"""Renderer HTML murni halaman admin "Kurikulum Merdeka" (papan P14: satu kelas per tab; tanpa JS, tanpa I/O).

Data (status, jenis, variasi, pemakaian) dihitung `kurikulum_kelas_hitung` dan disuntikkan pemanggil.
Hanya bab kelas terpilih yang dirender, jadi halaman tidak lagi 8.700 px. Tiap baris membawa aksi
"Pemetaan CP" (`<details>` berisi form CP yang ada), "Pratinjau soal", dan "Cetakan"; form CP dan
cetakan merender N+1 baris (terisi + satu baris kosong), bukan 12/4/5 slot kosong.
Halaman hanya menampilkan agregat; tidak ada data atau jawaban anak.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode

import admin_kurikulum_cetakan_ai_pages as ui_ai
import admin_kurikulum_cp_pages as cp_ui
import admin_kurikulum_pages as peta_ui
from admin_komponen import e
import kurikulum_kelas as kk
import kurikulum_kelas_hitung as hitung
from template_labels import nama_tipe_soal

RUTE = "/admin/kurikulum"
RUTE_BUAT = "/admin/kurikulum/buat"
RUTE_CETAKAN = "/admin/kurikulum/cetakan"
RUTE_DETAIL_CP = "/admin/kurikulum/cp-detail"
TANPA_DATA = "–"
# Satu-satunya kurikulum yang ada di `kurikulum_katalog` saat ini (sumbu kurikulum, T6).
KURIKULUM_ADA = ("Merdeka",)
# Empat kolom ringkas (S2): bab, jenis soal, status, dan aksi; di HP tabel menjadi kartu (`admin-tabel-kartu`).
KOLOM = ("Bab", "Jenis soal", "Status", "Aksi")
KETERANGAN_KOLOM = (
    ("Bab", "Judul bab di buku siswa kelas itu, pokok bahasan di dalamnya, dan jenis soal Jagomat yang melatihnya "
            "(baris \"Cetakan\" = cetakan berpola aktif buatan admin)."),
    ("Jenis soal", "Berapa macam soal yang tersedia untuk bab itu di kelas tersebut. Angka kecil di bawahnya = "
                   "perkiraan banyaknya soal berbeda: angka tanpa tanda itu tepat, \"±\" perkiraan dari %d contoh, "
                   "\"banyak\" berarti lebih dari itu; \"Dipakai\" = soal yang pernah dibuat untuk latihan."
                   % hitung.JUMLAH_SAMPEL),
    ("Status", "Sudah ada soal, perlu disempurnakan (soal ada tetapi belum pas), atau belum ada soal."),
    ("Aksi", "Pemetaan CP membuka form butir CP grup soal bab ini; Pratinjau soal membuat contoh soal dari bab itu, "
             "hanya untuk dilihat; Cetakan membuka cetakan berpola bab itu."),
)
CATATAN_TUTUP = (
    "Jenis soal bertanda \"belum dinyalakan\" sudah ada di kode tetapi sakelar rilisnya masih mati di server ini, "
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


def teks_variasi(v: hitung.VariasiBab) -> str:
    if v.jenis == hitung.JENIS_BANYAK:
        return "banyak"
    return ("±%d" if v.jenis == hitung.JENIS_PERKIRAAN else "%d") % v.total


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
    """`<details>` per baris berisi form CP yang ADA untuk tiap grup soal yang melatih bab ini."""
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
    return (
        '<details class="kur-cp"><summary>Pemetaan CP <span class="admin-meta">%d grup</span></summary>'
        '<ul class="kurikulum-daftar" aria-label="Butir CP grup bab ini">%s</ul></details>'
    ) % (len(bagian), "".join(bagian))


def _sel_aksi(kelas: int, b: hitung.RingkasanBab, draf_ai: bool, per_grup: Mapping[Tuple[str, str], object],
              token_cp: Optional[TokenCP]) -> str:
    aksi = []
    if b.jenis - len(b.variasi.tertutup) > 0:
        aksi.append('<a class="admin-tautan admin-tautan-kecil" href="%s">Pratinjau soal</a>'
                    % e(url_buat(kelas, b.nomor)))
    if draf_ai and b.status in (hitung.STATUS_BELUM, hitung.STATUS_SEBAGIAN):
        # Tautan GET ke halaman cetakan bab itu; tombol POST (dengan sandi ulang) hanya ada di sana.
        aksi.append('<a class="admin-tautan admin-tautan-kecil" href="%s">%s</a>'
                    % (e(url_cetakan(kelas, b.nomor)), e(ui_ai.LABEL_TAUTAN_TABEL)))
    aksi.append('<a class="admin-tautan admin-tautan-kecil" href="%s">Cetakan</a>'
                % e(url_cetakan(kelas, b.nomor)))
    return (_pemetaan_cp(b, per_grup, token_cp)
            + '<div class="admin-aksi-baca">%s</div>' % "".join(aksi))


def _baris(kelas: int, b: hitung.RingkasanBab, draf_ai: bool, per_grup: Mapping[Tuple[str, str], object],
           token_cp: Optional[TokenCP]) -> str:
    sub = "<br>".join("• " + e(x) for x in b.sub_materi)
    pakai = TANPA_DATA if b.terpakai is None else str(b.terpakai)
    # Empat kolom: soal Jagomat yang melatih bab ikut di sel Bab supaya informasi lamanya tidak hilang.
    bab = ('<strong>%d. %s</strong><br>%s<br><span class="admin-meta">Soal Jagomat: %s</span>'
           '<br><span class="admin-meta">Dipakai: %s</span>'
           % (b.nomor, e(b.judul), sub, _sel_soal(b), e(pakai)))
    jenis = '<strong data-angka>%d</strong><span class="admin-sel-sub">Variasi: %s</span>' % (
        b.jenis, _sel_variasi(b))
    return (
        '<tr><td data-l="Bab">%s</td><td data-l="Jenis soal">%s</td>'
        '<td data-l="Status"><strong>%s</strong></td><td data-l="Aksi">%s</td></tr>'
    ) % (bab, jenis, e(hitung.LABEL_STATUS[b.status]), _sel_aksi(kelas, b, draf_ai, per_grup, token_cp))


def _kartu_kelas(kelas: int, bab: Sequence[hitung.RingkasanBab], draf_ai: bool,
                 per_grup: Mapping[Tuple[str, str], object], token_cp: Optional[TokenCP]) -> str:
    st = [b.status for b in bab]
    kepala = "".join('<th scope="col">%s</th>' % e(k) for k in KOLOM)
    return (
        '<section class="admin-kartu admin-kartu-tabel" aria-labelledby="kelas-%d"><div class="admin-kartu-kepala">'
        '<h2 id="kelas-%d">Kelas %d</h2><span class="admin-meta">%d bab · %d sudah ada soal · '
        '%d perlu disempurnakan · %d belum ada soal</span></div>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-labelledby="kelas-%d">'
        '<table class="admin-tabel kur-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
        '</div></section>'
    ) % (kelas, kelas, kelas, len(st), st.count(hitung.STATUS_ADA), st.count(hitung.STATUS_SEBAGIAN),
         st.count(hitung.STATUS_BELUM), kelas, kepala,
         "".join(_baris(kelas, b, draf_ai, per_grup, token_cp) for b in bab))


def _tab_kelas(kelas_aktif: int) -> str:
    """Tab Kelas 1–6 sebagai tautan GET biasa; kelas aktif ditandai `aria-current`."""
    return '<div class="admin-chip-baris" role="tablist" aria-label="Kelas Kurikulum Merdeka">%s</div>' % "".join(
        '<a class="admin-chip" role="tab" href="%s" aria-selected="%s"%s>Kelas %d</a>' % (
            e(url_kelas(k.kelas)), "true" if k.kelas == kelas_aktif else "false",
            ' aria-current="true"' if k.kelas == kelas_aktif else "", k.kelas)
        for k in kk.KELAS)


def _chip_kurikulum() -> str:
    chip = "".join(
        '<span class="admin-chip" aria-current="true">%s</span>' % e(nama) for nama in KURIKULUM_ADA)
    return '<div class="admin-chip-baris"><span class="admin-meta">Kurikulum</span>%s</div>' % chip


def _angka(judul: str, angka: str, catatan: str) -> str:
    return ('<div class="admin-stat"><h2>%s</h2><div><strong>%s</strong><span>%s</span></div></div>'
            % (e(judul), e(angka), e(catatan)))


def _kepala(semua: Sequence[hitung.RingkasanBab], pemakaian_terbaca: bool, cetakan_aktif: int) -> str:
    st = [b.status for b in semua]
    ada = st.count(hitung.STATUS_ADA)
    kartu = (
        '<div class="admin-ringkas">%s%s%s</div>' % (
            _angka("Bab Kurikulum Merdeka", str(len(st)), "kelas 1–6"),
            _angka("Sudah ada soal", str(ada), "%d perlu disempurnakan" % st.count(hitung.STATUS_SEBAGIAN)),
            _angka("Cetakan aktif", str(cetakan_aktif), "dipakai tabel dan Pratinjau soal"))
    )
    keterangan = "".join("<dt>%s</dt><dd>%s</dd>" % (e(k), e(v)) for k, v in KETERANGAN_KOLOM)
    catatan = "" if pemakaian_terbaca else (
        '<p class="admin-meta">Data pemakaian belum bisa dibaca saat ini, jadi kolom "Sudah dipakai" kosong (%s).</p>'
        % TANPA_DATA)
    tutup = any(b.variasi.tertutup for b in semua)
    return (
        '<section class="admin-kartu"><h2>Kurikulum Merdeka per kelas</h2><p class="admin-meta">Sumber bab: %s.</p>'
        '%s%s%s<details><summary>Arti tiap kolom</summary><dl class="admin-rincian">%s</dl></details>'
        '<p class="admin-meta">Butir CP tiap fase dibaca di <a class="admin-tautan" href="%s">Detail CP</a>.</p>'
        '</section>'
    ) % (e(kk.SUMBER_BAB), kartu, catatan,
         '<p class="admin-meta">%s</p>' % e(CATATAN_TUTUP) if tutup else "", keterangan, RUTE_DETAIL_CP)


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
            token_cp: Optional[TokenCP] = None, cetakan_aktif: int = 0) -> str:
    """Isi halaman; `per_kelas` = ((kelas, ringkasan bab), ...) urut kelas.

    `kelas_aktif` menentukan satu-satunya kartu kelas yang dirender. `cp` = ItemCP efektif per grup
    (dari `kurikulum_override.daftar_cp()`), `token_cp` = token form CP per grup (None = baca-saja).
    `cetakan_aktif` = jumlah cetakan berstatus aktif (dari `cetakan_store.daftar`).
    `draf_ai` (diputuskan pemanggil sekali per render) menambah tautan "Buatkan draf cetakan"."""
    semua = [b for _k, bab in per_kelas for b in bab]
    per_grup = {(i.topik_id, i.grup_kode): i for i in cp}
    bab_aktif = next((bab for k, bab in per_kelas if k == kelas_aktif), ())
    return (
        _kepala(semua, pemakaian_terbaca, cetakan_aktif)
        + _chip_kurikulum() + _tab_kelas(kelas_aktif)
        + _kartu_kelas(kelas_aktif, bab_aktif, draf_ai, per_grup, token_cp) + _pengayaan()
    )
