from netfuse.downloader.probe import probe_range
from netfuse.network.adapter_detector import get_usable_adapters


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
            f"{adapter.ipv4} | Interface: {adapter.if_index}"
        )

    try:
        choice = int(input("\nSelect adapter number: "))
        adapter = adapters[choice]
    except (ValueError, IndexError):
        print("Invalid adapter selection.")
        return

    url = "https://httpbin.org/range/1024"

    print(f"\nTesting Range support through: {adapter.name}")
    print(f"URL: {url}\n")

    try:
        result = probe_range(url, adapter)

        print("========== RANGE PROBE RESULT ==========")
        print(f"HTTP Status: {result.status_code}")
        print(f"Supports Ranges: {result.supports_ranges}")
        print(f"File Size: {result.file_size}")
        print(f"Content Type: {result.content_type}")
        print(f"Result: {result.reason}")

    except Exception as error:
        print(f"\nProbe failed: {error}")


if __name__ == "__main__":
    main()