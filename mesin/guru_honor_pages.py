"""Render HTML halaman Panel Guru `/guru/honor` (Fase 5b)."""
from __future__ import annotations

import html

import design_tokens as T
import guru_murid_pages as mp
from teacher_shell import _halaman_stitch

RUTE = "/guru/honor"

GAYA = f"""<style>
.hr-kartu-nilai{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:0 0 16px}}
.hr-kotak{{background:{T.TEKS_PUTIH};border:1px solid {T.GARIS_KISI};border-radius:12px;padding:14px}}
.hr-label{{font-size:12px;color:{T.TEKS_SUBTLE};display:block;margin-bottom:4px}}
.hr-angka{{font-size:20px;font-weight:700;color:{T.TEKS_UTAMA}}}
.hr-tabel{{width:100%;border-collapse:collapse;font-size:14px}}
.hr-tabel th,.hr-tabel td{{padding:8px 10px;border-bottom:1px solid {T.GARIS_KISI};text-align:left}}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _rp(angka: int) -> str:
    return "Rp" + f"{int(angka):,}".replace(",", ".")


def render_halaman(data: dict, riwayat: list, menu_html: str = "", ident=None) -> str:
    if data.get("rekening_samar"):
        rek_teks = "%s %s — ubah lewat admin" % (data["rekening_bank"] or "", data["rekening_samar"])
    else:
        rek_teks = "Rekening belum diisi — hubungi admin"
    status_teks = "Sudah dibayar" if data["status"] == "dibayar" else "Dihitung"

    ringkas = (
        '<section class="mg-kartu"><h1>Riwayat &amp; Honor (%s)</h1>'
        '<form method="get" action="%s" class="mg-baris-cari" style="margin-bottom:12px">'
        '<label>Periode <input type="month" name="periode" value="%s" required></label>'
        '<button class="mg-tombol mg-tombol-garis" type="submit">Lihat</button></form>'
        '<div class="hr-kartu-nilai">'
        '<div class="hr-kotak"><span class="hr-label">Total honor bulan ini</span><span class="hr-angka">%s</span></div>'
        '<div class="hr-kotak"><span class="hr-label">Sesi terhitung</span><span class="hr-angka">%d sesi</span></div>'
        '<div class="hr-kotak"><span class="hr-label">Estimasi tanggal bayar</span><span class="hr-angka">Tanggal %d</span></div>'
        '<div class="hr-kotak"><span class="hr-label">Status</span><span class="hr-angka">%s</span></div>'
        '</div>'
        '<p class="mg-meta"><strong>Rekening tujuan:</strong> %s</p></section>'
        % (_e(data["periode"]), RUTE, _e(data["periode"]), _e(_rp(data["total_rupiah"])),
           int(data["jumlah_sesi"]), int(data["tanggal_bayar"]), _e(status_teks), _e(rek_teks))
    )

    baris = ""
    for r in data.get("rincian") or ():
        ket = "Pengganti" if r.get("pengganti") else "Utama"
        baris += (
            '<tr><td>%s</td><td>%s (%s · Pertemuan %d)</td><td>%d anak</td><td>%d%%</td><td>%s</td></tr>'
            % (_e(r["waktu"]), _e(r["label"]), _e(ket), int(r["ke"]),
               int(r["hadir_count"]), int(r["persen"]), _e(_rp(r["nominal"])))
        )
    if not baris:
        baris = '<tr><td colspan="5" class="mg-meta">Belum ada sesi dengan kehadiran &amp; laporan terkirim pada periode ini.</td></tr>'
    tabel = (
        '<section class="mg-kartu"><h2>Rincian sesi terhitung</h2>'
        '<div style="overflow-x:auto"><table class="hr-tabel">'
        '<thead><tr><th>Waktu</th><th>Kelas</th><th>Hadir</th><th>Tarif</th><th>Honor</th></tr></thead>'
        '<tbody>%s</tbody></table></div></section>' % baris
    )

    riw_li = "".join(
        '<li><strong>%s</strong>: %d sesi · %s (%s)</li>'
        % (_e(b["periode"]), int(b["jumlah_sesi"]), _e(_rp(b["total_rupiah"])),
           _e("Sudah dibayar" if b["status"] == "dibayar" else "Dihitung"))
        for b in riwayat
    )
    riwayat_blok = (
        '<section class="mg-kartu"><h2>Riwayat pembayaran</h2>%s</section>'
        % ('<ul class="mg-daftar">%s</ul>' % riw_li if riw_li else '<p class="mg-meta">Belum ada riwayat pembayaran.</p>')
    )

    badan = '<main class="mg-st">%s</main>' % (ringkas + tabel + riwayat_blok)
    if menu_html:
        badan = '<div class="pg-tata">%s%s</div>' % (menu_html, badan)
    return _halaman_stitch("Riwayat & Honor", mp.GAYA + mp.GAYA_PANEL + GAYA + badan, ident=ident,
                           kelas_bungkus=mp.KELAS_BUNGKUS, privat=True)
