"""Tahan/buka akses (scripts/tahan_akses.py): berkas Caddy dan cron sintetis di tmp, perintah sistem palsu, tanpa jaringan."""
import importlib.util
import json
import os
from pathlib import Path

import pytest

SKRIP = Path(__file__).resolve().parents[2] / "scripts" / "tahan_akses.py"
spec = importlib.util.spec_from_file_location("tahan_akses", SKRIP)
ta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ta)

CADDY_ASLI = "jagomat.id {\n\tencode gzip\n\treverse_proxy 127.0.0.1:8724\n}\n"
CRON_A = "17 20 * * * root docker exec osn-mesin python /app/assistant_maintenance.py >/dev/null 2>&1\n"
CRON_B = "*/10 * * * * root docker exec osn-mesin python rekonsiliasi_langganan.py\n"
CRON_C = "43 20 * * * root docker exec osn-mesin python /app/cek_retensi.py\n"


class Sistem:
    """Perintah sistem palsu: mencatat panggilan, hasilnya bisa diatur per tes."""

    def __init__(self, validate=0, reload_=0, ss="", state_awal="running|true", stop_efektif=True, ada=True, galat=None):
        self.galat = galat or {}
        self.validate, self.reload_, self.ss = validate, reload_, ss
        self.state, self.stop_efektif, self.ada = state_awal, stop_efektif, ada
        self.panggilan = []

    def __call__(self, argv):
        self.panggilan.append(list(argv))
        for awalan, kesalahan in self.galat.items():
            if tuple(argv[:len(awalan)]) == awalan:
                raise kesalahan
        if argv[0] == "caddy":
            return (self.validate, "", "")
        if argv[:2] == ["systemctl", "reload"]:
            return (self.reload_, "", "")
        if argv[0] == "ss":
            return (0, self.ss, "")
        if argv[:2] == ["docker", "inspect"]:
            if not self.ada:
                return (1, "", "Error: No such object: osn-mesin")
            return (0, self.state + "\n", "")
        if argv[:2] == ["docker", "stop"]:
            if self.stop_efektif:
                self.state = "exited|false"
            return (0, "", "")
        raise AssertionError(argv)

    def hitung(self, *awal):
        return sum(1 for p in self.panggilan if p[:len(awal)] == list(awal))


@pytest.fixture
def lingkungan(tmp_path):
    caddy = tmp_path / "etc" / "Caddyfile"
    caddy.parent.mkdir()
    caddy.write_text(CADDY_ASLI)
    caddy.chmod(0o644)
    crons = []
    for nama, isi in (("osn-pendamping-retensi", CRON_A), ("osn-rekonsiliasi-langganan", CRON_B), ("osn-cek-retensi", CRON_C)):
        p = tmp_path / "etc" / nama
        p.write_text(isi)
        p.chmod(0o644)
        crons.append(p)
    root = tmp_path / "kit"
    root.mkdir()
    return root, caddy, tuple(crons)


def _jalan(aksi, lingkungan, sistem, *, terapkan=True, uid_kit=None):
    root, caddy, crons = lingkungan
    keluar = []
    kode = ta.jalankan(aksi, root, terapkan, caddy=caddy, crons=crons, runner=sistem, tidur=lambda s: None, lapor=keluar.append,
                       uid_kit=os.getuid() if uid_kit is None else uid_kit)
    return kode, "\n".join(keluar)


def _isi(lingkungan):
    _, caddy, crons = lingkungan
    return {p.name: p.read_text() for p in (caddy, *crons)}


def test_dry_run_bawaan_tidak_menulis_apa_pun_dan_hanya_memvalidasi_salinan(lingkungan):
    sebelum = _isi(lingkungan)
    sistem = Sistem()
    kode, log = _jalan("tahan", lingkungan, sistem, terapkan=False)
    assert kode == 0 and "DRY-RUN" in log
    assert _isi(lingkungan) == sebelum
    assert not (lingkungan[0] / "akses").exists()
    assert sistem.hitung("systemctl") == 0 and sistem.hitung("docker", "stop") == 0
    assert sistem.hitung("caddy", "validate") == 1
    assert str(lingkungan[1]) not in " ".join(sistem.panggilan[0])  # yang divalidasi salinan tertahan, bukan Caddyfile live


def test_tahan_mengganti_proxy_dengan_503_mengosongkan_cron_dan_menghentikan_container_tanpa_bundle(lingkungan):
    root, caddy, crons = lingkungan
    sistem = Sistem()
    kode, log = _jalan("tahan", lingkungan, sistem)
    assert kode == 0 and "TERTAHAN" in log
    assert "reverse_proxy" not in caddy.read_text() and ta.HOLD in caddy.read_text() and "encode gzip" in caddy.read_text()
    assert all(c.read_text() == ta.CRON_TAHAN for c in crons)
    assert sistem.hitung("systemctl", "reload", "caddy") == 1 and sistem.hitung("docker", "stop") == 1
    assert not (root / "bundle").exists() and not (root / "backup.json").exists()
    state = json.loads((root / "akses" / "state.json").read_text())
    assert state["status"] == "tertahan"
    siklus = root / "akses" / state["siklus"]
    assert (siklus / "sebelum-0").read_text() == CADDY_ASLI
    assert (siklus / "sebelum-1").read_text() == CRON_A


def test_mode_dan_pemilik_berkas_dipertahankan_setelah_tahan_dan_buka(lingkungan):
    _, caddy, crons = lingkungan
    crons[0].chmod(0o640)
    _jalan("tahan", lingkungan, Sistem())
    assert caddy.stat().st_mode & 0o777 == 0o644 and crons[0].stat().st_mode & 0o777 == 0o640
    _jalan("buka", lingkungan, Sistem())
    assert caddy.stat().st_mode & 0o777 == 0o644 and crons[0].stat().st_mode & 0o777 == 0o640


@pytest.mark.parametrize("teks", ["jagomat.id {\n}\n", CADDY_ASLI + CADDY_ASLI, CADDY_ASLI.replace("jagomat.id", "lain.test")])
def test_caddy_tidak_sesuai_pola_ditolak_tanpa_menulis(lingkungan, teks):
    lingkungan[1].write_text(teks)
    sebelum = _isi(lingkungan)
    kode, log = _jalan("tahan", lingkungan, Sistem())
    assert kode == 1 and "caddy_tidak_sesuai_pola_terbuka" in log
    assert _isi(lingkungan) == sebelum and not (lingkungan[0] / "akses").exists()


def test_caddy_validate_gagal_menolak_sebelum_menulis(lingkungan):
    sebelum = _isi(lingkungan)
    sistem = Sistem(validate=1)
    kode, log = _jalan("tahan", lingkungan, sistem)
    assert kode == 1 and "caddy_validate_gagal" in log
    assert _isi(lingkungan) == sebelum and sistem.hitung("systemctl") == 0 and not (lingkungan[0] / "akses").exists()


def test_koneksi_masih_ada_gagal_lalu_ulangan_idempoten_selesai_tanpa_siklus_baru(lingkungan):
    root, _, _ = lingkungan
    kode, log = _jalan("tahan", lingkungan, Sistem(ss="ESTAB 127.0.0.1:8724\n"))
    assert kode == 2 and "koneksi_ke_app_masih_ada" in log
    sistem = Sistem()
    kode2, _ = _jalan("tahan", lingkungan, sistem)
    assert kode2 == 0 and sistem.hitung("systemctl", "reload", "caddy") == 1  # berkas sudah tertahan: tidak ditulis ulang, reload tetap
    assert len(list((root / "akses").glob("siklus-*"))) == 1 and sistem.hitung("docker", "stop") == 1


def test_container_tidak_berhenti_setelah_stop_gagal(lingkungan):
    kode, log = _jalan("tahan", lingkungan, Sistem(stop_efektif=False))
    assert kode == 2 and "kontainer_belum_berhenti" in log


def test_container_tidak_ada_diterima_tanpa_stop(lingkungan):
    sistem = Sistem(ada=False)
    assert _jalan("tahan", lingkungan, sistem)[0] == 0 and sistem.hitung("docker", "stop") == 0


def test_container_tidak_ada_dikenali_pada_pesan_docker_huruf_kecil(lingkungan):
    # Docker 29 (VPS 3 Des 2026) menulis "Error: no such object: <nama>".
    class Docker29(Sistem):
        def __call__(self, argv):
            if argv[:2] == ["docker", "inspect"]:
                self.panggilan.append(list(argv))
                return (1, "", "Error: no such object: osn-mesin")
            return super().__call__(argv)

    sistem = Docker29(ada=False)
    assert _jalan("tahan", lingkungan, sistem)[0] == 0 and sistem.hitung("docker", "stop") == 0


def test_status_container_tidak_pasti_gagal(lingkungan):
    class Rusak(Sistem):
        def __call__(self, argv):
            if argv[:2] == ["docker", "inspect"]:
                return (1, "", "Cannot connect to the Docker daemon")
            return super().__call__(argv)

    kode, log = _jalan("tahan", lingkungan, Rusak())
    assert kode == 2 and "status_kontainer_tidak_pasti" in log


def test_buka_memulihkan_persis_seperti_sebelum_tahan_tanpa_menjalankan_container(lingkungan):
    asli = _isi(lingkungan)
    _jalan("tahan", lingkungan, Sistem())
    sistem = Sistem()
    kode, log = _jalan("buka", lingkungan, sistem)
    assert kode == 0 and "TERBUKA" in log and _isi(lingkungan) == asli
    assert sistem.hitung("systemctl", "reload", "caddy") == 1 and sistem.hitung("docker") == 0
    sistem2 = Sistem()
    kode2, log2 = _jalan("buka", lingkungan, sistem2)
    assert kode2 == 0 and "idempoten" in log2 and sistem2.panggilan == []


def test_buka_menolak_bila_berkas_berubah_di_luar_skrip(lingkungan):
    _jalan("tahan", lingkungan, Sistem())
    lingkungan[1].write_text(lingkungan[1].read_text() + "\n# diubah operator\n")
    sebelum = _isi(lingkungan)
    kode, log = _jalan("buka", lingkungan, Sistem())
    assert kode == 1 and "berubah_di_luar_skrip_Caddyfile" in log and _isi(lingkungan) == sebelum


def test_tahan_ulang_menolak_bila_berkas_berubah_di_luar_skrip(lingkungan):
    _jalan("tahan", lingkungan, Sistem())
    lingkungan[2][0].write_text("# diubah operator\n")
    kode, log = _jalan("tahan", lingkungan, Sistem())
    assert kode == 1 and "konfigurasi_berubah_sejak_tahan" in log


def test_buka_menolak_bila_salinan_sebelum_rusak(lingkungan):
    root, _, _ = lingkungan
    _jalan("tahan", lingkungan, Sistem())
    siklus = next((root / "akses").glob("siklus-*"))
    (siklus / "sebelum-0").write_text("rusak")
    sebelum = _isi(lingkungan)
    kode, log = _jalan("buka", lingkungan, Sistem())
    assert kode == 1 and "salinan_sebelum_rusak" in log and _isi(lingkungan) == sebelum


def test_buka_tanpa_state_ditolak(lingkungan):
    kode, log = _jalan("buka", lingkungan, Sistem())
    assert kode == 1 and "tidak_ada_state_tahan" in log


def test_reload_gagal_lalu_buka_tetap_bisa_memulihkan(lingkungan):
    asli = _isi(lingkungan)
    kode, log = _jalan("tahan", lingkungan, Sistem(reload_=1))
    assert kode == 2 and "caddy_reload_gagal" in log
    assert _jalan("buka", lingkungan, Sistem())[0] == 0 and _isi(lingkungan) == asli


def test_gagal_menulis_caddy_setelah_cron_lalu_tahan_ulang_menyelesaikan_dan_buka_memulihkan(lingkungan, monkeypatch):
    _, caddy, crons = lingkungan
    asli = _isi(lingkungan)
    nyata = ta.tulis_atomik

    def tulis_gagal_di_caddy(target, isi, info):
        if target == caddy:
            raise OSError("disk penuh sintetis")
        return nyata(target, isi, info)

    monkeypatch.setattr(ta, "tulis_atomik", tulis_gagal_di_caddy)
    kode, log = _jalan("tahan", lingkungan, Sistem())
    assert kode == 2 and "OSError" in log
    assert all(c.read_text() == ta.CRON_TAHAN for c in crons) and caddy.read_text() == CADDY_ASLI
    monkeypatch.setattr(ta, "tulis_atomik", nyata)
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0 and ta.HOLD in caddy.read_text()
    assert _jalan("buka", lingkungan, Sistem())[0] == 0 and _isi(lingkungan) == asli


def test_hasil_pulih_yang_hash_nya_tidak_cocok_dilaporkan_gagal(lingkungan, monkeypatch):
    _jalan("tahan", lingkungan, Sistem())
    nyata = ta.tulis_atomik
    monkeypatch.setattr(ta, "tulis_atomik", lambda target, isi, info: nyata(target, isi + b"#rusak\n", info))
    sistem = Sistem()
    kode, log = _jalan("buka", lingkungan, sistem)
    assert kode == 2 and "hash_setelah_pulih_tidak_cocok" in log and sistem.hitung("systemctl") == 0


def test_siklus_kedua_setelah_buka_membuat_salinan_baru(lingkungan):
    root, _, _ = lingkungan
    _jalan("tahan", lingkungan, Sistem())
    _jalan("buka", lingkungan, Sistem())
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    assert sorted(p.name for p in (root / "akses").glob("siklus-*")) == ["siklus-1", "siklus-2"]


def test_log_tidak_memuat_isi_konfigurasi(lingkungan):
    _, log1 = _jalan("tahan", lingkungan, Sistem())
    _, log2 = _jalan("buka", lingkungan, Sistem())
    for log in (log1, log2):
        assert "reverse_proxy" not in log and "assistant_maintenance" not in log


TIMEOUT = lambda nama: ta.Ditolak("perintah_tidak_menjawab_" + nama)  # noqa: E731
HILANG = lambda nama: ta.Ditolak("perintah_tidak_tersedia_" + nama)  # noqa: E731


@pytest.mark.parametrize("awalan,kesalahan", [
    (("systemctl",), TIMEOUT("systemctl")), (("systemctl",), HILANG("systemctl")),
    (("ss",), TIMEOUT("ss")), (("docker", "inspect"), TIMEOUT("docker")), (("docker", "inspect"), HILANG("docker"))])
def test_galat_perintah_setelah_berkas_ditulis_jadi_gagal_exit_2_dengan_petunjuk_buka(lingkungan, awalan, kesalahan):
    root, caddy, crons = lingkungan
    kode, log = _jalan("tahan", lingkungan, Sistem(galat={awalan: kesalahan}))
    assert kode == 2 and "GAGAL" in log and "DITOLAK" not in log and ta.PESAN_SEBAGIAN in log
    assert ta.HOLD in caddy.read_text()  # berkas live memang sudah ditulis
    kode2, _ = _jalan("buka", lingkungan, Sistem())
    assert kode2 == 0 and caddy.read_text() == CADDY_ASLI


def test_timeout_docker_stop_setelah_tulis_jadi_gagal(lingkungan):
    kode, log = _jalan("tahan", lingkungan, Sistem(galat={("docker", "stop"): TIMEOUT("docker")}))
    assert kode == 2 and ta.PESAN_SEBAGIAN in log and "DITOLAK" not in log


@pytest.mark.parametrize("kesalahan", [TIMEOUT("systemctl"), HILANG("systemctl")])
def test_galat_perintah_saat_buka_setelah_berkas_ditulis_jadi_gagal_dan_state_belum_terbuka(lingkungan, kesalahan):
    root, caddy, _ = lingkungan
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    kode, log = _jalan("buka", lingkungan, Sistem(galat={("systemctl",): kesalahan}))
    assert kode == 2 and ta.PESAN_SEBAGIAN in log and "DITOLAK" not in log
    assert caddy.read_text() == CADDY_ASLI  # sudah dipulihkan, reload yang gagal
    assert json.loads((root / "akses" / "state.json").read_text())["status"] == "tertahan"
    assert _jalan("buka", lingkungan, Sistem())[0] == 0


def test_timeout_validate_sebelum_menulis_tetap_ditolak_exit_1_tanpa_perubahan(lingkungan):
    sebelum = _isi(lingkungan)
    kode, log = _jalan("tahan", lingkungan, Sistem(galat={("caddy",): TIMEOUT("caddy")}))
    assert kode == 1 and "DITOLAK" in log and _isi(lingkungan) == sebelum


def test_ketiga_cron_termasuk_cek_retensi_ikut_ditahan_dan_dikembalikan(lingkungan):
    _, _, crons = lingkungan
    assert [c.name for c in crons][-1] == "osn-cek-retensi"
    assert "osn-cek-retensi" in [c.name for c in ta.CRONS]
    _jalan("tahan", lingkungan, Sistem())
    assert all(c.read_text() == ta.CRON_TAHAN for c in crons)
    _jalan("buka", lingkungan, Sistem())
    assert crons[2].read_text() == CRON_C


# ---- kepemilikan kit (root menyalin dari kit ke /etc) ----

@pytest.mark.parametrize("aksi", ["tahan", "buka"])
@pytest.mark.parametrize("mode", [0o775, 0o757, 0o777])
def test_folder_kit_bisa_ditulis_group_atau_other_ditolak_tanpa_menulis(lingkungan, aksi, mode):
    root, _, _ = lingkungan
    if aksi == "buka":
        assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    root.chmod(mode)
    sebelum = _isi(lingkungan)
    sistem = Sistem()
    kode, log = _jalan(aksi, lingkungan, sistem)
    assert kode == 1 and "kit_tidak_aman" in log and _isi(lingkungan) == sebelum and not sistem.panggilan


def test_folder_akses_bisa_ditulis_orang_lain_ditolak(lingkungan):
    root, _, _ = lingkungan
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    (root / "akses").chmod(0o777)
    for aksi in ("tahan", "buka"):
        kode, log = _jalan(aksi, lingkungan, Sistem())
        assert kode == 1 and "akses_tidak_aman" in log


def test_pemilik_kit_bukan_uid_yang_diharapkan_ditolak(lingkungan):
    sebelum = _isi(lingkungan)
    sistem = Sistem()
    kode, log = _jalan("tahan", lingkungan, sistem, uid_kit=os.getuid() + 1)
    assert kode == 1 and "kit_tidak_aman" in log and _isi(lingkungan) == sebelum and not sistem.panggilan


def test_salinan_atau_state_yang_bisa_ditulis_orang_lain_ditolak_saat_buka(lingkungan):
    root, caddy, _ = lingkungan
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    state = json.loads((root / "akses" / "state.json").read_text())
    salinan = root / "akses" / state["siklus"] / state["sebelum"][str(caddy)]["salinan"]
    salinan.chmod(0o666)
    kode, log = _jalan("buka", lingkungan, Sistem())
    assert kode == 1 and "salinan_sebelum_tidak_aman" in log and ta.HOLD in caddy.read_text()
    salinan.chmod(0o600)
    (root / "akses" / "state.json").chmod(0o666)
    kode, log = _jalan("buka", lingkungan, Sistem())
    assert kode == 1 and "state_tidak_aman" in log and ta.HOLD in caddy.read_text()


def test_folder_siklus_bisa_ditulis_orang_lain_ditolak_saat_buka_dan_tahan_lanjutan(lingkungan):
    root, caddy, _ = lingkungan
    assert _jalan("tahan", lingkungan, Sistem(ss="ESTAB 127.0.0.1:8724\n"))[0] == 2  # berhenti sesudah tulis: state tertahan
    state = json.loads((root / "akses" / "state.json").read_text())
    (root / "akses" / state["siklus"]).chmod(0o777)
    for aksi in ("buka", "tahan"):
        kode, log = _jalan(aksi, lingkungan, Sistem())
        assert kode == 1 and "siklus_tidak_aman" in log


@pytest.mark.parametrize("ubah", [lambda s: s.update(siklus="../luar"), lambda s: s.update(siklus="siklus-1/../../x"),
                                  lambda s: s["sebelum"][next(iter(s["sebelum"]))].update(salinan="../x"),
                                  lambda s: s.update(status="aneh"), lambda s: s["tertahan"].popitem()])
def test_state_dengan_nama_jalur_atau_bentuk_tidak_sah_ditolak(lingkungan, ubah):
    root, caddy, _ = lingkungan
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    jalur = root / "akses" / "state.json"
    state = json.loads(jalur.read_text())
    ubah(state)
    jalur.write_text(json.dumps(state))
    sebelum = _isi(lingkungan)
    for aksi in ("buka", "tahan"):
        kode, log = _jalan(aksi, lingkungan, Sistem())
        assert kode == 1 and ("state_tidak_sah" in log) and _isi(lingkungan) == sebelum

# ---- halaman galat statis: penanda di Caddyfile memilih HOLD_GALAT (error 503) ----

CADDY_GALAT = CADDY_ASLI.replace("\treverse_proxy", "\t" + ta.PENANDA_GALAT + "\n\treverse_proxy")


def test_tahan_dengan_penanda_halaman_galat_memakai_error_503(lingkungan):
    _, caddy, _ = lingkungan
    caddy.write_text(CADDY_GALAT)
    kode, log = _jalan("tahan", lingkungan, Sistem())
    teks = caddy.read_text()
    assert kode == 0 and "TERTAHAN" in log
    assert ta.HOLD_GALAT in teks and ta.HOLD not in teks and "respond" not in teks
    assert ta.PENANDA_GALAT in teks and "encode gzip" in teks


def test_tahan_tanpa_penanda_tetap_memakai_respon_503_lama(lingkungan):
    _, caddy, _ = lingkungan
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    teks = caddy.read_text()
    assert ta.HOLD in teks and ta.HOLD_GALAT not in teks and ta.PENANDA_GALAT not in teks


@pytest.mark.parametrize("teks_awal", [CADDY_ASLI, CADDY_GALAT])
def test_tahan_di_kedua_cabang_tidak_menyisakan_proxy_aplikasi(lingkungan, teks_awal):
    _, caddy, _ = lingkungan
    caddy.write_text(teks_awal)
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    assert "reverse_proxy 127.0.0.1:8724" not in caddy.read_text()


def test_buka_dengan_penanda_halaman_galat_memulihkan_caddy_byte_per_byte(lingkungan):
    _, caddy, _ = lingkungan
    caddy.write_text(CADDY_GALAT)
    asli = caddy.read_bytes()
    assert _jalan("tahan", lingkungan, Sistem())[0] == 0
    assert _jalan("buka", lingkungan, Sistem())[0] == 0
    assert caddy.read_bytes() == asli
