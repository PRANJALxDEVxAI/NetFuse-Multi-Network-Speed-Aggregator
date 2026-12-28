"""Show which adapters NetFuse can see and whether each one reaches the internet."""

from netfuse.network.adapter_detector import get_network_adapters, get_usable_adapters
from netfuse.network.connection_monitor import measure_latency

TEST_URL = "https://speed.cloudflare.com/"


def main():
    print("All interfaces:")
    for a in get_network_adapters():
        print(f"  {a.name:30} {a.adapter_type:14} up={a.is_up} ipv4={a.ipv4}")

    print("\nUsable by NetFuse:")
    usable = get_usable_adapters()
    if not usable:
        print("  none (adapter detection only works on Windows)")
    for a in usable:
        latency = measure_latency(TEST_URL, a)
        result = f"{latency:.0f} ms" if latency is not None else "NO CONNECTION"
        print(f"  {a.name:30} {result}")


if __name__ == "__main__":
    main()
