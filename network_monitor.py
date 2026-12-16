import platform
import re
import socket
import subprocess

import psutil


def get_local_ip():
    try:
        connection = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        connection.connect(("8.8.8.8", 80))

        local_ip = connection.getsockname()[0]
        connection.close()

        return local_ip

    except OSError:
        return "Unavailable"


def get_active_interface():
    stats = psutil.net_if_stats()
    addresses = psutil.net_if_addrs()

    for interface, interface_stats in stats.items():

        if not interface_stats.isup:
            continue

        if interface.startswith("lo"):
            continue

        if interface not in addresses:
            continue

        for address in addresses[interface]:

            if (
                address.family == socket.AF_INET
                and not address.address.startswith("127.")
            ):
                return interface

    return "Unavailable"


def get_network_usage():
    counters = psutil.net_io_counters()

    return {
        "sent": counters.bytes_sent,
        "received": counters.bytes_recv
    }


def format_bytes(byte_count):

    value = float(byte_count)

    if value < 1024:
        return f"{value:.0f} B"

    value /= 1024

    if value < 1024:
        return f"{value:.2f} KB"

    value /= 1024

    if value < 1024:
        return f"{value:.2f} MB"

    value /= 1024

    return f"{value:.2f} GB"

def ping_host(host="8.8.8.8"):

    system = platform.system().lower()

    if system == "windows":
        command = ["ping", "-n", "1", "-w", "2000", host]
    else:
        command = ["ping", "-c", "1", host]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=3
        )

        if result.returncode != 0:
            return None

        match = re.search(
            r"time[=<]([\d.]+)\s*ms",
            result.stdout
        )

        if match:
            return float(match.group(1))

    except (
        subprocess.TimeoutExpired,
        OSError
    ):
        return None

    return None