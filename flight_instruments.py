import math  # noqa: F401

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget


class ArtificialHorizonWidget(QWidget):
    """Widget Artificial Horizon (Attitude Indicator)"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.roll = 0.0  # Derajat (-180 ke 180)
        self.pitch = 0.0  # Derajat (-90 ke 90)
        self.setMinimumSize(150, 150)

    def set_attitude(self, roll, pitch):
        self.roll = roll
        self.pitch = pitch
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)  # type: ignore

        w, h = self.width(), self.height()
        radius = min(w, h) / 2.0 - 4
        center = QPointF(w / 2.0, h / 2.0)

        # 1. Batasi area gambar dalam lingkaran (Clipping Path)
        clip_path = QPainterPath()
        clip_path.addEllipse(center, radius, radius)
        painter.setClipPath(clip_path)

        # 2. Gambar Background (Langit & Tanah)
        painter.save()
        painter.translate(center)
        painter.rotate(-self.roll)  # Rotasi sesuai Roll

        # Pergeseran Pitch (1 derajat = 2.5 piksel)
        pitch_offset = self.pitch * 2.5
        painter.translate(0, pitch_offset)

        # Sky (Langit - Blue Slate)
        sky_rect = QRectF(-radius * 2, -radius * 3, radius * 4, radius * 3)
        painter.fillRect(sky_rect, QColor("#1e3a5f"))

        # Ground (Tanah - Dark Amber/Brown)
        ground_rect = QRectF(-radius * 2, 0, radius * 4, radius * 3)
        painter.fillRect(ground_rect, QColor("#3d2914"))

        # Garis Cakrawala (Horizon Line)
        painter.setPen(QPen(QColor("#ffffff"), 2))
        painter.drawLine(int(-radius * 2), 0, int(radius * 2), 0)

        # Tangga Pitch (Pitch Ladder Lines)
        painter.setPen(QPen(QColor("#e6f0fa"), 1, Qt.DashLine))  # type: ignore
        for p in [-20, -10, 10, 20]:
            y_pos = -p * 2.5
            painter.drawLine((-15), int(y_pos), 15, int(y_pos))

        painter.restore()

        # 3. Restorasi Clip & Gambar Indikator Pesawat/UGV Tetap (Center Reticle)
        painter.setClipping(False)
        pen_gold = QPen(QColor("#d98729"), 3)
        painter.setPen(pen_gold)

        # Titik Tengah
        painter.drawPoint(center)

        # Wings (Garis Sayap Kiri & Kanan)
        painter.drawLine(
            int(center.x() - 40), int(center.y()), int(center.x() - 10), int(center.y())
        )
        painter.drawLine(
            int(center.x() - 10),
            int(center.y()),
            int(center.x() - 10),
            int(center.y() + 6),
        )

        painter.drawLine(
            int(center.x() + 10), int(center.y()), int(center.x() + 40), int(center.y())
        )
        painter.drawLine(
            int(center.x() + 10),
            int(center.y()),
            int(center.x() + 10),
            int(center.y() + 6),
        )

        # Ring Bingkai Outer
        painter.setPen(QPen(QColor("#1a2d42"), 4))
        painter.drawEllipse(center, radius, radius)
        painter.setPen(QPen(QColor("#d98729"), 1))
        painter.drawEllipse(center, radius - 2, radius - 2)


class CompassWidget(QWidget):
    """Widget Kompas / Heading Dial Indicator"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.heading = 0.0  # Derajat (0 - 360)
        self.setMinimumSize(150, 150)

    def set_heading(self, heading):
        self.heading = heading % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)  # type: ignore

        w, h = self.width(), self.height()
        radius = min(w, h) / 2.0 - 4
        center = QPointF(w / 2.0, h / 2.0)

        # 1. Background Dial
        painter.setPen(QPen(QColor("#1a2d42"), 2))
        painter.setBrush(QBrush(QColor("#122236")))
        painter.drawEllipse(center, radius, radius)

        # 2. Rotasi Peta Angin Sesuai Heading
        painter.save()
        painter.translate(center)
        painter.rotate(-self.heading)

        font = QFont("Arial", 9, QFont.Bold)  # type: ignore
        painter.setFont(font)

        # Tanda Titik Kardinal & Strip Garis (Ticks)
        cardinals = {0: "N", 90: "E", 180: "S", 270: "W"}

        for deg in range(0, 360, 15):
            painter.save()
            painter.rotate(deg)

            if deg in cardinals:
                # Text Mata Angin Utama
                painter.setPen(
                    QPen(QColor("#d98729") if deg == 0 else QColor("#e6f0fa"))
                )
                painter.drawText(
                    -10,
                    int(-radius + 20),
                    20,
                    15,
                    Qt.AlignCenter,  # type: ignore
                    cardinals[deg],  # type: ignore
                )
                painter.setPen(QPen(QColor("#d98729"), 2))
                painter.drawLine(0, int(-radius + 2), 0, int(-radius + 8))
            else:
                # Sub-ticks
                painter.setPen(QPen(QColor("#829bb0"), 1))
                painter.drawLine(0, int(-radius + 2), 0, int(-radius + 6))

            painter.restore()

        painter.restore()

        # 3. Penunjuk Arah Utama Tetap di Atas (North Lubber Line / Arrow)
        painter.setPen(Qt.NoPen)  # type: ignore
        painter.setBrush(QBrush(QColor("#d98729")))

        # Segitiga Panah Top Pointer
        top_arrow = [
            QPointF(center.x(), center.y() - radius + 2),
            QPointF(center.x() - 6, center.y() - radius + 12),
            QPointF(center.x() + 6, center.y() - radius + 12),
        ]
        painter.drawPolygon(top_arrow)

        # Teks Angka Heading di Tengah Dial
        font_center = QFont("Consolas", 10, QFont.Bold)  # type: ignore
        painter.setFont(font_center)
        painter.setPen(QPen(QColor("#8ebade")))
        painter.drawText(
            int(center.x() - 30),
            int(center.y() - 10),
            60,
            20,
            Qt.AlignCenter,  # type: ignore
            f"{int(self.heading):03d}°",
        )
