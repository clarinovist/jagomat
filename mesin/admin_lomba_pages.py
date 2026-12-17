"""Renderer halaman admin Event Lomba (`/admin/lomba`): murni, tanpa I/O dan tanpa JavaScript.

Daftar memuat satu tabel: event Aktif, lalu Draf, lalu Arsip. Form ubah dan buat hanya memuat isian yang boleh diubah admin;
jumlah soal dan isian soal tampil baca-saja ("diatur kode"). Setiap tombol status adalah form kecil sendiri dengan
token terikat `tujuan`; tombol Arsip memakai `data-konfirmasi` yang menyebut konsekuensinya. Semua nilai dinamis
di-escape dengan `admin_komponen.e`; tidak ada warna hex di sini (kelas admin saja).
"""
from __future__ import annotations

import datetime
from typing import Mapping, Optional, Sequence

import contest_bank as BANK
import contest_paket as PK
from admin_komponen import e
from admin_pola import chip
from contest_format import BULAN_SINGKAT, NAMA_HARI
import admin_lomba_store as st

RUTE = "/admin/lomba"
RUTE_BARU = RUTE + "/baru"
KUNCI_TAB = "tab"
TAB_EVENT, TAB_BANK = "event", "bank"
TAB_VIDEO = "video"      # rute sendiri (`admin_lomba_video_http`), bukan nilai `?tab=`
TAB_SAH = frozenset((TAB_EVENT, TAB_BANK))
_TAB = ((TAB_EVENT, "Event", RUTE), (TAB_BANK, "Bank soal", RUTE + "?tab=" + TAB_BANK),
        (TAB_VIDEO, "Video", RUTE + "/video-soal"))
COPY_BANK = ("Soal Lomba dibuat oleh template: tiap jenis soal menghasilkan banyak variasi angka dan cerita, "
             "lengkap dengan kunci, pengecoh, dan pembahasan.")
COPY_BANK_PILIH = "Memilih bank yang sudah ada. Bank baru disusun di tab Bank soal."
JUDUL = "Lomba"
SUBJUDUL = "Event lomba dan bank soal untuk Mode Lomba. Satu event = satu lomba; anak yang Mode Lombanya aktif berlatih sampai hari H."
HASIL_TERSIMPAN, HASIL_DIBUAT, HASIL_STATUS = "tersimpan", "dibuat", "status"
HASIL_TERSIMPAN_AKTIF, HASIL_DIBUAT_AKTIF = "tersimpan_aktif", "dibuat_aktif"
COPY_HASIL = {
    HASIL_TERSIMPAN: "Event lomba tersimpan.",
    HASIL_DIBUAT: "Event dibuat sebagai Draf. Anak belum bisa membukanya sampai event diaktifkan.",
    HASIL_STATUS: "Status event diperbarui.",
    HASIL_TERSIMPAN_AKTIF: "Event lomba tersimpan dan diaktifkan (anak bisa berlatih).",
    HASIL_DIBUAT_AKTIF: "Event dibuat dan diaktifkan (anak bisa berlatih).",
}
KODE_HASIL = frozenset(COPY_HASIL)
LABEL_STATUS = {st.STATUS_AKTIF: "Aktif", st.STATUS_DRAF: "Draf", st.STATUS_ARSIP: "Arsip"}
URUTAN_STATUS = {st.STATUS_AKTIF: 0, st.STATUS_DRAF: 1, st.STATUS_ARSIP: 2}
NADA_STATUS = {st.STATUS_AKTIF: "baik", st.STATUS_DRAF: "netral", st.STATUS_ARSIP: "biru"}
AKSI_STATUS = {st.STATUS_AKTIF: "Aktifkan", st.STATUS_DRAF: "Jadikan draf", st.STATUS_ARSIP: "Arsipkan"}
COPY_ARSIP = ("Arsipkan event ini? Anak yang ditugaskan tidak bisa membuka Mode Lomba event ini lagi. "
              "Sesi lama tetap tersimpan.")
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengubah event."
COPY_ARSIP_BACA = "Event arsip hanya bisa dibaca. Aktifkan kembali lewat kartu Status bila perlu mengubahnya."
COPY_ARSIP_TERKUNCI = "Event arsip tidak bisa diubah. Aktifkan kembali lewat kartu Status bila perlu mengubahnya."
COPY_TIDAK_DIUBAH = "Tidak ada yang diubah."
KELAS_ISIAN_PILIH = "lomba-isian-pilih"
KELAS_ISIAN_KET = "lomba-isian-ket"
COPY_ISIAN_LATIHAN_BERLAKU = "Berlaku untuk sesi baru pada bank dengan komposisi yang bisa diatur."
COPY_ISIAN_SOAL = (f"Jumlah soal tetap: {PK.JUMLAH_SOAL_WAJIB} (Latihan) dan {PK.JUMLAH_SOAL_SIMULASI_WAJIB} "
                   "(Simulasi Lomba). Mengubah isian hanya berlaku untuk sesi BARU; sesi yang sedang berjalan "
                   "atau sudah selesai tidak dirakit ulang.")
COPY_ID_DIPAKAI = COPY_ID_DIPAKAI = "Id event sudah dipakai. Pilih id lain."
COPY_ID_TIDAK_BISA_DIUBAH = "Id tidak bisa diubah setelah event dibuat."
COPY_DAFTAR_KOSONG = "Belum ada event lomba. Buat event pertama."
COPY_ALUR_STATUS = ("Status: Draf (belum tampil ke siapa pun) → Aktif (anak bisa berlatih) → "
                    "Arsip (setelah tanggal lomba; riwayat anak tetap tersimpan).")
COPY_BANK_RINGKAS = ("Bank baru disusun dari contoh soal yang diunggah, lalu Pemilik memilih jenis soal "
                    "baru yang dibuat.")
COPY_BARU = ("Simpan sebagai draf membuat event belum tampil ke siapa pun. "
             "Simpan dan aktifkan langsung membuat event aktif.")
COPY_NAMA_EVENT = "Tampil ke admin, guru, dan orang tua. Tidak tampil ke anak."
COPY_TARGET = "%d sampai %d. Guru bisa mengubahnya per anak." % (st.TARGET_TERENDAH, PK.MAKS_TARGET_HARIAN)
COPY_LAYANAN = "Event lomba belum bisa diproses sekarang. Coba lagi sebentar. Tidak ada yang diubah."
TOMBOL_SIMPAN = "Simpan perubahan"
TOMBOL_SIMPAN_DRAF = "Simpan sebagai draf"
TOMBOL_SIMPAN_AKTIF = "Simpan dan aktifkan"
KUNCI_TUJUAN = "tujuan"
PEMISAH_KELAS = "–"  # en dash: "1–3"
KEMBALI_DAFTAR = '<p class="admin-meta"><a class="admin-tautan" href="%s">Kembali ke daftar event</a></p>' % RUTE


def _hidden(nama: str, nilai: str) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (e(nama), e(nilai))


def _menit(detik: int) -> str:
    return str(detik // PK.DETIK_PER_MENIT)


def nilai_dari_baris(baris: Mapping) -> dict:
    """Nilai awal form ubah dari baris DB (durasi ditampilkan dalam menit)."""
    return {
        "nama": baris["nama"], "nama_pendek": baris["nama_pendek"], "tanggal": baris["tanggal"] or "",
        "kelas_min": str(baris["kelas_min"]), "kelas_maks": str(baris["kelas_maks"]),
        "target_harian": str(baris["target_harian"]),
        "durasi_latihan_menit": _menit(baris["durasi_latihan_detik"]),
        "durasi_simulasi_menit": _menit(baris["durasi_simulasi_detik"]),
        st.KUNCI_ISIAN_LATIHAN: str(baris["jumlah_isian"]), st.KUNCI_ISIAN_SIMULASI: str(baris["isian_simulasi"]),
        "tampil_hitung_mundur": bool(baris["tampil_hitung_mundur"]),
        st.KUNCI_BANK: BANK.bank_efektif(baris["bank_id"]),
        "keterangan": baris["keterangan"] or "",
    }


def nilai_baru_kosong() -> dict:
    """Nilai awal form buat event: kosong dengan batas tengah yang wajar (kelas 1 sampai 9, tanpa target)."""
    return {
        "id": "", "nama": "", "nama_pendek": "", "tanggal": "", "kelas_min": "1", "kelas_maks": "9",
        "target_harian": "0", "durasi_latihan_menit": "15", "durasi_simulasi_menit": "60",
        st.KUNCI_ISIAN_LATIHAN: str(PK.JUMLAH_ISIAN_WAJIB),
        st.KUNCI_ISIAN_SIMULASI: str(PK.JUMLAH_ISIAN_SIMULASI_WAJIB),
        "tampil_hitung_mundur": False, st.KUNCI_BANK: BANK.BANK_BAWAAN, "keterangan": "",
    }


def _tanggal_teks(tanggal: Optional[str]) -> str:
    """"Sab, 12 Des 2026" (hari dan bulan singkat, dengan tahun); "Tanpa tanggal" bila kosong."""
    if not tanggal:
        return "Tanpa tanggal"
    hari = datetime.date.fromisoformat(tanggal)
    return "%s, %d %s %d" % (NAMA_HARI[hari.weekday()][:3], hari.day, BULAN_SINGKAT[hari.month - 1], hari.year)


def _hari_lagi(tanggal: Optional[str], hari_ini: datetime.date) -> str:
    """"10 hari lagi" bila tanggal lomba di masa depan; kosong untuk hari ini, tanggal lewat, atau tanpa tanggal."""
    if not tanggal:
        return ""
    sisa = (datetime.date.fromisoformat(tanggal) - hari_ini).days
    return "%d hari lagi" % sisa if sisa > 0 else ""


def _galat_kartu(judul: str, pesan: str) -> str:
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>%s</h2><p>%s</p></section>'
            % (e(judul), e(pesan)))


def galat_isian(pesan: str) -> str:
    """Isian salah: pesan ramah lalu penegasan bahwa tidak ada yang tersimpan."""
    return _galat_kartu("Permintaan tidak dapat diproses", "%s %s" % (pesan, COPY_TIDAK_DIUBAH))


def galat_layanan() -> str:
    return _galat_kartu("Belum siap", COPY_LAYANAN)


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in KODE_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _baris_kecil(teks: str) -> str:
    """Baris kecil di bawah sebuah sel (keterangan event, "10 hari lagi"); kosong bila teks kosong."""
    return '<br><small class="admin-meta">%s</small>' % e(teks) if teks else ""


def _baris_event(baris: Mapping, jumlah_anak: int, hari_ini: datetime.date) -> str:
    """Satu event: nama adalah tautan ke detail (Ubah, atau Lihat bila arsip); tanpa kolom Aksi (mockup)."""
    kini = baris["status"]
    sisa = "" if kini == st.STATUS_ARSIP else _hari_lagi(baris["tanggal"], hari_ini)
    nama = '<a class="admin-tautan-teks" href="%s/%s"><b>%s</b></a>' % (RUTE, e(baris["id"]), e(baris["nama"]))
    return ('<tr><td data-l="Event">%s%s</td>'
            '<td data-l="Tanggal lomba">%s%s</td>'
            '<td data-l="Bank soal">%s</td>'
            '<td data-l="Anak" data-angka>%d</td>'
            '<td data-l="Status">%s</td></tr>'
            % (nama, _baris_kecil(baris["keterangan"] or ""),
               e(_tanggal_teks(baris["tanggal"])), _baris_kecil(sisa),
               e(_nama_bank(baris["bank_id"])), jumlah_anak,
               chip(LABEL_STATUS[kini], NADA_STATUS[kini])))


def _tabel_event(baris: Sequence[Mapping], jumlah_anak: Mapping[str, int], hari_ini: datetime.date) -> str:
    """Satu tabel: aktif, lalu draf, lalu arsip. Di dalam setiap status urutan masukan (tanggal) dipertahankan."""
    terurut = sorted(baris, key=lambda b: URUTAN_STATUS[b["status"]])
    isi = "".join(_baris_event(b, jumlah_anak.get(b["id"], 0), hari_ini) for b in terurut)
    return ('<div class="admin-tabel-wrap admin-lomba-tabel"><table class="admin-tabel admin-tabel-kartu"><thead><tr>'
            '<th>Event</th><th>Tanggal lomba</th><th>Bank soal</th><th data-angka>Anak</th>'
            '<th>Status</th></tr></thead><tbody>%s</tbody></table></div>' % isi)


def _nama_bank(bank_id: Optional[str]) -> str:
    efektif = BANK.bank_efektif(bank_id)
    return BANK.daftar_bank().get(efektif, efektif)


def tab_lomba(aktif: str) -> str:
    """Bar tab Event / Bank soal / Video: tautan GET biasa, yang sedang dibuka ditandai `aria-current`."""
    return '<div class="admin-tab-baris" role="group" aria-label="Event, bank soal, dan video">%s</div>' % "".join(
        '<a class="admin-tab" href="%s"%s>%s</a>' % (href, ' aria-current="page"' if kode == aktif else "", e(nama))
        for kode, nama, href in _TAB
    )


def aksi_kepala_daftar() -> str:
    """Tombol Buat event untuk kepala halaman (aksi_header), tidak lagi di bawah tab."""
    return '<a class="admin-tombol" href="%s">Buat event</a>' % RUTE_BARU


def _kartu_bank(ringkas: Mapping) -> str:
    """Kartu ringkas bank soal di bawah tabel event (mockup): jumlah jenis soal dan sebarannya dari katalog."""
    sebaran = " · ".join("%s %d" % (BANK.label_topik(t), n) for t, n in ringkas["sebaran"])
    return ('<section class="admin-kartu admin-ringkas-bank" id="bank-ringkas"><h2>Bank soal</h2>'
            '<p class="admin-meta">%s: %d jenis soal (%s). %s</p></section>'
            % (e(ringkas["nama"]), ringkas["jenis"], e(sebaran), e(COPY_BANK_RINGKAS)))


def halaman_daftar(baris: Sequence[Mapping], jumlah_anak: Mapping[str, int], hari_ini: datetime.date,
                   ringkasan_bank: Optional[Mapping] = None) -> str:
    isi = (_tabel_event(baris, jumlah_anak, hari_ini) if baris
           else '<p class="admin-meta">%s</p>' % e(COPY_DAFTAR_KOSONG))
    kartu = ('<section class="admin-kartu" id="event">%s<p class="admin-meta">%s</p></section>'
             % (isi, e(COPY_ALUR_STATUS)))
    bank = _kartu_bank(ringkasan_bank) if ringkasan_bank else ""
    return tab_lomba(TAB_EVENT) + kartu + bank


def _baris_bank(ringkas: Mapping, dipakai: int, catatan: str = "") -> str:
    sebaran = " · ".join("%s %d" % (BANK.label_topik(t), n) for t, n in ringkas["sebaran"])
    keterangan = " · ".join(t for t in ("Bank yang dipakai sekarang" if ringkas["id"] == BANK.BANK_BAWAAN else "",
                                        catatan) if t)
    return ('<tr><td data-l="Bank soal"><b>%s</b><br><small class="admin-meta">%s</small></td>'
            '<td data-l="Jenis soal" data-angka><b>%d</b><br><small class="admin-meta">%d pilihan ganda, %d isian'
            '</small></td><td data-l="Sebaran topik">%s</td><td data-l="Dipakai">%d event</td>'
            '<td data-l="Status">%s</td></tr>'
            % (e(ringkas["nama"]), e(keterangan), ringkas["jenis"], ringkas["pg"], ringkas["isian"], e(sebaran),
               dipakai, chip("Aktif")))


def halaman_bank(ringkasan: Sequence[Mapping], pemakaian: Mapping[str, int], tambahan: str = "", *,
                 baris_draf: str = "", catatan: Optional[Mapping[str, str]] = None) -> str:
    """Tab Bank soal (P7g-1): angka dihitung dari katalog; bank draf (P7g-3b) ditambah sebagai baris tabel."""
    teks = catatan or {}
    tabel = ('<div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu"><thead><tr>'
             '<th>Bank soal</th><th data-angka>Jenis soal</th><th>Sebaran topik</th><th>Dipakai</th><th>Status</th>'
             '</tr></thead><tbody>%s%s</tbody></table></div>'
             % ("".join(_baris_bank(r, pemakaian.get(r["id"], 0), teks.get(r["id"], "")) for r in ringkasan),
                baris_draf))
    return tab_lomba(TAB_BANK) + ('<section class="admin-kartu" id="bank"><h2>Bank soal lomba</h2>'
                                  '<p class="admin-meta">%s</p>%s</section>' % (e(COPY_BANK), tabel)) + tambahan


def _pilih_bank(nilai: Optional[str]) -> str:
    opsi = "".join('<option value="%s"%s>%s</option>' % (e(b), " selected" if b == nilai else "", e(nama))
                   for b, nama in BANK.daftar_bank().items())
    return ('<label>Bank soal<select name="%s" required>%s</select><small class="admin-meta">%s</small></label>'
            % (st.KUNCI_BANK, opsi, e(COPY_BANK_PILIH)))


def _keterangan(teks: str) -> str:
    return '<small class="admin-meta">%s</small>' % e(teks) if teks else ""


def _field_opsional(label: str, nama: str, nilai: str, maks: int, keterangan: str = "") -> str:
    """Input teks yang boleh kosong (tanpa `required`); validasi tetap di server."""
    return ('<label>%s<input type="text" name="%s" value="%s" maxlength="%d">%s</label>'
            % (e(label), nama, e(nilai), maks, _keterangan(keterangan)))


def _teks_field(label: str, nama: str, nilai: str, maks: int, keterangan: str = "") -> str:
    return ('<label>%s<input type="text" name="%s" value="%s" maxlength="%d" required>%s</label>'
            % (e(label), nama, e(nilai), maks, _keterangan(keterangan)))


def _pilihan_angka(legend: str, nama: str, nilai: str, bawah: int, atas: int, keterangan: str = "", *,
                   kelas: str = "", keterangan_html: str = "") -> str:
    """Deretan radio angka bulat `bawah` sampai `atas`; `nilai` yang dipilih. Validasi server tetap di field `nama`.

    `keterangan_html` (sudah di-escape pemanggil) menggantikan `keterangan` teks; `kelas` = class fieldset."""
    pilihan = "".join('<label><input type="radio" name="%s" value="%d"%s required> %d</label>'
                      % (nama, angka, " checked" if str(angka) == nilai else "", angka)
                      for angka in range(bawah, atas + 1))
    atribut = ' class="%s"' % e(kelas) if kelas else ""
    return ('<fieldset%s><legend>%s</legend><div class="admin-form-baris">%s</div>%s</fieldset>'
            % (atribut, e(legend), pilihan, keterangan_html or _keterangan(keterangan)))


def _pilihan_target(nilai: str) -> str:
    """Target harian 0 sampai 5 sebagai deretan radio; nilai dan validasi server tetap di field `target_harian`."""
    return _pilihan_angka("Target harian", "target_harian", nilai, st.TARGET_TERENDAH, PK.MAKS_TARGET_HARIAN,
                          COPY_TARGET)


def teks_isian_latihan(jumlah: int) -> str:
    """Arti satu pilihan Isian Latihan terhadap jumlah soal Latihan (0 = semua pilihan ganda)."""
    total = PK.JUMLAH_SOAL_WAJIB
    if jumlah == 0:
        return f"Pilihan 0: semua {total} soal latihan pilihan ganda, tanpa isian."
    return f"Pilihan {jumlah}: {jumlah} isian dan {total - jumlah} pilihan ganda dari {total} soal latihan."


def _keterangan_isian_latihan(nilai: str) -> str:
    """Satu kalimat per pilihan; CSS (`:has`, admin_style_pages) menampilkan kalimat radio yang tercentang.

    Kalimat nilai tersimpan diberi `lomba-isian-ket-awal` sebagai cadangan browser tanpa `:has`."""
    bawah, atas = PK.ISIAN_LATIHAN_RENTANG
    kalimat = "".join('<span class="%s%s%s">%s </span>' % (
        KELAS_ISIAN_KET, " %s-%d" % (KELAS_ISIAN_KET, angka), " %s-awal" % KELAS_ISIAN_KET if str(angka) == nilai else "",
        e(teks_isian_latihan(angka))) for angka in range(bawah, atas + 1))
    return '<small class="admin-meta">%s%s</small>' % (kalimat, e(COPY_ISIAN_LATIHAN_BERLAKU))


def _pilihan_isian_latihan(nilai: Mapping) -> str:
    """Isian Latihan per event sebagai radio 0 sampai 3, sesudah durasi Latihan (urutan mockup).

    Keterangan mengikuti pilihan (temuan uji 16 Des 2026: dulu kalimat contoh "Pilihan 2" tidak ikut berubah)."""
    tersimpan = nilai[st.KUNCI_ISIAN_LATIHAN]
    return _pilihan_angka("Isian di Latihan", st.KUNCI_ISIAN_LATIHAN, tersimpan, *PK.ISIAN_LATIHAN_RENTANG,
                          kelas=KELAS_ISIAN_PILIH, keterangan_html=_keterangan_isian_latihan(tersimpan))


def _pilihan_isian_simulasi(nilai: Mapping) -> str:
    """Isian Simulasi per event sebagai radio 3 sampai 5, sesudah durasi Simulasi; catatan sesi baru ada di sini."""
    return _pilihan_angka("Isian di Simulasi", st.KUNCI_ISIAN_SIMULASI, nilai[st.KUNCI_ISIAN_SIMULASI],
                          *PK.ISIAN_SIMULASI_RENTANG, COPY_ISIAN_SOAL)


def _angka_field(label: str, nama: str, nilai: str, digit: int) -> str:
    return ('<label>%s<input type="text" name="%s" value="%s" inputmode="numeric" pattern="[0-9]{1,%d}" '
            'required></label>' % (e(label), nama, e(nilai), digit))


def _centang(nilai: bool) -> str:
    return ('<label class="admin-meta"><input type="checkbox" name="%s" value="1"%s> Tampilkan hitung mundur '
            'ke tanggal lomba</label>' % (st.KUNCI_CENTANG, " checked" if nilai else ""))


def _field_isian(nilai: Mapping) -> str:
    return "".join((
        _teks_field("Nama event", "nama", nilai["nama"], st.NAMA_MAKS, COPY_NAMA_EVENT),
        _teks_field("Nama pendek", "nama_pendek", nilai["nama_pendek"], st.NAMA_PENDEK_MAKS),
        _field_opsional("Keterangan (opsional, maks. 80 karakter)", "keterangan", nilai["keterangan"],
                        st.KETERANGAN_MAKS, "Tidak tampil ke anak."),
        '<label>Tanggal lomba (kosongkan bila belum ada)<input type="date" name="tanggal" value="%s"></label>'
        % e(nilai["tanggal"]),
        _angka_field("Kelas minimum (1 sampai 9)", "kelas_min", nilai["kelas_min"], 1),
        _angka_field("Kelas maksimum (1 sampai 9)", "kelas_maks", nilai["kelas_maks"], 1),
        _pilihan_target(nilai["target_harian"]),
        _angka_field("Durasi latihan (menit, 5 sampai 180)", "durasi_latihan_menit",
                     nilai["durasi_latihan_menit"], 3),
        _pilihan_isian_latihan(nilai),
        _angka_field("Durasi simulasi (menit, 5 sampai 180)", "durasi_simulasi_menit",
                     nilai["durasi_simulasi_menit"], 3),
        _pilihan_isian_simulasi(nilai),
        _centang(bool(nilai["tampil_hitung_mundur"])),
        _pilih_bank(nilai.get(st.KUNCI_BANK)),
    ))


def _form_status(id_event: str, tujuan: str, token: str) -> str:
    konfirmasi = ' data-konfirmasi="%s"' % e(COPY_ARSIP) if tujuan == st.STATUS_ARSIP else ""
    return ('<form method="post" action="%s/%s/status"%s>%s%s'
            '<button class="admin-tombol" type="submit">%s</button></form>'
            % (RUTE, e(id_event), konfirmasi, _hidden("token", token), _hidden("tujuan", tujuan),
               e(AKSI_STATUS[tujuan])))


def _kartu_status(baris: Mapping, tokens: Optional[Mapping]) -> str:
    kini = baris["status"]
    if tokens is None:
        aksi = '<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI)
    else:
        aksi = "".join(_form_status(baris["id"], tujuan, tokens["status"][tujuan])
                       for tujuan in st.STATUS_SAH if tujuan != kini)
    return ('<section class="admin-kartu" id="status"><h2>Status</h2><p>Sekarang: %s</p>%s</section>'
            % (chip(LABEL_STATUS[kini]), aksi))


def _tombol(label: str, atribut: str = "") -> str:
    return '<button class="admin-tombol" type="submit"%s>%s</button>' % (atribut, e(label))


def _tombol_simpan(kini: Optional[str]) -> str:
    """Aktif: hanya "Simpan perubahan". Draf dan event baru juga bisa diaktifkan; tombol pertama bawaan Enter."""
    if kini == st.STATUS_AKTIF:
        return _tombol(TOMBOL_SIMPAN)
    tombol_aktif = _tombol(TOMBOL_SIMPAN_AKTIF, ' name="%s" value="%s"' % (KUNCI_TUJUAN, st.STATUS_AKTIF))
    return _tombol(TOMBOL_SIMPAN_DRAF) + tombol_aktif


def _form_isian(nilai: Mapping, token: str, action: str, tombol_html: str, id_baru: Optional[str]) -> str:
    """Form ubah (`id_baru` None) atau buat (`id_baru` berisi nilai awal field id)."""
    id_field = ""
    if id_baru is not None:
        id_field = _hidden("id", "") + '<p class="admin-meta">ID event dibuat otomatis dari nama event.</p>'
    return ('<form method="post" action="%s" class="admin-form-bagian admin-form-pendek">%s%s%s'
            '%s</form>'
            % (action, _hidden("token", token), id_field, _field_isian(nilai), tombol_html))


def _ringkas_baca(nilai: Mapping, pesan: str) -> str:
    """Ringkasan isian event tanpa form: tampilan baca-saja untuk event arsip dan untuk tampilan tanpa sesi."""
    ringkasan = (
        ("Nama event", nilai["nama"]),
        ("Nama pendek", nilai["nama_pendek"]),
        ("Keterangan", nilai["keterangan"] or "Tidak ada"),
        ("Tanggal lomba", _tanggal_teks(nilai["tanggal"] or None)),
        ("Kelas", "%s%s%s" % (nilai["kelas_min"], PEMISAH_KELAS, nilai["kelas_maks"])),
        ("Target harian", nilai["target_harian"]),
        ("Durasi latihan", "%s menit" % nilai["durasi_latihan_menit"]),
        ("Durasi simulasi", "%s menit" % nilai["durasi_simulasi_menit"]),
        ("Isian di Latihan", nilai[st.KUNCI_ISIAN_LATIHAN]),
        ("Isian di Simulasi", nilai[st.KUNCI_ISIAN_SIMULASI]),
        ("Hitung mundur", "Tampil" if nilai["tampil_hitung_mundur"] else "Sembunyikan"),
        ("Bank soal", _nama_bank(nilai[st.KUNCI_BANK])),
    )
    baris = "".join("<tr><th>%s</th><td>%s</td></tr>" % (e(label), e(str(isi))) for label, isi in ringkasan)
    return ('<p class="admin-meta">%s</p><div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu">'
            '<tbody>%s</tbody></table></div>' % (e(pesan), baris))


def _kartu_ubah(baris: Mapping, nilai: Mapping, tokens: Optional[Mapping]) -> str:
    """Form ubah untuk event aktif dan draf; event arsip dan tampilan tanpa sesi hanya ringkasan baca-saja."""
    if baris["status"] == st.STATUS_ARSIP:
        isi = _ringkas_baca(nilai, COPY_ARSIP_BACA)
    elif tokens is None:
        isi = _ringkas_baca(nilai, COPY_TANPA_SESI)
    else:
        isi = _form_isian(nilai, tokens["ubah"], "%s/%s" % (RUTE, e(baris["id"])),
                          _tombol_simpan(baris["status"]), None)
    return '<section class="admin-kartu" id="ubah"><h2>Detail event</h2>%s</section>' % isi


def halaman_ubah(baris: Mapping, nilai: Mapping, tokens: Optional[Mapping], hasil: Optional[str] = None,
                 pesan: str = "", kartu_paket: str = "") -> str:
    """Isi halaman ubah satu event. `nilai` = isian form (dari baris, atau isian salah yang dikirim ulang).

    `kartu_paket` = HTML kartu Paket Lomba yang sudah jadi (`admin_lomba_paket_pages.kartu`).
    """
    return "".join((
        galat_isian(pesan) if pesan else "",
        _umpan_balik(hasil),
        '<p class="admin-meta">%s</p>' % e("Id event %s. %s" % (baris["id"], COPY_ID_TIDAK_BISA_DIUBAH)),
        _kartu_status(baris, tokens),
        kartu_paket,
        _kartu_ubah(baris, nilai, tokens),
        KEMBALI_DAFTAR,
    ))


def halaman_baru(nilai: Mapping, token: Optional[str], pesan: str = "") -> str:
    """Isi halaman buat event baru. Isian per event ikut form (bawaan dari konstanta perakit)."""
    if token is None:
        bagian = '<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI)
    else:
        bagian = _form_isian(nilai, token, RUTE_BARU, _tombol_simpan(None), nilai.get("id", ""))
    return "".join((
        galat_isian(pesan) if pesan else "",
        '<section class="admin-kartu" id="baru"><h2>Event baru</h2><p class="admin-meta">%s</p>%s</section>'
        % (e(COPY_BARU), bagian),
        KEMBALI_DAFTAR,
    ))
