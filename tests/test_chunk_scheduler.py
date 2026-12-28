import unittest

from netfuse.downloader.chunk_scheduler import schedule_chunks


class TestChunkScheduler(unittest.TestCase):

    def test_basic_scheduling(self):
        chunks = schedule_chunks(20, 8)

        self.assertEqual(len(chunks), 3)

        self.assertEqual(
            [(c.start, c.end) for c in chunks],
            [(0, 7), (8, 15), (16, 19)],
        )

    def test_chunk_sizes(self):
        chunks = schedule_chunks(20, 8)

        self.assertEqual(
            [c.size for c in chunks],
            [8, 8, 4],
        )

    def test_exact_chunk_size(self):
        chunks = schedule_chunks(16, 8)

        self.assertEqual(len(chunks), 2)

    def test_empty_file(self):
        self.assertEqual(schedule_chunks(0), [])

    def test_invalid_file_size(self):
        with self.assertRaises(ValueError):
            schedule_chunks(-1)

    def test_invalid_chunk_size(self):
        with self.assertRaises(ValueError):
            schedule_chunks(100, 0)


if __name__ == "__main__":
    unittest.main()