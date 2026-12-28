
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from netfuse.downloader.multi_manager import download_multi


class TestDownloadResume(unittest.TestCase):

    def test_download_resumes_after_failure(self):
        adapter = SimpleNamespace(
            name="Test Ethernet",
            is_up=True,
            ipv4="192.0.2.1",
            if_index=1,
            adapter_type="ETHERNET",
        )

        url = "https://example.com/test.bin"
        file_size = 4096
        chunk_size = 1024

        calls = []
        fail_once = {"value": True}

        def fake_download(url, chunk, total_size, adapter, temp_dir,
                          timeout=30, max_retries=3, retry_delay=1):

            calls.append(chunk.index)

            if chunk.index == 2 and fail_once["value"]:
                fail_once["value"] = False
                raise ConnectionError("Simulated interruption")

            chunk_path = Path(temp_dir) / f"chunk_{chunk.index}.part"
            chunk_path.write_bytes(
                bytes([65 + chunk.index]) * chunk.size
            )

            return SimpleNamespace(bytes_written=chunk.size)

        probe_result = SimpleNamespace(
            supports_ranges=True,
            file_size=file_size,
        )

        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "test.bin"
            resume_dir = Path(str(output) + ".netfuse_temp")

            with patch(
                "netfuse.downloader.multi_manager.probe_range",
                return_value=probe_result,
            ), patch(
                "netfuse.downloader.multi_manager.get_usable_adapters",
                return_value=[adapter],
            ), patch(
                "netfuse.downloader.multi_manager.download_chunk_with_retry",
                side_effect=fake_download,
            ):

                # First run: simulate a failure on chunk 2.
                with self.assertRaises(Exception):
                    download_multi(
                        url=url,
                        output_path=str(output),
                        chunk_size=chunk_size,
                    )

                # Earlier chunks must survive the interruption.
                self.assertTrue(
                    (resume_dir / "chunk_0.part").exists()
                )
                self.assertTrue(
                    (resume_dir / "chunk_1.part").exists()
                )

                self.assertFalse(output.exists())

                first_run_calls = calls.copy()

                # Second run: completed chunks should be skipped.
                download_multi(
                    url=url,
                    output_path=str(output),
                    chunk_size=chunk_size,
                )

                second_run_calls = calls[len(first_run_calls):]

                self.assertEqual(second_run_calls, [2, 3])
                self.assertTrue(output.exists())
                self.assertEqual(output.stat().st_size, file_size)
                self.assertFalse(resume_dir.exists())

        print("SUCCESS: Interrupted download resumed correctly!")


if __name__ == "__main__":
    unittest.main()
