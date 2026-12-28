
import hashlib
from pathlib import Path


def calculate_sha256(file_path, buffer_size=1024 * 1024):
    path = Path(file_path)
    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        while True:
            chunk = file.read(buffer_size)

            if not chunk:
                break

            sha256.update(chunk)

    return sha256.hexdigest()


def verify_sha256(file_path, expected_hash):
    actual_hash = calculate_sha256(file_path)

    return actual_hash.lower() == expected_hash.strip().lower()

def save_sha256(file_path):
    path = Path(file_path)
    digest = calculate_sha256(path)

    checksum_path = path.with_suffix(path.suffix + ".sha256")
    checksum_path.write_text(digest, encoding="utf-8")

    return digest