"""Render halaman catat kehadiran & jurnal pertemuan guru (Fase 2a-2): murni render, tanpa DB, HTTP, atau berkas.

View-model tanpa id internal: `judul`, `ke`, `mulai`, `menit`, `anggota` (`nama`, `handle`, `status_terkini`,
`akses_habis`), `topik_terkini`, `opsi_topik` (pasangan (id, label)), `aksi_form` dan `token` (None = halaman
baca-saja), `pesan` (banner, mis. tersimpan), dan `keterangan` (alasan baca-saja). Semua nilai di-escape; waktu
tampil WIB lewat `waktu_wib`. Form native tanpa JS; status selalu berupa teks, bukan hanya warna.
"""
from __future__ import annotations

import html
from typing import Optional

import design_tokens as T
import guru_pertemuan_aturan as aturan
import kontrol_pil
from pesanan_transfer_pages import waktu_wib
from teacher_shell import _halaman_stitch

KELAS_BUNGKUS = "pertemuan-guru-st"
RUTE_JADWAL = "/guru/jadwal"
LABEL_STATUS = {"hadir": "Hadir", "izin": "Izin", "tidak_hadir": "Tidak hadir"}
COPY_TOPIK_KOSONG = "Pilih topik"
COPY_BELUM_DICATAT = "Belum dicatat"
COPY_AKSES_HABIS = "Akses habis"
COPY_MATERI = "Materi yang dibahas"
COPY_MATERI_BANTU = "Satu baris satu materi, maksimal lima atau empat jika ada topik tambahan. Orang tua melihatnya setelah dikirim."
COPY_CATATAN_KELOMPOK = "Catatan materi kelompok (sama untuk semua orang tua)"
COPY_CATATAN_ANAK = "Catatan untuk {nama} dan orang tua"
COPY_DRAF = "Simpan draf"
COPY_KIRIM = "Simpan dan kirim"
COPY_STATUS = {
    "draf": "Draf, belum terkirim ke orang tua. Catatan yang pernah terkirim tetap tampil di orang tua sampai Anda mengirim yang baru.",
    "terkirim": "Sudah terkirim ke orang tua.",
}
COPY_KEMBALI = "Kembali ke Jadwal saya"
JENIS_KELOMPOK = "kelompok"

GAYA = f"""<style>
.pertemuan-st {{ display: grid; gap: {T.SP_4}; }}
.pertemuan-st h1 {{ margin: 0 0 {T.SP_2}; }}
.pertemuan-alis-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; letter-spacing: .04em; margin: 0; }}
.pertemuan-meta-st {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; margin: 0; }}
.pertemuan-kartu-st {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  border-radius: {T.RADIUS_SEDANG}; padding: {T.SP_4}; display: grid; gap: {T.SP_3}; }}
.pertemuan-kartu-st h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.pertemuan-banner-st {{ background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN};
  border: {T.TEBAL_GARIS} solid {T.BORDER_TERSIMPAN}; border-radius: {T.RADIUS_KECIL}; padding: {T.SP_3}; margin: 0; }}
.pertemuan-form-st {{ display: grid; gap: {T.SP_4}; margin: 0; }}
.pertemuan-form-st select {{ padding: {T.SP_2}; border: {T.TEBAL_GARIS} solid {T.BORDER_INTERAKTIF};
  border-radius: {T.RADIUS_KECIL}; font: inherit; max-width: 100%; }}
.pertemuan-anak-st {{ border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; border-radius: {T.RADIUS_KECIL};
  padding: {T.SP_3}; display: grid; gap: {T.SP_2}; margin: 0; }}
.pertemuan-anak-st legend {{ font-weight: 600; padding: 0 {T.SP_1}; }}
.pertemuan-pilihan-st {{ display: inline-flex; gap: {T.SP_2}; align-items: center; margin-right: {T.SP_3}; }}
.pertemuan-status-st {{ display: flex; flex-wrap: wrap; align-items: center; }}
.pertemuan-daftar-st {{ margin: 0; padding-left: {T.SP_5}; }}
.pertemuan-tombol-st {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; border: 0;
  border-radius: {T.RADIUS_KECIL}; padding: {T.SP_3} {T.SP_5}; font: inherit; font-weight: 600;
  cursor: pointer; justify-self: start; }}
.pertemuan-area-st {{ width: 100%; box-sizing: border-box; padding: {T.SP_2}; border: {T.TEBAL_GARIS} solid {T.BORDER_INTERAKTIF};
  border-radius: {T.RADIUS_KECIL}; font: inherit; }}
.pertemuan-aksi-st {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; }}
.pertemuan-tombol-lunak-st {{ background: transparent; color: {T.AKSEN_TEAL_TUA}; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA};
  border-radius: {T.RADIUS_KECIL}; padding: {T.SP_3} {T.SP_5}; font: inherit; font-weight: 600; cursor: pointer; }}
.pertemuan-tautan-st {{ color: {T.AKSEN_TEAL_TUA}; }}
.pertemuan-pratinjau-st {{ border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; border-radius: {T.RADIUS_KECIL};
  padding: {T.SP_3}; }}
.pertemuan-pratinjau-st summary {{ font-weight: 600; cursor: pointer; }}
.pertemuan-pratinjau-st p {{ margin: {T.SP_2} 0 0; }}
.pertemuan-st :focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
</style>"""

GAYA_PANEL = f"""<style>
/* Panel Guru (menu samping): dua kolom form + "Yang dilihat orang tua", status berupa chip, tombol kirim koral. */
.pg-tata .pertemuan-alis-st {{ display: none; }}
.pertemuan-dua-st {{ display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
.pertemuan-samping-st {{ display: grid; gap: {T.SP_4}; min-width: 0; align-content: start; }}
.pg-tata .pertemuan-kartu-st, .pg-tata .pertemuan-pratinjau-st {{ background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_4}; }}
.pg-tata .pertemuan-pratinjau-st {{ border-style: dashed; }}
.pg-tata .pertemuan-pratinjau-st summary {{ font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.pg-tata .pertemuan-anak-st {{ border-color: {T.ANAK_BORDER}; border-radius: {T.RADIUS_SEDANG}; background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.pg-tata .pertemuan-pilihan-st {{ position: relative; margin: 0 {T.SP_2} {T.SP_2} 0; padding: {T.SP_1} {T.SP_4};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_KARTU};
  font-weight: 600; cursor: pointer; }}
.pg-tata .pertemuan-pilihan-st input {{ position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0;
  cursor: pointer; }}
.pg-tata .pertemuan-pilihan-st:has(input:checked) {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA};
  color: {T.TEKS_PUTIH}; }}
.pg-tata .pertemuan-pilihan-st:has(input:focus-visible) {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.pg-tata .pertemuan-tugas-st {{ display: grid; gap: {T.SP_2}; padding: {T.SP_3}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_SEDANG}; background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.pg-tata .pertemuan-tugas-judul-st {{ margin: 0; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.pg-tata .pertemuan-tombol-st {{ background: {T.AKSEN_KORAL_TUA}; border-radius: {T.RADIUS_SEDANG};
  box-shadow: 0 3px 0 {T.AKSEN_KORAL_TEPI}; }}
.pg-tata .pertemuan-tombol-lunak-st {{ border-radius: {T.RADIUS_SEDANG}; background: {T.LATAR_KARTU}; }}
.pertemuan-belum-st {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_2}; }}
.pertemuan-belum-st a {{ font-weight: 700; color: {T.TEKS_JUDUL}; }}
@media (max-width: 62rem) {{ .pertemuan-dua-st {{ grid-template-columns: minmax(0, 1fr); }} }}
</style>"""



def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _label_status(status: Optional[str]) -> str:
    return LABEL_STATUS.get(status, COPY_BELUM_DICATAT)


def _label_topik(tampilan: dict) -> str:
    """Label topik terkini dari opsi yang sudah diturunkan server; None atau tak dikenal = belum dicatat."""
    return dict(tampilan["opsi_topik"]).get(tampilan["topik_terkini"], COPY_BELUM_DICATAT)


def _tanda_akses(anak: dict) -> str:
    """Teks 'Akses habis' bila masa akses lewat, supaya status tidak hanya tampil lewat warna."""
    return (" · " + COPY_AKSES_HABIS) if anak["akses_habis"] else ""


def _banner(pesan: Optional[str]) -> str:
    if not pesan:
        return ""
    return f'<p class="pertemuan-banner-st" role="status">{_e(pesan)}</p>'


def _opsi_topik(opsi, terpilih: Optional[str]) -> str:
    kosong = " selected" if terpilih is None else ""
    baris = [f'<option value="" disabled{kosong}>{_e(COPY_TOPIK_KOSONG)}</option>']
    for id_topik, label in opsi:
        pilih = " selected" if id_topik == terpilih else ""
        baris.append(f'<option value="{_e(id_topik)}"{pilih}>{_e(label)}</option>')
    return "".join(baris)


def _pilihan_status(handle: str, terpilih: Optional[str]) -> str:
    """Tiga radio wajib per anak; label berupa teks, nilai tetap dari aturan."""
    radio = []
    for nilai in aturan.STATUS_KEHADIRAN:
        centang = " checked" if nilai == terpilih else ""
        radio.append(
            f'<label class="pertemuan-pilihan-st"><input type="radio" name="anak_{_e(handle)}" '
            f'value="{_e(nilai)}" required{centang}> {_e(LABEL_STATUS[nilai])}</label>'
        )
    return '<div class="pertemuan-status-st">' + "".join(radio) + "</div>"


def _area_catatan_anak(anak: dict) -> str:
    """Catatan untuk satu anak, dikirim sebagai `catatan_<handle>` (handle buram, bukan id)."""
    handle = _e(anak["handle"])
    return (f'<label for="catatan_{handle}">{_e(COPY_CATATAN_ANAK.format(nama=anak["nama"]))}</label>'
            f'<textarea id="catatan_{handle}" name="catatan_{handle}" rows="3" class="pertemuan-area-st">'
            f'{_e(anak["catatan"])}</textarea>')


def _fieldset_anak(anak: dict) -> str:
    return (f'<fieldset class="pertemuan-anak-st"><legend>{_e(anak["nama"])}{_e(_tanda_akses(anak))}</legend>'
            f'{_pilihan_status(anak["handle"], anak["status_terkini"])}{_area_catatan_anak(anak)}</fieldset>')


def _bagian_materi(catatan: dict, jenis: str) -> str:
    """Materi yang dibahas (satu baris satu materi). Catatan materi kelompok hanya untuk Mini Class."""
    materi = (f'<label for="materi">{_e(COPY_MATERI)}</label>'
              f'<textarea id="materi" name="materi" rows="4" class="pertemuan-area-st">{_e(catatan["materi"])}</textarea>'
              f'<p class="pertemuan-meta-st">{_e(COPY_MATERI_BANTU)}</p>')
    if jenis != JENIS_KELOMPOK:
        return materi
    return materi + (f'<label for="catatan_kelompok">{_e(COPY_CATATAN_KELOMPOK)}</label>'
                     f'<textarea id="catatan_kelompok" name="catatan_kelompok" rows="3" class="pertemuan-area-st">'
                     f'{_e(catatan["kelompok"])}</textarea>')


def _tombol_aksi(status: Optional[str]) -> str:
    """Dua tombol; 'Simpan draf' pertama di DOM supaya Enter pada isian menyimpan draf, bukan mengirim."""
    keterangan = COPY_STATUS.get(status, "")
    teks = f'<p class="pertemuan-meta-st">{_e(keterangan)}</p>' if keterangan else ""
    return (f'{teks}<div class="pertemuan-aksi-st">'
            f'<button class="pertemuan-tombol-lunak-st" type="submit" name="aksi" value="draf">{_e(COPY_DRAF)}</button>'
            f'<button class="pertemuan-tombol-st" type="submit" name="aksi" value="kirim">{_e(COPY_KIRIM)}</button>'
            "</div>")


COPY_TUGAS_JUDUL = "Tugas pertemuan {ke}"
COPY_PRATINJAU_JUDUL = "Yang dilihat orang tua"
COPY_PRATINJAU_ISI = ("Pratinjau dari isian tersimpan. Setelah Simpan dan kirim, orang tua melihat materi dan catatan "
                      "untuk anaknya sendiri; nama anak lain dan catatan anak lain tidak ditampilkan ke mereka.")
COPY_PRATINJAU_KOSONG = "Belum ada materi atau catatan yang tersimpan. Isi dulu, lalu simpan untuk melihat pratinjaunya."
COPY_TUGAS_BANTU = ("Tugas dibuat saat Simpan dan kirim. Benar dan salah dinilai otomatis; "
                    "guru melihat coretan dan menandai soal yang perlu dibahas.")
COPY_TENGGAT = "Tenggat otomatis: {waktu}"
COPY_TENGGAT_TANPA = "Tanpa tenggat (pertemuan terakhir)"
COPY_TANPA_TUGAS = "Tanpa tugas"
COPY_DISARANKAN = "Disarankan dari Peta Kemampuan dan tugas terakhir"
COPY_BANK_SOAL = "Bank soal"


def _baris_opsi(daftar) -> str:
    return "".join(f'<option value="{_e(i)}">{_e(label)}</option>' for i, label in daftar)


def _opsi_tugas(opsi, disarankan=()) -> str:
    """Pilihan topik tugas. `disarankan` (Panel Guru) = dua kelompok: saran dari Peta/tugas terakhir lalu Bank soal."""
    baris = _baris_opsi
    if not disarankan:
        return baris(opsi)
    saran = [(i, label) for i, label in opsi if i in disarankan]
    lain = [(i, label) for i, label in opsi if i not in disarankan]
    return (f'<optgroup label="{_e(COPY_DISARANKAN)}">{baris(saran)}</optgroup>'
            + (f'<optgroup label="{_e(COPY_BANK_SOAL)}">{baris(lain)}</optgroup>' if lain else ""))


def _bagian_tugas(tugas: Optional[dict], *, v2: bool = False) -> str:
    """Bagian 'Tugas pertemuan N' di form. Kosong bila `tugas` None (gerbang mati atau tidak ada anak tertaut)."""
    if tugas is None:
        return ""
    judul = f'<h3 class="pertemuan-tugas-judul-st">{_e(COPY_TUGAS_JUDUL.format(ke=int(tugas["ke"])))}</h3>'
    if not tugas["bisa_pilih"]:
        return (f'<section class="pertemuan-tugas-st" aria-label="Tugas pertemuan">{judul}'
                f'<p class="pertemuan-meta-st">{_e(tugas["catatan"])}</p></section>')
    waktu = (COPY_TENGGAT_TANPA if tugas["tenggat_utc"] is None
             else COPY_TENGGAT.format(waktu=waktu_wib(tugas["tenggat_utc"])))
    atur_v2 = ('<p class="pertemuan-meta-st"><a class="pertemuan-tautan-st" href="/guru/tugas-penilaian?tab=buat">'
               'Atur sendiri di Tugas &amp; Penilaian</a></p>' if v2 else "")
    return (f'<section class="pertemuan-tugas-st" aria-label="Tugas pertemuan">{judul}'
            '<label for="tugas_topik">Topik tugas</label>'
            f'<select id="tugas_topik" name="tugas_topik"><option value="">{_e(COPY_TANPA_TUGAS)}</option>'
            f'{_opsi_tugas(tugas["opsi_topik"], tugas.get("disarankan", ()))}</select>'
            f'<p class="pertemuan-meta-st">{_e(waktu)}</p>'
            f'<p class="pertemuan-meta-st">{_e(COPY_TUGAS_BANTU)}</p>{atur_v2}</section>')


def _pilih_topik(tampilan: dict, *, v2: bool) -> str:
    """Topik pertemuan: v2 = pil ketuk (mockup "Materi yang dibahas"), v1 = select. Field `topik` dan nilainya sama;
    tanpa topik tersimpan tidak ada pil tercentang (sama dengan opsi kosong disabled di select)."""
    terpilih = tampilan["topik_terkini"]
    if v2:
        return kontrol_pil.pil("topik", tampilan["opsi_topik"], terpilih, legend="Topik pertemuan", required=True,
                               kelas="pertemuan-topik-st", tanpa_pilihan_awal=terpilih is None)
    return ('<label for="topik">Topik pertemuan</label>'
            f'<select id="topik" name="topik" required>{_opsi_topik(tampilan["opsi_topik"], terpilih)}</select>')


def _tambahan(tampilan):
    terpilih = list(tampilan["catatan"].get("tambahan", ()))
    bidang = []
    for nomor, nilai in enumerate((terpilih + ["", ""])[:2], 1):
        opsi = "".join('<option value="%s"%s>%s</option>' %
                       (_e(kode), " selected" if kode == nilai else "", _e(label))
                       for kode, label in tampilan["opsi_topik"])
        bidang.append(f'<label>Topik tambahan {nomor}<select name="tambahan_{nomor}">'
                      f'<option value="">Tidak ada</option>{opsi}</select></label>')
    buka = " open" if terpilih else ""
    return (f'<details{buka}><summary>Tambah topik lain (opsional)</summary>'
            '<p>Pilih hingga dua topik untuk laporan orang tua. Statistik mengikuti topik utama. '
            'Jika dipilih, tersisa empat baris materi.</p>' + "".join(bidang) + '</details>')


def _form(tampilan: dict, *, v2: bool = False) -> str:
    anak = "".join(_fieldset_anak(a) for a in tampilan["anggota"])
    return (f'<form class="pertemuan-form-st" method="post" action="{_e(tampilan["aksi_form"])}">'
            f'<input type="hidden" name="token" value="{_e(tampilan["token"])}">'
            f'{_pilih_topik(tampilan, v2=v2)}'
            f'{_tambahan(tampilan)}'
            f"{_bagian_materi(tampilan['catatan'], tampilan['jenis'])}"
            f"{anak}"
            f"{_bagian_tugas(tampilan.get('tugas'), v2=v2)}"
            f"{_tombol_aksi(tampilan['catatan']['status'])}</form>")


def isi_pratinjau(tampilan: dict, *, ringkasan=False) -> str:
    """Isi "Yang dilihat orang tua" dari isian tersimpan (materi + catatan per anak); tanpa data anak lain.

    Hanya teks yang sudah tersimpan di halaman ini (bukan isian yang belum disimpan); Mini menunjukkan materi kelompok
    yang memang dibagikan ke semua orang tua kelompok.
    """
    catatan = tampilan["catatan"]
    bagian = []
    if catatan.get("tambahan"):
        opsi = dict(tampilan["opsi_topik"])
        bagian.append("<p><strong>Topik tambahan</strong> " +
                      " · ".join(_e(opsi[k]) for k in catatan["tambahan"]) + "</p>")
    materi = catatan["materi"].strip()
    if materi:
        bagian.append(f'<p><strong>Materi yang dibahas:</strong> {_e(materi)}</p>')
    if tampilan["jenis"] == JENIS_KELOMPOK and catatan["kelompok"].strip():
        bagian.append(f'<p><strong>Materi kelompok:</strong> {_e(catatan["kelompok"])}</p>')
    for anak in tampilan["anggota"]:
        teks = anak["catatan"].strip()
        if teks:
            bagian.append(f'<p><strong>Catatan untuk orang tua {_e(anak["nama"])}:</strong> {_e(teks)}</p>')
    if not bagian:
        bagian.append(f'<p>{_e(COPY_PRATINJAU_KOSONG)}</p>')
    if ringkasan:
        return "".join(bagian)
    return f'<p class="pertemuan-meta-st">{_e(COPY_PRATINJAU_ISI)}</p>{"".join(bagian)}'


def _pratinjau_orang_tua(tampilan: dict, terbuka: bool = False) -> str:
    buka = " open" if terbuka else ""
    return (f'<details class="pertemuan-pratinjau-st"{buka}><summary>{_e(COPY_PRATINJAU_JUDUL)}</summary>'
            f'{isi_pratinjau(tampilan)}</details>')


def _badan_form(tampilan: dict, panel: bool = False, *, v2: bool = False) -> str:
    """Panel Guru: pratinjau "Yang dilihat orang tua" pindah ke kolom samping (lihat `_samping`)."""
    judul_form = "Laporan sesi" if v2 else "Catat kehadiran dan jurnal"
    return ('<section class="pertemuan-kartu-st" aria-label="Catat kehadiran dan jurnal">'
            f"<h2>{judul_form}</h2>"
            f'<p class="pertemuan-meta-st">Terakhir dicatat: {_e(_label_topik(tampilan))}</p>'
            f"{_form(tampilan, v2=v2)}{'' if panel else _pratinjau_orang_tua(tampilan)}</section>")


COPY_BELUM_DIISI = "Catatan yang belum diisi"
COPY_BELUM_DIISI_V2 = "Laporan yang belum dikirim"


def _kartu_belum(daftar, *, v2: bool = False) -> str:
    if not daftar:
        return ""
    judul = COPY_BELUM_DIISI_V2 if v2 else COPY_BELUM_DIISI
    baris = "".join(f'<li><a href="{_e(b["href"])}">{_e(b["judul"])}</a><br>'
                    f'<span class="pertemuan-meta-st">{_e(b["meta"])}</span></li>' for b in daftar)
    return ('<section class="pertemuan-kartu-st" aria-label="Catatan yang belum diisi">'
            f'<h2>{_e(judul)}</h2><ul class="pertemuan-belum-st">{baris}</ul></section>')


def _dua_kolom(tampilan: dict, *, v2: bool = False) -> str:
    """Panel Guru: form di kiri; pratinjau orang tua (terbuka) dan catatan tertunggak di kanan."""
    return ('<div class="pertemuan-dua-st">' + _badan_form(tampilan, panel=True, v2=v2)
            + '<aside class="pertemuan-samping-st" aria-label="Pendamping form">'
            + _pratinjau_orang_tua(tampilan, terbuka=True) + _kartu_belum(tampilan.get("belum_diisi"), v2=v2)
            + "</aside></div>")


def _baris_baca_saja(anak: dict) -> str:
    return f"<li>{_e(anak['nama'])}{_e(_tanda_akses(anak))} · Status: {_e(_label_status(anak['status_terkini']))}</li>"


def _badan_baca_saja(tampilan: dict) -> str:
    baris = "".join(_baris_baca_saja(a) for a in tampilan["anggota"])
    daftar = f'<ul class="pertemuan-daftar-st">{baris}</ul>' if baris else ""
    return ('<section class="pertemuan-kartu-st" aria-label="Keadaan pertemuan">'
            "<h2>Hanya dibaca</h2>"
            f'<p class="pertemuan-meta-st">{_e(tampilan["keterangan"])}</p>'
            f'<p class="pertemuan-meta-st">Topik: {_e(_label_topik(tampilan))}</p>{daftar}</section>')


def _kartu_info_pengganti(info_pg: Optional[dict]) -> str:
    if info_pg is None:
        return ""
    if info_pg.get("terkirim"):
        return ('<section class="pertemuan-kartu-st" aria-label="Info pengganti">'
                '<h2>Info terbatas pengganti</h2>'
                '<p class="pertemuan-meta-st">Akses persiapan berakhir setelah laporan sesi dikirim.</p></section>')
    anak_li = "".join(
        '<li><strong>%s</strong>: %s</li>' % (
            _e(a["nama"]),
            _e(", ".join(a["lemah"]) if a.get("lemah") else "Belum ada catatan materi lemah"),
        )
        for a in info_pg.get("anak") or ()
    )
    cat_p = ('<p><strong>Catatan persiapan guru utama:</strong> %s</p>' % _e(info_pg["catatan_persiapan"])
             if info_pg.get("catatan_persiapan") else "")
    return ('<section class="pertemuan-kartu-st" aria-label="Info pengganti">'
            '<h2>Info terbatas pengganti</h2>'
            '<p class="pertemuan-meta-st">Target: %s</p>%s'
            '<ul class="pertemuan-daftar-st">%s</ul></section>'
            % (_e(info_pg.get("target") or ""), cat_p, anak_li))


def halaman_pertemuan(ident, tampilan: dict, menu_html: str = "", *, v2: bool = False) -> bytes:
    """Halaman form bila `aksi_form` ada; selain itu halaman baca-saja tanpa form dan tanpa token."""
    if tampilan["aksi_form"] is None:
        badan = _badan_baca_saja(tampilan)
    else:
        badan = _dua_kolom(tampilan, v2=v2) if menu_html else _badan_form(tampilan, v2=v2)
    info_pg = _kartu_info_pengganti(tampilan.get("info_pengganti"))
    isi = ('<main aria-labelledby="judul-pertemuan" class="pertemuan-st">'
           '<header><p class="pertemuan-alis-st">RUANG GURU</p>'
           f'<h1 id="judul-pertemuan">{_e(tampilan["judul"])}</h1>'
           f'<p class="pertemuan-meta-st">Pertemuan {int(tampilan["ke"])} · {_e(waktu_wib(tampilan["mulai"]))}'
           f' · {int(tampilan["menit"])} menit</p></header>'
           f'{_banner(tampilan["pesan"])}{info_pg}{badan}'
           f'<p><a class="pertemuan-tautan-st" href="{RUTE_JADWAL}">{_e(COPY_KEMBALI)}</a></p></main>')
    if menu_html:
        isi = f'<div class="pg-tata">{menu_html}{isi}</div>'
    judul_tab = "Laporan sesi" if v2 else "Catat pertemuan"
    return _halaman_stitch(judul_tab, GAYA + (GAYA_PANEL if menu_html else "") + isi, ident=ident,
                           kelas_bungkus=KELAS_BUNGKUS, privat=True)
