from types import SimpleNamespace

from netfuse.network import adapter_detector


def test_only_connected_physical_adapters(monkeypatch):
    def adapter(**kw):
        base = dict(is_up=True, ipv4="192.168.1.5", adapter_type="WIFI")
        return SimpleNamespace(**{**base, **kw})

    good = adapter()
    others = [
        adapter(is_up=False),
        adapter(ipv4=None),
        adapter(ipv4="169.254.1.1"),
        adapter(adapter_type="VIRTUAL"),
    ]
    monkeypatch.setattr(adapter_detector, "get_network_adapters", lambda: [good, *others])
    assert adapter_detector.get_usable_adapters() == [good]
