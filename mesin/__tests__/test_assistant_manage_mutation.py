"""Mutasi in-memory pada guard yang benar-benar dipanggil tes kendali data."""
import inspect
import pytest

import assistant_manage as manage
import assistant_service as service


def pasang(monkeypatch, module, nama, lama, baru):
    source = inspect.getsource(getattr(module,nama))
    assert source.count(lama)==1
    ruang = dict(module.__dict__)
    exec(compile(source.replace(lama,baru),'<mutasi-terisolasi>','exec'),ruang)
    monkeypatch.setattr(module,nama,ruang[nama])










