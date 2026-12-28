
import unittest
from unittest.mock import patch

from netfuse.downloader.retry_manager import download_chunk_with_retry


class FakeChunk:
    index = 0


class RetryManagerTests(unittest.TestCase):

    @patch("netfuse.downloader.retry_manager.time.sleep")
    @patch("netfuse.downloader.retry_manager.download_chunk")
    def test_recovers_after_temporary_failure(
        self, mock_download, mock_sleep
    ):
        expected_result = object()

        mock_download.side_effect = [
            ConnectionError("Temporary network failure"),
            expected_result,
        ]

        result = download_chunk_with_retry(
            url="https://example.com/file",
            chunk=FakeChunk(),
            total_size=1024,
            adapter=None,
            temp_dir="temp",
            max_retries=3,
        )

        self.assertIs(result, expected_result)
        self.assertEqual(mock_download.call_count, 2)
        self.assertEqual(mock_sleep.call_count, 1)

    @patch("netfuse.downloader.retry_manager.time.sleep")
    @patch("netfuse.downloader.retry_manager.download_chunk")
    def test_raises_after_all_retries_fail(
        self, mock_download, mock_sleep
    ):
        mock_download.side_effect = ConnectionError(
            "Network unavailable"
        )

        with self.assertRaises(RuntimeError):
            download_chunk_with_retry(
                url="https://example.com/file",
                chunk=FakeChunk(),
                total_size=1024,
                adapter=None,
                temp_dir="temp",
                max_retries=3,
            )

        self.assertEqual(mock_download.call_count, 4)
        self.assertEqual(mock_sleep.call_count, 3)


if __name__ == "__main__":
    unittest.main()
