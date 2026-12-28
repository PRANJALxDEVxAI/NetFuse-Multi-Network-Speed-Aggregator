# Architecture

```
ui/  <-signals / snapshot()->  core/controller  ->  core/engine
                                                       |
                        downloader/  (probe, chunk queue, workers, writer)
                                                       |
                        network/     (detect adapters, bind sockets)
```

- The UI never touches the network. It emits signals and draws `snapshot()`.
- `DownloadEngine` has no Qt code and runs downloads on background threads.
- The controller refreshes the dashboard every 500 ms.
- Each adapter takes the next chunk from a shared queue. A failed chunk goes
  back to the queue and that adapter is dropped for this run.
- Chunks are stored with a SHA-256 in `<file>.netfuse_temp` until assembled.
