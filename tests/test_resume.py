from netfuse.storage.metadata import output_path_for, safe_filename


def test_server_cannot_choose_the_folder():
    assert safe_filename("http://x/a", "..\\..\\evil.exe") == "evil.exe"
    assert safe_filename("http://x/%2e%2e%2f") == "download.bin"
    assert safe_filename("http://x/", "CON.txt") == "_CON.txt"


def test_no_overwrite_and_partial_is_reused(tmp_path):
    (tmp_path / "a.bin").write_bytes(b"x")
    assert output_path_for(tmp_path, "a.bin", "u1").name == "a (1).bin"

    partial = tmp_path / "b.bin.netfuse_temp"
    partial.mkdir()
    (partial / "manifest.json").write_text('{"url": "u1"}')
    assert output_path_for(tmp_path, "b.bin", "u1").name == "b.bin"
    assert output_path_for(tmp_path, "b.bin", "u2").name == "b (1).bin"
