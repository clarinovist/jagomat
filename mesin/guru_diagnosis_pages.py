"""Renderer tab "Latihan & Diagnosis" Panel Guru v2 (P3 tahap 3c): buat sesi, daftar sesi, fokus, dan kode bulan ini.

Dipanggil hanya setelah guard `guru_akses` lolos. Sisi guru: kode B/K/H/E/N/T boleh tampil di sini. Tanpa kunci,
malrule, jawaban benar, atau kontak orang tua. Semua nilai di-escape; warna lewat kelas shell v2 (tanpa hex).
"""
from __future__ import annotations

from datetime import datetime
from typing import Mapping

import guru_diagnosis_baca as baca
import guru_diagnosis_style
import guru_sesi_aturan as aturan
import guru_v2_shell as S
import question_context
import share_links
import templates
import teacher_corrections as koreksi
import teacher_workspace as tw
import topics
from diagnosis_bulanan import KODE_URUT
from kontrol_pil import pil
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
    "sudah": "hijau", "perlu": "koral", "draf": "amber", "proses": "teal", "belum": "netral", "batal": "netral",
}
_JENIS = (
    (aturan.JENIS_CAMPURAN, "Diagnostik", "Anak menulis cara dan alasan. Kamu memberi kode kesalahan tiap soal."),
    (aturan.JENIS_CEPAT, "Latihan cepat", "Pilihan ganda, dinilai otomatis, tanpa kode."),
)  # Diagnostik baku tidak ditawarkan lagi (ikut mockup, 4 Des 2026); server tetap menerimanya dari form lama.
_BENTUK_WAKTU = "%Y-%m-%d %H:%M:%S"
_LABEL_AKSI_UTAMA = {"perlu": "Tinjau", "draf": "Lanjut tinjau"}
_KALIMAT_FOKUS = ("Fokus diambil dari kode K atau H yang sama di dua sesi yang sudah dikonfirmasi. "
                 "Kamu bisa menggantinya sebelum intervensi dimulai.")
_KALIMAT_BUKTI = "Sudah jadi bukti belajar, jadi tidak bisa dihapus."
_PENJELAS_CETAK = ("Lembar cetak: jawaban dari kertas kamu masukkan di layar Tinjau, "
                   "lalu foto kertasnya bisa dilampirkan.")
_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
          "Oktober", "November", "Desember")


# Label v2 (mockup diagnosis); fungsi bersama `tw` tetap memberi label v1 agar tampilan lama byte-identik.
_LABEL_STATUS_V2 = {"✓ Selesai": "Dikonfirmasi", "Belum Dikerjakan": "Belum dikerjakan",
                    "Sedang Dikerjakan": "Sedang dikerjakan", "Draf tersimpan": "Belum dikonfirmasi"}
_LABEL_MODE_V2 = {"Mode Diagnosa": "Diagnostik", "Latihan Cepat": "Latihan cepat"}
_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_BULAN_PENDEK = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
_WARNA_KODE = {"K": "koral", "H": "amber", "B": "biru", "E": "teal"}
_KODE_PENDEK = {**{k: label.split(" — ", 1)[1] for k, label in koreksi.KODE_PILIHAN if " — " in label},
                "T": "belum pernah"}


def penanda_perlu(jumlah: int) -> str:
    """Chip jumlah sesi perlu ditinjau untuk tab-bar; kosong bila tidak ada."""
    if jumlah <= 0:
        return ""
    return '<span class="%schip %sc-koral" title="%d perlu ditinjau">%d</span>' % (P, P, jumlah, jumlah)


def isi_tab(data: Mapping) -> str:
    """Kolom kiri: buat sesi dan daftar sesi. Kolom kanan: fokus, perkembangan, dan kode bulan ini."""
    kiri = _kartu_buat(data) + _kartu_daftar(data)
    kanan = _kartu_fokus(data) + _kartu_perkembangan(data) + _kartu_kode(data)
    return guru_diagnosis_style.GAYA_TAB + _kabar(data) + (
        '<div class="%sgrid2"><div class="%skolom">%s</div><div class="%skolom">%s</div></div>' % (P, P, kiri, P, kanan))


def _kabar(data: Mapping) -> str:
    pesan = PESAN.get(data.get("pesan") or "")
    if pesan is None:
        return ""
    teks, warna = pesan
    # Kalimat panjang: chip boleh membungkus di HP (chip biasa nowrap).
    return S.kartu('<span class="%schip %sc-%s %schip-bungkus" role="status">%s</span>' % (P, P, _e(warna), P, _e(teks)))


def _judul_kartu(teks: str, kanan: str = "") -> str:
    return '<h2 class="%skh">%s%s</h2>' % (P, teks, kanan)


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
        '<form method="post" action="/guru/anak/%(sid)d/sesi" class="%(p)sform-sesi">'
        '<input type="hidden" name="token" value="%(token)s">'
        '<input type="hidden" name="kembali" value="%(kembali)s">'
        '%(jenis)s<div class="%(p)sform-t"><label>Materi<select name="topik">%(topik)s</select></label>'
        '%(level)s%(jumlah)s%(waktu)s</div>%(cara)s'
        '<div class="%(p)sbaris-aksi"><a class="%(p)st %(p)st-garis" href="%(tutup)s">Batal</a>'
        '<button class="%(p)st %(p)st-koral" type="submit">Buat sesi</button></div>'
        '</form>'
    ) % {
        "sid": int(data["siswa_id"]), "p": P, "tutup": tutup, "token": _e(data.get("token", "")),
        "kembali": _e(data.get("kembali", "")), "jenis": _grup_jenis(), "topik": _opsi_topik(),
        "level": _pilih_level(data), "jumlah": _pilih_jumlah(), "waktu": _pilih_waktu(), "cara": _grup_cara(data),
    }


def _pil(nama: str, nilai: str, label_html: str, terpilih: bool) -> str:
    return '<label class="%spil %spil-r"><input type="radio" name="%s" value="%s"%s>%s</label>' % (
        P, P, nama, _e(nilai), " checked" if terpilih else "", label_html)


def _opsi(nilai: str, label: str, terpilih: bool) -> str:
    return '<option value="%s"%s>%s</option>' % (_e(nilai), " selected" if terpilih else "", _e(label))


def _pilih(judul: str, nama: str, opsi: str) -> str:
    return '<label>%s<select name="%s">%s</select></label>' % (_e(judul), nama, opsi)


def _grup_jenis() -> str:
    """Jenis sebagai kartu radio besar (mockup "set"); nama field form tetap jenis."""
    pilihan = "".join(
        '<label class="%sset"><input type="radio" name="jenis" value="%s"%s><span class="%sbulat"></span>'
        '<span><b>%s</b><small>%s</small></span></label>'
        % (P, _e(kode), " checked" if kode == aturan.JENIS_CAMPURAN else "", P, _e(judul), _e(penjelas))
        for kode, judul, penjelas in _JENIS)
    return ('<div><span class="%slbl">Jenis</span><div class="%sset-dua" role="radiogroup" aria-label="Jenis">%s</div></div>'
            % (P, P, pilihan))


def _pilih_level(data: Mapping) -> str:
    nama = data.get("nama") or "anak"
    opsi = "".join(
        _opsi(kode, _label_level(kode, templates.label_kelas(level), nama), kode == aturan.LEVEL_RELATIF_BAWAAN)
        for kode, level in aturan.opsi_level(data.get("tingkat") or ""))
    return _pilih("Level", "level", opsi)


def _label_level(kode: str, label_kelas: str, nama: str) -> str:
    return "%s (sesuai %s)" % (label_kelas, nama) if kode == aturan.LEVEL_RELATIF_BAWAAN else label_kelas


def _pilih_jumlah() -> str:
    return pil("jumlah_soal", [(str(n), str(n)) for n in aturan.JUMLAH_PILIHAN],
               str(aturan.JUMLAH_BAWAAN), legend="Jumlah soal")


def _pilih_waktu() -> str:
    return pil("durasi_menit",
               [("", "Tanpa batas waktu"),
                (str(aturan.DURASI_PILIHAN), "%d menit untuk satu sesi" % aturan.DURASI_PILIHAN)],
               "", legend="Waktu")


def _grup_cara(data: Mapping) -> str:
    nama = data.get("nama") or "anak"
    label = {aturan.CARA_AKUN: "Dari akun %s" % nama, aturan.CARA_TAUTAN: "Tautan sekali pakai",
             aturan.CARA_CETAK: "Lembar cetak"}
    pilihan = "".join(_pil("cara", cara, _e(label[cara]), cara == aturan.CARA_BAWAAN)
                      for cara in aturan.CARA_PILIHAN)
    judul = "Cara %s mengerjakan" % nama
    return ('<div><span class="%slbl">%s</span><div class="%spil-grup" role="radiogroup" aria-label="%s">%s</div>'
            '<p class="%sbantu">%s</p></div>' % (P, _e(judul), P, _e(judul), pilihan, P, _e(_PENJELAS_CETAK)))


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
        isi = ('<p class="%ssub">Belum ada sesi. Buat sesi dari kartu di atas, atau siapkan pertemuan lewat '
               '<a class="%slnk-d" href="/anak/%d/persiapan">Lembar persiapan</a>.</p>' % (P, P, int(data["siswa_id"])))
    else:
        sid = int(data["siswa_id"])
        isi = '<ul class="%ssesi-list">%s</ul>' % (
            P, "".join(_baris_sesi(b, str(data.get("sorot") or ""), sid) for b in sesi))
        if total > len(sesi):
            isi += '<p class="%sbantu">Menampilkan %d dari %d sesi.</p>' % (P, len(sesi), total)
    kanan = '<span class="%ssub">%s</span>' % (P, _e(ringkas))
    return S.kartu(_judul_kartu("Sesi %s" % _e(data.get("nama") or "anak"), kanan) + isi)


def _tanggal_hari(nilai) -> str:
    """Hari dan tanggal pendek (Rabu, 9 Des); nilai warisan tetap tampil apa adanya (di-escape)."""
    mentah = str(nilai or "")[:10]
    try:
        tgl = datetime.strptime(mentah, "%Y-%m-%d")
    except ValueError:
        return _e(mentah or "—")
    return "%s, %d %s" % (_HARI[tgl.weekday()], tgl.day, _BULAN_PENDEK[tgl.month - 1])


def _waktu_sesi(baris) -> str:
    """Hari dan tanggal, plus jam mulai bila tercatat; jam tidak dikarang bila kosong."""
    tanggal = _tanggal_hari(baris["tanggal"])
    jam = _jam_mulai(tw._ambil(baris, "mulai", None))
    return "%s %s" % (tanggal, jam) if jam else tanggal


def _jam_mulai(mulai) -> str:
    if not mulai:
        return ""
    try:
        return datetime.strptime(str(mulai), _BENTUK_WAKTU).strftime("%H.%M")
    except ValueError:
        return ""


def _skor_sesi(baris) -> str:
    """Skor benar/total hanya untuk sesi yang sudah selesai dan tidak dibatalkan; selain itu tanda pisah."""
    if tw._ambil(baris, "selesai", None) is None or tw._ambil(baris, "dibatalkan", None) is not None:
        return "–"
    total = int(tw._ambil(baris, "n", 0) or 0)
    if total == 0:
        return "–"
    return "%d/%d" % (int(tw._ambil(baris, "benar", 0) or 0), total)


def _keterangan_cara(baris) -> str:
    """Cara dari data yang ada: lembar yang sudah dibekukan, lalu tautan yang pernah dibuat, selain itu akun."""
    if tw._ambil(baris, "penyajian_dibekukan", None) is not None:
        return "lembar cetak"
    if baris.get("tautan"):
        return "tautan sekali pakai"
    if tw._ambil(baris, "selesai", None) is not None:
        return "dikerjakan dari akun"
    return "dari akun"


def _meta_sesi(baris) -> str:
    mode = tw._mode_sesi(baris)
    waktu = _waktu_sesi(baris)
    if tw._ambil(baris, "selesai", None) is None:
        waktu = "dibuat " + waktu
    return " · ".join((_e(_LABEL_MODE_V2.get(mode, mode)), waktu, _e(_keterangan_cara(baris))))


def _aksi_utama(sid: int, kelas: str) -> str:
    """Satu aksi utama per status: Tinjau (perlu ditinjau), Lanjut tinjau (draf), selain itu Lihat."""
    dasar = kelas.split()[0]
    label = _LABEL_AKSI_UTAMA.get(dasar)
    if label is None:
        return S.tombol("Lihat", "/sesi/%d" % sid, gaya="garis", kecil=True)
    return S.tombol(label, "/sesi/%d" % sid, gaya="koral" if dasar == "perlu" else "garis", kecil=True)


def _sakelar(jenis: str, sid: int, label: str, kelas_label: str) -> str:
    """Checkbox tanpa nama (bukan bagian form) + label sebagai tombol buka/tutup laci; CSS :has membuka lacinya."""
    ident = "%s%s-%d" % (P, jenis, sid)
    return ('<input type="checkbox" class="%ssr-sakelar %ssk-%s" id="%s"><label class="%s" for="%s">%s</label>'
            % (P, P, jenis, ident, kelas_label, ident, _e(label)))


def _laci_cetak(sid: int, siswa_id: int) -> str:
    tautan = (("Lembar soal", "/lembar/%d" % sid), ("Lembar penilaian", "/lembar/%d/penilaian" % sid),
              ("Lembar persiapan", "/anak/%d/persiapan" % siswa_id))
    return '<div class="%ssr-laci %scetak">%s</div>' % (
        P, P, "".join(S.tombol(label, href, gaya="garis", kecil=True) for label, href in tautan))


def _salin_tautan(sid: int) -> str:
    return (
        '<form method="post" action="/sesi/%d/bagikan">'
        '<button class="%st %st-garis %st-kecil" type="submit" title="Tautan berlaku %s">Salin tautan</button></form>'
    ) % (sid, P, P, P, share_links.LABEL_MASA_BERLAKU)


def _kalimat_hapus(baris) -> str:
    terisi, foto = int(baris["terisi"]), int(baris["foto"])
    if terisi == 0 and foto == 0:
        return "Sesi ini belum dikerjakan. Soalnya ikut terhapus dan tidak bisa dikembalikan."
    return "%d jawaban dan %d foto ikut terhapus dan tidak bisa dikembalikan." % (terisi, foto)


def _laci_hapus(baris, sid: int, judul: str) -> str:
    """Laci Hapus menyebut angka nyata; tombolnya membuka konfirmasi hapus lama (POST bertoken di sana)."""
    batal = '<label class="%st %st-garis %st-kecil" for="%shapus-%d">Batal</label>' % (P, P, P, P, sid)
    return (
        '<div class="%ssr-laci %shapus"><p><b>Hapus sesi %s?</b> %s</p><div class="%sbaris-aksi">%s'
        '<a class="%st %st-kecil %st-hapus" href="/sesi/%d/hapus">Hapus sesi</a></div></div>'
    ) % (P, P, _e(judul), _e(_kalimat_hapus(baris)), P, batal, P, P, P, sid)


def _aksi_sesi(baris, kelas: str, siswa_id: int) -> tuple:
    """(tombol di baris, laci di bawah baris)."""
    sid = int(baris["id"])
    tombol = [_aksi_utama(sid, kelas), _sakelar("cetak", sid, "Cetak", P + "lnk-d")]
    laci = [_laci_cetak(sid, siswa_id)]
    if tw._ambil(baris, "selesai", None) is None and tw._ambil(baris, "dibatalkan", None) is None:
        # Tautan hanya untuk sesi yang masih bisa dikerjakan (rute lama menolak sesi selesai/dibatalkan).
        tombol.append(_salin_tautan(sid))
    if baris["boleh_hapus"]:
        tombol.append(_sakelar("hapus", sid, "Hapus", "%slnk-d %shapus" % (P, P)))
        laci.append(_laci_hapus(baris, sid, tw._nama_topik_sesi(baris["topik"])[0]))
    elif baris["bukti_belajar"]:
        laci.append('<p class="%ssr-catat">%s</p>' % (P, _KALIMAT_BUKTI))
    return '<div class="%ssr-aksi">%s</div>' % (P, "".join(tombol)), "".join(laci)


def _baris_sesi(baris, sorot: str, siswa_id: int) -> str:
    sid = int(baris["id"])
    judul, rincian = tw._nama_topik_sesi(baris["topik"])
    kelas, label = tw.status_review(baris)
    dasar = kelas.split()[0]
    warna = _WARNA_STATUS.get(dasar, "netral")
    kelas_baris = P + "sesi-r" + (" %sperlu" % P if dasar == "perlu" else "") + (" %ssorot" % P if str(sid) == sorot else "")
    rincian_html = " · %s" % rincian if rincian else ""
    aksi, laci = _aksi_sesi(baris, kelas, siswa_id)
    return (
        '<li id="sesi-%d" class="%s"><div class="%ssr-utama"><b>%s</b><small>%s%s</small></div>'
        '<span class="%ssr-skor">%s</span>%s%s%s</li>'
        % (sid, kelas_baris, P, _e(judul), _meta_sesi(baris), rincian_html, P, _skor_sesi(baris),
           S.chip(_LABEL_STATUS_V2.get(label, label), warna), aksi, laci)
    )


def _kartu_fokus(data: Mapping) -> str:
    fokus = list(data.get("fokus") or [])
    judul = _judul_kartu("Fokus putaran ini", '<span class="%ssub">maks. %d</span>' % (P, baca.MAKS_FOKUS))
    if not data.get("fokus_terbaca", True):
        isi = '<p class="%ssub">Fokus putaran belum bisa dibaca sekarang.</p>' % P
    elif not fokus:
        isi = '<p class="%ssub">Belum ada fokus putaran.</p>' % P
    else:
        isi = '<ol class="%surut">%s</ol><p class="%sbantu">%s</p>' % (
            P, "".join(_item_fokus(i, item) for i, item in enumerate(fokus, 1)), P, _KALIMAT_FOKUS)
    return S.kartu(judul + isi)


def _item_fokus(nomor: int, item: Mapping) -> str:
    template, kode = item["kunci"][0], item["kunci"][1]
    catatan = ('<small class="%ssub-b">Muncul di %d sesi dikonfirmasi</small>' % (P, item["sesi"])
               if item["sesi"] else "")
    chip = S.chip(kode, _WARNA_KODE.get(kode, "netral")) if kode else ""
    return '<li%s><span class="%sn">%d</span><span><span title="%s">%s</span>%s</span>%s</li>' % (
        ' class="aktif"' if nomor == 1 else "", P, nomor, _e(koreksi.label_penilaian(kode)),
        _e(nama_tipe_soal(template)), catatan, chip)


_WARNA_PETA = {"Dikuasai": "hijau", "Perlu diperkuat": "amber", "Belum dikuasai": "koral"}


def _bar_peta(m: Mapping) -> str:
    persen = max(0, min(100, int(m.get("persen") or 0)))
    return ('<div class="%sbar-m %sbar-peta"><span>%s</span><span class="%sbar"><i class="%s%s" style="width:%d%%">'
            '</i></span><span class="%sn">%s</span></div>'
            % (P, P, _e(m["materi"]), P, P, _WARNA_PETA.get(m["status"], "amber"), persen, P, _e(m["status"])))


def _kartu_perkembangan(data: Mapping) -> str:
    """Status per materi dari laporan Peta terbit (sumber sama dengan halaman orang tua); baca saja."""
    peta = list(data.get("peta") or [])
    kanan = ""
    if not data.get("peta_terbaca", True):
        isi = '<p class="%ssub">Perkembangan Peta belum bisa dibaca sekarang.</p>' % P
    elif not peta:
        isi = '<p class="%ssub">Belum ada laporan Peta Kemampuan yang terbit untuk anak ini.</p>' % P
    else:
        kanan = '<a class="%slnk-d" href="/anak/%d/peta">Peta Kemampuan</a>' % (P, int(data["siswa_id"]))
        isi = ('<p class="%ssub">Dari laporan Peta Kemampuan yang terakhir terbit %s: Dikuasai, Perlu diperkuat, '
               'atau Belum dikuasai per materi.</p>%s<p class="%sbantu">Sesi latihan di tab ini tidak mengubah '
               'status ini.</p>') % (P, _e(_tanggal_terbit(data.get("peta_terbit"))),
                                     "".join(_bar_peta(m) for m in peta), P)
    return S.kartu(_judul_kartu("Perkembangan", kanan) + isi)


def _tanggal_terbit(nilai) -> str:
    try:
        tgl = datetime.fromisoformat(str(nilai)[:10])
    except ValueError:
        return "sebelumnya"
    return "%d %s %d" % (tgl.day, _BULAN[tgl.month - 1], tgl.year)


def _kartu_kode(data: Mapping) -> str:
    kode = data.get("kode_bulan") or {}
    bulan = data.get("bulan")
    label_bulan = "%s %d" % (_BULAN[bulan.month - 1], bulan.year) if bulan else "bulan ini"
    butir = [(k, int(kode.get(k, 0))) for k in KODE_URUT if int(kode.get(k, 0)) > 0]
    if not butir:
        isi = ('<p class="%ssub">Belum ada butir dengan kode di %s. Hanya sesi yang sudah dikonfirmasi guru '
               'yang dihitung.</p>' % (P, _e(label_bulan)))
    else:
        isi = '<div class="%skode-ring">%s</div>' % (P, "".join(
            '<span title="%s"><b>%s</b>%d<small>%s</small></span>'
            % (_e(koreksi.label_penilaian(k)), _e(k), n, _e(_KODE_PENDEK.get(k, ""))) for k, n in butir))
    kanan = '<span class="%ssub">%s</span>' % (P, _e(label_bulan))
    return S.kartu(_judul_kartu("Kode kesalahan bulan ini", kanan) + isi)
