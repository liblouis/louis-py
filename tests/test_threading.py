import importlib
import sys
import sysconfig
import threading

import pytest


@pytest.mark.skipif(
    not sysconfig.get_config_var("Py_GIL_DISABLED"),
    reason="needs a free-threaded Python",
)
def test_import_keeps_the_gil_disabled():
    importlib.import_module("louis_py.metadata")

    assert sys.version_info >= (3, 13)
    assert not sys._is_gil_enabled()


def test_concurrent_translate_no_deadlock():
    from louis_py import Translator

    t = Translator(["mini.ctb"])
    expected = t.translate("hello world")
    results = []
    lock = threading.Lock()

    def worker():
        out = t.translate("hello world")
        with lock:
            results.append(out)

    threads = [threading.Thread(target=worker) for _ in range(16)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()

    assert len(results) == 16
    assert all(r == expected for r in results)
