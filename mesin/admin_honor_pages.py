"""Render HTML halaman admin Honor Guru (`/admin/honor`, Fase 5b)."""
from __future__ import annotations

import html
from typing import List

import admin_verifikasi_pages as vp

RUTE = "/admin/honor"
RUTE_ATURAN = "/admin/honor/aturan"
RUTE_BAYAR = "/admin/honor/bayar"
RUTE_CSV = "/admin/honor/csv"
JUDUL = "Honor Guru"
SUBJUDUL = "Atur persentase honor, tanggal bayar, rekap bulanan per guru, dan unduh CSV."


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _rp(angka: int) -> str:
    return "Rp" + f"{int(angka):,}".replace(",", ".")


def render_halaman(periode: str, aturan: dict, daftar_guru: List[dict],
                   token_aturan, token_bayar_map: dict, pesan: str = "") -> str:
    notif = ('<section class="admin-kartu"><p><strong>%s</strong></p></section>' % _e(pesan)) if pesan else ""
    form_aturan = ""
    if token_aturan is not None:
        form_aturan = (
            '<section class="admin-kartu"><h2>Aturan honor aktif</h2>'
            '<form method="post" action="%s" class="admin-form">'
            '%s'
            '<label>Persen Private (%%)<input type="number" name="persen_private" min="1" max="100" value="%d" required></label>'
            '<label>Persen Mini Class (%%)<input type="number" name="persen_mini" min="1" max="100" value="%d" required></label>'
            '<label>Tanggal bayar rutin (1–28)<input type="number" name="tanggal_bayar" min="1" max="28" value="%d" required></label>'
            '<label>Kata sandi admin<input type="password" name="reauth" autocomplete="current-password" required></label>'
            '<button class="admin-tombol" type="submit">Simpan aturan</button>'
            '</form></section>'
            % (RUTE_ATURAN, vp._hidden(token_aturan["csrf"], token_aturan["tinjauan"]),
               int(aturan["persen_private"]), int(aturan["persen_mini"]), int(aturan["tanggal_bayar"]))
        )

    baris = ""
    for g in daftar_guru:
        rek = ("%s %s (%s)" % (g["rekening_bank"], g["rekening_nomor"], g["rekening_pemilik"])
               if g.get("rekening_nomor") else "Belum diisi")
        status_label = "Sudah dibayar" if g["status"] == "dibayar" else "Dihitung"
        aksi_bayar = ""
        tok_b = token_bayar_map.get(g["guru_id"])
        if tok_b is not None and g["status"] != "dibayar":
            aksi_bayar = (
                '<form method="post" action="%s" class="admin-form-pendek">%s'
                '<input type="password" name="reauth" placeholder="Sandi admin" autocomplete="current-password" required>'
                '<button class="admin-tombol" type="submit">Tandai dibayar</button></form>'
                % (RUTE_BAYAR, vp._hidden(tok_b["csrf"], tok_b["tinjauan"]))
            )
        baris += (
            '<tr><td>%s</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
            % (_e(g["nama_guru"]), int(g["jumlah_sesi"]), _e(_rp(g["total_rupiah"])),
               _e(rek), _e(status_label), aksi_bayar or "—")
        )

    filter_blok = (
        '<section class="admin-kartu"><div class="admin-aksi-baca">'
        '<form method="get" action="%s" class="admin-form-pendek">'
        '<label>Periode <input type="month" name="periode" value="%s" required></label>'
        '<button class="admin-tombol admin-tombol-sekunder" type="submit">Lihat periode</button>'
        '</form>'
        '<a class="admin-tombol" href="%s?periode=%s">Unduh CSV</a>'
        '</div></section>'
        % (RUTE, _e(periode), RUTE_CSV, _e(periode))
    )
    tabel = vp._tabel(
        "Rekap honor %s" % _e(periode),
        ("Guru", "Sesi dihitung", "Total honor", "Rekening", "Status", "Tindakan"),
        baris,
        "Belum ada guru terdaftar.",
    )
    return notif + filter_blok + form_aturan + tabel
