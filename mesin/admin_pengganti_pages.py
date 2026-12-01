"""Render halaman admin Kelas Pengganti v2 (`/admin/jadwal/pengganti`): murni render, tanpa I/O."""
from __future__ import annotations

import html
from typing import Mapping, Sequence

from admin_komponen import e
import admin_verifikasi_pages as vp

RUTE = "/admin/jadwal/pengganti"
RUTE_TAWAR = "/admin/jadwal/pengganti/tawar"
RUTE_KONFIRMASI = "/admin/jadwal/pengganti/konfirmasi"
RUTE_BATAL = "/admin/jadwal/pengganti/batal"
JUDUL = "Kelas pengganti"
SUBJUDUL = "Tawarkan sesi terdampak izin ke calon pengganti, konfirmasi penerimaan guru, dan pantau rekap pelaksana."

LABEL_STATUS = {
    "ditawarkan": "Menunggu respons guru",
    "diterima": "Diterima guru (siap konfirmasi)",
    "ditolak": "Ditolak guru",
    "dikonfirmasi": "Dikonfirmasi",
    "batal": "Dibatalkan",
}


def _form_aksi(url: str, token: Mapping, isi_extra: str, tombol: str, *, bahaya: bool = False) -> str:
    kelas = "admin-tombol admin-bahaya" if bahaya else "admin-tombol"
    return (
        '<form method="post" action="%s" style="display:inline-flex;gap:0.5rem;align-items:center">'
        '%s%s<button class="%s" type="submit">%s</button></form>'
        % (e(url), vp._hidden(token["csrf"], token["tinjauan"]), isi_extra, kelas, e(tombol))
    )


def render_halaman(sesi_terdampak: Sequence[Mapping], tawaran: Sequence[Mapping],
                   rekap_pelaksana: Sequence[Mapping], *, pesan: str = "") -> str:
    banner = ('<p class="admin-pesan" role="status">%s</p>' % e(pesan)) if pesan else ""
    baris_sesi = []
    for s in sesi_terdampak:
        calon = s.get("calon") or []
        if not calon or not s.get("token_tawar"):
            aksi_tawar = '<span class="admin-redup">Tidak ada calon kosong / sesi belum siap</span>'
        else:
            opsi = "".join(
                '<option value="%s">%s (beban %d sesi)</option>' % (e(c["id_akun"]), e(c["nama"]), int(c["beban"]))
                for c in calon
            )
            aksi_tawar = _form_aksi(RUTE_TAWAR, s["token_tawar"], '<select name="guru_id">%s</select>' % opsi, "Tawarkan")
        baris_sesi.append(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
            % (e(s["waktu"]), e(s["judul"]), e(s["guru_asal"]), aksi_tawar)
        )
    kartu_sesi = (
        '<section class="admin-kartu"><h2>Sesi terdampak izin</h2>'
        '<table class="admin-tabel"><thead><tr><th>Waktu</th><th>Kelas</th><th>Guru asal</th><th>Tawarkan pengganti</th></tr></thead>'
        '<tbody>%s</tbody></table></section>'
        % ("".join(baris_sesi) or '<tr><td colspan="4" class="admin-kosong">Tidak ada sesi terdampak izin yang menunggu.</td></tr>')
    )

    baris_tawaran = []
    for t in tawaran:
        aksi = []
        if t.get("token_konfirmasi"):
            aksi.append(_form_aksi(RUTE_KONFIRMASI, t["token_konfirmasi"], "", "Konfirmasi"))
        if t.get("token_batal"):
            aksi.append(_form_aksi(RUTE_BATAL, t["token_batal"], "", "Batalkan", bahaya=True))
        baris_tawaran.append(
            '<tr><td>#%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
            % (int(t["pertemuan_id"]), e(t["guru_asal_nama"]), e(t["guru_nama"]),
               e(LABEL_STATUS.get(t["status"], t["status"])), " ".join(aksi) or "–")
        )
    kartu_tawaran = (
        '<section class="admin-kartu"><h2>Daftar tawaran &amp; riwayat pengganti</h2>'
        '<table class="admin-tabel"><thead><tr><th>Sesi</th><th>Guru utama</th><th>Pelaksana</th><th>Status</th><th>Tindakan</th></tr></thead>'
        '<tbody>%s</tbody></table></section>'
        % ("".join(baris_tawaran) or '<tr><td colspan="5" class="admin-kosong">Belum ada tawaran pengganti.</td></tr>')
    )

    baris_rekap = "".join(
        '<tr><td>%s</td><td data-angka>%d</td></tr>' % (e(r["nama"]), int(r["jumlah"]))
        for r in rekap_pelaksana
    ) or '<tr><td colspan="2" class="admin-kosong">Belum ada sesi pengganti terkonfirmasi.</td></tr>'
    kartu_rekap = (
        '<section class="admin-kartu"><h2>Rekap sesi per guru pelaksana</h2>'
        '<table class="admin-tabel"><thead><tr><th>Guru pelaksana</th><th data-angka>Sesi terkonfirmasi</th></tr></thead>'
        '<tbody>%s</tbody></table></section>' % baris_rekap
    )

    return (
        '<p class="admin-jejak"><a href="/admin/jadwal/kapasitas">← Kembali ke Peta kapasitas &amp; izin</a></p>'
        + banner + kartu_sesi + kartu_tawaran + kartu_rekap
    )
