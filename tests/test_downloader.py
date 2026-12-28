import time

from netfuse.core.engine import DownloadEngine
from netfuse.core.state import AppConfig, Status
from netfuse.storage.download_history import recent_downloads


def wait_for(condition, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if condition():
            return
        time.sleep(0.02)
    raise AssertionError("timed out")


def make_engine(adapters):
    return DownloadEngine(AppConfig(timeout_seconds=5), adapter_source=lambda: adapters)


def finish(engine):
    wait_for(lambda: not engine.status.busy)
    assert engine.status == Status.COMPLETED, engine.message


def test_splits_across_adapters(adapters, serve, tmp_path):
    base, data, server = serve(rate_kbps=8000)
    engine = make_engine(adapters)
    engine.start(base + "/file.bin", str(tmp_path))
    finish(engine)
    assert (tmp_path / "file.bin").read_bytes() == data
    assert {ip for ip, start, end in server.requests if end > 0} == {"127.0.0.1", "127.0.0.2"}
    assert engine.downloaded == len(data)
    assert len(recent_downloads()) == 1


def test_follows_redirects(adapters, serve, tmp_path):
    base, data, _ = serve()
    engine = make_engine(adapters)
    engine.start(base + "/redirect", str(tmp_path))
    finish(engine)
    assert (tmp_path / "file.bin").read_bytes() == data


def test_server_without_ranges(adapters, serve, tmp_path):
    base, data, _ = serve()
    engine = make_engine(adapters)
    engine.start(base + "/norange", str(tmp_path))
    finish(engine)
    assert (tmp_path / "norange").read_bytes() == data


def test_pause_and_resume(adapters, serve, tmp_path):
    base, data, _ = serve(rate_kbps=1500)
    engine = make_engine(adapters)
    engine.start(base + "/file.bin", str(tmp_path))
    wait_for(lambda: engine.chunks_done >= 2)
    engine.pause()
    wait_for(lambda: engine.status == Status.PAUSED)
    engine.resume()
    finish(engine)
    assert (tmp_path / "file.bin").read_bytes() == data
    assert engine.downloaded == len(data)


def test_one_broken_adapter_does_not_stop_the_download(adapters, serve, tmp_path):
    base, data, _ = serve()
    adapters[1].ipv4 = "203.0.113.9"  # cannot be bound
    engine = make_engine(adapters)
    engine.start(base + "/file.bin", str(tmp_path))
    finish(engine)
    assert (tmp_path / "file.bin").read_bytes() == data


def test_cancel_removes_partial_data(adapters, serve, tmp_path):
    base, _, _ = serve(rate_kbps=500)
    engine = make_engine(adapters)
    engine.start(base + "/file.bin", str(tmp_path))
    wait_for(lambda: engine.downloaded > 0)
    engine.cancel()
    wait_for(lambda: engine.status == Status.IDLE)
    assert not list(tmp_path.glob("file.bin*"))


def test_bad_checksum_is_reported(adapters, serve, tmp_path):
    base, _, _ = serve(size=100_000)
    engine = make_engine(adapters)
    engine.start(base + "/file.bin", str(tmp_path), "0" * 64)
    wait_for(lambda: not engine.status.busy)
    assert engine.status == Status.ERROR
    assert "does not match" in engine.message
