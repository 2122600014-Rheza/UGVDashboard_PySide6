import sys

import serial.tools.list_ports
from PySide6.QtCore import Qt, Slot
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config import DARK_THEME_STYLESHEET
from flight_instruments import ArtificialHorizonWidget, CompassWidget
from map_template import HTML_MAP_TEMPLATE
from mavlink_worker import MavlinkWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UGV MAVLink Dashboard - Monitoring & Map System")
        self.resize(950, 680)

        self.setStyleSheet(DARK_THEME_STYLESHEET)
        self.is_armed = None

        main_layout = QVBoxLayout()
        main_layout.setSpacing(8)

        # SECTION 1: CONNECTION SETTINGS
        conn_group = QGroupBox("CONNECTION SETTINGS")
        conn_layout = QHBoxLayout()

        self.combo_mode = QComboBox()
        self.combo_mode.addItems(["Serial (COM / UART)", "UDP Simulator"])
        self.combo_mode.currentIndexChanged.connect(self.toggle_connection_mode)

        self.combo_port = QComboBox()
        self.btn_refresh_ports = QPushButton("Scan")
        self.btn_refresh_ports.setFixedWidth(50)
        self.btn_refresh_ports.clicked.connect(self.scan_serial_ports)

        self.combo_baud = QComboBox()
        self.combo_baud.addItems(["57600", "115200", "921600", "1500000"])

        self.input_udp = QLineEdit("127.0.0.1:14551")
        self.input_udp.setPlaceholderText("127.0.0.1:14551")

        self.btn_connect = QPushButton("CONNECT")
        self.btn_connect.setObjectName("btnConnect")
        self.btn_connect.clicked.connect(self.start_mavlink)

        self.btn_disconnect = QPushButton("DISCONNECT")
        self.btn_disconnect.setObjectName("btnDisconnect")
        self.btn_disconnect.setEnabled(False)
        self.btn_disconnect.clicked.connect(self.stop_mavlink)

        conn_layout.addWidget(self.combo_mode)
        conn_layout.addWidget(self.combo_port)
        conn_layout.addWidget(self.btn_refresh_ports)
        conn_layout.addWidget(self.combo_baud)
        conn_layout.addWidget(self.input_udp)
        conn_layout.addWidget(self.btn_connect)
        conn_layout.addWidget(self.btn_disconnect)

        conn_group.setLayout(conn_layout)
        main_layout.addWidget(conn_group)

        self.status_bar = QLabel("STATUS: DISCONNECTED")
        self.status_bar.setAlignment(Qt.AlignCenter)  # type: ignore
        self.status_bar.setObjectName("statusBar")
        main_layout.addWidget(self.status_bar)

        # SECTION 2: TAB WIDGET
        self.tabs = QTabWidget()

        # TAB 1: TELEMETRY DASHBOARD
        self.tab_dashboard = QWidget()
        dash_layout = QGridLayout(self.tab_dashboard)
        dash_layout.setSpacing(10)

        # CARD 1: VEHICLE ARM & MODE STATUS
        arm_box = QGroupBox("VEHICLE ARM & MODE STATUS")
        arm_layout = QVBoxLayout()
        self.lbl_arm_status = QLabel("DISARMED")
        self.lbl_arm_status.setAlignment(Qt.AlignCenter)  # type: ignore
        self.lbl_arm_status.setStyleSheet(
            "font-size: 26px; font-weight: bold; color: #081018; background-color: #d98729; border-radius: 6px; padding: 12px;"
        )
        self.lbl_mode_status = QLabel("Mode Kontrol: --")
        self.lbl_mode_status.setAlignment(Qt.AlignCenter)  # type: ignore
        self.lbl_mode_status.setStyleSheet(
            "font-size: 14px; font-weight: bold; color: #89b4fa;"
        )
        arm_layout.addWidget(self.lbl_arm_status)
        arm_layout.addWidget(self.lbl_mode_status)
        arm_box.setLayout(arm_layout)
        dash_layout.addWidget(arm_box, 0, 0)

        # CARD 2: ROVER SPEED MONITOR
        speed_box = QGroupBox("ROVER SPEED MONITOR")
        speed_layout = QVBoxLayout()
        speed_layout.setAlignment(Qt.AlignCenter)  # type: ignore
        self.lbl_speed_val = QLabel("0.00")
        self.lbl_speed_val.setStyleSheet(
            "font-size: 36px; font-weight: bold; color: #89b4fa;"
        )
        self.lbl_speed_val.setAlignment(Qt.AlignCenter)  # type: ignore
        self.lbl_speed_unit = QLabel("m/s (0.0 km/h)")
        self.lbl_speed_unit.setStyleSheet("font-size: 13px; color: #a6adc8;")
        self.lbl_speed_unit.setAlignment(Qt.AlignCenter)  # type: ignore
        speed_layout.addWidget(self.lbl_speed_val)
        speed_layout.addWidget(self.lbl_speed_unit)
        speed_box.setLayout(speed_layout)
        dash_layout.addWidget(speed_box, 0, 1)

        # CARD 3: MOTOR PWM SIGNALS
        pwm_box = QGroupBox("MOTOR PWM SIGNALS (CH1 CH3)")
        pwm_layout = QVBoxLayout()
        self.lbl_pwm_ch1 = QLabel("Motor Kiri (CH1): 1500 µs [NETRAL]")
        self.progress_pwm_ch1 = QProgressBar()
        self.progress_pwm_ch1.setRange(1000, 2000)
        self.progress_pwm_ch1.setValue(1500)
        self.progress_pwm_ch1.setFormat("%v µs")

        self.lbl_pwm_ch3 = QLabel("Motor Kanan (CH3): 1500 µs [NETRAL]")
        self.progress_pwm_ch3 = QProgressBar()
        self.progress_pwm_ch3.setRange(1000, 2000)
        self.progress_pwm_ch3.setValue(1500)
        self.progress_pwm_ch3.setFormat("%v µs")

        pwm_layout.addWidget(self.lbl_pwm_ch1)
        pwm_layout.addWidget(self.progress_pwm_ch1)
        pwm_layout.addSpacing(4)
        pwm_layout.addWidget(self.lbl_pwm_ch3)
        pwm_layout.addWidget(self.progress_pwm_ch3)
        pwm_box.setLayout(pwm_layout)
        dash_layout.addWidget(pwm_box, 1, 0)

        # CARD 4: BMS MONITOR
        bms_box = QGroupBox("BATTERY / BMS MONITOR")
        bms_layout = QVBoxLayout()
        self.progress_battery = QProgressBar()
        self.progress_battery.setRange(0, 100)
        self.progress_battery.setValue(0)
        self.progress_battery.setTextVisible(True)
        self.progress_battery.setFormat("%v%")
        self.lbl_voltage = QLabel("Voltage: -- V")
        self.lbl_current = QLabel("Current: -- A")
        bms_layout.addWidget(self.progress_battery)
        bms_layout.addWidget(self.lbl_voltage)
        bms_layout.addWidget(self.lbl_current)
        bms_box.setLayout(bms_layout)
        dash_layout.addWidget(bms_box, 1, 1)

        # CARD 5: GPS TELEMETRY
        gps_box = QGroupBox("GPS TELEMETRY PRECISION")
        gps_layout = QVBoxLayout()
        self.lbl_gps_status = QLabel("GPS Status: No Fix (0 Satellites)")
        self.lbl_gps_status.setStyleSheet("color: #f38ba8; font-weight: bold;")
        self.lbl_gps_hdop = QLabel("HDOP (Presisi): --")
        self.lbl_lat = QLabel("Latitude: --")
        self.lbl_lon = QLabel("Longitude: --")
        gps_layout.addWidget(self.lbl_gps_status)
        gps_layout.addWidget(self.lbl_gps_hdop)
        gps_layout.addWidget(self.lbl_lat)
        gps_layout.addWidget(self.lbl_lon)
        gps_box.setLayout(gps_layout)
        dash_layout.addWidget(gps_box, 2, 0)

        # CARD 6: ATTITUDE & HEALTH SYSTEM (WITH INSTRUMENTS)
        sys_box = QGroupBox("ORIENTATION & FLIGHT INSTRUMENTS")
        sys_layout = QVBoxLayout()

        # Layout Horisontal untuk Visual Gauges
        gauges_layout = QHBoxLayout()

        # Instansiasi Widget Horizon & Kompas
        self.horizon_widget = ArtificialHorizonWidget()
        self.compass_widget = CompassWidget()

        gauges_layout.addWidget(self.horizon_widget)
        gauges_layout.addWidget(self.compass_widget)
        sys_layout.addLayout(gauges_layout)

        # Label Informasi Teks Status
        self.lbl_attitude = QLabel("Roll: 0.00° | Pitch: 0.00° | Yaw: 0.00°")
        self.lbl_attitude.setAlignment(Qt.AlignCenter)  # type: ignore
        self.lbl_attitude.setStyleSheet("font-weight: bold; color: #8ebade;")

        self.lbl_heartbeat = QLabel("Heartbeat: Inactive")
        self.lbl_comm_drop = QLabel("Packet Loss: 0.0 %")

        sys_layout.addWidget(self.lbl_attitude)
        sys_layout.addWidget(self.lbl_heartbeat)
        sys_layout.addWidget(self.lbl_comm_drop)

        sys_box.setLayout(sys_layout)
        dash_layout.addWidget(sys_box, 2, 1)

        # TAB 2: LIVE GPS MAP
        self.tab_map = QWidget()
        map_layout = QVBoxLayout(self.tab_map)
        map_layout.setContentsMargins(4, 4, 4, 4)

        map_info_layout = QHBoxLayout()
        self.lbl_map_coord = QLabel("UGV Position: Lat: -- | Lon: -- | Alt: -- m")
        self.lbl_map_coord.setStyleSheet(
            "font-weight: bold; color: #89b4fa; font-size: 13px;"
        )
        map_info_layout.addWidget(self.lbl_map_coord)
        map_layout.addLayout(map_info_layout)

        self.web_map_view = QWebEngineView()
        self.web_map_view.setHtml(HTML_MAP_TEMPLATE)
        map_layout.addWidget(self.web_map_view)

        self.tabs.addTab(self.tab_dashboard, " Telemetri Dashboard ")
        self.tabs.addTab(self.tab_map, " Live GPS Map ")

        main_layout.addWidget(self.tabs)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

        self.mav_worker = None
        self.scan_serial_ports()
        self.toggle_connection_mode()

    def scan_serial_ports(self):
        self.combo_port.clear()
        ports = serial.tools.list_ports.comports()
        for p in ports:
            self.combo_port.addItem(f"{p.device}", userData=p.device)
        if sys.platform.startswith("linux"):
            self.combo_port.addItem("/dev/ttyTHS1", userData="/dev/ttyTHS1")
            self.combo_port.addItem("/dev/ttyUSB0", userData="/dev/ttyUSB0")
        if self.combo_port.count() == 0:
            self.combo_port.addItem("No COM Port")

    def toggle_connection_mode(self):
        is_serial = self.combo_mode.currentIndex() == 0
        self.combo_port.setVisible(is_serial)
        self.btn_refresh_ports.setVisible(is_serial)
        self.combo_baud.setVisible(is_serial)
        self.input_udp.setVisible(not is_serial)

    def start_mavlink(self):
        if self.mav_worker is not None and self.mav_worker.isRunning():
            return

        if self.combo_mode.currentIndex() == 0:
            port_data = self.combo_port.currentData()
            connection_str = port_data if port_data else self.combo_port.currentText()
        else:
            raw_udp = self.input_udp.text().strip()
            if not raw_udp.startswith("udpin:"):
                connection_str = f"udpin:{raw_udp}"
            else:
                connection_str = raw_udp

        baud_rate = self.combo_baud.currentText()

        self.mav_worker = MavlinkWorker(
            connection_string=connection_str,
            baudrate=baud_rate,  # type: ignore
        )
        self.mav_worker.telemetry_received.connect(self.update_telemetry_ui)
        self.mav_worker.connection_status.connect(self.update_status_ui)
        self.mav_worker.start()

        self.btn_connect.setEnabled(False)
        self.btn_disconnect.setEnabled(True)
        self.combo_mode.setEnabled(False)

    def stop_mavlink(self):
        if self.mav_worker and self.mav_worker.isRunning():
            self.mav_worker.stop()
            self.mav_worker = None

        self.is_armed = None
        self.btn_connect.setEnabled(True)
        self.btn_disconnect.setEnabled(False)
        self.combo_mode.setEnabled(True)

    @Slot(str)
    def update_status_ui(self, status_text):
        self.status_bar.setText(f"STATUS: {status_text.upper()}")
        if "CONNECTED" in status_text:
            self.lbl_heartbeat.setText("Heartbeat: Active (OK)")
            self.lbl_heartbeat.setStyleSheet("color: #a6e3a1;")
        else:
            self.lbl_heartbeat.setText("Heartbeat: Inactive")
            self.lbl_heartbeat.setStyleSheet("color: #f38ba8;")

    @Slot(dict)
    def update_telemetry_ui(self, payload):
        msg_type = payload.get("type")
        data = payload.get("data")

        if msg_type == "HEARTBEAT_STATUS":
            armed = data.get("armed", False)
            mode = data.get("flight_mode", "UNKNOWN")

            if armed != self.is_armed:
                self.is_armed = armed
                if armed:
                    self.lbl_arm_status.setText("ARMED")
                    self.lbl_arm_status.setStyleSheet(
                        "font-size: 26px; font-weight: bold; color: #e6f0fa; background-color: #1a2d42; border-radius: 6px; padding: 12px;"
                    )
                else:
                    self.lbl_arm_status.setText("DISARMED")
                    self.lbl_arm_status.setStyleSheet(
                        "font-size: 26px; font-weight: bold; color: #081018; background-color: #d98729; border-radius: 6px; padding: 12px;"
                    )
            self.lbl_mode_status.setText(f"Mode Kontrol: {mode}")

        elif msg_type == "SPEED":
            v_ms = data.get("speed_ms", 0.0)
            v_kmh = data.get("speed_kmh", 0.0)
            self.lbl_speed_val.setText(f"{v_ms:.2f}")
            self.lbl_speed_unit.setText(f"m/s  ({v_kmh:.1f} km/h)")

        elif msg_type == "MOTOR_PWM":
            pwm1 = data.get("pwm_ch1", 1500)
            pwm3 = data.get("pwm_ch3", 1500)

            state1 = "MAJU" if pwm1 > 1530 else ("MUNDUR" if pwm1 < 1470 else "NETRAL")
            self.lbl_pwm_ch1.setText(f"Motor Kiri (CH1): {pwm1} µs [{state1}]")
            self.progress_pwm_ch1.setValue(pwm1)

            state3 = "MAJU" if pwm3 > 1530 else ("MUNDUR" if pwm3 < 1470 else "NETRAL")
            self.lbl_pwm_ch3.setText(f"Motor Kanan (CH3): {pwm3} µs [{state3}]")
            self.progress_pwm_ch3.setValue(pwm3)

        elif msg_type == "BMS":
            v = data.get("voltage", 0.0)
            c = data.get("current", 0.0)
            p = data.get("remaining", 0)
            drop = data.get("drop_rate_comm", 0.0)

            if p >= 0:
                self.progress_battery.setValue(p)
                if p < 20:
                    self.progress_battery.setStyleSheet(
                        "QProgressBar::chunk { background-color: #f38ba8; }"
                    )
                elif p < 50:
                    self.progress_battery.setStyleSheet(
                        "QProgressBar::chunk { background-color: #f9e2af; }"
                    )
                else:
                    self.progress_battery.setStyleSheet(
                        "QProgressBar::chunk { background-color: #a6e3a1; }"
                    )

            self.lbl_voltage.setText(f"Voltage: {v:.2f} V")
            self.lbl_current.setText(f"Current: {c:.2f} A")
            self.lbl_comm_drop.setText(f"Packet Loss: {drop:.1f} %")

        elif msg_type == "GPS":
            fix = data.get("fix_type", "No Fix")
            sats = data.get("satellites", 0)
            lat = data.get("lat", 0.0)
            lon = data.get("lon", 0.0)
            alt = data.get("alt", 0.0)
            hdop = data.get("hdop", 99.9)

            self.lbl_gps_status.setText(f"GPS Status: {fix} ({sats} Satellites)")
            if "3D" in fix or "RTK" in fix or "DGPS" in fix:
                self.lbl_gps_status.setStyleSheet("color: #a6e3a1; font-weight: bold;")
            else:
                self.lbl_gps_status.setStyleSheet("color: #f38ba8; font-weight: bold;")

            self.lbl_gps_hdop.setText(f"HDOP (Presisi): {hdop:.2f}")
            self.lbl_lat.setText(f"Latitude: {lat:.7f}°")
            self.lbl_lon.setText(f"Longitude: {lon:.7f}°")

            if lat != 0.0 and lon != 0.0:
                self.lbl_map_coord.setText(
                    f"UGV Position: Lat: {lat:.7f}° | Lon: {lon:.7f}° | Alt: {alt:.2f} m"
                )
                js_code = f"updateLocation({lat}, {lon});"
                self.web_map_view.page().runJavaScript(js_code)

        # 6. ATTITUDE & HEADING DATA UPDATE
        elif msg_type == "ATTITUDE":
            r = data.get("roll", 0.0)
            p = data.get("pitch", 0.0)
            y = data.get("yaw", 0.0)

            # Format Yaw ke rentang 0-360 derajat untuk Kompas
            heading = y if y >= 0 else (360.0 + y)

            self.lbl_attitude.setText(
                f"Roll: {r:.2f}° | Pitch: {p:.2f}° | Yaw: {heading:.2f}°"
            )

            # Update visual dial instrumen real-time
            self.horizon_widget.set_attitude(roll=r, pitch=p)
            self.compass_widget.set_heading(heading=heading)

    def closeEvent(self, event):
        if self.mav_worker and self.mav_worker.isRunning():
            self.mav_worker.stop()
        event.accept()
