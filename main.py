import threading
import time
from datetime import datetime

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from network_monitor import (
    format_bytes,
    get_active_interface,
    get_local_ip,
    get_network_usage,
    ping_host,
)


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class NetGuardApp(ctk.CTk):

    BG = "#1f1f1f"
    CARD = "#2b2b2b"
    CARD_DARK = "#252525"
    TEXT = "#f1f5f9"
    MUTED = "#a8b0ba"

    GREEN = "#36d399"
    CYAN = "#38bdf8"
    PURPLE = "#a78bfa"
    AMBER = "#fbbf24"
    RED = "#f87171"
    BLUE = "#3b9cff"

    def __init__(self):
        super().__init__()

        self.ping_target = "8.8.8.8"
        self.monitor_interval = 2000

        self.latency_history = []
        self.connection_history = []

        self.monitoring = False
        self.was_online = None
        self.monitor_job = None
        self.ping_in_progress = False
        self.session_id = 0

        self.session_start_time = None
        self.sample_count = 0
        self.failed_samples = 0
        self.disconnect_count = 0

        usage = get_network_usage()
        self.previous_sent = usage["sent"]
        self.previous_received = usage["received"]
        self.previous_usage_time = time.time()

        self.title("NetGuard - Network Monitor")
        self.geometry("1180x820")
        self.minsize(900, 650)
        self.configure(fg_color=self.BG)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.create_header()
        self.create_dashboard()
        self.bind_trackpad_scrolling()

        self.update_network_info()
        self.update_session_time()

        self.after(500, self.start_monitoring)

    # ==================== HEADER ====================

    def create_header(self):
        header = ctk.CTkFrame(self, corner_radius=0, fg_color="#292929")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=35, pady=20, sticky="w")

        ctk.CTkLabel(
            title_frame,
            text="NetGuard",
            text_color=self.TEXT,
            font=ctk.CTkFont(size=30, weight="bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="Real-time Network Monitor",
            text_color=self.MUTED,
            font=ctk.CTkFont(size=14)
        ).pack(anchor="w")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=1, padx=35, pady=20)

        self.status_label = ctk.CTkLabel(
            actions,
            text="●  STARTING",
            text_color=self.AMBER,
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.status_label.pack(side="left", padx=(0, 15))

        self.settings_button = ctk.CTkButton(
            actions,
            text="Settings",
            width=90,
            fg_color="#404040",
            hover_color="#505050",
            command=self.open_settings
        )
        self.settings_button.pack(side="left", padx=(0, 10))

        self.pause_button = ctk.CTkButton(
            actions,
            text="Pause",
            width=90,
            command=self.toggle_monitoring
        )
        self.pause_button.pack(side="left")

    # ==================== DASHBOARD ====================

    def create_dashboard(self):
        self.dashboard = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0
        )
        self.dashboard.grid(row=1, column=0, padx=18, pady=18, sticky="nsew")
        self.dashboard.grid_columnconfigure(0, weight=1)

        self.create_primary_status()
        self.create_graph_card()
        self.create_network_details()
        self.create_session_strip()
        self.create_history_card()

    # ==================== TRACKPAD SCROLLING ====================

    def bind_trackpad_scrolling(self):
        self.bind_all("<MouseWheel>", self.on_mousewheel, add="+")
        self.bind_all("<Button-4>", self.on_linux_scroll_up, add="+")
        self.bind_all("<Button-5>", self.on_linux_scroll_down, add="+")

    def on_mousewheel(self, event):
        try:
            canvas = self.dashboard._parent_canvas

            if event.delta == 0:
                return

            direction = -1 if event.delta > 0 else 1
            strength = max(2, min(8, abs(event.delta)))

            canvas.yview_scroll(direction * strength, "units")

        except (AttributeError, ctk.tkinter.TclError):
            pass

    def on_linux_scroll_up(self, event):
        try:
            self.dashboard._parent_canvas.yview_scroll(-3, "units")
        except AttributeError:
            pass

    def on_linux_scroll_down(self, event):
        try:
            self.dashboard._parent_canvas.yview_scroll(3, "units")
        except AttributeError:
            pass

    # ==================== PRIMARY STATUS ====================

    def create_primary_status(self):
        card = ctk.CTkFrame(self.dashboard, fg_color=self.CARD)
        card.grid(row=0, column=0, padx=5, pady=(0, 10), sticky="ew")
        card.grid_columnconfigure((0, 1, 2), weight=1)

        connection = ctk.CTkFrame(card, fg_color="transparent")
        connection.grid(row=0, column=0, padx=25, pady=22, sticky="nsew")

        ctk.CTkLabel(
            connection,
            text="CONNECTION",
            text_color=self.MUTED,
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w")

        self.quality_label = ctk.CTkLabel(
            connection,
            text="Checking...",
            text_color=self.AMBER,
            font=ctk.CTkFont(size=27, weight="bold")
        )
        self.quality_label.pack(anchor="w", pady=(5, 0))

        self.current_latency_label = ctk.CTkLabel(
            connection,
            text="-- ms",
            text_color=self.AMBER,
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.current_latency_label.pack(anchor="w")

        ctk.CTkLabel(
            connection,
            text="Current latency",
            text_color=self.MUTED
        ).pack(anchor="w")

        download = ctk.CTkFrame(card, fg_color="transparent")
        download.grid(row=0, column=1, padx=25, pady=22, sticky="nsew")

        ctk.CTkLabel(
            download,
            text="↓  DOWNLOAD",
            text_color=self.CYAN,
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w")

        self.download_speed_label = ctk.CTkLabel(
            download,
            text="0 B/s",
            text_color=self.CYAN,
            font=ctk.CTkFont(size=27, weight="bold")
        )
        self.download_speed_label.pack(anchor="w", pady=(5, 0))

        self.total_received_label = ctk.CTkLabel(
            download,
            text="Total: --",
            text_color=self.MUTED
        )
        self.total_received_label.pack(anchor="w")

        upload = ctk.CTkFrame(card, fg_color="transparent")
        upload.grid(row=0, column=2, padx=25, pady=22, sticky="nsew")

        ctk.CTkLabel(
            upload,
            text="↑  UPLOAD",
            text_color=self.PURPLE,
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(anchor="w")

        self.upload_speed_label = ctk.CTkLabel(
            upload,
            text="0 B/s",
            text_color=self.PURPLE,
            font=ctk.CTkFont(size=27, weight="bold")
        )
        self.upload_speed_label.pack(anchor="w", pady=(5, 0))

        self.total_sent_label = ctk.CTkLabel(
            upload,
            text="Total: --",
            text_color=self.MUTED
        )
        self.total_sent_label.pack(anchor="w")

        stats = ctk.CTkFrame(card, fg_color=self.CARD_DARK)
        stats.grid(row=1, column=0, columnspan=3, padx=20, pady=(0, 20), sticky="ew")
        stats.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.average_latency_label = self.create_stat(stats, 0, "AVERAGE", "-- ms")
        self.min_latency_label = self.create_stat(stats, 1, "MINIMUM", "-- ms")
        self.max_latency_label = self.create_stat(stats, 2, "MAXIMUM", "-- ms")

        packet_frame = ctk.CTkFrame(stats, fg_color="transparent")
        packet_frame.grid(row=0, column=3, padx=18, pady=12, sticky="ew")

        ctk.CTkLabel(
            packet_frame,
            text="PACKET LOSS",
            text_color=self.MUTED,
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(anchor="w")

        self.packet_loss_label = ctk.CTkLabel(
            packet_frame,
            text="0.0%",
            text_color=self.GREEN,
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.packet_loss_label.pack(anchor="w")

        self.packet_loss_bar = ctk.CTkProgressBar(
            packet_frame,
            height=6,
            progress_color=self.GREEN
        )
        self.packet_loss_bar.pack(fill="x", pady=(5, 0))
        self.packet_loss_bar.set(0)

    def create_stat(self, parent, column, title, value):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=column, padx=18, pady=12, sticky="w")

        ctk.CTkLabel(
            frame,
            text=title,
            text_color=self.MUTED,
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(anchor="w")

        label = ctk.CTkLabel(
            frame,
            text=value,
            text_color=self.TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        )
        label.pack(anchor="w")

        return label

    # ==================== GRAPH ====================

    def create_graph_card(self):
        card = ctk.CTkFrame(self.dashboard, fg_color=self.CARD)
        card.grid(row=1, column=0, padx=5, pady=10, sticky="ew")

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=22, pady=(18, 0))

        ctk.CTkLabel(
            header,
            text="Live Latency",
            text_color=self.TEXT,
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(side="left")

        self.graph_current_label = ctk.CTkLabel(
            header,
            text="-- ms",
            text_color=self.GREEN,
            font=ctk.CTkFont(size=16, weight="bold")
        )
        self.graph_current_label.pack(side="right")

        graph_frame = ctk.CTkFrame(card, fg_color="transparent", height=300)
        graph_frame.pack(fill="both", expand=True, padx=18, pady=(5, 15))
        graph_frame.pack_propagate(False)

        self.graph_figure = Figure(figsize=(9, 3), dpi=100, facecolor=self.CARD)
        self.graph_axis = self.graph_figure.add_subplot(111)

        self.graph_canvas = FigureCanvasTkAgg(self.graph_figure, master=graph_frame)

        graph_widget = self.graph_canvas.get_tk_widget()
        graph_widget.configure(background=self.CARD, highlightthickness=0)
        graph_widget.pack(fill="both", expand=True)

        self.reset_latency_graph()

    # ==================== NETWORK DETAILS ====================

    def create_network_details(self):
        card = ctk.CTkFrame(self.dashboard, fg_color=self.CARD)
        card.grid(row=2, column=0, padx=5, pady=10, sticky="ew")
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card,
            text="Network Details",
            text_color=self.TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(row=0, column=0, padx=22, pady=15, sticky="w")

        details = ctk.CTkFrame(card, fg_color="transparent")
        details.grid(row=0, column=1, padx=22, pady=15, sticky="e")

        self.local_ip_label = ctk.CTkLabel(details, text="IP: --", text_color=self.MUTED)
        self.local_ip_label.pack(side="left", padx=12)

        self.interface_label = ctk.CTkLabel(details, text="Interface: --", text_color=self.MUTED)
        self.interface_label.pack(side="left", padx=12)

        self.target_label = ctk.CTkLabel(
            details,
            text=f"Target: {self.ping_target}",
            text_color=self.MUTED
        )
        self.target_label.pack(side="left", padx=12)

    # ==================== SESSION ====================

    def create_session_strip(self):
        strip = ctk.CTkFrame(self.dashboard, fg_color=self.CARD_DARK)
        strip.grid(row=3, column=0, padx=5, pady=10, sticky="ew")
        strip.grid_columnconfigure((0, 1, 2), weight=1)

        self.uptime_value = self.create_session_metric(strip, 0, "00:00:00", "UPTIME")
        self.samples_value = self.create_session_metric(strip, 1, "0", "SAMPLES")
        self.disconnects_value = self.create_session_metric(strip, 2, "0", "DISCONNECTS")

    def create_session_metric(self, parent, column, value, title):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=0, column=column, pady=12)

        label = ctk.CTkLabel(
            frame,
            text=value,
            text_color=self.TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        )
        label.pack()

        ctk.CTkLabel(
            frame,
            text=title,
            text_color=self.MUTED,
            font=ctk.CTkFont(size=10, weight="bold")
        ).pack()

        return label

    # ==================== EVENTS ====================

    def create_history_card(self):
        card = ctk.CTkFrame(self.dashboard, fg_color=self.CARD)
        card.grid(row=4, column=0, padx=5, pady=(10, 5), sticky="ew")

        ctk.CTkLabel(
            card,
            text="Connection Events",
            text_color=self.TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(anchor="w", padx=22, pady=(18, 8))

        self.history_textbox = ctk.CTkTextbox(
            card,
            height=125,
            fg_color="transparent",
            text_color=self.TEXT
        )
        self.history_textbox.pack(fill="x", padx=18, pady=(0, 15))

        self.update_history_display()

    # ==================== MONITORING ====================

    def start_monitoring(self, resumed=False):
        if self.monitoring:
            return

        self.monitoring = True
        self.was_online = None
        self.ping_in_progress = False
        self.session_id += 1

        if self.session_start_time is None:
            self.session_start_time = time.time()

        self.pause_button.configure(text="Pause")
        self.set_status("CHECKING")

        self.add_history_event("Monitoring resumed" if resumed else "Monitoring started")
        self.start_ping_worker()

    def pause_monitoring(self):
        if not self.monitoring:
            return

        self.monitoring = False
        self.session_id += 1

        if self.monitor_job is not None:
            self.after_cancel(self.monitor_job)
            self.monitor_job = None

        self.set_status("PAUSED")
        self.pause_button.configure(text="Resume")
        self.add_history_event("Monitoring paused")

    def toggle_monitoring(self):
        if self.monitoring:
            self.pause_monitoring()
        else:
            self.start_monitoring(resumed=True)

    def set_status(self, status):
        colors = {
            "ONLINE": self.GREEN,
            "CHECKING": self.AMBER,
            "PAUSED": self.AMBER,
            "OFFLINE": self.RED
        }

        self.status_label.configure(
            text=f"●  {status}",
            text_color=colors.get(status, self.TEXT)
        )

    # ==================== BACKGROUND PING ====================

    def start_ping_worker(self):
        if not self.monitoring or self.ping_in_progress:
            return

        self.ping_in_progress = True
        current_session = self.session_id

        threading.Thread(
            target=self.ping_worker,
            args=(current_session,),
            daemon=True
        ).start()

    def ping_worker(self, session_id):
        latency = ping_host(self.ping_target)
        self.after(0, lambda: self.process_ping_result(latency, session_id))

    def process_ping_result(self, latency, session_id):
        if session_id != self.session_id:
            return

        self.ping_in_progress = False

        if not self.monitoring:
            return

        self.sample_count += 1
        self.samples_value.configure(text=str(self.sample_count))

        if latency is None:
            self.failed_samples += 1
            self.handle_offline_result()
        else:
            self.handle_online_result(latency)

        self.update_packet_loss()

        if self.monitoring:
            self.monitor_job = self.after(self.monitor_interval, self.start_ping_worker)

    # ==================== LATENCY ====================

    def handle_online_result(self, latency):
        self.latency_history.append(latency)

        if len(self.latency_history) > 60:
            self.latency_history.pop(0)

        average = sum(self.latency_history) / len(self.latency_history)
        minimum = min(self.latency_history)
        maximum = max(self.latency_history)

        quality = self.get_connection_quality(average)
        quality_color = self.get_quality_color(quality)

        self.quality_label.configure(text=quality, text_color=quality_color)
        self.current_latency_label.configure(text=f"{latency:.1f} ms", text_color=quality_color)
        self.graph_current_label.configure(text=f"{latency:.1f} ms", text_color=quality_color)

        self.average_latency_label.configure(text=f"{average:.1f} ms")
        self.min_latency_label.configure(text=f"{minimum:.1f} ms")
        self.max_latency_label.configure(text=f"{maximum:.1f} ms")

        self.set_status("ONLINE")
        self.update_latency_graph(quality_color)

        if self.was_online is False:
            self.add_history_event(f"Connection restored · {latency:.1f} ms")
        elif self.was_online is None:
            self.add_history_event(f"Connection online · {latency:.1f} ms")

        self.was_online = True

    def handle_offline_result(self):
        self.quality_label.configure(text="Offline", text_color=self.RED)
        self.current_latency_label.configure(text="Unavailable", text_color=self.RED)
        self.graph_current_label.configure(text="Offline", text_color=self.RED)

        self.set_status("OFFLINE")

        if self.was_online is True:
            self.disconnect_count += 1
            self.disconnects_value.configure(text=str(self.disconnect_count))
            self.add_history_event("Connection lost")

        elif self.was_online is None:
            self.add_history_event("Connection unavailable")

        self.was_online = False

    def get_connection_quality(self, latency):
        if latency < 30:
            return "Excellent"
        if latency < 60:
            return "Good"
        if latency < 100:
            return "Fair"
        return "Poor"

    def get_quality_color(self, quality):
        colors = {
            "Excellent": self.GREEN,
            "Good": self.CYAN,
            "Fair": self.AMBER,
            "Poor": self.RED
        }

        return colors.get(quality, self.TEXT)

    def update_packet_loss(self):
        packet_loss = 0 if self.sample_count == 0 else (self.failed_samples / self.sample_count) * 100

        if packet_loss == 0:
            color = self.GREEN
        elif packet_loss < 5:
            color = self.AMBER
        else:
            color = self.RED

        self.packet_loss_label.configure(text=f"{packet_loss:.1f}%", text_color=color)
        self.packet_loss_bar.configure(progress_color=color)
        self.packet_loss_bar.set(min(packet_loss / 100, 1))

    # ==================== NETWORK ====================

    def update_network_info(self):
        local_ip = get_local_ip()
        interface = get_active_interface()
        usage = get_network_usage()

        now = time.time()
        elapsed = now - self.previous_usage_time

        upload_speed = 0
        download_speed = 0

        if elapsed > 0:
            upload_speed = max(0, usage["sent"] - self.previous_sent) / elapsed
            download_speed = max(0, usage["received"] - self.previous_received) / elapsed

        self.download_speed_label.configure(text=f"{format_bytes(download_speed)}/s")
        self.upload_speed_label.configure(text=f"{format_bytes(upload_speed)}/s")

        self.total_received_label.configure(text=f"Total: {format_bytes(usage['received'])}")
        self.total_sent_label.configure(text=f"Total: {format_bytes(usage['sent'])}")

        self.local_ip_label.configure(text=f"IP: {local_ip}")
        self.interface_label.configure(text=f"Interface: {interface}")

        self.previous_sent = usage["sent"]
        self.previous_received = usage["received"]
        self.previous_usage_time = now

        self.after(1000, self.update_network_info)

    # ==================== SESSION ====================

    def update_session_time(self):
        elapsed = 0 if self.session_start_time is None else int(time.time() - self.session_start_time)

        hours = elapsed // 3600
        minutes = (elapsed % 3600) // 60
        seconds = elapsed % 60

        self.uptime_value.configure(text=f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        self.after(1000, self.update_session_time)

    # ==================== EVENTS ====================

    def add_history_event(self, message):
        timestamp = datetime.now().strftime("%I:%M:%S %p")
        self.connection_history.insert(0, f"{timestamp}    {message}")

        if len(self.connection_history) > 20:
            self.connection_history.pop()

        self.update_history_display()

    def update_history_display(self):
        self.history_textbox.configure(state="normal")
        self.history_textbox.delete("1.0", "end")

        if self.connection_history:
            self.history_textbox.insert("end", "\n\n".join(self.connection_history))
        else:
            self.history_textbox.insert("end", "No connection events yet.")

        self.history_textbox.configure(state="disabled")

    # ==================== GRAPH ====================

    def update_latency_graph(self, point_color):
        self.graph_axis.clear()

        measurements = list(range(1, len(self.latency_history) + 1))

        self.graph_axis.plot(
            measurements,
            self.latency_history,
            linewidth=2,
            color=self.BLUE
        )

        if len(self.latency_history) > 1:
            baseline = min(self.latency_history)

            self.graph_axis.fill_between(
                measurements,
                self.latency_history,
                baseline,
                color=self.BLUE,
                alpha=0.12
            )

        if self.latency_history:
            self.graph_axis.scatter(
                measurements[-1],
                self.latency_history[-1],
                s=40,
                color=point_color,
                zorder=3
            )

        self.style_graph()
        self.graph_canvas.draw_idle()

    def reset_latency_graph(self):
        self.graph_axis.clear()
        self.style_graph()
        self.graph_canvas.draw_idle()

    def style_graph(self):
        self.graph_figure.set_facecolor(self.CARD)
        self.graph_axis.set_facecolor(self.CARD)

        self.graph_axis.set_xlabel("Measurements", fontsize=9, color=self.MUTED)
        self.graph_axis.set_ylabel("Latency (ms)", fontsize=9, color=self.MUTED)
        self.graph_axis.tick_params(axis="both", labelsize=8, colors=self.MUTED)

        for spine in self.graph_axis.spines.values():
            spine.set_color("#555555")

        self.graph_axis.grid(True, color="#555555", alpha=0.25)
        self.graph_figure.tight_layout(pad=1.3)

    # ==================== SETTINGS ====================

    def open_settings(self):
        window = ctk.CTkToplevel(self)
        window.title("NetGuard Settings")
        window.geometry("430x340")
        window.resizable(False, False)
        window.transient(self)
        window.grab_set()

        ctk.CTkLabel(
            window,
            text="NetGuard Settings",
            font=ctk.CTkFont(size=24, weight="bold")
        ).pack(anchor="w", padx=25, pady=(25, 5))

        ctk.CTkLabel(
            window,
            text="Advanced monitoring options",
            text_color=self.MUTED
        ).pack(anchor="w", padx=25, pady=(0, 20))

        ctk.CTkLabel(window, text="Ping Target").pack(anchor="w", padx=25)

        target_entry = ctk.CTkEntry(window)
        target_entry.pack(fill="x", padx=25, pady=(5, 15))
        target_entry.insert(0, self.ping_target)

        ctk.CTkLabel(window, text="Monitoring Interval").pack(anchor="w", padx=25)

        interval_menu = ctk.CTkOptionMenu(
            window,
            values=["1 second", "2 seconds", "5 seconds", "10 seconds"]
        )
        interval_menu.pack(fill="x", padx=25, pady=(5, 10))
        interval_menu.set(f"{self.monitor_interval // 1000} seconds")

        error_label = ctk.CTkLabel(window, text="", text_color=self.RED)
        error_label.pack(anchor="w", padx=25)

        button_frame = ctk.CTkFrame(window, fg_color="transparent")
        button_frame.pack(fill="x", padx=25, pady=(15, 20))

        def save_settings():
            target = target_entry.get().strip()

            if not target:
                error_label.configure(text="Ping target cannot be empty.")
                return

            self.ping_target = target
            self.monitor_interval = int(interval_menu.get().split()[0]) * 1000
            self.target_label.configure(text=f"Target: {self.ping_target}")

            self.add_history_event("Settings updated")

            if self.monitoring:
                self.pause_monitoring()
                self.start_monitoring(resumed=True)

            window.destroy()

        ctk.CTkButton(
            button_frame,
            text="Cancel",
            width=90,
            fg_color="#404040",
            hover_color="#505050",
            command=window.destroy
        ).pack(side="right")

        ctk.CTkButton(
            button_frame,
            text="Save",
            width=90,
            command=save_settings
        ).pack(side="right", padx=(0, 10))


if __name__ == "__main__":
    app = NetGuardApp()
    app.mainloop()