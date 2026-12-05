"""Port sakelar untuk inti soal: pembaca DB dipasang oleh feature_switch, dan env dipakai bila belum ada."""
import basic_numbers_versions
import feature_switch
import sakelar_port


def test_tanpa_pembaca_pakai_nilai_env(monkeypatch):
    monkeypatch.setattr(sakelar_port, "_pembaca", None)
    assert sakelar_port.aktif("OSN_X", lambda: True) is True
    assert sakelar_port.aktif("OSN_X", lambda: False) is False


def test_pembaca_terpasang_menggantikan_env(monkeypatch):
    monkeypatch.setattr(sakelar_port, "_pembaca", lambda nama, dari_env: nama == "OSN_X")
    assert sakelar_port.aktif("OSN_X", lambda: False) is True
    assert sakelar_port.aktif("OSN_Y", lambda: True) is False


def test_feature_switch_memasang_pembaca_saat_dimuat():
    # Pembaca dipasang saat feature_switch dimuat, dan lookup aktif dilakukan saat dipanggil.
    assert sakelar_port._pembaca is not None


def test_monkeypatch_feature_switch_aktif_tetap_berlaku(monkeypatch):
    monkeypatch.setattr(feature_switch, "aktif", lambda nama, dari_env: True)
    assert sakelar_port.aktif("OSN_X", lambda: False) is True


def test_palang_dasar_mengikuti_port(monkeypatch):
    monkeypatch.setattr(sakelar_port, "_pembaca", lambda nama, dari_env: True)
    assert basic_numbers_versions.dasar_lengkap_aktif() is True
    assert basic_numbers_versions.template_dibuka("kurang_dasar") is True
