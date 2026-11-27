# Mapping Mode ArduPilot Rover
ROVER_MODES = {
    0: "MANUAL",
    1: "ACRO",
    3: "STEERING",
    4: "HOLD",
    5: "LOITER",
    10: "AUTO",
    11: "RTL",
    15: "GUIDED",
}

DARK_THEME_STYLESHEET = """
QMainWindow { 
    background-color: #081018; 
}

QGroupBox {
    color: #e6f0fa;
    font-weight: bold;
    font-size: 11px;
    letter-spacing: 0.5px;
    border: 1px solid #1a2d42;
    border-radius: 6px;
    margin-top: 8px;
    padding-top: 10px;
    background-color: #0d1926;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #8ebade;
    font-weight: bold;
}

QLabel { 
    color: #829bb0; 
    font-size: 12px; 
}

#statusBar {
    background-color: #122236;
    color: #d98729;
    font-weight: bold;
    padding: 6px;
    border-radius: 4px;
    border: 1px solid #1a2d42;
    font-size: 13px;
    letter-spacing: 1px;
}

QComboBox, QLineEdit {
    background-color: #122236;
    color: #e6f0fa;
    border: 1px solid #1a2d42;
    border-radius: 4px;
    padding: 5px 8px;
}

QComboBox:hover, QLineEdit:focus {
    border: 1px solid #d98729;
}

QPushButton {
    background-color: #1a2d42;
    color: #e6f0fa;
    border: 1px solid #243b55;
    border-radius: 4px;
    padding: 6px 12px;
    font-weight: bold;
    letter-spacing: 0.5px;
}

QPushButton:hover { 
    background-color: #243b55; 
    border-color: #8ebade;
}

#btnConnect { 
    background-color: #d98729; 
    color: #081018; 
    border: none;
}

#btnConnect:hover { 
    background-color: #eb9838; 
}

#btnDisconnect { 
    background-color: #8c2626; 
    color: #ffffff; 
    border: none;
}

#btnDisconnect:hover { 
    background-color: #a83232; 
}

QProgressBar {
    background-color: #122236;
    color: #ffffff;
    border: 1px solid #1a2d42;
    border-radius: 4px;
    text-align: center;
    font-weight: bold;
    height: 18px;
}

QProgressBar::chunk { 
    background-color: #d98729; 
    border-radius: 3px; 
}

/* Styling Tab Widget */
QTabWidget::pane {
    border: 1px solid #1a2d42;
    background-color: #081018;
    border-radius: 6px;
}

QTabBar::tab {
    background-color: #0d1926;
    color: #829bb0;
    padding: 8px 18px;
    border: 1px solid #1a2d42;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    margin-right: 3px;
    font-weight: bold;
    font-size: 11px;
    letter-spacing: 0.5px;
}

QTabBar::tab:selected {
    background-color: #d98729;
    color: #081018;
    border-color: #d98729;
}

QTabBar::tab:hover:!selected {
    background-color: #1a2d42;
    color: #e6f0fa;
}
"""
