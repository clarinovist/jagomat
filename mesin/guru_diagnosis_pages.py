"""Renderer tab "Latihan & Diagnosis" Panel Guru v2 (P3 tahap 3c): buat sesi, daftar sesi, fokus, dan kode bulan ini.

Dipanggil hanya setelah guard `guru_akses` lolos. Sisi guru: kode B/K/H/E/N/T boleh tampil di sini. Tanpa kunci,
malrule, jawaban benar, atau kontak orang tua. Semua nilai di-escape; warna lewat kelas shell v2 (tanpa hex).
"""
from __future__ import annotations

from typing import Mapping

import guru_sesi_aturan as aturan
import guru_v2_shell as S
import question_context
import share_links
import templates
import teacher_corrections as koreksi
import teacher_workspace as tw
import topics
from diagnosis_bulanan import KODE_URUT
from template_labels import nama_tipe_soal

P = S.P
_e = S._e
_KALIMAT_LEVEL_TERDEKAT = "Sesi dibuat di %s, level terdekat yang tersedia untuk materi ini."
_KALIMAT_TAUTAN_SESI = ("Tekan Salin tautan di baris sesinya untuk membuat tautan sekali pakai (berlaku %s)."
                        % share_links.LABEL_MASA_BERLAKU)


def _pesan_level_terdekat() -> dict:
    """Pesan sukses untuk sesi yang memakai profil terdekat; kunci dibentuk dari LEVEL, bukan dari nilai klien."""
    return {
        kunci % level[1:]: (teks % templates.label_kelas(level), "hijau")
        for level in templates.LEVEL
        for kunci, teks in (
            ("sesi-dibuat-kelas-%s", _KALIMAT_LEVEL_TERDEKAT),
            ("sesi-dibuat-tautan-kelas-%s", _KALIMAT_LEVEL_TERDEKAT + " " + _KALIMAT_TAUTAN_SESI),
        )
    }


PESAN = {
    "sesi-dibuat": ("Sesi baru sudah dibuat. Tinjau atau cetak dari daftar sesi di bawah.", "hijau"),
    "sesi-dibuat-tautan": (
        "Sesi dibuat. Tekan Salin tautan di baris sesinya untuk membuat tautan sekali pakai (berlaku %s)."
        % share_links.LABEL_MASA_BERLAKU, "hijau"),
    "token-kedaluwarsa": ("Form sudah kedaluwarsa. Muat ulang halaman lalu coba lagi.", "amber"),
    "sesi-dihapus": ("Sesi sudah dihapus.", "hijau"),
    "sesi-dibatalkan": ("Sesi dibatalkan. Riwayatnya tetap tersimpan.", "hijau"),
    "tautan-dicabut": ("Tautan sesi dicabut. Link lama tidak bisa dibuka lagi.", "hijau"),
    **_pesan_level_terdekat(),
}
_WARNA_STATUS = {
    "sudah": "hijau", "perlu": "amber", "draf": "biru", "proses": "teal", "belum": "netral", "batal": "netral",
}
_JENIS = (
    (aturan.JENIS_CAMPURAN, "Diagnostik", "Anak menulis cara dan alasan. Kamu memberi kode kesalahan tiap soal."),
    (aturan.JENIS_CEPAT, "Latihan cepat", "Dinilai otomatis, tanpa kode."),
    (aturan.JENIS_DIAGNOSTIK, "Diagnostik baku", "Paket tetap lintas materi. Tidak memakai materi, jumlah, atau waktu."),
)
_PENJELAS_CETAK = ("Lembar cetak: jawaban dari kertas kamu masukkan di layar Tinjau, "
                   "lalu foto kertasnya bisa dilampirkan.")
_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
          "Oktober", "November", "Desember")


def penanda_perlu(jumlah: int) -> str:
    """Chip jumlah sesi perlu ditinjau untuk tab-bar; kosong bila tidak ada."""
    return S.chip("%d perlu ditinjau" % jumlah, "amber") if jumlah > 0 else ""


def isi_tab(data: Mapping) -> str:
    """Kolom kiri: buat sesi dan daftar sesi. Kolom kanan: fokus, kode bulan ini, dan tautan."""
    kiri = _kartu_buat(data) + _kartu_daftar(data)
    kanan = _kartu_fokus(data) + _kartu_kode(data) + _kartu_tautan(data)
    return _kabar(data) + '<div class="%sgrid2"><div>%s</div><div>%s</div></div>' % (P, kiri, kanan)


def _kabar(data: Mapping) -> str:
    pesan = PESAN.get(data.get("pesan") or "")
    if pesan is None:
        return ""
    teks, warna = pesan
    # Kalimat panjang: chip boleh membungkus di HP (chip biasa nowrap).
    return S.kartu('<span class="%schip %sc-%s %schip-bungkus" role="status">%s</span>' % (P, P, _e(warna), P, _e(teks)))


def _kartu_buat(data: Mapping) -> str:
    return S.kartu(_panel(data))


def _panel(data: Mapping) -> str:
    nama = _e(data.get("nama") or "anak")
    buka = " open" if data.get("buka_buat") else ""
    return '<details id="buat-sesi" class="%sbuat-sesi"%s><summary>Buat sesi untuk %s</summary>%s</details>' % (
        P, buka, nama, _form(data))


def _form(data: Mapping) -> str:
    tutup = _e("%s?tab=diagnosis" % (data.get("kembali") or ""))
    return (
        '<form method="post" action="/guru/anak/%(sid)d/sesi" class="%(p)sform-t">'
        '<p class="%(p)spenuh"><a class="%(p)st %(p)st-garis" href="%(tutup)s">Tutup</a></p>'
        '<input type="hidden" name="token" value="%(token)s">'
        '<input type="hidden" name="kembali" value="%(kembali)s">'
        '%(jenis)s<label>Materi<select name="topik">%(topik)s</select></label>'
        '%(level)s%(jumlah)s%(waktu)s%(cara)s'
        '<div class="%(p)spenuh"><button class="%(p)st %(p)st-teal" type="submit">Buat sesi</button> '
        '<a class="%(p)st %(p)st-garis" href="%(tutup)s">Batal</a></div>'
        '</form>'
    ) % {
        "sid": int(data["siswa_id"]), "p": P, "tutup": tutup, "token": _e(data.get("token", "")),
        "kembali": _e(data.get("kembali", "")), "jenis": _grup_jenis(), "topik": _opsi_topik(),
        "level": _grup_level(data), "jumlah": _grup_jumlah(), "waktu": _grup_waktu(), "cara": _grup_cara(data),
    }


def _pil(nama: str, nilai: str, label_html: str, terpilih: bool) -> str:
    return '<label class="%spil %spil-r"><input type="radio" name="%s" value="%s"%s>%s</label>' % (
        P, P, nama, _e(nilai), " checked" if terpilih else "", label_html)


def _grup(judul: str, pilihan: str, catatan: str = "") -> str:
    """Grup radio seperti Buat tugas v2: `.f` berisi `pil-grup` role radiogroup."""
    return ('<div class="%sf %spenuh">%s<div class="%spil-grup" role="radiogroup" aria-label="%s">%s</div>%s</div>'
            % (P, P, _e(judul), P, _e(judul), pilihan, catatan))


def _grup_jenis() -> str:
    pilihan = "".join(
        _pil("jenis", kode, "<strong>%s</strong> <small>%s</small>" % (_e(judul), _e(penjelas)),
             kode == aturan.JENIS_CAMPURAN)
        for kode, judul, penjelas in _JENIS)
    return _grup("Jenis sesi", pilihan)


def _grup_level(data: Mapping) -> str:
    nama = data.get("nama") or "anak"
    pilihan = "".join(
        _pil("level", kode, _e(_label_level(kode, templates.label_kelas(level), nama)),
             kode == aturan.LEVEL_RELATIF_BAWAAN)
        for kode, level in aturan.opsi_level(data.get("tingkat") or ""))
    return _grup("Level", pilihan)


def _label_level(kode: str, label_kelas: str, nama: str) -> str:
    return "%s (sesuai %s)" % (label_kelas, nama) if kode == aturan.LEVEL_RELATIF_BAWAAN else label_kelas


def _grup_jumlah() -> str:
    pilihan = "".join(_pil("jumlah_soal", str(n), _e(str(n)), n == aturan.JUMLAH_BAWAAN)
                      for n in aturan.JUMLAH_PILIHAN)
    return _grup("Jumlah soal", pilihan)


def _grup_waktu() -> str:
    pilihan = (_pil("durasi_menit", "", "Tanpa batas waktu", True)
               + _pil("durasi_menit", str(aturan.DURASI_PILIHAN),
                      "%d menit untuk satu sesi" % aturan.DURASI_PILIHAN, False))
    return _grup("Waktu", pilihan, "<small>Waktu hanya untuk Latihan cepat.</small>")


def _grup_cara(data: Mapping) -> str:
    nama = data.get("nama") or "anak"
    label = {aturan.CARA_AKUN: "Dari akun %s" % nama, aturan.CARA_TAUTAN: "Tautan sekali pakai",
             aturan.CARA_CETAK: "Lembar cetak"}
    pilihan = "".join(_pil("cara", cara, _e(label[cara]), cara == aturan.CARA_BAWAAN)
                      for cara in aturan.CARA_PILIHAN)
    return _grup("Cara %s mengerjakan" % nama, pilihan, "<small>%s</small>" % _e(_PENJELAS_CETAK))


def _opsi_topik() -> str:
    return "".join(
        '<option value="%s">%s</option>' % (_e(topik), _e(topics.ambil(topik).nama))
        for topik in question_context.daftar_topik_latihan()
    )


def _kartu_daftar(data: Mapping) -> str:
    sesi = list(data.get("sesi") or [])
    total = int(data.get("total") or 0)
    perlu = int(data.get("perlu_tinjauan") or 0)
    ringkas = "%d sesi" % total + (" · %d perlu ditinjau" % perlu if perlu else "")
    if not sesi:
        isi = '<p class="%ssub">Belum ada sesi. Buat sesi dari kartu di atas.</p>' % P
    else:
        isi = _tabel(sesi, str(data.get("sorot") or ""))
        if total > len(sesi):
            isi += '<p class="%ssub">Menampilkan %d dari %d sesi.</p>' % (P, len(sesi), total)
    judul = "<h2>Sesi %s</h2>" % _e(data.get("nama") or "anak")
    return S.kartu(judul + '<p class="%ssub">%s</p>%s' % (P, _e(ringkas), isi))


def _tabel(sesi: list, sorot: str) -> str:
    baris = "".join(_baris_sesi(b, sorot) for b in sesi)
    return (
        '<div class="%(p)stabel-wrap"><table class="%(p)stb"><thead><tr><th>Sesi</th>'
        '</tr></thead><tbody>%(baris)s</tbody></table></div>'
    ) % {"p": P, "baris": baris}


def _baris_sesi(baris, sorot: str) -> str:
    sid = int(baris["id"])
    judul, rincian = tw._nama_topik_sesi(baris["topik"])
    kelas, label = tw.status_review(baris)
    warna = _WARNA_STATUS.get(kelas.split()[0], "netral")
    kelas_baris = ' class="%ssorot"' % P if str(sid) == sorot else ""
    rincian_html = "<small>%s</small>" % rincian if rincian else ""
    return (
        '<tr id="sesi-%d"%s><td><strong>%s</strong> %s<small>%s &middot; %s</small>%s<div class="%saksi">%s</div></td></tr>'
        % (sid, kelas_baris, _e(judul), S.chip(label, warna), _e(tw._mode_sesi(baris)),
           tw._tanggal_ringkas(baris["tanggal"]), rincian_html, P, _aksi_sesi(baris))
    )


def _aksi_sesi(baris) -> str:
    sid = int(baris["id"])
    aksi = [
        S.tombol("Tinjau", "/sesi/%d" % sid, gaya="garis", kecil=True),
        S.tombol("Cetak", "/sesi/%d/cetak" % sid, gaya="garis", kecil=True),
    ]
    if tw._ambil(baris, "selesai", None) is None and tw._ambil(baris, "dibatalkan", None) is None:
        # Tautan hanya untuk sesi yang masih bisa dikerjakan (rute lama menolak sesi selesai/dibatalkan).
        aksi.append('<form method="post" action="/sesi/%d/bagikan" class="%sbagi" style="display:inline"><button class="%st %st-garis '
                    '%st-kecil" type="submit">Salin tautan</button></form>' % (sid, P, P, P, P))
    if baris["boleh_hapus"]:
        aksi.append(S.tombol("Hapus", "/sesi/%d/hapus" % sid, gaya="koral", kecil=True))
    return "".join(aksi)


def _kartu_fokus(data: Mapping) -> str:
    fokus = list(data.get("fokus") or [])
    if not data.get("fokus_terbaca", True):
        isi = '<p class="%ssub">Fokus putaran belum bisa dibaca sekarang.</p>' % P
    elif not fokus:
        isi = '<p class="%ssub">Belum ada fokus putaran.</p>' % P
    else:
        isi = "<ul>%s</ul>" % "".join(_item_fokus(item) for item in fokus)
    return S.kartu("<h2>Fokus putaran</h2>" + isi)


def _item_fokus(item: Mapping) -> str:
    template, kode = item["kunci"][0], item["kunci"][1]
    catatan = " · muncul di %d latihan yang sudah diperiksa" % item["sesi"] if item["sesi"] else ""
    return "<li><strong>%s</strong> — %s%s</li>" % (
        _e(nama_tipe_soal(template)), _e(koreksi.label_penilaian(kode)), _e(catatan))


def _kartu_kode(data: Mapping) -> str:
    kode = data.get("kode_bulan") or {}
    bulan = data.get("bulan")
    label_bulan = "%s %d" % (_BULAN[bulan.month - 1], bulan.year) if bulan else "bulan ini"
    butir = [(k, int(kode.get(k, 0))) for k in KODE_URUT if int(kode.get(k, 0)) > 0]
    if not butir:
        isi = ('<p class="%ssub">Belum ada butir dengan kode di %s. Hanya sesi yang sudah dikonfirmasi guru '
               'yang dihitung.</p>' % (P, _e(label_bulan)))
    else:
        isi = "<ul>%s</ul>" % "".join(
            "<li>%s %s</li>" % (S.chip("%s · %d" % (k, n), "netral"), _e(koreksi.label_penilaian(k)))
            for k, n in butir)
    return S.kartu('<h2>Kode kesalahan bulan ini</h2><p class="%ssub">%s</p>%s' % (P, _e(label_bulan), isi))


def _kartu_tautan(data: Mapping) -> str:
    sid = int(data["siswa_id"])
    tautan = S.tombol("Persiapan", "/anak/%d/persiapan" % sid, gaya="garis", kecil=True) + " " + S.tombol(
        "Ruang kerja lama", "/anak/%d" % sid, gaya="garis", kecil=True)
    return S.kartu("<h2>Tautan lain</h2>" + tautan)
