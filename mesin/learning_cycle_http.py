"""Parser ketat dan handler POST permukaan guru siklus belajar."""
from __future__ import annotations

import html
import re
import threading
import time
import urllib.parse

import database
import ip_klien
import learning_cycle_service as layanan

_POLA = re.compile(r"/(sesi|siklus)/([1-9][0-9]*)/(konfirmasi|tinjauan|batalkan|aksi|buat|pilot)")
_AKSI = {"sesi": {"konfirmasi", "tinjauan", "batalkan"}, "siklus": {"aksi", "buat", "pilot"}}
_BATAS_FORM = 1_000_000
_BATAS_PER_MENIT = 120
_riwayat = {}
_kunci_laju = threading.Lock()


def _batasi_laju(penangan, guru):
    """Batasi burst per akun/IP tanpa menahan transaksi database."""
    global _riwayat
    kini = time.monotonic()
    kunci = (
        penangan.server.server_address,
        guru,
        ip_klien.ip_klien(penangan.headers, penangan.client_address),
    )
    with _kunci_laju:
        aktif = {k: tuple(t for t in waktu if kini - t < 60)
                 for k, waktu in _riwayat.items() if waktu and kini - waktu[-1] < 60}
        waktu = aktif.get(kunci, ())
        if len(waktu) >= _BATAS_PER_MENIT:
            raise GalatForm("Terlalu banyak permintaan. Coba lagi sebentar.", 429)
        _riwayat = {**aktif, kunci: (*waktu, kini)}


class GalatForm(ValueError):
    """Permintaan tidak dapat dibaca secara aman."""

    def __init__(self, pesan: str, status: int = 400):
        super().__init__(pesan)
        self.status = status


def _pesan_pengguna(aksi: str, galat: Exception) -> str:
    """Istilah implementasi tidak bocor ke permukaan pendampingan orang tua."""
    pesan = str(galat)
    if aksi != "pilot":
        return pesan
    pesan = re.sub(
        "pilot", lambda cocok: "Pendampingan" if cocok.group(0)[0].isupper() else "pendampingan",
        pesan, flags=re.IGNORECASE,
    )
    return pesan.replace('tuntutan', 'keterampilan').replace('Tuntutan', 'Keterampilan')


def _baca_form(penangan) -> dict[str, str]:
    asal = penangan.headers.get("Origin")
    situs = penangan.headers.get("Sec-Fetch-Site")
    # no-referrer dapat membuat Origin null pada POST dari situs sendiri.
    # Pengecualian hanya dengan bukti same-origin dari header milik browser.
    if asal == "null":
        asal_ditolak = situs != "same-origin"
    else:
        asal_ditolak = bool(asal) and urllib.parse.urlsplit(asal).netloc != penangan.headers.get("Host")
    if asal_ditolak:
        raise GalatForm("Permintaan harus berasal dari situs ini.", 403)
    if situs == "cross-site":
        raise GalatForm("Permintaan harus berasal dari situs ini.", 403)
    panjang = penangan.headers.get("Content-Length", "0")
    if not re.fullmatch(r"[0-9]+", panjang) or penangan.headers.get("Transfer-Encoding"):
        raise GalatForm("Panjang isian tidak dikenal.")
    if int(panjang) > _BATAS_FORM:
        raise GalatForm("Isian terlalu besar.", 413)
    if penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        raise GalatForm("Format isian tidak dikenal.")
    try:
        mentah = penangan.rfile.read(int(panjang)).decode("utf-8")
        data = urllib.parse.parse_qs(mentah, keep_blank_values=True, errors="strict", max_num_fields=2000)
    except (UnicodeError, ValueError) as galat:
        raise GalatForm("Isian tidak dapat dibaca.") from galat
    if any(len(nilai) != 1 for nilai in data.values()):
        raise GalatForm("Isian ganda tidak diizinkan.")
    return {nama: nilai[0] for nama, nilai in data.items()}


def _tanpa_marker_transport(kon, sesi_id, data):
    """Validasi lalu buang marker draf sebelum boundary bukti resmi."""
    ids = {int(b["sesi_soal_id"]) for b in database.isi_sesi(kon, sesi_id)}
    hasil = dict(data)
    for nama in tuple(hasil):
        if nama == "hadir_sertakan_pemetaan":
            if hasil[nama] != "1":
                raise ValueError("marker formulir tidak sah")
            del hasil[nama]
            continue
        cocok = re.fullmatch(r"hadir_(?:dilewati|belum)_([1-9][0-9]*)", nama)
        if nama.startswith("hadir_"):
            if cocok is None or int(cocok[1]) not in ids or hasil[nama] != "1":
                raise ValueError("marker formulir tidak sah")
            # Marker parsial sah juga berarti unchecked yang eksplisit.
            # Lengkapi field jawaban dari DB agar boundary lama memahami form penuh.
            if cocok:
                sid = int(cocok[1])
                if f'jwb_{sid}' not in hasil:
                    import review_store
                    b = next(b for b in database.isi_sesi(kon, sesi_id) if int(b['sesi_soal_id']) == sid)
                    hasil[f'jwb_{sid}'] = b['jawaban'] or ''
                    # Hanya marker yang hadir menyatakan unchecked; checkbox
                    # lain yang tidak dikirim tetap memakai keadaan tersimpan.
                    if f'hadir_belum_{sid}' not in data and b['belum_pernah']:
                        hasil.setdefault(f'belum_{sid}', '1')
                    t = review_store.muat(kon, sesi_id).get(sid, {})
                    if f'hadir_dilewati_{sid}' not in data and t.get('dilewati'):
                        hasil.setdefault(f'dilewati_{sid}', '1')
            del hasil[nama]
    return hasil


def _tujuan_anak(principal, siswa_id: int, lama: str, pesan: str = "") -> str:
    """Profil anak lama, atau tab Latihan & Diagnosis bila Panel Guru v2 berlaku untuk guru ini."""
    import guru_kembali
    return guru_kembali.tujuan(principal, siswa_id, pesan=pesan) or lama


def _jalankan(kon, jenis, identitas, aksi, guru, data, sensor=None, principal=None):
    if sensor is None:
        sensor = {}
    if jenis == "sesi":
        if aksi == "tinjauan":
            layanan.simpan_tinjauan_dari_form(kon, identitas, guru, _tanpa_marker_transport(kon, identitas, data))
            sensor.update(sesi_id=identitas, kode='tinjauan_disimpan')
            return f"/sesi/{identitas}?pesan=Tinjauan%20tersimpan"
        if aksi == "konfirmasi":
            konfirmasi_id = layanan.konfirmasi_dari_form(
                kon, identitas, guru, _tanpa_marker_transport(kon, identitas, data)
            )
            sensor.update(sesi_id=identitas, kode='dikonfirmasi', konfirmasi_id=konfirmasi_id)
            from mapping_results import bukti_pemetaan, sesi_pemetaan_aktif
            siswa_id = kon.execute(
                "SELECT siswa_id FROM sesi WHERE id = ?", (identitas,)
            ).fetchone()["siswa_id"]
            bukti = database.muat_bukti_siklus(kon, int(siswa_id))
            tampil_hasil = (
                sesi_pemetaan_aktif(bukti, identitas) is not None
                and identitas in {s.id for s in bukti_pemetaan(bukti)}
            )
            anchor = "#hasil-pemetaan" if tampil_hasil else ""
            return f"/sesi/{identitas}{anchor}"
        if set(data) - {"alasan"}:
            raise ValueError("Isian pembatalan tidak dikenal.")
        siswa_id = layanan.batalkan_sesi(kon, identitas, data.get("alasan", ""))
        sensor.update(sesi_id=identitas, kode='dibatalkan')
        return _tujuan_anak(principal, siswa_id, f"/anak/{siswa_id}?section=rencana", "sesi-dibatalkan")
    if aksi == 'pilot':
        from skill_pilot_service import jalankan
        return jalankan(kon, identitas, data)
    if aksi == "aksi":
        layanan.proses_aksi(kon, identitas, data)
        return _tujuan_anak(principal, identitas, f"/anak/{identitas}?section=rencana")
    sumber_sensor = kon.execute(
        "SELECT id FROM sesi WHERE siswa_id=? AND tujuan!='bebas' "
        "AND dikonfirmasi_guru IS NOT NULL AND dibatalkan IS NULL "
        "ORDER BY id DESC LIMIT 1", (identitas,),
    ).fetchone()
    if data:
        if set(data) != {'profil_parameter'}:
            raise GalatForm("Rencana dihitung ulang oleh server.")
        sesi_id, baru = layanan.mulai_dengan_variasi(kon, identitas, data['profil_parameter'])
    else:
        siswa = kon.execute('SELECT tingkat FROM siswa WHERE id=?', (identitas,)).fetchone()
        if siswa is None:
            raise ValueError('siswa tidak dikenal')
        if siswa['tingkat'] == '':
            sesi_id, baru = layanan.mulai_dengan_fondasi(kon, identitas)
        else:
            sesi_id, baru = layanan.buat_dari_rekomendasi(kon, identitas)
    if baru:
        sensor.update(sesi_id=sesi_id, kode='disiapkan')
        if sumber_sensor:
            sensor['sumber'] = sumber_sensor['id']
    return f"/sesi/{sesi_id}"


def tangani(penangan, jalur: str, halaman) -> None:
    """Tegakkan kepemilikan sebelum payload; commit sebelum redirect."""
    cocok = _POLA.fullmatch(jalur)
    if not cocok or cocok[3] not in _AKSI[cocok[1]]:
        return penangan._kirim(halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
    jenis, nomor, aksi = cocok.groups()
    identitas = int(nomor)
    guru = penangan._identitas()
    sensor = {}
    with database.buka() as kon:
        boleh = penangan._bisa_lihat_sesi if jenis == "sesi" else penangan._bisa_lihat_siswa
        if not guru or not boleh(kon, identitas):
            return penangan._kirim(halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
        try:
            _batasi_laju(penangan, guru[0])
            data = _baca_form(penangan)
            principal = penangan._principal()
            kon.execute("BEGIN IMMEDIATE")
            tujuan = _jalankan(kon, jenis, identitas, aksi, guru[0], data, sensor, principal)
        except layanan.KonfirmasiBelumLengkap as galat:
            kon.rollback()
            import session_http
            from teacher_pages import halaman_sesi_stitch

            return penangan._kirim_privat(halaman_sesi_stitch(
                kon, identitas, peran=guru[1], pengguna=guru[0],
                draf_koreksi=galat.draf, masalah_konfirmasi=galat.masalah,
                privat=True, **session_http.tampilan_v2(penangan, kon, identitas),
            ), 400)
        except (ValueError, GalatForm) as galat:
            kon.rollback()
            status = getattr(galat, "status", 409 if aksi in {"buat", "batalkan"} else 400)
            pesan = _pesan_pengguna(aksi, galat)
            return penangan._kirim(halaman("Permintaan belum dapat diproses", "<h1>Permintaan belum dapat diproses</h1>" + f"<p>{html.escape(pesan)}</p>"), status)
    if sensor:
        import sensor_http
        sensor_http.sesi(sensor['sesi_id'], sensor['kode'], pengguna=guru[0], peran=guru[1],
                         konfirmasi_id=sensor.get('konfirmasi_id'))
        if sensor.get('sumber'):
            sensor_http.sesi(sensor['sumber'], 'lanjutan_disiapkan', pengguna=guru[0], peran=guru[1])
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()
