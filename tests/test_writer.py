import tempfile
import unittest
from pathlib import Path

from netfuse.downloader.chunk_scheduler import schedule_chunks
from netfuse.downloader.writer import assemble_file


class TestWriter(unittest.TestCase):

    def test_assemble_file(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            chunk_dir = temp_path / "chunks"
            chunk_dir.mkdir()

            output = temp_path / "result.bin"

            original_data = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            chunks = schedule_chunks(len(original_data), 8)

            for chunk in chunks:
                data = original_data[chunk.start:chunk.end + 1]

                (chunk_dir / f"chunk_{chunk.index}.part").write_bytes(data)

            result = assemble_file(
                chunks=chunks,
                output_path=str(output),
                temp_dir=str(chunk_dir),
                total_size=len(original_data),
            )

            self.assertEqual(Path(result).read_bytes(), original_data)

    def test_missing_chunk(self):
        with tempfile.TemporaryDirectory() as temp:
            temp_path = Path(temp)
            chunk_dir = temp_path / "chunks"
            chunk_dir.mkdir()

            chunks = schedule_chunks(16, 8)

            with self.assertRaises(FileNotFoundError):
                assemble_file(
                    chunks,
                    str(temp_path / "result.bin"),
                    str(chunk_dir),
                    16,
                )

    def test_incomplete_chunk_coverage(self):
        with tempfile.TemporaryDirectory() as temp:
            chunks = schedule_chunks(16, 8)[:1]

            with self.assertRaises(ValueError):
                assemble_file(
                    chunks,
                    str(Path(temp) / "result.bin"),
                    temp,
                    16,
                )


if __name__ == "__main__":
    unittest.main()