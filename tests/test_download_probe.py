from netfuse.downloader.probe import probe_range


def test_probe_follows_redirect(serve):
    base, data, _ = serve(size=5000)
    result = probe_range(base + "/redirect")
    assert result.supports_ranges
    assert result.file_size == len(data)
    assert result.final_url == base + "/file.bin"


def test_probe_without_ranges(serve):
    base, _, _ = serve(size=5000)
    assert not probe_range(base + "/norange").supports_ranges
