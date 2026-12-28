
from pathlib import Path

from netfuse.network.adapter_detector import get_usable_adapters
from netfuse.downloader.multi_manager import download_multi


URL = "https://httpbin.org/range/8192"
OUTPUT = "downloads/netfuse_multi_test.bin"


def main():
    adapters = get_usable_adapters()

    usable = [
        adapter for adapter in adapters
        if adapter.is_up
        and adapter.ipv4
        and adapter.if_index
        and adapter.adapter_type in {
            "WIFI", "ETHERNET", "USB_TETHERING"
        }
    ]

    print("\n========== AVAILABLE ADAPTERS ==========")

    for adapter in usable:
        print(
            f"{adapter.name} | "
            f"{adapter.adapter_type} | "
            f"IP: {adapter.ipv4} | "
            f"Index: {adapter.if_index}"
        )

    if len(usable) < 2:
        raise RuntimeError(
            "Connect at least two supported network adapters "
            "before running this test."
        )

    print("\n========== STARTING MULTI DOWNLOAD ==========")

    def show_progress(downloaded, total):
        percentage = downloaded / total * 100
        print(
            f"\rProgress: {percentage:.1f}% "
            f"({downloaded}/{total} bytes)",
            end="",
            flush=True,
        )

    result = download_multi(
        url=URL,
        output_path=OUTPUT,
        adapters=usable,
        chunk_size=1024,
        progress_callback=show_progress,
    )

    print("\n\n========== DOWNLOAD RESULT ==========")
    print(f"Output: {result.output_path}")
    print(f"Size: {result.total_bytes} bytes")
    print(f"Chunks: {result.chunk_count}")
    print(f"Adapters used: {result.adapters_used}")
    print(f"Time: {result.elapsed_seconds:.2f} seconds")
    print(f"Average speed: {result.average_speed_mbps:.2f} MB/s")

    assert Path(OUTPUT).exists()
    assert Path(OUTPUT).stat().st_size == 8192
    assert result.chunk_count == 8
    assert len(result.adapters_used) >= 2

    print("\nSUCCESS: Multi-interface download test passed!")


if __name__ == "__main__":
    main()
