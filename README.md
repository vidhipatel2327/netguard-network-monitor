# NetGuard

NetGuard is a real-time desktop network monitoring application built with Python. It provides a visual dashboard for monitoring connection status, latency, network activity, packet loss, and connection events.

![NetGuard Dashboard](screenshots/netguard-dashboard.png)

## Features

- Automatic network monitoring on startup
- Real-time online and offline status detection
- Live latency monitoring
- Current, average, minimum, and maximum latency statistics
- Interactive live latency graph
- Real-time download and upload speeds
- Total sent and received network data
- Packet loss tracking
- Connection quality classification
- Network interface and local IP detection
- Connection event history
- Session uptime tracking
- Sample and disconnect counters
- Pause and resume monitoring
- Configurable ping target
- Configurable monitoring interval
- Responsive scrollable interface
- Dark desktop dashboard

## Connection Quality

NetGuard classifies connection quality using average latency:

| Average Latency | Quality |
| --- | --- |
| Under 30 ms | Excellent |
| 30–59 ms | Good |
| 60–99 ms | Fair |
| 100+ ms | Poor |

Packet loss is tracked separately based on failed monitoring samples during the current session.

## Tech Stack

- Python
- CustomTkinter
- psutil
- Matplotlib
- Threading
- Socket and subprocess-based network utilities

## How It Works

NetGuard automatically begins monitoring when the application launches.

Network information and system network counters are collected using `psutil`. Latency measurements are performed in a background worker thread so network checks do not block the graphical interface.

Successful latency samples are stored in memory and used to calculate current, average, minimum, and maximum latency values. The latest samples are also displayed in a live Matplotlib graph.

NetGuard tracks failed monitoring samples to estimate packet loss and records important connection events such as connection loss, recovery, monitoring pauses, and settings changes.

## Project Structure

```text
netguard-network-monitor/
├── main.py
├── network_monitor.py
├── requirements.txt
├── .gitignore
├── README.md
└── screenshots/
    └── netguard-dashboard.png
```

### `main.py`

Contains the CustomTkinter interface, monitoring workflow, background threading, latency statistics, graph updates, session statistics, settings, and connection event handling.

### `network_monitor.py`

Contains the network utility functions used to detect network information, collect network usage statistics, format data values, and measure latency.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/vidhipatel2327/netguard-network-monitor.git
cd netguard-network-monitor
```

### 2. Create a virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Running NetGuard

Start the application with:

```bash
python main.py
```

NetGuard automatically begins monitoring the network after launch.

By default, the application monitors `8.8.8.8` with a two-second interval. These values can be changed from the Settings window.

## Monitoring Dashboard

The dashboard displays:

- Connection status
- Connection quality
- Current latency
- Average latency
- Minimum latency
- Maximum latency
- Packet loss
- Download speed
- Upload speed
- Total network usage
- Live latency history
- Local IP address
- Active network interface
- Session uptime
- Number of monitoring samples
- Disconnect count
- Connection events

## Background Monitoring

Network latency checks run in a separate worker thread. This keeps the desktop interface responsive even when a network request is slow or the connection becomes unavailable.

Session IDs are used to prevent outdated worker results from changing the interface after monitoring has been paused or restarted.

## Settings

The Settings window allows the user to change:

- Ping target
- Monitoring interval

The main dashboard remains automatic and uncluttered while advanced monitoring options remain available when needed.

## Error Handling

NetGuard handles several network and application conditions, including:

- Unavailable network connections
- Failed ping requests
- Invalid or unreachable monitoring targets
- Empty ping targets
- Network disconnects and reconnections
- Monitoring pause and resume states

## Future Improvements

Possible future versions could include:

- Exportable monitoring reports
- Persistent connection history
- Desktop notifications for connection loss
- Additional network diagnostics
- Historical performance comparisons

## Purpose

I built NetGuard to practice creating a complete Python desktop application that combines real-time system information, network monitoring, background processing, data visualization, responsive GUI design, and error handling.

The project helped me work with multiple Python libraries while separating network-monitoring logic from the graphical interface.