from dataclasses import dataclass


DEFAULT_CHUNK_SIZE = 8 * 1024 * 1024  # 8 MiB


@dataclass
class DownloadChunk:
    index: int
    start: int
    end: int

    @property
    def size(self):
        return self.end - self.start + 1


def schedule_chunks(
    file_size: int,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> list[DownloadChunk]:

    if file_size < 0:
        raise ValueError("File size cannot be negative.")

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    chunks = []

    start = 0
    index = 0

    while start < file_size:
        end = min(start + chunk_size - 1, file_size - 1)

        chunks.append(
            DownloadChunk(
                index=index,
                start=start,
                end=end,
            )
        )

        start = end + 1
        index += 1

    return chunks