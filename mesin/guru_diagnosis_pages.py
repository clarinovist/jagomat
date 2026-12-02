"""Renderer tab "Latihan & Diagnosis" Panel Guru v2 (P3 tahap 3c): buat sesi, daftar sesi, fokus, dan kode bulan ini.

Dipanggil hanya setelah guard `guru_akses` lolos. Sisi guru: kode B/K/H/E/N/T boleh tampil di sini. Tanpa kunci,
malrule, jawaban benar, atau kontak orang tua. Semua nilai di-escape; warna lewat kelas shell v2 (tanpa hex).
"""
from __future__ import annotations

from typing import Mapping

import guru_sesi_aturan as aturan
import guru_v2_shell as S
import question_context
import teacher_corrections as koreksi
import teacher_workspace as tw
import topics
from diagnosis_bulanan import KODE_URUT
from template_labels import nama_tipe_soal

P = S.P
_e = S._e
PESAN = {
    "sesi-dibuat": ("Sesi baru sudah dibuat. Tinjau atau cetak dari daftar sesi di bawah.", "hijau"),
    "input-tidak-sah": ("Isian belum lengkap atau tidak sesuai. Periksa pilihan lalu coba lagi.", "koral"),
    "token-kedaluwarsa": ("Form sudah kedaluwarsa. Muat ulang halaman lalu coba lagi.", "amber"),
    "sesi-dihapus": ("Sesi sudah dihapus.", "hijau"),
    "sesi-dibatalkan": ("Sesi dibatalkan. Riwayatnya tetap tersimpan.", "hijau"),
    "tautan-dicabut": ("Tautan sesi dicabut. Link lama tidak bisa dibuka lagi.", "hijau"),
}
_WARNA_STATUS = {
    "sudah": "hijau", "perlu": "amber", "draf": "biru", "proses": "teal", "belum": "netral", "batal": "netral",
}
_JENIS = (
    (aturan.JENIS_CAMPURAN, "Latihan campuran"),
    (aturan.JENIS_CEPAT, "Latihan cepat"),
    (aturan.JENIS_DIAGNOSTIK, "Tes diagnostik baku"),
)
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
    return S.kartu(S.chip(teks, warna))


def _kartu_buat(data: Mapping) -> str:
    nama = _e(data.get("nama") or "anak")
    isi = '<summary>Buat sesi untuk %s</summary>%s' % (nama, _form(data))
    return S.kartu('<details class="%sbuat-sesi">%s</details>' % (P, isi))


def _form(data: Mapping) -> str:
    return (
        '<form method="post" action="/guru/anak/%(sid)d/sesi" class="%(p)sform-t">'
        '<input type="hidden" name="token" value="%(token)s">'
        '<input type="hidden" name="kembali" value="%(kembali)s">'
        '<label class="%(p)spenuh">Jenis sesi<select name="jenis">%(radio)s</select></label>'
        '<label>Materi<select name="topik">%(topik)s</select></label>'
        '<label>Jumlah soal<select name="jumlah_soal">%(jumlah)s</select></label>'
        '<label>Waktu (menit, Latihan cepat)<input type="number" name="durasi_menit" min="%(min)d" '
        'max="%(maks)d" inputmode="numeric" placeholder="Kosong = tanpa timer"></label>'
        '<p class="%(p)ssub %(p)spenuh">Tes diagnostik baku tidak memakai materi, jumlah, atau waktu.</p>'
        '<div class="%(p)spenuh"><button class="%(p)st %(p)st-teal" type="submit">Buat sesi</button></div>'
        '</form>'
    ) % {
        "sid": int(data["siswa_id"]), "p": P, "token": _e(data.get("token", "")),
        "kembali": _e(data.get("kembali", "")), "radio": _radio(), "topik": _opsi_topik(),
        "jumlah": _opsi_jumlah(), "min": aturan.DURASI_MIN, "maks": aturan.DURASI_MAKS,
    }


def _radio() -> str:
    return "".join(
        '<option value="%s"%s>%s</option>'
        % (kode, " selected" if i == 0 else "", _e(label))
        for i, (kode, label) in enumerate(_JENIS)
    )


def _opsi_topik() -> str:
    return "".join(
        '<option value="%s">%s</option>' % (_e(topik), _e(topics.ambil(topik).nama))
        for topik in question_context.daftar_topik_latihan()
    )


def _opsi_jumlah() -> str:
    pilihan = '<option value="">Sesuai topik</option>'
    return pilihan + "".join('<option value="%d">%d soal</option>' % (n, n) for n in aturan.JUMLAH_PILIHAN)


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
        '<tr%s><td><strong>%s</strong> %s<small>%s &middot; %s</small>%s<div class="%saksi">%s</div></td></tr>'
        % (kelas_baris, _e(judul), S.chip(label, warna), _e(tw._mode_sesi(baris)),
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
                    '%st-kecil" type="submit">Bagikan tautan</button></form>' % (sid, P, P, P, P))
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
