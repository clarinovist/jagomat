"""Primitive recourse keluarga: preview, guard, isolasi, dan bundle hasil."""
from __future__ import annotations

import dataclasses
import datetime
import json
import shutil
import sqlite3
import threading

import pytest

import admin_backup
import admin_contracts as c
import admin_store
import admin_students
import ai_store
import assistant_schema
import assistant_store
import auth
import cek_gratis
import database
import family_deletion as hapus
import kontak_akun
import sessions
from test_admin_backup import _portable


ADMIN = "akun_" + "a" * 32
TARGET = "akun_" + "b" * 32
LAIN = "akun_" + "c" * 32
TOKEN = "T" * 48


def _akun(pengguna, peran, identitas, sandi, revisi=1):
    return {"pengguna": pengguna, "peran": peran, "id_akun": identitas,
            "revisi_auth": revisi, **auth.buat_hash(sandi)}


@pytest.fixture()
def penyimpanan(tmp_path):
    live = tmp_path / "live"
    live.mkdir()
    paths = {
        "belajar": live / "latihan.db", "auth": live / "sandi.json",
        "admin": live / "admin-control.db", "ai": live / "ai-control.db",
        "pendamping": live / "pendamping.db", "sesi": live / "sesi.json",
    }
    database.siapkan(paths["belajar"])
    admin_students.siapkan(paths["belajar"])
    admin_store.siapkan(paths["admin"], sekarang=1)
    ai_store.siapkan(paths["ai"], sekarang=1)
    _siapkan_pendamping_sebelum_drop(paths["pendamping"])
    paths["auth"].write_text(json.dumps({"akun": [
        _akun("admin-sintetis", "admin", ADMIN, "sandi-admin-sintetis", 2),
        _akun("keluarga-target", "guru", TARGET, "sandi-target-sintetis"),
        _akun("keluarga-lain", "guru", LAIN, "sandi-lain-sintetis"),
    ]}), encoding="utf-8")
    for path in paths.values():
        if path.exists():
            path.chmod(0o600)
    with database.buka(paths["belajar"]) as kon:
        target = database.tambah_siswa(kon, "Anak Target", "P3", pemilik="keluarga-target")
        lain = database.tambah_siswa(kon, "Anak Lain", "P3", pemilik="keluarga-lain")
        sesi_target = database.buat_sesi(kon, target, seed=31, jumlah_soal=1)
        database.buat_sesi(kon, target, seed=33, jumlah_soal=1)
        sesi_lain = database.buat_sesi(kon, lain, seed=32, jumlah_soal=1)
        baris = database.isi_sesi(kon, sesi_target)[0]
        jid = database.simpan_jawaban(kon, baris["sesi_soal_id"], jawaban=baris["kunci"], cara="cara sintetis")
        database.simpan_diagnosis(kon, jid, True, None, None, None, "")
        database.tandai_selesai(kon, sesi_target)
        database.konfirmasi_hasil(kon, sesi_target, "keluarga-target")
    principal_target = auth.autentikasi("keluarga-target", "sandi-target-sintetis", paths["auth"])
    sessions.buat_dari_principal(principal_target, path=paths["sesi"], path_akun=paths["auth"])
    with assistant_schema.buka(paths["pendamping"]) as kon:
        assistant_store.buat_chat(kon, TARGET, "aktif", sekarang=10)
    bundle = tmp_path / "backup"
    bundle.mkdir(mode=0o700)
    for jenis, nama in admin_backup.BERKAS_WAJIB.items():
        if jenis == "auth":
            shutil.copy2(paths[jenis], bundle / nama)
        else:
            _portable(paths[jenis], bundle / nama)
        (bundle / nama).chmod(0o600)
    admin_backup.buat_manifest(bundle, bundle_id="backup-recourse-001", cutoff=20)
    return paths, bundle, tmp_path / "hasil", target, lain, sesi_target, sesi_lain


def _siapkan_pendamping_sebelum_drop(path):
    """Keadaan produksi sebelum tahap C (skema v4 dengan tabel chat). `assistant_schema.siapkan` kini membangun lalu
    men-DROP semuanya; penghapusan keluarga tetap harus menghapus chat bila tabelnya ada (cadangan pra-DROP)."""
    with assistant_schema.buka(path) as kon:
        assistant_schema._bangun_skema_sebelum_drop(kon)


def _perintah(inv, *, verifikasi=True, sidik=None, operasi="operasi_hapus_keluarga_001"):
    return c.PerintahHapusKeluarga(
        operasi, ADMIN, 2, "family_data_delete", TARGET, 1, "guru",
        sidik or inv.sidik, "backup-recourse-001", verifikasi, TOKEN,
    )


def _jalankan(data, perintah):
    paths, bundle, hasil, *_ = data
    return hapus.jalankan(
        paths["belajar"], paths["auth"], paths["admin"], paths["ai"],
        paths["pendamping"], bundle=bundle, bundle_hasil=hasil,
        perintah=perintah, sekarang=30, path_sesi=paths["sesi"],
    )


def test_preview_agregat_dan_matriks_tanpa_isi_keluarga(penyimpanan):
    paths, _bundle, _hasil, *_ = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    assert (inv.jumlah_profil, inv.jumlah_sesi, inv.jumlah_sesi_berbukti) == (1, 2, 1)
    assert inv.jumlah_chat == 1 and len(inv.sidik) == 64
    teks = repr(inv)
    assert "Anak Target" not in teks and "cara sintetis" not in teks
    assert ("bukti belajar serta arsip pengiriman append-only", "anonimkan") in inv.matriks


def test_verifikasi_independen_dan_backup_exact_wajib(penyimpanan):
    paths, bundle, hasil, *_ = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    with pytest.raises(c.KontrakTidakSah, match="verifikasi independen"):
        _perintah(inv, verifikasi=False)
    # Defense in depth pada service tetap diuji, bukan hanya constructor typed.
    palsu = _perintah(inv)
    object.__setattr__(palsu, "verifikasi_independen", False)
    with pytest.raises(hapus.PenghapusanDitolak, match="verifikasi independen"):
        _jalankan(penyimpanan, palsu)
    with pytest.raises(hapus.PenghapusanDitolak, match="inventaris berubah"):
        _jalankan(penyimpanan, _perintah(inv, sidik="f" * 64))
    assert not hasil.exists()
    assert auth.cari_akun("keluarga-target", paths["auth"]) is not None


def test_bundle_hasil_menghapus_kontak_keluarga_target_dan_tidak_menyentuh_lain(penyimpanan):
    paths, _bundle, hasil, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        kontak_akun.simpan(kon, TARGET, "6281234567890", "2026-11-16T08:00:00")
        kontak_akun.simpan(kon, LAIN, "6285551234567", "2026-11-16T08:00:00")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert kontak_akun.ambil(kon, TARGET) is None
        assert kontak_akun.ambil(kon, LAIN)["wa"] == "6285551234567"
    # Live tidak tersentuh: bundle hasil hanya kandidat cutover.
    with database.buka(paths["belajar"]) as kon:
        assert kontak_akun.ambil(kon, TARGET)["wa"] == "6281234567890"


def test_bundle_hasil_tanpa_tabel_kontak_tetap_berhasil(penyimpanan):
    """Basis lama tanpa tabel kontak (belum migrasi aditif) tidak menggagalkan hapus."""
    paths, _bundle, hasil, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        kon.execute("DROP TABLE kontak_akun")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    selesai = _jalankan(penyimpanan, _perintah(inv))

    assert selesai.status == "succeeded"


MURID_TARGET = "akun_" + "e" * 32
MURID_LAIN = "akun_" + "f" * 32


def _tambah_akun_murid(path_auth, id_akun, siswa_id):
    raw = json.loads(path_auth.read_text(encoding="utf-8"))
    raw["akun"].append({
        "pengguna": "murid-%d" % siswa_id, "peran": "murid", "id_akun": id_akun,
        "siswa_id": siswa_id, "revisi_auth": 1, **auth.buat_hash("murid-sintetis"),
    })
    path_auth.write_text(json.dumps(raw), encoding="utf-8")


def test_bundle_hasil_menghapus_kontak_akun_murid_anak_target_saja(penyimpanan):
    paths, _bundle, hasil, target, lain, *_ = penyimpanan
    _tambah_akun_murid(paths["auth"], MURID_TARGET, target)
    _tambah_akun_murid(paths["auth"], MURID_LAIN, lain)
    with database.buka(paths["belajar"]) as kon:
        kontak_akun.simpan(kon, MURID_TARGET, "6281234567890", "2026-11-16T08:00:00")
        kontak_akun.simpan(kon, MURID_LAIN, "6285551234567", "2026-11-16T08:00:00")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert kontak_akun.ambil(kon, MURID_TARGET) is None
        assert kontak_akun.ambil(kon, MURID_LAIN)["wa"] == "6285551234567"
    # Live tidak tersentuh: bundle hasil hanya kandidat cutover.
    with database.buka(paths["belajar"]) as kon:
        assert kontak_akun.ambil(kon, MURID_TARGET)["wa"] == "6281234567890"


def _buat_cek(kon, id_akun, siswa_id, pemilik):
    import learning_profile

    learning_profile.simpan_kelas(kon, siswa_id, 4, revisi=0, pemilik=pemilik)
    return cek_gratis.mulai(kon, id_akun, siswa_id, pemilik, True, "2026-11-18T10:00:00", seed=3)["sesi_id"]


def test_bundle_hasil_menghapus_cek_gratis_keluarga_target_dan_tidak_menyentuh_lain(penyimpanan):
    paths, _bundle, hasil, target_sid, lain_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        sesi_cek_target = _buat_cek(kon, TARGET, target_sid, "keluarga-target")
        sesi_cek_lain = _buat_cek(kon, LAIN, lain_sid, "keluarga-lain")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert kon.execute("SELECT COUNT(*) FROM cek_gratis WHERE id_akun=? OR siswa_id=?",
                           (TARGET, target_sid)).fetchone()[0] == 0
        assert kon.execute("SELECT COUNT(*) FROM sesi WHERE id=?", (sesi_cek_target,)).fetchone()[0] == 0
        assert [tuple(r) for r in kon.execute("SELECT id_akun, siswa_id, sesi_id FROM cek_gratis")] == [
            (LAIN, lain_sid, sesi_cek_lain)]
        assert kon.execute("SELECT COUNT(*) FROM sesi WHERE id=?", (sesi_cek_lain,)).fetchone()[0] == 1
    # Live tidak tersentuh: bundle hasil hanya kandidat cutover.
    with database.buka(paths["belajar"]) as kon:
        assert kon.execute("SELECT COUNT(*) FROM cek_gratis").fetchone()[0] == 2


def test_bundle_hasil_tanpa_tabel_cek_gratis_tetap_berhasil(penyimpanan):
    """Basis lama tanpa tabel cek (belum migrasi aditif) tidak menggagalkan hapus."""
    paths, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        kon.execute("DROP TABLE cek_gratis")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    selesai = _jalankan(penyimpanan, _perintah(inv))

    assert selesai.status == "succeeded"


def test_bundle_hasil_memutus_data_aktif_menjaga_arsip_dan_isolasi(penyimpanan):
    paths, _bundle, hasil, target_sid, lain_sid, sesi_target, sesi_lain = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    sebelum_live = {k: p.read_bytes() for k, p in paths.items()}
    selesai = _jalankan(penyimpanan, _perintah(inv))
    replay = _jalankan(penyimpanan, _perintah(inv))
    assert selesai.status == "succeeded" and selesai.baru_dieksekusi
    assert replay.status == "succeeded" and not replay.baru_dieksekusi
    assert {k: p.read_bytes() for k, p in paths.items()} == sebelum_live
    assert selesai.sesi_dicabut == 1 and len(sessions.muat(paths["sesi"])) == 1

    bundle_hasil = hasil / "bundle"
    auth_hasil = bundle_hasil / "sandi.json"
    assert auth.cari_akun("keluarga-target", auth_hasil) is None
    tombstone = next(a for a in auth.muat_akun(auth_hasil) if a["id_akun"] == TARGET)
    assert tombstone["dinonaktifkan"] is True
    assert auth.autentikasi(tombstone["pengguna"], "sandi-target-sintetis", auth_hasil) is None
    assert auth.cari_akun("keluarga-lain", auth_hasil) is not None
    assert "keluarga-target" not in auth_hasil.read_text(encoding="utf-8")
    with database.buka(bundle_hasil / "latihan.db") as kon:
        target = kon.execute("SELECT nama,pemilik FROM siswa WHERE id=?", (target_sid,)).fetchone()
        lain = kon.execute("SELECT nama,pemilik FROM siswa WHERE id=?", (lain_sid,)).fetchone()
        assert target["nama"].startswith("Dihapus-") and target["pemilik"].startswith("keluarga_dihapus_")
        assert tuple(lain) == ("Anak Lain", "keluarga-lain")
        assert kon.execute("SELECT 1 FROM sesi WHERE id=?", (sesi_target,)).fetchone()
        assert kon.execute("SELECT COUNT(*) FROM sesi WHERE siswa_id=?", (target_sid,)).fetchone()[0] == 1
        assert kon.execute("SELECT 1 FROM sesi WHERE id=?", (sesi_lain,)).fetchone()
        assert kon.execute("SELECT COUNT(*) FROM konfirmasi_hasil WHERE sesi_id=?", (sesi_target,)).fetchone()[0] == 1
        assert kon.execute("SELECT COUNT(*) FROM snapshot_outcome so JOIN konfirmasi_hasil kh ON kh.id=so.konfirmasi_id WHERE kh.sesi_id=?", (sesi_target,)).fetchone()[0] == 1
        assert kon.execute("SELECT COUNT(*) FROM jawaban j JOIN sesi_soal ss ON ss.id=j.sesi_soal_id WHERE ss.sesi_id=?", (sesi_target,)).fetchone()[0] == 0
        assert kon.execute("PRAGMA foreign_key_check").fetchone() is None
    with assistant_schema.buka(bundle_hasil / "pendamping.db") as kon:
        assert kon.execute("SELECT COUNT(*) FROM chat WHERE account_id=?", (TARGET,)).fetchone()[0] == 0
    receipt_path = hasil / "receipt.json"
    receipt = json.loads(receipt_path.read_text())
    assert admin_backup.validasi_bundle(bundle_hasil).bundle_id == receipt["bundle_hasil_id"]
    assert hapus.cabut_sesi_setelah_cutover(
        paths["sesi"], target_id=TARGET, receipt_path=receipt_path) == 1
    assert sessions.muat(paths["sesi"]) == {}
    assert receipt["inventaris_sidik"] == inv.sidik
    assert "keluarga-target" not in json.dumps(receipt)


def test_dua_eksekutor_operation_id_sama_hanya_satu_baru(penyimpanan):
    paths, _bundle, _hasil, *_ = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    perintah = _perintah(inv)
    hasil = []
    galat = []
    def kerja():
        try:
            hasil.append(_jalankan(penyimpanan, perintah))
        except Exception as exc:  # pragma: no cover - dilaporkan assert
            galat.append(exc)
    threads = [threading.Thread(target=kerja) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
    assert not galat
    assert len(hasil) == 2
    assert sorted(x.baru_dieksekusi for x in hasil) == [False, True]


def test_state_berubah_setelah_preview_ditolak_tanpa_bundle(penyimpanan):
    paths, _bundle, hasil, *_ = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    auth.naikkan_revisi_auth(TARGET, paths["auth"])
    with pytest.raises(hapus.PenghapusanDitolak, match="inventaris berubah"):
        _jalankan(penyimpanan, _perintah(inv))
    assert not hasil.exists()


def test_penghalang_rekonsiliasi_hanya_pekerjaan_belum_selesai(penyimpanan):
    """Baris tagihan/ledger tidak menahan; tiap pekerjaan setengah jadi tetap menahan."""
    paths, bundle, *_ = penyimpanan
    ringkasan = admin_backup.validasi_bundle(bundle, bundle_id="backup-recourse-001")
    assert hapus._penghalang_rekonsiliasi(ringkasan) == ""
    tagihan_saja = dataclasses.replace(ringkasan, perlu_rekonsiliasi=True)
    assert hapus._penghalang_rekonsiliasi(tagihan_saja) == ""
    harapan = (
        ("operasi_admin_pending", 1, "operasi admin yang belum selesai"),
        ("operasi_admin_uncertain", 1, "operasi admin yang belum selesai"),
        ("operasi_kuota_pending", 1, "operasi kuota Pendamping yang belum selesai"),
        ("operasi_kuota_unknown", 1, "operasi kuota Pendamping yang belum selesai"),
        ("operasi_foto_pending", 1, "operasi foto yang belum selesai"),
        ("operasi_foto_unknown", 1, "operasi foto yang belum selesai"),
        ("operasi_registrasi_profil_pending", 1, "registrasi profil yang belum selesai"),
    )
    for medan, nilai, pesan in harapan:
        tersentuh = dataclasses.replace(tagihan_saja, **{medan: nilai})
        assert hapus._penghalang_rekonsiliasi(tersentuh) == pesan


def _palsukan_ringkasan(monkeypatch, **perubahan):
    """Bundle input dilaporkan dengan flag tertentu; validasi asli tetap dipakai untuk bundle hasil."""
    asli = admin_backup.validasi_bundle
    panggilan = []

    def palsu(bundle, *, bundle_id=None):
        hasil = asli(bundle, bundle_id=bundle_id)
        panggilan.append(bundle)
        return dataclasses.replace(hasil, **perubahan) if len(panggilan) == 1 else hasil

    monkeypatch.setattr(admin_backup, "validasi_bundle", palsu)


def test_bundle_dengan_tagihan_saja_tetap_boleh_dihapus(penyimpanan, monkeypatch):
    """Keadaan produksi: perlu_rekonsiliasi true karena baris invoice, bukan operasi menggantung."""
    paths, _bundle, hasil, *_ = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    _palsukan_ringkasan(monkeypatch, perlu_rekonsiliasi=True)
    keluaran = _jalankan(penyimpanan, _perintah(inv))
    assert keluaran.status == "succeeded"
    auth_hasil = hasil / "bundle" / "sandi.json"
    assert auth_hasil.is_file()
    # Login lama lepas, tombstone pseudonim tetap ada, akun lain tidak tersentuh.
    assert auth.cari_akun("keluarga-target", auth_hasil) is None
    assert next(a for a in auth.muat_akun(auth_hasil) if a["id_akun"] == TARGET)["dinonaktifkan"] is True
    assert auth.cari_akun("keluarga-lain", auth_hasil) is not None


def test_bundle_keluarga_dengan_pendaftaran_anak_ikut_dilepas(penyimpanan, tmp_path):
    """Anak yang daftar sendiri (mode anak) menyimpan intent + receipt publik + baris immutable.

    Login anak ikut dihapus, jadi ketiga pasangannya harus lepas bersamaan; kalau tidak,
    validasi bundle menolak seluruh hasil (bug yang ditemukan saat operasi produksi 15 Des).
    """
    import admin_registration as reg
    import lembaga_store

    paths, _bundle_lama, _hasil, target_sid, lain_sid, *_ = penyimpanan
    reg.migrasikan_profil_registrasi(paths["belajar"])
    with database.buka(paths["belajar"]) as kon:
        lid = lembaga_store.buat_lembaga(kon, nama="Jagomat Uji", pemilik="keluarga-target")
    reg.daftar_dengan_profil(
        paths["admin"], paths["auth"], paths["belajar"],
        operasi_id="registrasi_anak_uji", alias="raka-uji", sandi="sandi-anak-sintetis",
        token_form="x" * 64, sekarang=1800000000, nama_anak="Raka Uji", kelas_sekolah=4,
        wa="6281234567890", mode_anak=reg.ModeAnak(lembaga_id=lid, setuju=True, pin=None),
    )
    with database.buka(paths["belajar"]) as kon:
        anak_baru = kon.execute("SELECT id FROM siswa WHERE pemilik=?", ("keluarga-target",)).fetchall()
        assert len(anak_baru) == 2
        assert kon.execute("SELECT COUNT(*) FROM registrasi_profil_anak").fetchone()[0] == 1

    bundle = tmp_path / "bundle-anak"
    bundle.mkdir(mode=0o700)
    for jenis, nama in admin_backup.BERKAS_WAJIB.items():
        if jenis == "auth":
            shutil.copy2(paths["auth"], bundle / nama)
        else:
            _portable(paths[jenis], bundle / nama)
        (bundle / nama).chmod(0o600)
    admin_backup.buat_manifest(bundle, bundle_id="backup-anak-002", cutoff=2)

    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    perintah = c.PerintahHapusKeluarga(
        "operasi_hapus_anak_001", ADMIN, 2, "family_data_delete", TARGET,
        inv.target_revisi, "guru", inv.sidik, "backup-anak-002", True, TOKEN,
    )
    keluaran = hapus.jalankan(
        paths["belajar"], paths["auth"], paths["admin"], paths["ai"], paths["pendamping"],
        bundle=bundle, bundle_hasil=tmp_path / "hasil-anak", perintah=perintah,
        sekarang=5, path_sesi=paths["sesi"],
    )
    assert keluaran.status == "succeeded"

    hasil_bundle = tmp_path / "hasil-anak" / "bundle"
    data = json.loads((hasil_bundle / "sandi.json").read_text(encoding="utf-8"))
    assert "registrasi_anak_uji" not in (data.get("registrasi_profil") or {})
    assert "registrasi_anak_uji" not in (data.get("operasi_registrasi") or {})
    assert auth.cari_akun("raka-uji", hasil_bundle / "sandi.json") is None
    assert auth.cari_akun("keluarga-lain", hasil_bundle / "sandi.json") is not None

    with database.buka(hasil_bundle / "latihan.db") as kon:
        assert kon.execute("SELECT COUNT(*) FROM registrasi_profil_anak").fetchone()[0] == 0
        reg.validasi_schema_profil(kon)
        sisa = kon.execute("SELECT id FROM siswa WHERE pemilik LIKE 'keluarga_dihapus_%'").fetchall()
        assert len(sisa) == 2
    # Trigger immutability harus hidup lagi setelah dilepas sementara: buktikan dengan baris uji.
    with sqlite3.connect(hasil_bundle / "latihan.db") as kon:
        kon.execute(
            "INSERT INTO registrasi_profil_anak (operasi_id, akun_id, siswa_id, sidik_perintah, "
            "profil_sidik, dibuat) VALUES ('uji_tolak','akun_uji',999,?,?,0)", ("a" * 64, "b" * 64))
        with pytest.raises(sqlite3.DatabaseError, match="immutable"):
            kon.execute("DELETE FROM registrasi_profil_anak WHERE operasi_id='uji_tolak'")
        kon.rollback()

    receipt = json.loads((tmp_path / "hasil-anak" / "receipt.json").read_text())
    assert receipt["registrasi_anak_dihapus"] == {"intent": 1, "baris_db": 1}
    # Inilah pemeriksaan yang dulu menolak: bundle hasil wajib lolos validasi penuh.
    assert admin_backup.validasi_bundle(hasil_bundle).bundle_id == receipt["bundle_hasil_id"]


def test_bundle_dengan_operasi_admin_menggantung_tetap_ditolak(penyimpanan, monkeypatch):
    paths, _bundle, hasil, *_ = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    _palsukan_ringkasan(monkeypatch, perlu_rekonsiliasi=True, operasi_admin_pending=1)
    with pytest.raises(hapus.PenghapusanDitolak, match="operasi admin yang belum selesai"):
        _jalankan(penyimpanan, _perintah(inv))
    assert not hasil.exists()


def test_bundle_dengan_registrasi_profil_menggantung_tetap_ditolak(penyimpanan, monkeypatch):
    paths, _bundle, hasil, *_ = penyimpanan
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    _palsukan_ringkasan(monkeypatch, perlu_rekonsiliasi=True, operasi_registrasi_profil_pending=1)
    with pytest.raises(hapus.PenghapusanDitolak, match="registrasi profil yang belum selesai"):
        _jalankan(penyimpanan, _perintah(inv))
    assert not hasil.exists()


def _buat_lomba(kon, siswa_id, seed):
    import contest_assignment_store
    import contest_store

    contest_assignment_store.atur(kon, siswa_id, aktif=True, target_harian=3, tampil_hitung_mundur=False, durasi_latihan_detik=None, durasi_simulasi_detik=None,
                                  tanggal_lomba=datetime.date(2026, 12, 12), nama_lomba=None, sekarang=1_800_000_000, oleh="guru-sintetis")
    sesi = contest_store.mulai_atau_lanjut(kon, siswa_id, 1_800_000_000, seed=seed)
    contest_store.simpan_jawaban(kon, siswa_id, sesi.id, 1, "A", 1_800_000_010)
    return sesi.id


def _hitung_lomba(kon, siswa_ids):
    penampung = ",".join("?" * len(siswa_ids))
    return tuple(kon.execute(sql % penampung, tuple(siswa_ids)).fetchone()[0] for sql in (
        "SELECT COUNT(*) FROM lomba_sesi WHERE siswa_id IN (%s)",
        "SELECT COUNT(*) FROM lomba_soal WHERE sesi_id IN (SELECT id FROM lomba_sesi WHERE siswa_id IN (%s))",
        "SELECT COUNT(*) FROM lomba_jawaban WHERE sesi_id IN (SELECT id FROM lomba_sesi WHERE siswa_id IN (%s))",
        "SELECT COUNT(*) FROM lomba_penugasan WHERE siswa_id IN (%s)"))


def test_bundle_hasil_menghapus_data_latihan_lomba_anak_target_dan_tidak_menyentuh_lain(penyimpanan):
    paths, _bundle, hasil, target_sid, lain_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        _buat_lomba(kon, target_sid, seed=1)
        _buat_lomba(kon, lain_sid, seed=2)
        sebelum_lain = _hitung_lomba(kon, [lain_sid])
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert _hitung_lomba(kon, [target_sid]) == (0, 0, 0, 0)
        assert _hitung_lomba(kon, [lain_sid]) == sebelum_lain and sebelum_lain == (1, 10, 1, 1)
    # Live tidak tersentuh: bundle hasil hanya kandidat cutover.
    with database.buka(paths["belajar"]) as kon:
        assert _hitung_lomba(kon, [target_sid]) == (1, 10, 1, 1)


def test_bundle_hasil_menghapus_akses_lomba_manual_anak_target_dan_tidak_menyentuh_lain(penyimpanan):
    import lomba_akses_manual

    paths, _bundle, hasil, target_sid, lain_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        kon.execute("UPDATE lomba_event SET tanggal=NULL WHERE id='corexis_l1_matematika'")
        kon.commit()
        for sid in (target_sid, lain_sid):
            lomba_akses_manual.beri(kon, sid, "corexis_l1_matematika", "Alasan sintetis", "admin_uji", "2026-12-01T03:00:00")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert [b[0] for b in kon.execute("SELECT siswa_id FROM lomba_akses_manual")] == [lain_sid]


def _hitung_hasil_resmi(kon, siswa_ids):
    penampung = ",".join("?" * len(siswa_ids))
    return kon.execute("SELECT COUNT(*) FROM lomba_hasil_resmi WHERE siswa_id IN (%s)" % penampung,
                       tuple(siswa_ids)).fetchone()[0]


def test_bundle_hasil_menghapus_hasil_resmi_lomba_anak_target_dan_tidak_menyentuh_lain(penyimpanan):
    import lomba_hasil_resmi

    paths, _bundle, hasil, target_sid, lain_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        lomba_hasil_resmi.catat(kon, "corexis_l1_matematika", target_sid, "emas", "Sintetis", "guru-sintetis", 1_800_000_000)
        lomba_hasil_resmi.catat(kon, "corexis_l1_matematika", lain_sid, "perak", None, "guru-sintetis", 1_800_000_000)
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert _hitung_hasil_resmi(kon, [target_sid]) == 0
        assert _hitung_hasil_resmi(kon, [lain_sid]) == 1
    # Live tidak tersentuh: bundle hasil hanya kandidat cutover.
    with database.buka(paths["belajar"]) as kon:
        assert _hitung_hasil_resmi(kon, [target_sid]) == 1


def _hitung_ragu_lomba(kon, siswa_id):
    import contest_ragu

    if not contest_ragu.ada(kon):
        return 0
    return kon.execute("SELECT COUNT(*) FROM lomba_ragu r JOIN lomba_sesi s ON s.id = r.sesi_id "
                       "WHERE s.siswa_id = ?", (siswa_id,)).fetchone()[0]


def test_bundle_hasil_menghapus_tanda_ragu_lomba_anak_target_dan_tidak_menyentuh_lain(penyimpanan):
    import contest_ragu

    paths, _bundle, hasil, target_sid, lain_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        sesi_target = _buat_lomba(kon, target_sid, seed=1)
        sesi_lain = _buat_lomba(kon, lain_sid, seed=2)
        contest_ragu.atur_ragu(kon, target_sid, sesi_target, 1, True, 1_800_000_020)
        contest_ragu.atur_ragu(kon, lain_sid, sesi_lain, 1, True, 1_800_000_020)
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert _hitung_ragu_lomba(kon, target_sid) == 0
        assert _hitung_ragu_lomba(kon, lain_sid) == 1
    with database.buka(paths["belajar"]) as kon:
        assert _hitung_ragu_lomba(kon, target_sid) == 1


def _hitung_fokus_lomba(kon, siswa_id):
    import contest_fokus

    if not contest_fokus.ada(kon):
        return 0
    return kon.execute("SELECT COUNT(*) FROM lomba_sesi_fokus f JOIN lomba_sesi s ON s.id = f.sesi_id "
                       "WHERE s.siswa_id = ?", (siswa_id,)).fetchone()[0]


def test_bundle_hasil_menghapus_tanda_fokus_lomba_anak_target_dan_tidak_menyentuh_lain(penyimpanan):
    import contest_fokus

    paths, _bundle, hasil, target_sid, lain_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        sesi_target = _buat_lomba(kon, target_sid, seed=1)
        sesi_lain = _buat_lomba(kon, lain_sid, seed=2)
        contest_fokus.tandai(kon, sesi_target, 1_800_000_020)
        contest_fokus.tandai(kon, sesi_lain, 1_800_000_020)
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert _hitung_fokus_lomba(kon, target_sid) == 0
        assert _hitung_fokus_lomba(kon, lain_sid) == 1
    with database.buka(paths["belajar"]) as kon:
        assert _hitung_fokus_lomba(kon, target_sid) == 1


def _hitung_belajar_lomba(kon, siswa_id):
    import contest_belajar_selesai

    return len(contest_belajar_selesai.sudah(kon, siswa_id, "event-uji"))


def test_bundle_hasil_menghapus_tanda_sudah_belajar_anak_target_dan_tidak_menyentuh_lain(penyimpanan):
    import contest_belajar_selesai

    paths, _bundle, hasil, target_sid, lain_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        contest_belajar_selesai.tandai(kon, target_sid, "event-uji", "bil_a", 1_800_000_020)
        contest_belajar_selesai.tandai(kon, lain_sid, "event-uji", "bil_a", 1_800_000_020)
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert _hitung_belajar_lomba(kon, target_sid) == 0
        assert _hitung_belajar_lomba(kon, lain_sid) == 1
    with database.buka(paths["belajar"]) as kon:
        assert _hitung_belajar_lomba(kon, target_sid) == 1


def test_bundle_hasil_tanpa_tabel_latihan_lomba_tetap_berhasil(penyimpanan):
    """Basis lama tanpa tabel lomba (belum migrasi aditif) tidak menggagalkan hapus."""
    paths, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        for tabel in ("lomba_jawaban", "lomba_soal", "lomba_sesi", "lomba_penugasan"):
            kon.execute(f"DROP TABLE {tabel}")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    selesai = _jalankan(penyimpanan, _perintah(inv))

    assert selesai.status == "succeeded"


def test_bundle_hasil_tanpa_tabel_penugasan_lomba_tetap_menghapus_data_sesi(penyimpanan):
    """Basis tanpa `lomba_penugasan` (hanya tiga tabel lomba lama) tetap menghapus sesi anak target."""
    paths, _bundle, hasil, target_sid, *_ = penyimpanan
    with database.buka(paths["belajar"]) as kon:
        _buat_lomba(kon, target_sid, seed=1)
        kon.execute("DROP TABLE lomba_penugasan")
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    selesai = _jalankan(penyimpanan, _perintah(inv))

    assert selesai.status == "succeeded"
    with database.buka(hasil / "bundle" / "latihan.db") as kon:
        assert kon.execute("SELECT COUNT(*) FROM lomba_sesi WHERE siswa_id=?", (target_sid,)).fetchone()[0] == 0


PENDAMPING_TABEL = (
    "tinjauan_usulan", "usulan_latihan", "operasi", "pesan", "chat", "memori",
    "preferensi_memori", "persetujuan_konteks", "persetujuan", "migrasi_pendamping",
)


def _hapus_tabel_pendamping(path):
    """Keadaan setelah tabel Pendamping dihapus; berkasnya tetap ada."""
    with sqlite3.connect(path) as kon:
        kon.execute("PRAGMA foreign_keys = OFF")
        for tabel in PENDAMPING_TABEL:
            kon.execute(f"DROP TABLE IF EXISTS {tabel}")


def _tabel_pendamping_tersisa(path):
    with sqlite3.connect(path) as kon:
        return [r[0] for r in kon.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN (%s)"
            % ",".join("?" * len(PENDAMPING_TABEL)), PENDAMPING_TABEL)]


def test_preview_dan_ubah_pendamping_tanpa_tabel_tidak_gagal_dan_tidak_membuat_ulang_tabel(penyimpanan):
    """Setelah tabel Pendamping di-drop, kedua titik sentuh (preview dan penghapusan) tidak galat dan tidak
    membuat ulang tabelnya. Jalur bundle penuh tidak diuji di sini: validator backup masih menuntut tabel itu."""
    paths, *_ = penyimpanan
    _hapus_tabel_pendamping(paths["pendamping"])

    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)
    hapus._ubah_pendamping(paths["pendamping"], TARGET)

    assert inv.jumlah_chat == 0
    assert _tabel_pendamping_tersisa(paths["pendamping"]) == []


def test_preview_tanpa_berkas_pendamping_tidak_membuat_berkas_baru(penyimpanan):
    paths, *_ = penyimpanan
    paths["pendamping"].unlink()

    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    assert inv.jumlah_chat == 0
    assert not paths["pendamping"].exists()
