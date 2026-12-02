"""Bagian "Honor guru" di Aturan les dan jalur simpannya (/admin/kelas/pengaturan-les/honor).

Aturan honor memakai satu sumber data yang sama dengan `/admin/honor`: `guru_honor_dasar.aturan_aktif`
untuk dibaca dan `guru_honor_dasar.simpan_aturan` untuk ditulis. Handler ini tidak menambah penulis aturan,
tidak mengubah handler lama, dan TIDAK menulis `pengganti_tawar_aktif` — sakelar itu tetap ditulis lewat
form Pengaturan les yang sama seperti sebelumnya (dari halaman Sakelar fitur).

Simpan memakai CSRF + tinjauan bertanda tangan + sandi ulang (aksi berat `honor_aturan`, tidak masuk
jendela ingatan sandi). Tinjauan mengikat revisi aturan saat halaman dibuka; form usang dan tinjauan basi
ditolak sebelum apa pun ditulis. Validasi angka memakai `simpan_aturan` yang sama dengan halaman honor lama.
"""
from __future__ import annotations

import html
import threading

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pola
import admin_security
import admin_store
import admin_verifikasi_pages as vp
import guru_honor_dasar as hd
import jadwal_admin_http as jah
import pesanan_alur as alur

RUTE = "/admin/kelas/pengaturan-les/honor"
AKSI_SIMPAN = "honor_aturan"
TARGET = "aturan_honor"
JUDUL = "Honor guru"
SATUAN_PERSEN = "% dari yang ditransfer klien ÷ 8"
SATUAN_TANGGAL = "bulan berikutnya"
COPY_RINGKAS = "Persen dihitung dari yang ditransfer klien dibagi delapan per sesi."
COPY_MATI = "Modul honor sedang mati. Nyalakan dulu di Sakelar fitur sebelum menyimpan aturan honor."
COPY_TANPA_SESI = "Masuk dengan sesi cookie untuk menyimpan aturan honor."
COPY_ISIAN = "Isian honor tidak sah: persen 1–100 dan tanggal bayar 1–28. Tidak ada yang diubah."
COPY_KONFLIK = "Aturan honor berubah sejak halaman dibuka. Muat ulang halaman, lalu coba lagi."
COPY_LAYANAN = "Layanan honor belum siap. Tidak ada yang diubah."
# Server admin satu proses: kunci ini mengapac pemeriksaan revisi dan penulisan supaya dua kiriman
# bersamaan tidak lolos pemeriksaan yang sama. Tidak mengubah `guru_honor_dasar.simpan_aturan`.
_KUNCI_SIMPAN = threading.Lock()


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def revisi(aturan) -> int:
    """Penanda keadaan aturan honor: id baris terbaru, atau 0 bila masih nilai bawaan."""
    try:
        return int(aturan.get("id", 0))
    except (TypeError, ValueError):
        return 0


def token(penangan, principal, aturan):
    """{csrf, tinjauan} untuk satu form honor; None bila sesi bukan cookie."""
    return jah.bentuk_token(penangan, principal, AKSI_SIMPAN, {
        "target_id": TARGET, "target_revisi": revisi(aturan)})


def _medan(nama: str, label: str, nilai, batas: int, satuan: str, *, required: bool) -> str:
    wajib = " required" if required else " readonly"
    return (
        '<label>%s<span class="admin-aksi-baca"><input type="number" name="%s" min="1" max="%d" '
        'value="%d"%s><span class="admin-meta">%s</span></span></label>'
        % (_e(label), nama, batas, int(nilai), wajib, _e(satuan))
    )


def bagian(aturan, token_honor, *, aktif: bool, flag_pengganti: bool, rute_sakelar) -> str:
    """Kartu "Honor guru" untuk halaman Aturan les; isian selalu membawa nilai yang sedang berlaku."""
    sejak = aturan.get("berlaku_sejak")
    penjelasan = ("Berlaku sejak %s." % admin_pola.tanggal_wib(sejak)) if sejak else "Nilai bawaan, belum pernah disimpan."
    isian = (
        _medan("persen_private", "Persen Private per sesi", aturan["persen_private"], 100,
               SATUAN_PERSEN, required=bool(token_honor and aktif))
        + _medan("persen_mini", "Persen Mini per anak hadir", aturan["persen_mini"], 100,
                 SATUAN_PERSEN, required=bool(token_honor and aktif))
        + _medan("tanggal_bayar", "Tanggal bayar honor", aturan["tanggal_bayar"], 28,
                 SATUAN_TANGGAL, required=bool(token_honor and aktif))
    )
    if token_honor is not None and aktif:
        form = (
            '<form method="post" action="%s" class="admin-form">%s%s'
            '<label>Kata sandi admin<input type="password" name="reauth" autocomplete="current-password" required></label>'
            '<button class="admin-tombol" type="submit">Simpan honor</button></form>'
            % (RUTE, vp._hidden(token_honor["csrf"], token_honor["tinjauan"]), isian)
        )
    else:
        petunjuk = COPY_MATI if not aktif else COPY_TANPA_SESI
        form = '<div class="admin-form">%s</div><p class="admin-meta">%s</p>' % (isian, _e(petunjuk))
    return (
        '<section class="admin-kartu" id="aturan-honor-guru"><h2>%s</h2>'
        '<p class="admin-meta">%s %s</p>%s</section>'
        % (_e(JUDUL), _e(penjelasan), _e(COPY_RINGKAS), form)
    )


def _periksa_revisi(tinjauan) -> None:
    """Form dibuka pada revisi lain = konflik; tidak boleh menimpa aturan yang baru disimpan."""
    meta = tinjauan["data"]
    revisi_form = meta.get("target_revisi")
    if meta.get("target_id") != TARGET or type(revisi_form) is not int or revisi_form < 0:
        raise PermissionError("Tinjauan honor tidak cocok.")
    if revisi_form != revisi(hd.aturan_aktif()):
        raise admin_store.KonflikOperasi("aturan honor berubah sejak form dibuka")


def _simpan(penangan, principal) -> None:
    data = admin_security.baca_form(penangan, maksimum_field=8)
    _akun, tinjauan, _token = h._token_final(penangan, principal, data, AKSI_SIMPAN)
    aksi.wajib_field(data, frozenset(("persen_private", "persen_mini", "tanggal_bayar")))
    angka = (int(data["persen_private"]), int(data["persen_mini"]), int(data["tanggal_bayar"]))
    with _KUNCI_SIMPAN:
        _periksa_revisi(tinjauan)
        hd.simpan_aturan(angka[0], angka[1], angka[2], principal.id_akun, alur.waktu_sekarang())
    h._redirect(penangan, "/admin/kelas/pengaturan-les")


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not hd.aktif():
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _simpan(penangan, principal), copy_konflik=COPY_KONFLIK,
                       copy_isian=COPY_ISIAN, copy_layanan=COPY_LAYANAN)
    return True
