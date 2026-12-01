"""Render layar "Ketersediaan saya" guru (`/guru/jadwal-tetap`): grid minggu, form izin, dan "Pengajuan saya".

Murni render (sisa mockup Panel Guru, 30 Nov 2026). View:
- `bagian_pekan(pekan, senin, nav)`: `pekan` = list (tanggal, [(mulai, selesai, status)]) dari `kapasitas.ruas_hari`
  atau None (galat baca); `nav` = {sebelum, sesudah, ini} tautan atau None.
- `bagian_izin(izin)`: None (sakelar mati) atau {daftar, token_ajukan, token_batal {id: token}, hari_minimal,
  tanggal_min, penanganan {id: [kalimat]}}.
- `bagian_pengajuan(izin, usulan)`: izin di atas + usulan jadwal tetap (list dict judul, status, sub, waktu).
Tanpa nama anak atau id akun. Form native tanpa JS. Semua nilai di-escape. Warna dari `design_tokens`.
"""
from __future__ import annotations

import html
from datetime import date, timedelta
from typing import Mapping, Optional, Sequence

import design_tokens as T
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_selisih as selisih

RUTE = "/guru/jadwal-tetap"
RUTE_IZIN = "/guru/izin"
RUTE_IZIN_BATAL = "/guru/izin/batal"
MENIT_PER_JAM = 60
# Grid selalu menampilkan jam kerja lazim (09.00-20.00, seperti mockup); jam di luar itu hanya ditambah bila ada ruas.
JAM_AWAL_TAMPIL = 9
JAM_AKHIR_TAMPIL = 21  # eksklusif: baris terakhir 20.00-21.00
LABEL_SEL = {"isi": "Terisi murid", "kosong": "Kosong, ditawarkan ke orang tua", "izin": "Izin",
             "luar": "Di luar jadwal"}
LABEL_IZIN = {"menunggu": "Menunggu admin", "disetujui": "Disetujui", "ditolak": "Ditolak", "dibatalkan": "Dibatalkan"}
KELAS_STATUS = {"menunggu": "kt-c-amber", "disetujui": "kt-c-hijau", "ditolak": "kt-c-koral"}
NAMA_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
_PRIORITAS = (("terisi", "isi"), ("luar", "isi"), ("izin", "izin"), ("kosong", "kosong"))
GAYA = f"""<style>
.kt-dua{{display:grid;gap:{T.SP_4};min-width:0}}
.kt-dua>*,.kt-kolom>*,.jt-st>*{{min-width:0}}
@media (min-width:60rem){{.kt-dua{{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);align-items:start}}}}
.kt-kolom{{display:grid;gap:{T.SP_4}}}
.kt-chip{{display:inline-block;border-radius:{T.RADIUS_PIL};padding:.125rem .625rem;font-size:{T.UKURAN_TEKS_META};
  font-weight:600;background:{T.LATAR_SEKUNDER_NETRAL};color:{T.TEKS_SUBTLE};vertical-align:middle}}
.kt-c-teal{{background:{T.ANAK_AKSEN_LATAR};color:{T.AKSEN_TEAL_TUA}}}
.kt-c-hijau{{background:{T.LATAR_TERSIMPAN};color:{T.AKSEN_TEAL_TUA}}}
.kt-c-amber{{background:{T.LATAR_REVIEW};color:{T.TEKS_REVIEW}}}
.kt-c-koral{{background:{T.LATAR_GALAT};color:{T.AKSEN_KORAL_TUA}}}
.kt-c-biru{{background:{T.LATAR_KARTU_SEKUNDER};color:{T.TEKS_JUDUL}}}
.kt-nav{{display:flex;flex-wrap:wrap;gap:{T.SP_3};margin:0;font-size:{T.UKURAN_TEKS_LABEL}}}
.kt-nav a{{color:{T.AKSEN_TEAL_TUA}}}
.kt-grid-wrap{{overflow-x:auto}}
.kt-grid{{border-collapse:separate;border-spacing:3px;width:100%;min-width:18rem;font-size:{T.UKURAN_TEKS_META}}}
.kt-grid th{{font-weight:600;color:{T.TEKS_SUBTLE};text-align:center}}
.kt-grid th.kt-jam{{text-align:right;padding-right:{T.SP_2};white-space:nowrap}}
.kt-grid td{{height:1.75rem;border-radius:{T.RADIUS_KECIL}}}
.kt-isi{{background:{T.AKSEN_TEAL_TUA}}}
.kt-kosong{{background:{T.ANAK_AKSEN_LATAR};border:1px dashed {T.BORDER_TERSIMPAN}}}
.kt-izin{{background:{T.LATAR_REVIEW};box-shadow:inset 0 0 0 1px {T.BORDER_CATATAN}}}
.kt-luar{{background:{T.LATAR_SEKUNDER_LEMBUT}}}
.kt-legenda{{display:flex;flex-wrap:wrap;gap:{T.SP_3};font-size:{T.UKURAN_TEKS_META};color:{T.TEKS_SUBTLE}}}
.kt-legenda i{{display:inline-block;width:.875rem;height:.875rem;border-radius:4px;margin-right:.375rem;
  vertical-align:-2px}}
.kt-sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}
.kt-form label{{display:block;margin:.5rem 0}}.kt-form textarea{{width:100%;min-height:4.5rem}}
.kt-ajuan{{list-style:none;margin:0;padding:0;display:grid;gap:{T.SP_3}}}
.kt-ajuan li{{display:grid;gap:.25rem;padding-bottom:{T.SP_3};border-bottom:{T.TEBAL_GARIS} solid {T.BORDER_HALUS}}}
.kt-ajuan li:last-child{{border-bottom:0;padding-bottom:0}}
.kt-sub{{color:{T.TEKS_SUBTLE};font-size:{T.UKURAN_TEKS_LABEL};margin:0}}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _tgl(tanggal: date) -> str:
    return "%s, %s" % (aturan.NAMA_HARI[tanggal.weekday()], selisih.tanggal_pendek(tanggal))


def judul_minggu(senin: date) -> str:
    """"Minggu 14–20 Des" atau "Minggu 28 Des–3 Jan"."""
    minggu = senin + timedelta(days=6)
    if senin.month == minggu.month:
        return "Minggu %d–%s" % (senin.day, selisih.tanggal_pendek(minggu))
    return "Minggu %s–%s" % (selisih.tanggal_pendek(senin), selisih.tanggal_pendek(minggu))


# --- grid minggu ----------------------------------------------------------------------------

def _rentang_jam(pekan: Sequence) -> range:
    semua = [(m, s) for _t, ruas in pekan for m, s, _st in ruas]
    if not semua:
        return range(0)
    awal = min(m for m, _s in semua) // MENIT_PER_JAM
    akhir = -(-max(s for _m, s in semua) // MENIT_PER_JAM)
    return range(min(awal, JAM_AWAL_TAMPIL), max(akhir, JAM_AKHIR_TAMPIL))


def status_sel(ruas: Sequence, jam: int) -> str:
    """Status satu sel jam: 'isi' (sesi murid, termasuk di luar jadwal), 'izin', 'kosong', atau 'luar'."""
    awal, akhir = jam * MENIT_PER_JAM, (jam + 1) * MENIT_PER_JAM
    ada = {st for m, s, st in ruas if m < akhir and awal < s}
    return next((sel for st, sel in _PRIORITAS if st in ada), "luar")


def _sel(status: str) -> str:
    label = LABEL_SEL[status]
    return '<td class="kt-%s" title="%s"><span class="kt-sr">%s</span></td>' % (status, _e(label), _e(label))


def _tabel(pekan: Sequence, jam_jam: range) -> tuple:
    hitung = {"isi": 0, "kosong": 0}
    baris = []
    for jam in jam_jam:
        sel = [status_sel(ruas, jam) for _t, ruas in pekan]
        for st in sel:
            if st in hitung:
                hitung[st] += 1
        baris.append('<tr><th scope="row" class="kt-jam">%s</th>%s</tr>'
                     % (aturan.label_menit(jam * MENIT_PER_JAM), "".join(_sel(st) for st in sel)))
    kepala = "".join('<th scope="col">%s<br><small>%d</small></th>' % (NAMA_HARI_PENDEK[t.weekday()], t.day)
                     for t, _r in pekan)
    tabel = ('<div class="kt-grid-wrap" role="region" tabindex="0" aria-label="Ketersediaan per jam">'
             '<table class="kt-grid"><thead><tr><th></th>%s</tr></thead><tbody>%s</tbody></table></div>'
             % (kepala, "".join(baris)))
    return tabel, hitung


def _legenda() -> str:
    return '<div class="kt-legenda">%s</div>' % "".join(
        '<span><i class="kt-%s"></i>%s</span>' % (st, _e(LABEL_SEL[st])) for st in ("isi", "kosong", "izin", "luar"))


def _nav(nav: Optional[Mapping]) -> str:
    if not nav:
        return ""
    tautan = []
    if nav.get("sebelum"):
        tautan.append('<a href="%s">&lsaquo; Minggu sebelumnya</a>' % _e(nav["sebelum"]))
    if nav.get("ini"):
        tautan.append('<a href="%s">Minggu ini</a>' % _e(nav["ini"]))
    if nav.get("sesudah"):
        tautan.append('<a href="%s">Minggu berikutnya &rsaquo;</a>' % _e(nav["sesudah"]))
    return '<p class="kt-nav">%s</p>' % "".join(tautan)


def bagian_pekan(pekan: Optional[Sequence], senin: date, nav: Optional[Mapping] = None) -> str:
    kepala = '<h2 id="h-pekan">%s%s</h2>'
    if pekan is None:
        isi = '<p class="jt-meta-st">Ketersediaan belum bisa dibaca sekarang. Muat ulang halaman nanti.</p>'
        return ('<section class="jt-kartu-st" aria-labelledby="h-pekan">%s%s%s</section>'
                % (kepala % (_e(judul_minggu(senin)), ""), _nav(nav), isi))
    jam_jam = _rentang_jam(pekan)
    if not jam_jam:
        isi, chip = '<p class="jt-meta-st">Belum ada jam tetap yang berlaku untuk minggu ini.</p>', ""
    else:
        tabel, hitung = _tabel(pekan, jam_jam)
        isi = tabel + _legenda()
        chip = ' <span class="kt-chip kt-c-teal">%d terisi &middot; %d kosong</span>' % (hitung["isi"], hitung["kosong"])
    return ('<section class="jt-kartu-st" aria-labelledby="h-pekan">%s%s%s</section>'
            % (kepala % (_e(judul_minggu(senin)), chip), _nav(nav), isi))


# --- izin -----------------------------------------------------------------------------------

def bagian_izin(izin: Optional[Mapping]) -> str:
    if izin is None or izin.get("token_ajukan") is None:
        return ""
    form = ('<form class="kt-form" method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<label>Tanggal izin<input type="date" name="tanggal" min="%s" required></label>'
            '<label>Alasan singkat (maks. 200 karakter, tanpa nama murid)<textarea name="alasan" maxlength="200" '
            'required placeholder="Contoh: acara keluarga"></textarea></label>'
            '<button class="jt-tombol-st" type="submit">Kirim ke admin</button></form>'
            % (RUTE_IZIN, _e(izin["token_ajukan"]), _e(izin["tanggal_min"])))
    return ('<section class="jt-kartu-st" aria-labelledby="h-izin"><h2 id="h-izin">Ajukan izin</h2>'
            '<p class="jt-meta-st">Izin seharian, paling lambat H-%d. Admin memilih guru pengganti untuk sesi Anda '
            'di hari itu atau mengatur ulang jadwal dengan orang tua.</p>%s</section>' % (int(izin["hari_minimal"]), form))


# --- pengajuan saya -------------------------------------------------------------------------

def _form_batal(token: str) -> str:
    return ('<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
            '<button class="jt-tombol-st" type="submit">Batalkan</button></form>' % (RUTE_IZIN_BATAL, _e(token)))


def _item_izin(i, izin: Mapping) -> dict:
    dampak = izin.get("dampak", {}).get(i.id)
    baris_dampak = ["%d sesi terdampak" % dampak] if dampak else []
    sub = [i.alasan] + baris_dampak + list(izin.get("penanganan", {}).get(i.id, ()))
    aksi = _form_batal(izin["token_batal"][i.id]) if i.id in izin["token_batal"] else ""
    return {"judul": "Izin %s" % _tgl(date.fromisoformat(i.tanggal)), "status": LABEL_IZIN.get(i.status, i.status),
            "kelas": KELAS_STATUS.get(i.status, ""), "sub": sub, "aksi": aksi, "waktu": i.dibuat}


def _li(item: Mapping) -> str:
    sub = "".join('<p class="kt-sub">%s</p>' % _e(s) for s in item["sub"])
    return ('<li><span><strong>%s</strong> <span class="kt-chip %s">%s</span></span>%s%s</li>'
            % (_e(item["judul"]), _e(item["kelas"]), _e(item["status"]), sub, item.get("aksi", "")))


def bagian_pengajuan(izin: Optional[Mapping], usulan: Sequence[Mapping], izin_galat: bool = False) -> str:
    """Izin dan usulan perubahan jadwal tetap, terbaru dahulu (menurut waktu diajukan)."""
    item = list(usulan)
    if izin is not None:
        item += [_item_izin(i, izin) for i in izin["daftar"]]
    item.sort(key=lambda x: x["waktu"], reverse=True)
    if item:
        isi = '<ul class="kt-ajuan">%s</ul>' % "".join(_li(x) for x in item)
    else:
        isi = '<p class="jt-meta-st">Belum ada pengajuan.</p>'
    if izin_galat:
        isi += '<p class="jt-meta-st">Daftar izin belum bisa dibaca sekarang.</p>'
    return '<section class="jt-kartu-st" aria-labelledby="h-ajuan"><h2 id="h-ajuan">Pengajuan saya</h2>%s</section>' % isi
