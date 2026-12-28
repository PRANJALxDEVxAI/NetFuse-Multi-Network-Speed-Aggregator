
import time

from netfuse.downloader.worker import DownloadCancelled, download_chunk


def download_chunk_with_retry(
    url,
    chunk,
    total_size,
    adapter,
    temp_dir,
    timeout=30,
    max_retries=3,
    retry_delay=1,
    on_bytes=None,
    cancel_event=None,
):
    if max_retries < 0:
        raise ValueError("max_retries cannot be negative.")

    last_error = None

    extra = {}
    if on_bytes is not None:
        extra["on_bytes"] = on_bytes
    if cancel_event is not None:
        extra["cancel_event"] = cancel_event

    for attempt in range(max_retries + 1):
        if cancel_event is not None and cancel_event.is_set():
            raise DownloadCancelled()

        try:
            return download_chunk(
                url=url,
                chunk=chunk,
                total_size=total_size,
                adapter=adapter,
                temp_dir=temp_dir,
                timeout=timeout,
                **extra,
            )

        except DownloadCancelled:
            raise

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

            if cancel_event is not None:
                if cancel_event.wait(delay):
                    raise DownloadCancelled()
            else:
                time.sleep(delay)

    raise RuntimeError(
        f"Chunk {chunk.index} failed after "
        f"{max_retries + 1} attempts."
    ) from last_error
