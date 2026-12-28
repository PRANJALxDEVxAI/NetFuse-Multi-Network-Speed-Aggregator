
from netfuse.network.adapter_detector import get_usable_adapters
from netfuse.downloader.manager import download_file


def show_progress(progress):
    speed_mbps = progress.speed_bps / (1024 * 1024)

    if progress.percent is not None:
        print(
            f"\rProgress: {progress.percent:6.2f}% | "
            f"Speed: {speed_mbps:.2f} MB/s",
            end="",
            flush=True,
        )
    else:
        print(
            f"\rDownloaded: {progress.downloaded_bytes} bytes | "
            f"Speed: {speed_mbps:.2f} MB/s",
            end="",
            flush=True,
        )


def main():
    adapters = get_usable_adapters()

    if not adapters:
        print("No usable network adapters found.")
        return

    print("\nAvailable NetFuse adapters:\n")

    for index, adapter in enumerate(adapters):
        print(
            f"{index}. {adapter.name} | "
            f"{adapter.adapter_type} | "
            f"{adapter.ipv4} | "
            f"Interface: {adapter.if_index}"
        )

    try:
        selected = int(input("\nSelect adapter number: "))
        adapter = adapters[selected]
    except (ValueError, IndexError):
        print("Invalid selection.")
        return

    url = "https://speed.cloudflare.com/__down?bytes=1048576"
    destination = "downloads/netfuse_test.bin"

    print(f"\nDownloading through: {adapter.name}")
    print(f"Destination: {destination}\n")

    try:
        result = download_file(
            url=url,
            destination=destination,
            adapter=adapter,
            progress_callback=show_progress,
        )

        print("\n\nDownload successful!")
        print(f"File: {result.file_path}")
        print(f"Size: {result.total_bytes:,} bytes")
        print(f"Time: {result.elapsed_seconds:.2f} seconds")
        print(
            f"Average speed: "
            f"{result.average_speed_bps / (1024 * 1024):.2f} MB/s"
        )

    except Exception as error:
        print(f"\n\nDownload failed: {error}")


if __name__ == "__main__":
    main()
