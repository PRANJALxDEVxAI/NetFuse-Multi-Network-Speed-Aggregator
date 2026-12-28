import hashlib

from netfuse.downloader.checksum import calculate_sha256, verify_sha256


def test_checksum(tmp_path):
    path = tmp_path / "a.bin"
    path.write_bytes(b"netfuse")
    digest = hashlib.sha256(b"netfuse").hexdigest()
    assert calculate_sha256(path) == digest
    assert verify_sha256(path, f" {digest.upper()} ")
    assert not verify_sha256(path, "0" * 64)
