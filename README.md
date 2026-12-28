
# ⚡ NetFuse – Multi-Network Speed Aggregator

**A Python-based multi-network download manager designed to utilize multiple internet connections for faster and more reliable downloads.**

NetFuse is an experimental download acceleration project that aims to make better use of available network interfaces by distributing download workloads across Wi-Fi, Ethernet, and USB tethering connections.

Instead of depending on a single network interface, NetFuse explores intelligent network selection, HTTP Range-based downloading, parallel chunk processing, and download recovery.

---

## 🚀 Project Overview

Most traditional download managers rely on a single network connection for a download.

NetFuse aims to overcome this limitation by identifying available network interfaces and distributing download chunks across usable connections.

The ultimate goal is to build a unified download management system that can intelligently utilize multiple network interfaces.

## ✨ Key Features

- **Network Adapter Detection:** Detects available network interfaces.
- **Multi-Network Support:** Designed for Wi-Fi, Ethernet, and USB tethering.
- **HTTP Range Downloads:** Splits supported files into smaller downloadable chunks.
- **Parallel Downloads:** Downloads multiple chunks concurrently.
- **Interface Binding:** Supports binding network sockets to specific interfaces.
- **Intelligent Chunk Scheduling:** Distributes download chunks across available adapters.
- **Automatic Retry Mechanism:** Retries failed chunk downloads.
- **Download Resume:** Preserves completed chunks and resumes interrupted downloads.
- **Persistent Progress:** Stores download progress for recovery.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core backend |
| PySide6 | Desktop GUI |
| HTTP Range Requests | Chunk-based downloading |
| Socket Programming | Network interface binding |
| ThreadPoolExecutor | Concurrent downloads |
| Git & GitHub | Version control |

## 🏗️ Project Architecture

NetFuse follows a modular architecture that separates network management, download scheduling, and download execution.

Core components include:

- **Network Module:** Detects and classifies network adapters.
- **Interface Binding:** Handles interface-specific socket binding.
- **Download Scheduler:** Creates and distributes download chunks.
- **Download Manager:** Coordinates concurrent downloads.
- **Retry Manager:** Handles failed download attempts.
- **Resume Manager:** Maintains persistent download progress.
- **Frontend:** Provides a desktop interface for interacting with the application.

## 💻 Supported Network Interfaces

| Interface | Purpose |
|---|---|
| Wi-Fi | Wireless internet connection |
| Ethernet | Wired internet connection |
| USB Tethering | Mobile internet connection |
| Virtual Adapters | Detection and classification |

Actual download performance depends on adapter availability, independent internet connectivity, server support, and network conditions.

## ⚙️ Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/PRANJALxDEVxAI/NetFuse-Multi-Network-Speed-Aggregator.git

cd NetFuse-Multi-Network-Speed-Aggregator
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Python path

```powershell
$env:PYTHONPATH = "src"
```

### 6. Run the tests

```powershell
python -m unittest discover -s tests -v
```

## 📈 Development Status

NetFuse is actively under development.

Current development areas include:

- [x] Network adapter detection
- [x] Network adapter classification
- [x] Interface-specific socket binding implementation
- [x] HTTP Range-based chunk scheduling
- [x] Parallel chunk downloading
- [x] Retry handling
- [x] Download resume and recovery
- [ ] Complete multi-network download integration
- [ ] Intelligent bandwidth-aware scheduling
- [ ] Backend and frontend integration
- [ ] End-to-end performance benchmarking
- [ ] Stable desktop application release

*Development status reflects the current implementation and ongoing integration work.*

## 🎯 Vision

The long-term vision of NetFuse is to create an intelligent download manager capable of utilizing multiple available internet connections efficiently.

By combining parallel downloading, network interface management, and intelligent scheduling, NetFuse aims to provide a more flexible and reliable downloading experience.

## 👨‍💻 Author

**PRANJALxDEVxAI**

Computer Science Student | Aspiring AI/ML & GenAI Developer

GitHub: https://github.com/PRANJALxDEVxAI

## 📜 License

This project is licensed under the MIT License.

See the [LICENSE](LICENSE) file for details.
