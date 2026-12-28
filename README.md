# NetFuse

A Windows download accelerator that splits one file into chunks and pulls them
through several network connections at once (Wi-Fi, Ethernet, USB tethering).

## Run

```powershell
.\scripts\run_dev.ps1
```

Paste a download link, pick a folder, press **Start download**.

## What it does

- Detects adapters and shows live speed and latency for each
- Shares chunks between adapters, so the faster one does more
- Carries on if one adapter fails
- Pause, resume (finished chunks are kept) and cancel
- Turbo: several connections per adapter
- Optional SHA-256 check, download history

## Limits

- Adapter detection and binding are Windows only.
- You only gain speed if the adapters use **different** internet connections
  (for example home broadband plus phone data). Two adapters on the same
  router share the same line.
- Servers without HTTP Range support are downloaded through one adapter.
- Mobile data used through tethering counts against your plan.

See [docs/](docs/) for details.
