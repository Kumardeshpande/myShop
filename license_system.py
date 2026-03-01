# -*- coding: utf-8 -*-
# license_system.py
"""
myShop - दुकान व्यवस्थापन प्रणाली
License System - Secure Embedded Version
"""

import sys
import hashlib
import json
import os
import platform
import ctypes
import time
import random
from datetime import datetime
from PySide6.QtWidgets import (QMessageBox, QDialog, QVBoxLayout, QLabel,
                              QPushButton, QHBoxLayout, QApplication,
                              QFrame, QTextEdit)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont

# Windows API for anti-debugging
try:
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.IsDebuggerPresent.restype = wintypes.BOOL
    kernel32.IsDebuggerPresent.argtypes = []
    kernel32.CheckRemoteDebuggerPresent.restype = wintypes.BOOL
    kernel32.CheckRemoteDebuggerPresent.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
    ntdll = ctypes.WinDLL('ntdll', use_last_error=True)
    ntdll.NtQueryInformationProcess.restype = wintypes.LONG
    ntdll.NtQueryInformationProcess.argtypes = [
        wintypes.HANDLE, wintypes.ULONG, ctypes.c_void_p,
        wintypes.ULONG, ctypes.POINTER(wintypes.ULONG)
    ]
    PROCESS_DEBUG_PORT = 7
    WINDOWS_AVAILABLE = True
except Exception:
    WINDOWS_AVAILABLE = False


# ─────────────────────────────────────────────────────────────────────────────
# INTERNAL SECURITY: salt pieces recombined at runtime
# ─────────────────────────────────────────────────────────────────────────────
def _p1(): return "SH" + "OP"
def _p2(): return "LI" + "FE" + "TI" + "ME"
def _p3(): return "SE" + "CU" + "RE" + "20" + "25"
def _base_salt(): return _p1() + "@2025#SECURE"


def _compute_expected_key(hardware_id: str) -> str:
    """Core key derivation - embedded in EXE, never on disk as plain text."""
    hid = hardware_id.strip().upper()
    if len(hid) != 64:
        hid = hashlib.sha512(hid.encode()).hexdigest().upper()[:64]
    salt_a = _p1() + hid[:10] + _p2()
    h1     = hashlib.sha256(salt_a.encode()).hexdigest().upper()
    salt_b = h1[:20] + _p3()
    h2     = hashlib.sha512(salt_b.encode()).hexdigest().upper()
    raw    = h2[:25]
    return '-'.join([raw[i:i+5] for i in range(0, 25, 5)])


def _safe_compare(a: str, b: str) -> bool:
    """Constant-time comparison to resist timing attacks."""
    if len(a) != len(b):
        return False
    result = 0
    for x, y in zip(a, b):
        result |= ord(x) ^ ord(y)
    return result == 0


# ─────────────────────────────────────────────────────────────────────────────
class AntiCrackProtection:

    @staticmethod
    def check_debugger_presence():
        if not WINDOWS_AVAILABLE:
            return False
        try:
            if kernel32.IsDebuggerPresent():
                return True
            is_remote = wintypes.BOOL(False)
            kernel32.CheckRemoteDebuggerPresent(
                kernel32.GetCurrentProcess(), ctypes.byref(is_remote))
            if is_remote.value:
                return True
            dbg_port = wintypes.ULONG()
            r = ntdll.NtQueryInformationProcess(
                kernel32.GetCurrentProcess(), PROCESS_DEBUG_PORT,
                ctypes.byref(dbg_port), ctypes.sizeof(dbg_port), None)
            if r == 0 and dbg_port.value != 0:
                return True
            return False
        except Exception:
            return False

    @staticmethod
    def check_source_file_absent():
        """
        In production EXE: license_system.py must NOT exist next to the EXE.
        If someone drops the extracted .py beside the EXE, we abort.
        """
        try:
            if not getattr(sys, 'frozen', False):
                return True  # Dev mode - skip
            exe_dir = os.path.dirname(sys.executable)
            if os.path.exists(os.path.join(exe_dir, 'license_system.py')):
                return False   # Source found - tampered
            return True
        except Exception:
            return True


# ─────────────────────────────────────────────────────────────────────────────
class LicenseChecker:

    LICENSE_FILE     = "license.key"
    HARDWARE_ID_FILE = "hardware.id"

    def __init__(self):
        self.app = QApplication.instance() or QApplication(sys.argv)
        self._anti_crack()

    def _anti_crack(self):
        if AntiCrackProtection.check_debugger_presence():
            self._crack_dlg("Debugger detected!")
            sys.exit(1)
        if not AntiCrackProtection.check_source_file_absent():
            self._crack_dlg("Unauthorized file detected!")
            sys.exit(1)

    def _crack_dlg(self, msg):
        try:
            m = QMessageBox()
            m.setWindowTitle("Security Error")
            m.setIcon(QMessageBox.Icon.Critical)
            m.setText("Unauthorized access detected!\n\n" + msg)
            m.exec()
        except Exception:
            pass

    # ── Hardware ID ───────────────────────────────────────────────────────────

    @staticmethod
    def get_hardware_id() -> str:
        try:
            info = [
                platform.node(), platform.processor(), platform.machine(),
                str(os.cpu_count()), platform.system(), platform.version(),
            ]
            if platform.system() == 'Windows':
                info.append(str(os.getenv('COMPUTERNAME', '')))
                info.append(str(os.getenv('USERNAME', '')))
                try:
                    import uuid
                    info.append(str(uuid.getnode()))
                except Exception:
                    pass
            raw  = '|'.join(x for x in info if x)
            salt = _base_salt()
            raw  = salt + raw + salt
            return hashlib.sha512(raw.encode()).hexdigest().upper()[:64]
        except Exception:
            fb = f"{platform.node()}-{os.cpu_count()}-{random.randint(1000,9999)}"
            return hashlib.sha512(fb.encode()).hexdigest().upper()[:64]

    @staticmethod
    def save_hardware_id():
        try:
            hid = LicenseChecker.get_hardware_id()
            with open(LicenseChecker.HARDWARE_ID_FILE, 'w') as f:
                f.write(hid)
            return hid
        except Exception:
            return None

    @staticmethod
    def load_license():
        try:
            if os.path.exists(LicenseChecker.LICENSE_FILE):
                with open(LicenseChecker.LICENSE_FILE, 'r') as f:
                    content = f.read().strip()
                if len(content) < 10:
                    return None
                data = json.loads(content)
                if 'key' not in data or 'hardware_id' not in data:
                    return None
                return data
        except Exception:
            pass
        return None

    @staticmethod
    def save_license(license_data: dict) -> bool:
        try:
            with open(LicenseChecker.LICENSE_FILE, 'w', encoding='utf-8') as f:
                json.dump(license_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    @staticmethod
    def validate_license_key(license_key: str, hardware_id: str) -> bool:
        try:
            key = license_key.strip().upper()
            parts = key.split('-')
            if len(parts) != 5:
                return False
            for part in parts:
                if len(part) != 5 or not part.isalnum():
                    return False
            expected = _compute_expected_key(hardware_id)
            return _safe_compare(key, expected)
        except Exception:
            return False

    @staticmethod
    def validate_license_file():
        data = LicenseChecker.load_license()
        if not data:
            return False, "License not found"
        hid = LicenseChecker.get_hardware_id()
        if LicenseChecker.validate_license_key(data.get('key', ''), hid):
            return True, "License valid"
        return False, "Invalid license key"

    @classmethod
    def check_and_show_license(cls):
        try:
            valid, msg = cls.validate_license_file()
            if valid:
                return True, msg
            return cls.show_activation_dialog()
        except Exception as e:
            return cls.show_error_dialog(str(e))

    # ── Activation Dialog ─────────────────────────────────────────────────────

    @classmethod
    def show_activation_dialog(cls):
        dialog = QDialog()
        dialog.setWindowTitle("myShop - \u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u0905\u0945\u0915\u094D\u091F\u093F\u0935\u094D\u0939\u0947\u0936\u0928")
        dialog.setMinimumSize(700, 550)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title = QLabel("\U0001F3EA \u0926\u0941\u0915\u093E\u0928 \u0935\u094D\u092F\u0935\u0938\u094D\u0925\u093E\u092A\u0928 \u092A\u094D\u0930\u0923\u093E\u0932\u0940")
        title.setStyleSheet(
            "font-size:22px;font-weight:bold;color:#2c3e50;"
            "background-color:#ecf0f1;padding:12px;border-radius:8px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Developer contact
        dev_frame = QFrame()
        dev_frame.setStyleSheet(
            "QFrame{background-color:#fff3cd;border:2px solid #ffc107;border-radius:8px;padding:5px;}")
        dev_vl = QVBoxLayout(dev_frame)
        lbl1 = QLabel("\u0938\u0949\u092B\u094D\u091F\u0935\u0947\u0905\u0930 \u0905\u0945\u0915\u094D\u091F\u093F\u0935\u094D\u0939\u0947\u091F \u0915\u0930\u0923\u094D\u092F\u093E\u0938\u093E\u0920\u0940 \u0921\u0947\u0935\u094D\u0939\u0932\u092A\u0930\u0936\u0940 \u0938\u0902\u092A\u0930\u094D\u0915 \u0915\u0930\u093E:")
        lbl1.setStyleSheet("font-size:13px;font-weight:bold;color:#856404;")
        lbl1.setAlignment(Qt.AlignCenter)
        lbl2 = QLabel("\u0921\u0947\u0935\u094D\u0939\u0932\u092A\u0930: \u0936\u094D\u0930\u0940. \u0915\u0941\u092E\u093E\u0930 \u0926\u0947\u0936\u092A\u093E\u0902\u0921\u0947  \u2022  \u092E\u094B\u092C\u093E\u0908\u0932: 9766601516")
        lbl2.setStyleSheet(
            "font-size:15px;font-weight:bold;color:#2c3e50;"
            "background-color:white;padding:6px;border-radius:5px;border:1px solid #ffc107;")
        lbl2.setAlignment(Qt.AlignCenter)
        dev_vl.addWidget(lbl1)
        dev_vl.addWidget(lbl2)
        layout.addWidget(dev_frame)

        # Hardware ID
        hw_frame = QFrame()
        hw_frame.setStyleSheet(
            "QFrame{background-color:#2c3e50;border:2px solid #3498db;border-radius:10px;padding:12px;}")
        hw_hl = QHBoxLayout(hw_frame)
        hw_lbl = QLabel("\u0939\u093E\u0930\u094D\u0921\u0935\u0947\u0905\u0930 \u0906\u092F\u0921\u0940:")
        hw_lbl.setStyleSheet("color:#ecf0f1;font-size:14px;font-weight:bold;")
        hw_lbl.setFixedWidth(130)
        hw_hl.addWidget(hw_lbl)

        hardware_id = cls.get_hardware_id()
        hw_val = QLabel(hardware_id)
        hw_val.setStyleSheet(
            "font-family:'Courier New',monospace;font-size:11px;font-weight:bold;"
            "color:#2ecc71;background:#34495e;padding:8px;"
            "border:1px solid #3498db;border-radius:5px;")
        hw_val.setAlignment(Qt.AlignCenter)
        hw_val.setWordWrap(True)
        hw_hl.addWidget(hw_val, 1)

        copy_btn = QPushButton("\u0915\u0949\u092A\u0940")
        copy_btn.setFixedSize(70, 35)
        copy_btn.setStyleSheet(
            "QPushButton{background-color:#3498db;color:white;font-size:12px;"
            "font-weight:bold;border:none;border-radius:5px;}"
            "QPushButton:hover{background-color:#2980b9;}")

        def do_copy():
            QApplication.clipboard().setText(hardware_id)
            copy_btn.setText("Done!")
            QTimer.singleShot(1500, lambda: copy_btn.setText("\u0915\u0949\u092A\u0940"))

        copy_btn.clicked.connect(do_copy)
        hw_hl.addWidget(copy_btn)
        layout.addWidget(hw_frame)

        # License key input
        lic_lbl = QLabel("\U0001F511 \u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u0915\u0940 \u092F\u0947\u0925\u0947 \u092A\u0947\u0938\u094D\u091F \u0915\u0930\u093E:")
        lic_lbl.setStyleSheet("font-size:14px;font-weight:bold;color:#2c3e50;margin-top:5px;")
        layout.addWidget(lic_lbl)

        lic_input = QTextEdit()
        lic_input.setPlaceholderText("XXXXX-XXXXX-XXXXX-XXXXX-XXXXX")
        lic_input.setMaximumHeight(70)
        lic_input.setStyleSheet(
            "QTextEdit{border:2px solid #4CAF50;border-radius:8px;padding:10px;"
            "font-family:'Courier New',monospace;font-size:14px;background-color:white;}"
            "QTextEdit:focus{border-color:#2196F3;}")
        layout.addWidget(lic_input)

        # Buttons row
        btn_frame = QFrame()
        btn_hl = QHBoxLayout(btn_frame)
        btn_hl.setSpacing(15)

        paste_btn = QPushButton("\U0001F4CB \u092A\u0947\u0938\u094D\u091F \u0915\u0930\u093E")
        paste_btn.setMinimumHeight(45)
        paste_btn.setStyleSheet(
            "QPushButton{background-color:#9b59b6;color:white;font-size:14px;"
            "font-weight:bold;border:none;border-radius:6px;}"
            "QPushButton:hover{background-color:#8e44ad;}")

        def do_paste():
            t = QApplication.clipboard().text()
            if t:
                lic_input.setText(t)
                paste_btn.setText("\u2705 \u092A\u0947\u0938\u094D\u091F \u091D\u093E\u0932\u0947!")
                QTimer.singleShot(1500,
                    lambda: paste_btn.setText("\U0001F4CB \u092A\u0947\u0938\u094D\u091F \u0915\u0930\u093E"))

        paste_btn.clicked.connect(do_paste)
        btn_hl.addWidget(paste_btn)

        act_btn = QPushButton("\u2705 \u0905\u0945\u0915\u094D\u091F\u093F\u0935\u094D\u0939\u0947\u091F \u0915\u0930\u093E")
        act_btn.setMinimumHeight(45)
        act_btn.setStyleSheet(
            "QPushButton{background-color:#4CAF50;color:white;font-size:16px;"
            "font-weight:bold;border:none;border-radius:6px;}"
            "QPushButton:hover{background-color:#45a049;}")

        def do_activate():
            key = lic_input.toPlainText().strip()
            key = key.replace('\n','').replace('\r','').replace(' ','')
            if not key:
                QMessageBox.warning(dialog, "\u26A0\uFE0F \u0938\u093E\u0935\u0927\u093E\u0928",
                    "\u0915\u0943\u092A\u092F\u093E \u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u0915\u0940 \u092A\u094D\u0930\u0935\u093F\u0937\u094D\u091F \u0915\u0930\u093E!")
                return
            if cls.validate_license_key(key, hardware_id):
                data = {
                    'type': 'lifetime', 'key': key,
                    'hardware_id': hardware_id,
                    'activated_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'version': '2.0',
                }
                if cls.save_license(data):
                    cls.save_hardware_id()
                    QMessageBox.information(dialog, "\u2705 \u092F\u0936\u0938\u094D\u0935\u0940",
                        "\u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u092F\u0936\u0938\u094D\u0935\u0940\u0930\u093F\u0924\u094D\u092F\u093E \u0905\u0945\u0915\u094D\u091F\u093F\u0935\u094D\u0939\u0947\u091F \u091D\u093E\u0932\u0947!\n\n\u0938\u0949\u092F\u094D\u091F\u0935\u0947\u0905\u0930 \u092A\u0941\u0928\u094D\u0939\u093E \u0938\u0941\u0930\u0942 \u0939\u094B\u0908\u0932.")
                    dialog.accept()
                    QApplication.quit()
                    os.startfile(sys.executable)
                    sys.exit(0)
                else:
                    QMessageBox.critical(dialog, "\u274C \u0924\u094D\u0930\u0941\u091F\u0940",
                        "\u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u0938\u0947\u0935\u094D\u0939 \u0915\u0930\u0924\u093E\u0928\u093E \u0924\u094D\u0930\u0941\u091F\u0940.")
            else:
                QMessageBox.critical(dialog, "\u274C \u0905\u0935\u0948\u0927 \u0932\u093E\u092F\u0938\u0928\u094D\u0938",
                    "\u0939\u0940 \u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u0915\u0940 \u092F\u093E \u0938\u0902\u0917\u0923\u0915\u093E\u0938\u093E\u0920\u0940 \u0935\u0948\u0927 \u0928\u093E\u0939\u0940.\n\n"
                    "\u0915\u0943\u092A\u092F\u093E \u092F\u094B\u0917\u094D\u092F \u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u0915\u0940 \u092A\u094D\u0930\u0935\u093F\u0937\u094D\u091F \u0915\u0930\u093E.")

        act_btn.clicked.connect(do_activate)
        btn_hl.addWidget(act_btn)
        layout.addWidget(btn_frame)

        exit_btn = QPushButton("\U0001FA9A \u092C\u093E\u0939\u0947\u0930 \u092A\u0921\u093E")
        exit_btn.setMinimumHeight(40)
        exit_btn.setStyleSheet(
            "QPushButton{background-color:#e74c3c;color:white;font-size:14px;"
            "font-weight:bold;border:none;border-radius:6px;}"
            "QPushButton:hover{background-color:#c0392b;}")

        def do_exit():
            r = QMessageBox.question(dialog,
                "\u092C\u093E\u0939\u0947\u0930 \u092A\u0921\u093E",
                "\u0938\u0949\u092F\u094D\u091F\u0935\u0947\u0905\u0930 \u092C\u0902\u0926 \u0915\u0930\u093E\u092F\u091A\u0947?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if r == QMessageBox.StandardButton.Yes:
                sys.exit(0)

        exit_btn.clicked.connect(do_exit)
        layout.addWidget(exit_btn)

        dialog.exec()
        return False, "Activation shown"

    @staticmethod
    def show_error_dialog(error_msg):
        msg = QMessageBox()
        msg.setWindowTitle("\u0924\u094D\u0930\u0941\u091F\u0940")
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setText("\u0932\u093E\u092F\u0938\u0928\u094D\u0938 \u0924\u092A\u093E\u0938\u0923\u0940\u0924 \u0938\u092E\u0938\u094D\u092F\u093E")
        msg.setInformativeText("\u0915\u0943\u092A\u092F\u093E \u092A\u094D\u0930\u0936\u093E\u0938\u0915\u093E\u0936\u0940 \u0938\u0902\u092A\u0930\u094D\u0915 \u0938\u093E\u0927\u093E")
        msg.setDetailedText(f"Error: {error_msg}")
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()
        sys.exit(1)


__all__ = ['LicenseChecker', 'AntiCrackProtection']

if __name__ == '__main__':
    app = QApplication(sys.argv)
    LicenseChecker.show_activation_dialog()
    sys.exit(app.exec())
