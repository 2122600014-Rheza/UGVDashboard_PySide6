import math

from pymavlink import mavutil
from PySide6.QtCore import QThread, Signal

from config import ROVER_MODES


class MavlinkWorker(QThread):
    telemetry_received = Signal(dict)
    connection_status = Signal(str)

    def __init__(self, connection_string, baudrate=57600):
        super().__init__()
        self.connection_string = connection_string
        self.baudrate = int(baudrate)
        self.is_running = True
        self.mav_connection = None

    def run(self):
        try:
            self.connection_status.emit(f"Connecting to {self.connection_string}...")

            if self.connection_string.startswith("udpin"):
                self.mav_connection = mavutil.mavlink_connection(self.connection_string)
            else:
                self.mav_connection = mavutil.mavlink_connection(
                    self.connection_string, baudrate=self.baudrate, autoreconnect=True
                )

                self.connection_status.emit("Waiting for Heartbeat...")
                self.mav_connection.mav.heartbeat_send(
                    mavutil.mavlink.MAV_TYPE_GCS,  # type: ignore
                    mavutil.mavlink.MAV_AUTOPILOT_INVALID,  # type: ignore
                    0,
                    0,
                    0,
                )

            target_sys = None
            target_comp = None
            data_received_flag = False

            while self.is_running:
                latest_msgs = {}

                first_msg = self.mav_connection.recv_match(blocking=True, timeout=0.02)
                if not self.is_running:
                    break

                if first_msg:
                    src_sys = first_msg.get_srcSystem()
                    src_comp = first_msg.get_srcComponent()

                    if src_sys != 255:
                        if target_sys is None and first_msg.get_type() == "HEARTBEAT":
                            target_sys = src_sys
                            target_comp = src_comp
                            self.mav_connection.mav.request_data_stream_send(
                                target_sys,
                                target_comp,
                                mavutil.mavlink.MAV_DATA_STREAM_ALL,  # type: ignore
                                10,
                                1,
                            )
                        if target_sys is None or (
                            src_sys == target_sys and src_comp == target_comp
                        ):
                            latest_msgs[first_msg.get_type()] = first_msg

                while True:
                    msg = self.mav_connection.recv_match(blocking=False)
                    if not msg:
                        break
                    src_sys = msg.get_srcSystem()
                    src_comp = msg.get_srcComponent()

                    if src_sys == 255:
                        continue
                    if target_sys and (
                        src_sys != target_sys or src_comp != target_comp
                    ):
                        continue

                    latest_msgs[msg.get_type()] = msg

                if not data_received_flag and target_sys is not None:
                    self.connection_status.emit(f"CONNECTED ({self.connection_string})")
                    data_received_flag = True

                for msg_type, msg in latest_msgs.items():
                    data = {}
                    if msg_type == "HEARTBEAT":
                        is_armed = bool(
                            msg.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED  # type: ignore
                        )
                        mode_id = msg.custom_mode
                        data["armed"] = is_armed
                        data["flight_mode"] = ROVER_MODES.get(
                            mode_id, f"MODE_{mode_id}"
                        )
                        self.telemetry_received.emit(
                            {"type": "HEARTBEAT_STATUS", "data": data}
                        )

                    elif msg_type == "VFR_HUD":
                        speed_ms = msg.groundspeed
                        data["speed_ms"] = speed_ms
                        data["speed_kmh"] = speed_ms * 3.6
                        self.telemetry_received.emit({"type": "SPEED", "data": data})

                    elif msg_type == "SERVO_OUTPUT_RAW":
                        data["pwm_ch1"] = msg.servo1_raw
                        data["pwm_ch3"] = msg.servo3_raw
                        self.telemetry_received.emit(
                            {"type": "MOTOR_PWM", "data": data}
                        )

                    elif msg_type == "SYS_STATUS":
                        data["voltage"] = (
                            msg.voltage_battery / 1000.0
                            if msg.voltage_battery != 65535
                            else 0.0
                        )
                        data["current"] = (
                            msg.current_battery / 100.0
                            if msg.current_battery != -1
                            else 0.0
                        )
                        data["remaining"] = (
                            msg.battery_remaining if msg.battery_remaining != -1 else 0
                        )
                        data["drop_rate_comm"] = msg.drop_rate_comm / 100.0
                        self.telemetry_received.emit({"type": "BMS", "data": data})

                    elif msg_type == "GPS_RAW_INT":
                        fix_map = {
                            0: "No Fix",
                            1: "No Fix",
                            2: "2D Fix",
                            3: "3D Fix",
                            4: "DGPS",
                            5: "RTK Float",
                            6: "RTK Fixed",
                        }
                        data["fix_type"] = fix_map.get(msg.fix_type, "Unknown")
                        data["satellites"] = msg.satellites_visible
                        data["lat"] = msg.lat / 1e7
                        data["lon"] = msg.lon / 1e7
                        data["alt"] = msg.alt / 1000.0
                        data["hdop"] = msg.eph / 100.0 if msg.eph != 65535 else 99.9
                        self.telemetry_received.emit({"type": "GPS", "data": data})

                    elif msg_type == "ATTITUDE":
                        data["roll"] = math.degrees(msg.roll)
                        data["pitch"] = math.degrees(msg.pitch)
                        data["yaw"] = math.degrees(msg.yaw)
                        self.telemetry_received.emit({"type": "ATTITUDE", "data": data})

        except Exception as e:  # noqa: BLE001
            self.connection_status.emit(f"Error: {e!s}")
        finally:
            if self.mav_connection:
                try:
                    self.mav_connection.close()
                except:  # noqa: E722, S110
                    pass
            self.connection_status.emit("DISCONNECTED")

    def stop(self):
        self.is_running = False
        self.wait()
