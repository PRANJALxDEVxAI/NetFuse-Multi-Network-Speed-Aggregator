
import time

from netfuse.downloader.worker import download_chunk


def download_chunk_with_retry(
    url,
    chunk,
    total_size,
    adapter,
    temp_dir,
    timeout=30,
    max_retries=3,
    retry_delay=1,
):
    if max_retries < 0:
        raise ValueError("max_retries cannot be negative.")

    last_error = None

    for attempt in range(max_retries + 1):
        try:
            return download_chunk(
                url=url,
                chunk=chunk,
                total_size=total_size,
                adapter=adapter,
                temp_dir=temp_dir,
                timeout=timeout,
            )

        except Exception as error:
            last_error = error

            if attempt == max_retries:
                break

            delay = retry_delay * (2 ** attempt)

            print(
                f"\nChunk {chunk.index} failed on "
                f"attempt {attempt + 1}. "
                f"Retrying in {delay}s..."
            )

            time.sleep(delay)

    raise RuntimeError(
        f"Chunk {chunk.index} failed after "
        f"{max_retries + 1} attempts."
    ) from last_error
