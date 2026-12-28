import json
import tempfile
import unittest
from pathlib import Path
from netfuse.downloader.checksum import save_sha256

from netfuse.downloader.resume_manager import (
    prepare_resume_directory,
    get_completed_chunks,
    cleanup_resume_directory,
)
from netfuse.downloader.chunk_scheduler import schedule_chunks


class TestResumeManager(unittest.TestCase):

    def test_preserves_valid_completed_chunks(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "test.bin"

            resume_dir = prepare_resume_directory(
                output, "https://example.com/file.bin", 2048, 1024
            )

            chunks = schedule_chunks(2048, 1024)

            # Simulate one successfully downloaded chunk.
            chunk_file = Path(resume_dir) / "chunk_0.part"
            chunk_file.write_bytes(b"A" * 1024)

            # Generate its checksum, as the real download manager does.
            save_sha256(chunk_file)

            completed = get_completed_chunks(chunks, resume_dir)

            self.assertEqual([chunk.index for chunk in completed], [0])

            cleanup_resume_directory(resume_dir)

    def test_invalid_manifest_resets_resume_data(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "test.bin"

            resume_dir = prepare_resume_directory(
                output, "https://example.com/file.bin", 2048, 1024
            )

            chunk_file = Path(resume_dir) / "chunk_0.part"
            chunk_file.write_bytes(b"A" * 1024)

            # Change the URL: old chunks must not be reused.
            new_dir = prepare_resume_directory(
                output, "https://example.com/other.bin", 2048, 1024
            )

            self.assertFalse(chunk_file.exists())

            manifest = json.loads(
                (Path(new_dir) / "manifest.json").read_text()
            )
            self.assertEqual(
                manifest["url"], "https://example.com/other.bin"
            )

            cleanup_resume_directory(new_dir)


if __name__ == "__main__":
    unittest.main()