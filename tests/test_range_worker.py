from pathlib import Path
import tempfile

from netfuse.downloader.chunk_scheduler import schedule_chunks
from netfuse.downloader.worker import download_chunk
from netfuse.network.adapter_detector import get_usable_adapters


def main():
    adapters = get_usable_adapters()

    if not adapters:
        print("No usable adapters found.")
        return

    print("\nAvailable adapters:\n")

    for index, adapter in enumerate(adapters):
        print(
            f"{index}. {adapter.name} | "
            f"{adapter.adapter_type} | {adapter.ipv4}"
        )

    try:
        choice = int(input("\nSelect adapter number: "))
        adapter = adapters[choice]
    except (ValueError, IndexError):
        print("Invalid selection.")
        return

    url = "https://httpbin.org/range/1024"
    total_size = 1024

    # Use four chunks of 256 bytes each.
    chunks = schedule_chunks(total_size, 256)

    print(f"\nTesting chunk downloads through {adapter.name}")

    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            for chunk in chunks:
                result = download_chunk(
                    url=url,
                    chunk=chunk,
                    total_size=total_size,
                    adapter=adapter,
                    temp_dir=temp_dir,
                )

                print(
                    f"Chunk {result.chunk_index}: "
                    f"{result.bytes_written} bytes | "
                    f"{result.speed_mbps:.2f} MB/s"
                )

            print("\nAll chunks downloaded successfully!")

            for chunk in chunks:
                path = Path(temp_dir) / f"chunk_{chunk.index}.part"
                assert path.exists()
                assert path.stat().st_size == chunk.size

            print("All chunk sizes verified.")

        except Exception as error:
            print(f"\nWorker test failed: {error}")


if __name__ == "__main__":
    main()