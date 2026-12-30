"""Rute admin antrean "Pesan WhatsApp" (/admin/kelas/pesan-wa), Fase 3 semi-otomatis (P2).

Gerbang `WA_ANTREAN_AKTIF` mati atau bukan admin = 404 identik. Halaman: momen yang belum ditandai (diturunkan ulang
server tiap muat), tombol "Buka WhatsApp" (wa.me, tab baru, `rel="noopener noreferrer"`), dan form "Tandai terkirim"
(CSRF + tinjauan bertanda tangan, `target_id` = kunci momen; pola `ruang_guru_admin_http`). Baris yang belum bisa
dikirim (tanpa nomor/tautan orang tua) menyebut sebab + tautan perbaikan dan tombolnya `disabled`; server tetap yang
memutuskan. Editor templat pindah ke GET `/admin/templat-pesan` (POST lama tetap). Server menghitung ulang
antrean saat POST: kunci yang sudah tidak ada di antrean = 404 tanpa tulis. Respons privat (no-store) karena memuat
nomor WhatsApp orang tua dan tautan pribadi /ortu. Kontak tidak pernah dirender di sisi murid/tautan.
"""
from __future__ import annotations

import html
import logging
import sqlite3
import urllib.parse
from typing import Dict, List, Mapping, Optional

import admin_antrean_murid_baru
import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_pola
import admin_store
import admin_store_core
import admin_verifikasi_pages as vp
import database
import jadwal_admin_http as jah
import jadwal_store
import nama_akun
import pesanan_alur as alur
import wa_antrean
import wa_antrean_aturan
import wa_tanda
import wa_templat

RUTE = "/admin/kelas/pesan-wa"
RUTE_TEMPLAT = RUTE + "/templat"
RUTE_GURU = RUTE + "/guru"
RUTE_TEMPLAT_HALAMAN = "/admin/templat-pesan"
RUTE_DAFTAR_ANAK = "/admin?section=siswa"
RUTE_GURU_DETAIL = "/admin?section=guru"
COPY_GURU_TANPA_NOMOR = "Nomor WhatsApp guru belum ada"
COPY_GURU_SUB = "muncul bila sakelar Notifikasi guru hidup"
AKSI_TANDAI = "pesan_wa_tandai"
AKSI_TEMPLAT = "pesan_wa_templat"
AKSI_TANDAI_GURU = "pesan_wa_guru_tandai"
COPY_TANDAI_GURU = "Tandai terkirim"
COPY_SUDAH_HUBUNGI = "Sudah saya hubungi"
KELAS_TOMBOL_HARI_INI = "admin-tombol admin-tombol-kecil"
_log = logging.getLogger(__name__)
COPY_BERLAKU_TEMPLAT = "Berlaku untuk pesan berikutnya; versi lama tersimpan di riwayat."
JUDUL_GALAT_TEMPLAT = "Templat tidak bisa dimuat"
COPY_GALAT_TEMPLAT = "Pesan di antrean tetap memakai templat terakhir."
COPY_ISIAN_TEMPLAT = ("Templat tidak sah: 20-700 karakter, wajib memuat {nama} dan {url}, penanda lain hanya {ke}. "
                      "Tidak ada yang diubah.")
SECTION = "pesan_wa"
SECTION_TEMPLAT = "templat"
JUDUL = "Pesan WhatsApp"
SUBJUDUL = ("Pesan siap kirim untuk orang tua. Buka WhatsApp, kirim, lalu tandai terkirim. "
             "Server tidak mengirim apa pun sendiri.")
JUDUL_TEMPLAT = "Templat pesan"
SUBJUDUL_TEMPLAT = "Teks pesan per momen dan kanal. Wajib memuat {nama} dan {url}; {ke} = nomor pertemuan."
URUTAN_TAMPIL_TEMPLAT = (wa_antrean.DAFTAR, wa_antrean.CATATAN, wa_antrean.TAGIHAN, wa_antrean.BUKTI_SETUJU,
                         wa_antrean.BUKTI_TOLAK, wa_antrean.PAKET, wa_antrean.GANTI, wa_antrean.ULANG,
                         wa_antrean.TENGGAT, wa_antrean.GURU_BARU)
PIL_WA_ADA = "ada"
PIL_EMAIL_ADA, PIL_EMAIL_TIDAK = "ada", "tidak"
# Momen yang juga dikirim lewat email (`surel_ortu_momen`). Teks email ada di `surel_ortu_teks` dan TIDAK ikut templat.
MOMEN_EMAIL = frozenset((wa_antrean.CATATAN, wa_antrean.TAGIHAN, wa_antrean.BUKTI_SETUJU, wa_antrean.BUKTI_TOLAK,
                         wa_antrean.PAKET, wa_antrean.GANTI, wa_antrean.GURU_BARU, wa_antrean.KELOMPOK))
PENANDA_TEMPLAT = ("{nama}", "{url}", "{ke}")
PENANDA_NETRAL = ("{ke}",)  # penanda netral; {nama} dan {url} memakai chip teal
KEPALA_TABEL_TEMPLAT = ("Momen", "WhatsApp", "Email", "Aksi")
COPY_TOMBOL_TEMPLAT = "Templat pesan"
COPY_KOSONG = "Semua pesan sudah terkirim"
COPY_KOSONG_LANGKAH = "Pesan baru muncul saat ada tagihan, catatan les, atau paket selesai."
COPY_TANPA_WA = "Nomor WhatsApp orang tua belum ada."
COPY_TANPA_TAUTAN = "Tautan orang tua belum dibuat."
COPY_PERBAIKAN = "Buka daftar anak untuk memperbaiki"
COPY_PERBAIKAN_NOMOR = "Perbaiki nomor"
COPY_BUAT_TAUTAN = "Buat tautan"
COPY_LIHAT_PESAN = "Lihat pesan"
CONTOH_NAMA = "Anak Contoh Satu"
CONTOH_URL = "jagomat.id/ortu/••••••"
CONTOH_KE = "5"
COPY_KONFLIK = "Pesan ini sudah tidak ada di antrean. Muat ulang halaman."
COPY_LAYANAN = "Antrean pesan belum siap. Coba lagi beberapa saat; tidak ada yang diubah."
_GALAT_LAYANAN = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def nomor_samar(wa: str) -> str:
    """+62 ••• 1234: halaman hanya menampilkan empat digit terakhir; nomor lengkap hanya di tautan wa.me."""
    return "+62 ••• " + wa[-4:]


def _tanggal(nilai) -> str:
    """Tanggal WIB manusiawi untuk nilai ledger UTC naif; kosong/tak sah = "—"."""
    return admin_pola.tanggal_wib(str(nilai) + "Z") if nilai else "—"


def _siswa_id(item: dict) -> Optional[int]:
    siswa_id = item.get("siswa_id")
    return siswa_id if type(siswa_id) is int and siswa_id > 0 else None


def alamat_perbaikan(item: dict) -> str:
    """Tautan perbaikan: detail anak tab Orang tua bila `siswa_id` ada, selain itu daftar anak.

    Tab Orang tua (F4) memuat nomor WA dan tombol putar tautan, jadi admin bisa memperbaiki tepat di sana.
    """
    siswa_id = _siswa_id(item)
    if siswa_id is not None:
        return "%s&id=%d&tab=orang_tua" % (RUTE_DAFTAR_ANAK, siswa_id)
    return RUTE_DAFTAR_ANAK


def _label_perbaikan(item: dict) -> str:
    """Nomor kosong tetapi siswa diketahui: tautan langsung ke tab Orang tua, jadi labelnya "Perbaiki nomor"."""
    if item.get("wa") is None and _siswa_id(item) is not None:
        return COPY_PERBAIKAN_NOMOR
    return COPY_PERBAIKAN


def _tautan_perbaikan(item: dict) -> str:
    """Tombol kecil perbaikan (mockup): "Buat tautan" bila tautan orang tua belum ada; selain itu "Perbaiki nomor" di tab Orang tua."""
    label = COPY_BUAT_TAUTAN if item.get("url") is None else _label_perbaikan(item)
    return '<a class="%s" href="%s">%s</a>' % (admin_pola.KELAS_TOMBOL_BARIS, _e(alamat_perbaikan(item)), _e(label))


def _sebab(item: dict) -> str:
    """Baris "Tertahan: sebab" (amber, mockup) + tombol perbaikan ke detail anak (tab Orang tua) atau daftar anak."""
    sebab = []
    if item["wa"] is None:
        sebab.append(COPY_TANPA_WA)
    if item["tautan_wa"] is None:
        sebab.append(COPY_TANPA_TAUTAN)
    if not sebab:
        return ""
    return '<p class="admin-antre-tertahan">%s</p>%s' % (_e("Tertahan: " + " ".join(sebab)), _tautan_perbaikan(item))


def _sel_pesan(teks) -> str:
    """Teks pesan di balik "Lihat pesan" (`<details>`, tanpa JavaScript) sebagai gelembung; tanpa teks = tautan belum ada."""
    if not teks:
        return '<p class="admin-meta">%s</p>' % _e(COPY_TANPA_TAUTAN)
    return ('<details class="antre-pesan"><summary class="admin-tombol admin-tombol-sekunder admin-tombol-kecil">'
            '<span class="admin-label-tertutup">%s</span><span class="admin-label-terbuka">Tutup</span></summary>'
            '<div class="gelembung">%s</div></details>' % (_e(COPY_LIHAT_PESAN), _e(teks)))


def _sel_kirim(item: dict, token, siap: bool) -> str:
    """Kolom Kirim: "Buka WhatsApp" + "Tandai terkirim" bila siap; bila tertahan, baris sebab + perbaikan saja (tanpa Tandai)."""
    if siap:
        aksi_html = ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s" target="_blank" rel="noopener noreferrer">Buka WhatsApp</a>'
                     % _e(item["tautan_wa"]))
    else:
        aksi_html = _sebab(item)
    return aksi_html + _form_tandai(token, siap)


def _form_tandai(token, aktif: bool = True) -> str:
    """Form "Tandai terkirim"; kosong bila butir tertahan (tanpa nomor/tautan) — server tetap menolak POST-nya."""
    if token is None or not aktif:
        return ""
    return (f'<form method="post" action="{RUTE}" class="admin-form-pendek">'
            f'{vp._hidden(token["csrf"], token["tinjauan"])}'
            '<button class="admin-tombol admin-tombol-kecil" type="submit">Tandai terkirim</button></form>')


def form_tandai_guru(token, label: str = COPY_TANDAI_GURU, kelas_tombol: str = "admin-tombol") -> str:
    """Form POST "tandai terkirim" momen guru (target_id = kunci); kosong bila tanpa token (sesi non-cookie)."""
    if token is None:
        return ""
    return (f'<form method="post" action="{RUTE_GURU}" class="admin-form-pendek">'
            f'{vp._hidden(token["csrf"], token["tinjauan"])}'
            f'<button class="{kelas_tombol}" type="submit">{_e(label)}</button></form>')


def _antre(item: dict, token) -> str:
    """Baris antrean (mockup `.antre`): "Momen · Anak", nomor dan waktu masuk, lalu pesan dan aksi kirim."""
    siap = item["wa"] is not None and item["tautan_wa"] is not None
    wa = nomor_samar(item["wa"]) if item["wa"] else "-"
    return ('<div class="antre"><div class="t"><b>%s · %s</b><br><span class="sub">%s · masuk %s</span></div>'
            '<div class="antre-aksi">%s%s</div></div>'
            % (_e(wa_antrean.LABEL[item["momen"]]), _e(item["nama"]), _e(wa), _e(_tanggal(item["waktu"])),
               _sel_pesan(item["teks"]), _sel_kirim(item, token, siap)))


def _urut_momen() -> List[str]:
    """Momen sesuai urutan mockup; momen lain (mis. kursi kosong) menyusul sesuai urutan `TEMPLAT`."""
    urut = [m for m in URUTAN_TAMPIL_TEMPLAT if m in wa_antrean.TEMPLAT]
    return urut + [m for m in wa_antrean.TEMPLAT if m not in urut]


def _penanda() -> str:
    return '<p class="admin-meta">Penanda: %s</p>' % " ".join(admin_pola.chip(p, "netral" if p in PENANDA_NETRAL else "teal") for p in PENANDA_TEMPLAT)


def _pratinjau(teks: str) -> str:
    isi = wa_templat.isi(teks, {"nama": CONTOH_NAMA, "url": CONTOH_URL, "ke": CONTOH_KE})
    return ('<p class="admin-meta">Pratinjau</p>'
            '<div class="admin-pratinjau" aria-label="Pratinjau pesan"><div class="gelembung">%s</div></div>' % _e(isi))


def _form_templat(teks: str, token) -> str:
    """Form teks WhatsApp (field `teks`, csrf dan tinjauan tetap), penanda, dan tombol Simpan."""
    return "".join([
        f'<form method="post" action="{RUTE_TEMPLAT}" class="admin-form-pendek">',
        vp._hidden(token["csrf"], token["tinjauan"]),
        f'<label>Teks WhatsApp<textarea name="teks" rows="4" maxlength="{wa_templat.PANJANG_MAKS}" '
        f'required>{_e(teks)}</textarea></label>',
        _penanda(),
        '<div class="admin-templat-simpan"><button class="admin-tombol" type="submit">Simpan templat</button>',
        f'<span class="admin-meta">{_e(COPY_BERLAKU_TEMPLAT)}</span></div></form>',
    ])


ID_TABEL_TEMPLAT = "templat-tabel"


def _id_ubah_templat(momen: str) -> str:
    return "ubah-templat-%s" % momen


def _tautan_ubah_templat(momen: str, label: str) -> str:
    """Tautan ke baris terbuka di bawah momennya (`:target`, tanpa JavaScript), seperti tautan Ubah di Harga."""
    return admin_pola.tombol_baris(label, "#" + _id_ubah_templat(momen))


def _isi_ubah_templat(teks: str, token) -> str:
    """Isi baris terbuka: form dan pratinjau bila ada token; sesi baca-saja hanya pratinjau."""
    if token is None:
        return _pratinjau(teks)
    return ('<div class="admin-templat-kolom"><div>%s</div><div>%s</div></div>'
            % (_form_templat(teks, token), _pratinjau(teks)))


def _baris_ubah_templat(momen: str, isi: str) -> str:
    """Baris colspan di bawah momen; tersembunyi sampai tautannya dipilih. Tutup kembali ke tabel."""
    return ('<tr id="%s" class="admin-ubah-baris"><td colspan="4">%s'
            '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="#%s">Tutup</a></td></tr>'
            % (_id_ubah_templat(momen), isi, ID_TABEL_TEMPLAT))


def _chip_email(momen: str) -> str:
    if momen in MOMEN_EMAIL:
        return admin_pola.chip(PIL_EMAIL_ADA, "baik")
    return admin_pola.chip(PIL_EMAIL_TIDAK, "netral")


def _baris_templat(momen: str, teks: str, token) -> str:
    """Satu momen: Momen (tebal), WhatsApp (pil ada), Email (pil ada/tidak), Aksi (Ubah/Lihat); editor di baris terbuka."""
    label = "Ubah" if token is not None else "Lihat"
    baris = ('<tr><td data-l="Momen"><strong>%s</strong></td><td data-l="WhatsApp">%s</td>'
             '<td data-l="Email">%s</td><td data-l="Aksi">%s</td></tr>' % (
                 _e(wa_antrean.LABEL[momen]), admin_pola.chip(PIL_WA_ADA, "baik"),
                 _chip_email(momen), _tautan_ubah_templat(momen, label)))
    return baris + _baris_ubah_templat(momen, _isi_ubah_templat(teks, token))


def bagian_templat(templat: Mapping[str, str], token_templat: Mapping[str, object]) -> str:
    """Tabel templat seperti mockup: satu baris per momen (urutan mockup), editor terbuka di baris colspan bawahnya."""
    baris = "".join(_baris_templat(m, templat[m], token_templat.get(m)) for m in _urut_momen())
    kepala = "".join('<th scope="col">%s</th>' % _e(k) for k in KEPALA_TABEL_TEMPLAT)
    return ('<section class="admin-kartu admin-kartu-tabel" id="%s">'
            '<p class="admin-geser" aria-hidden="true">Geser tabel ke samping untuk melihat kolom lainnya &rarr;</p>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Templat pesan">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            '</div></section>' % (ID_TABEL_TEMPLAT, kepala, baris))


COPY_ANTREAN_JUDUL = "Antrean pesan"
COPY_TAB_ANTREAN = "Antrean (%d)"
COPY_TAB_TERKIRIM = "Terkirim %d hari"
COPY_CHIP_SEMUA = "Semua"
COPY_TERKIRIM_KOSONG_JUDUL = "Belum ada pesan terkirim"
COPY_TERKIRIM_KOSONG_KALIMAT = "Pesan yang ditandai terkirim muncul di sini selama %d hari."
COPY_TERKIRIM_JUDUL = "Terkirim %d hari terakhir"


def _alamat_tab(tab: str, momen: str = "") -> str:
    pasangan = [("tab", tab)]
    if momen:
        pasangan.append(("momen", momen))
    return RUTE + "?" + "&".join("%s=%s" % (k, q) for k, q in pasangan)


def _tautan_templat() -> str:
    """Tombol "Templat pesan" di kepala halaman (mockup L.wa); `id` menjaga jangkar lama."""
    return ('<a class="admin-tombol admin-tombol-sekunder" id="templat-pesan" href="%s">%s</a>'
            % (RUTE_TEMPLAT_HALAMAN, _e(COPY_TOMBOL_TEMPLAT)))


def _tab(tab: str, momen: str, hari: int, jumlah_antrean: int) -> str:
    isi = [(COPY_TAB_ANTREAN % jumlah_antrean, "antrean"), (COPY_TAB_TERKIRIM % hari, "terkirim")]
    return '<nav class="admin-tab-baris" aria-label="Antrean atau terkirim">%s</nav>' % "".join(
        '<a class="admin-tab"%s href="%s">%s</a>' % (
            ' aria-current="page"' if kode == tab else "", _e(_alamat_tab(kode, momen if kode == "antrean" else "")),
            _e(label)) for label, kode in isi)


def _chip_filter_momen(alamat: str, label: str, jumlah: int, aktif: bool) -> str:
    return '<a class="admin-chip"%s href="%s">%s<span class="admin-cnt">%d</span></a>' % (
        ' aria-current="true"' if aktif else "", _e(alamat), _e(label), jumlah)


def _chip_momen(daftar: List[dict], momen: str) -> str:
    """Filter GET per jenis momen beserta jumlahnya; hanya momen yang benar-benar ada di antrean."""
    ada = []
    for item in daftar:
        if item["momen"] not in ada:
            ada.append(item["momen"])
    if not ada:
        return ""
    chip = [_chip_filter_momen(_alamat_tab("antrean"), COPY_CHIP_SEMUA, len(daftar), not momen)]
    for kode in ada:
        jumlah = sum(1 for item in daftar if item["momen"] == kode)
        chip.append(_chip_filter_momen(_alamat_tab("antrean", kode), wa_antrean.LABEL.get(kode, kode), jumlah,
                                       kode == momen))
    return ('<nav class="admin-chip-baris" aria-label="Saring momen"><span class="admin-meta">Momen</span>%s</nav>'
            % "".join(chip))


def _tabel_terkirim(terkirim: List[dict], hari: int, peta_nama: Mapping[str, str]) -> str:
    """Tabel terkirim seperti mockup: tiga kolom, Ditandai memuat waktu dan nama admin (`waktu · admin`); kosong = kartu kosong."""
    if not terkirim:
        return admin_pola.kosong(COPY_TERKIRIM_KOSONG_JUDUL, COPY_TERKIRIM_KOSONG_KALIMAT % hari)
    baris = "".join(
        '<tr><td data-l="Momen">%s</td><td data-l="Anak">%s</td><td data-l="Ditandai terkirim">%s</td></tr>' % (
            _e(wa_antrean.LABEL.get(i["momen"], i["momen"])), _e(i["nama"] or "—"),
            _e("%s · %s" % (_tanggal(i["ditandai"]), nama_akun.nama(i["oleh"], peta_nama)))) for i in terkirim)
    return vp._tabel(COPY_TERKIRIM_JUDUL % hari, ("Momen", "Anak", "Ditandai terkirim"), baris, "", kartu=True)


def halaman(daftar: List[dict], token: Mapping[str, object], *, tab: str = "antrean", momen: str = "",
            terkirim: List[dict] | None = None, peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Isi section Pesan WhatsApp: tab Antrean/Terkirim (GET), chip momen, dan baris antrean atau tabel terkirim."""
    hari = wa_antrean.jendela_hari()
    kepala = _tab(tab, momen, hari, len(daftar))
    if tab == "terkirim":
        return kepala + _tabel_terkirim(terkirim or [], hari, peta_nama or {})
    tampil = [i for i in daftar if not momen or i["momen"] == momen]
    baris = "".join(_antre(i, token.get(i["kunci"])) for i in tampil)
    tabel = (_kartu_antre(COPY_ANTREAN_JUDUL, baris) if baris else admin_pola.kosong(COPY_KOSONG, COPY_KOSONG_LANGKAH))
    return kepala + _chip_momen(daftar, momen) + tabel


def _kartu_antre(judul: str, baris: str, sub: str = "") -> str:
    """Kartu berisi baris `.antre` (mockup): judul di kepala, sub opsional, baris di badan."""
    catatan = '<span class="admin-meta">%s</span>' % _e(sub) if sub else ""
    return ('<section class="admin-kartu"><div class="admin-kartu-kepala"><h2>%s</h2>%s</div>%s</section>'
            % (_e(judul), catatan, baris))


def _kirim(penangan, principal, isi: str, kode: int = 200, aksi_header: str = "") -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION, isi, penangan=penangan, skrip=True, judul=JUDUL, subjudul=SUBJUDUL,
        aksi_header=aksi_header), kode, skrip=True)


def _antrean(kini: str) -> List[dict]:
    with database.buka() as kon_belajar:
        try:
            with jadwal_store.buka(admin_store.BAWAAN) as kon_jadwal:
                return wa_antrean.antrean(kon_belajar, kon_jadwal, kini)
        except admin_store_core.StoreBelumSiap:
            return wa_antrean.antrean(kon_belajar, None, kini)


def _antrean_guru(kon_belajar) -> List[dict]:
    import auth
    import guru_honor_dasar as hd
    import guru_izin
    import guru_notifikasi_dasar as nd
    import guru_pengganti_tawar as gpt
    import kontak_akun
    if not nd.aktif():
        return []
    sudah = nd.wa_guru_sudah()
    nama_guru = {a["id_akun"]: a.get("pengguna", "Guru") for a in auth.muat_akun() if a.get("id_akun")}
    calon: List[dict] = []

    try:
        for t in gpt.semua_tawaran():
            if t["status"] == gpt.STATUS_DITAWARKAN:
                calon.append({
                    "kunci": f"tawar:{t['id']}", "guru_id": t["guru_id"], "momen": "Tawaran pengganti",
                    "teks": f"Halo Kak {nama_guru.get(t['guru_id'], 'Guru')}, ada tawaran kelas pengganti di Panel Guru Jagomat.",
                })
    except Exception:  # noqa: BLE001
        pass

    try:
        for a in auth.muat_akun():
            gid = a.get("id_akun")
            if a.get("peran") != "guru" or not gid:
                continue
            for iz in guru_izin.izin_guru(gid):
                if iz.status in (guru_izin.PUTUSAN_SETUJU, guru_izin.PUTUSAN_TOLAK):
                    label = "disetujui" if iz.status == guru_izin.PUTUSAN_SETUJU else "ditolak"
                    calon.append({
                        "kunci": f"izin:{iz.id}:{iz.status}", "guru_id": gid, "momen": "Keputusan izin",
                        "teks": f"Halo Kak {nama_guru.get(gid, 'Guru')}, izin tanggal {iz.tanggal} telah {label}.",
                    })
            for st in nd.serah_terima_untuk_guru(gid):
                calon.append({
                    "kunci": admin_antrean_murid_baru.kunci_serah(st["id"]),
                    "guru_id": gid,
                    "momen": "Serah terima murid",
                    "teks": f"Halo Kak {nama_guru.get(gid, 'Guru')}, ada ringkasan serah terima murid baru di Panel Guru.",
                })
            for h_row in hd.riwayat_bayar_guru(gid):
                if h_row["status"] == "dibayar":
                    calon.append({
                        "kunci": f"honor:{gid}:{h_row['periode']}", "guru_id": gid, "momen": "Honor dibayar",
                        "teks": f"Halo Kak {nama_guru.get(gid, 'Guru')}, honor periode {h_row['periode']} telah dibayar.",
                    })
    except Exception:  # noqa: BLE001
        pass

    hasil = []
    for c in calon:
        if c["kunci"] in sudah:
            continue
        kontak = kontak_akun.ambil(kon_belajar, c["guru_id"])
        wa = kontak["wa"] if kontak else None
        tautan = wa_antrean.tautan_wa(wa, c["teks"]) if wa else None
        hasil.append({
            **c,
            "nama_guru": nama_guru.get(c["guru_id"], "Guru"),
            "wa": wa,
            "tautan_wa": tautan,
        })
    return hasil


def _alamat_guru(item: dict) -> str:
    """Tautan "Isi nomor guru": detail guru (kontak WA) untuk akun guru pemilik momen."""
    return "%s&id=%s" % (RUTE_GURU_DETAIL, urllib.parse.quote(str(item["guru_id"]), safe=""))


def _antre_guru(item: dict, token) -> str:
    """Baris "Pesan ke guru" (mockup): momen · guru, nomor, pesan; nomor kosong = tertahan + Isi nomor guru."""
    siap = item["wa"] is not None and item["tautan_wa"] is not None
    if siap:
        sub, tertahan = nomor_samar(item["wa"]), ""
        aksi = ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s" target="_blank" '
                'rel="noopener noreferrer">Buka WhatsApp</a>' % _e(item["tautan_wa"]))
        form = form_tandai_guru(token, kelas_tombol="admin-tombol admin-tombol-kecil")
    else:
        sub, tertahan = COPY_GURU_TANPA_NOMOR, '<br><span class="admin-meta">Tertahan: %s.</span>' % _e(COPY_GURU_TANPA_NOMOR)
        aksi = ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s">Isi nomor guru</a>'
                % _e(_alamat_guru(item)))
        form = ""
    return ('<div class="antre"><div class="t"><b>%s · %s</b><br><span class="sub">%s</span>%s</div>'
            '<div class="antre-aksi">%s%s%s</div></div>'
            % (_e(item["momen"]), _e(item["nama_guru"]), _e(sub), tertahan, _sel_pesan(item["teks"]), aksi, form))


def _bagian_guru(daftar_guru: List[dict], token_guru: Mapping[str, object]) -> str:
    """Kartu "Pesan ke guru" (mockup waGuru): hanya di tab Antrean; tanpa pesan = satu kalimat."""
    baris = "".join(_antre_guru(i, token_guru.get(i["kunci"])) for i in daftar_guru)
    judul = "Pesan ke guru" + (" · %d menunggu" % len(daftar_guru) if daftar_guru else "")
    return _kartu_antre(judul, baris or '<p class="sub">Tidak ada pesan guru yang menunggu.</p>',
                        COPY_GURU_SUB)


def _tombol_satu(penangan, principal, kunci: str) -> str:
    """Form "Sudah saya hubungi" untuk satu kunci. Galat token hanya menghilangkan tombol; tautan tetap."""
    try:
        tok = jah.bentuk_token(penangan, principal, AKSI_TANDAI_GURU, {"target_id": kunci})
    except (PermissionError, ValueError, LookupError) as galat:  # Hari ini tetap tampil; tautan tetap ada
        _log.warning("Tombol Sudah saya hubungi dilewati (%s)", type(galat).__name__)
        return ""
    return form_tandai_guru(tok, COPY_SUDAH_HUBUNGI, KELAS_TOMBOL_HARI_INI)


def tombol_tandai_guru(penangan, principal, butir) -> Dict[str, str]:
    """Form "Sudah saya hubungi" per butir murid baru di Hari ini, memakai POST AKSI_TANDAI_GURU yang sama dengan
    halaman WA. Sesi non-cookie: form kosong, sehingga baris hanya menyisakan tautan."""
    return {i.kunci_tandai: _tombol_satu(penangan, principal, i.kunci_tandai) for i in butir if i.kunci_tandai}


def _get(penangan, principal) -> None:
    if principal.metode != "cookie":
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    try:
        query = h._query(penangan, diizinkan={"tab", "momen"})
    except ValueError:
        return h._tidak_ada(penangan)
    tab = query.get("tab", "antrean")
    momen = query.get("momen", "")
    if tab not in ("antrean", "terkirim") or (momen and momen not in wa_antrean.LABEL):
        return h._tidak_ada(penangan)
    try:
        import guru_notifikasi_dasar as nd
        ortu_aktif = wa_antrean_aturan.aktif()
        kini = alur.waktu_sekarang()
        daftar = _antrean(kini) if ortu_aktif else []
        token = {i["kunci"]: jah.bentuk_token(penangan, principal, AKSI_TANDAI, {"target_id": i["kunci"]})
                 for i in daftar}
        peta_akun = nama_akun.peta() if tab == "terkirim" else {}
        with database.buka() as kon:
            daftar_guru = _antrean_guru(kon) if nd.aktif() else []
            terkirim = []
            if tab == "terkirim":
                nama = {}
                catatan = wa_tanda.riwayat(kon, wa_antrean._batas(kini))
                import admin_pembayaran_semua as bayar_semua
                nama = bayar_semua.nama_anak({b["siswa_id"] for b in catatan})
                terkirim = [{"momen": wa_antrean.momen_dari_kunci(b["kunci"]) or "-",
                             "nama": nama.get(b["siswa_id"]), "ditandai": b["ditandai"], "oleh": b["oleh"]}
                            for b in catatan]
        token_guru = {i["kunci"]: jah.bentuk_token(penangan, principal, AKSI_TANDAI_GURU, {"target_id": i["kunci"]})
                      for i in daftar_guru}
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_LAYANAN:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    isi = halaman(daftar, token, tab=tab, momen=momen, terkirim=terkirim, peta_nama=peta_akun) if ortu_aktif else ""
    if nd.aktif() and tab == "antrean":
        isi += _bagian_guru(daftar_guru, token_guru)
    _kirim(penangan, principal, isi, aksi_header=_tautan_templat())


def _kirim_templat(penangan, principal, isi: str, kode: int = 200) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION_TEMPLAT, isi, penangan=penangan, judul=JUDUL_TEMPLAT,
        subjudul=SUBJUDUL_TEMPLAT), kode)


def _get_templat(penangan, principal) -> None:
    """Halaman editor templat yang dulu menumpang di antrean; gerbang dan 404 sama dengan antrean."""
    if principal.metode != "cookie":
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    try:
        h._query(penangan, diizinkan=frozenset())
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        with database.buka() as kon:
            templat = wa_templat.berlaku(kon, wa_antrean.TEMPLAT)
        token_templat = {m: jah.bentuk_token(penangan, principal, AKSI_TEMPLAT, {"target_id": m})
                         for m in wa_antrean.TEMPLAT}
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_LAYANAN:
        return _kirim_templat(penangan, principal, admin_pola.galat_kartu(JUDUL_GALAT_TEMPLAT, COPY_GALAT_TEMPLAT), 503)
    _kirim_templat(penangan, principal, bagian_templat(templat, token_templat))


def _tandai(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_TANDAI)
    aksi.wajib_field(data, frozenset())
    kunci = tinjauan["data"].get("target_id")
    if not wa_tanda.kunci_sah(kunci):
        raise ValueError("kunci tidak sah")
    kini = alur.waktu_sekarang()
    try:
        item = next((i for i in _antrean(kini) if i["kunci"] == kunci), None)
        if item is None:
            raise LookupError("momen tidak ada di antrean")
        if item["wa"] is None or item["tautan_wa"] is None:
            # Form ditahan untuk butir seperti ini; server menolak dengan respons yang sama seperti butir tak ada.
            raise LookupError("butir tertahan: nomor atau tautan belum ada")
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            wa_tanda.tandai(kon, kunci, item["siswa_id"], principal.id_akun, kini)
    except _GALAT_LAYANAN as galat:
        raise OSError("penanda pesan tidak bisa ditulis") from galat
    h._redirect(penangan, RUTE)


def _simpan_templat(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_TEMPLAT)
    aksi.wajib_field(data, frozenset({"teks"}))
    momen = tinjauan["data"].get("target_id")
    try:
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            wa_templat.simpan(kon, momen, data["teks"], principal.id_akun, alur.waktu_sekarang(),
                              momen_sah=frozenset(wa_antrean.TEMPLAT))
    except _GALAT_LAYANAN as galat:
        raise OSError("templat pesan tidak bisa ditulis") from galat
    h._redirect(penangan, RUTE_TEMPLAT_HALAMAN)


def _tandai_guru(penangan, principal) -> None:
    import guru_notifikasi_dasar as nd
    tinjauan, data = jah._terima(penangan, principal, AKSI_TANDAI_GURU)
    aksi.wajib_field(data, frozenset())
    kunci = tinjauan["data"].get("target_id")
    if not kunci or len(kunci) > 80:
        raise ValueError("kunci tidak sah")
    with database.buka() as kon:
        daftar = _antrean_guru(kon)
    item = next((i for i in daftar if i["kunci"] == kunci), None)
    if item is None:
        raise LookupError("momen guru tidak ada di antrean")
    nd.tandai_wa_guru(kunci, item["guru_id"], item["momen"], principal.id_akun, alur.waktu_sekarang())
    h._redirect(penangan, RUTE)


def _principal(penangan):
    """Admin DAN minimal satu gerbang (WA orang tua atau notifikasi guru) hidup; selain itu None."""
    import guru_notifikasi_dasar as nd
    if not (wa_antrean_aturan.aktif() or nd.aktif()):
        return None
    return h._principal_admin(penangan)


def tangani_get(penangan, jalur) -> bool:
    if jalur not in (RUTE, RUTE_TEMPLAT_HALAMAN):
        return False
    principal = _principal(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    if jalur == RUTE_TEMPLAT_HALAMAN:
        _get_templat(penangan, principal)
    else:
        _get(penangan, principal)
    return True


def tangani_post(penangan, jalur) -> bool:
    import guru_notifikasi_dasar as nd
    if jalur == RUTE_GURU:
        principal = h._principal_admin(penangan)
        if principal is None or not nd.aktif():
            h._tidak_ada(penangan)
            return True
        aksi.jalankan_aman(penangan, lambda: _tandai_guru(penangan, principal), copy_konflik=COPY_KONFLIK,
                           copy_layanan=COPY_LAYANAN)
        return True
    if jalur not in (RUTE, RUTE_TEMPLAT) or not wa_antrean_aturan.aktif():
        if jalur in (RUTE, RUTE_TEMPLAT):
            h._tidak_ada(penangan)
            return True
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    if jalur == RUTE_TEMPLAT:
        aksi.jalankan_aman(penangan, lambda: _simpan_templat(penangan, principal), copy_konflik=COPY_KONFLIK,
                           copy_isian=COPY_ISIAN_TEMPLAT, copy_layanan=COPY_LAYANAN)
        return True
    aksi.jalankan_aman(penangan, lambda: _tandai(penangan, principal), copy_konflik=COPY_KONFLIK,
                       copy_layanan=COPY_LAYANAN)
    return True
