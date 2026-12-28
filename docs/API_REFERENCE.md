# API reference

## netfuse.core.engine.DownloadEngine

| Method | Does |
|---|---|
| `start(url, folder, expected_sha="")` | Begin a download |
| `pause()` / `resume()` | Stop and continue |
| `cancel()` | Stop and delete partial data |
| `set_enabled(adapter_name, on)` | Include or exclude an adapter |
| `set_turbo(on)` | Extra connections per adapter |
| `refresh_adapters()` | Rescan in the background |
| `snapshot()` | Current state as a dict |

## netfuse.downloader

- `multi_manager.download_multi(url, output_path, adapters=None, ...)`
- `manager.download_file(url, destination, adapter, ...)`
- `probe.probe_range(url, adapter)`
