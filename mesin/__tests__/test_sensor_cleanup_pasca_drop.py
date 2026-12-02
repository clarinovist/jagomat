"""Sensor cleanup setelah DROP tabel chat Pendamping (tahap C): tidak ada chat sah, tidak galat."""
from contextlib import closing
import sqlite3

import assistant_schema
import sensor_cleanup


def test_punya_tabel_chat_false_bila_berkas_tidak_ada(tmp_path):
    berkas = tmp_path / 'tidak-ada.db'

    assert sensor_cleanup._punya_tabel_chat(berkas) is False
    assert not berkas.exists()


def test_punya_tabel_chat_false_setelah_drop_tahap_c(tmp_path):
    berkas = tmp_path / 'pendamping.db'
    assistant_schema.siapkan(berkas)  # DROP tahap C yang sebenarnya

    assert sensor_cleanup._punya_tabel_chat(berkas) is False


def test_punya_tabel_chat_true_sebelum_drop(tmp_path):
    berkas = tmp_path / 'pendamping.db'
    with closing(sqlite3.connect(berkas)) as kon:
        kon.execute('CREATE TABLE chat (id TEXT)')
        kon.commit()

    assert sensor_cleanup._punya_tabel_chat(berkas) is True
