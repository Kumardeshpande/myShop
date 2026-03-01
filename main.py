import os
os.environ["QT_LOGGING_RULES"] = "qt.qpa.fonts.warning=false"
os.environ["QT_DEVICE_PIXEL_RATIO"] = "0"
os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
os.environ["QT_SCREEN_SCALE_FACTORS"] = "1"
os.environ["QT_SCALE_FACTOR"] = "1"
import sys
import warnings
warnings.filterwarnings("ignore", category=UserWarning)
import sqlite3
import datetime
from datetime import datetime, timedelta
import hashlib
import json
import shutil
import random
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QTabWidget, QPushButton, QLabel, QLineEdit, QTableWidget,
                             QTableWidgetItem, QMessageBox, QComboBox, QDateEdit,
                             QTextEdit, QGroupBox, QFormLayout, QSpinBox, QDoubleSpinBox,
                             QFileDialog, QDialog, QDialogButtonBox, QCheckBox, QListWidget,
                             QHeaderView, QFrame, QInputDialog, QSplitter, QGridLayout,
                             QAbstractItemView, QScrollArea, QSizePolicy)
from PySide6.QtCore import Qt, QDate, QTimer, QLocale, QEvent, QObject, Signal
from PySide6.QtGui import QFont, QIcon, QPixmap, QFontDatabase, QKeyEvent, QColor, QKeySequence
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from typing import Tuple, List, Any

# ======================================================================
# 🔐 LICENSE LOADING - हा नवीन भाग आहे
# ======================================================================

import importlib.util

def load_license_module():
    """License module लोड करा - Secure version"""

    # Frozen EXE: license_system is compiled into the bundle
    if getattr(sys, 'frozen', False):
        try:
            import license_system
            return license_system
        except ImportError as e:
            print(f"License bundle import error: {e}")
            return None

    # Development mode: load from .py file
    current_dir = os.path.dirname(os.path.abspath(__file__))
    license_path = os.path.join(current_dir, 'license_system.py')
    if os.path.exists(license_path):
        try:
            spec = importlib.util.spec_from_file_location("license_system", license_path)
            license_system = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(license_system)
            return license_system
        except Exception as e:
            print(f"License load error: {e}")
            return None
    else:
        print(f"license_system.py not found at: {license_path}")
        return None

# License module load करा
license_module = load_license_module()

if license_module is None:
    print("Fatal Error: License system could not be loaded!")
    sys.exit(1)

# LicenseChecker extract करा
try:
    LicenseChecker = license_module.LicenseChecker
    print("✅ LicenseChecker extracted")
except AttributeError:
    print("❌ LicenseChecker not found in module")
    sys.exit(1)
# Language translations dictionary
TRANSLATIONS = {
    'mr': {  # मराठी
        'login_title': 'लॉगिन - दुकान व्यवस्थापन प्रणाली',
        'language_select': 'भाषा निवड | Select Language:',
        'username': 'वापरकर्तानाव :',
        'password': 'पासवर्ड :',
        'theme': '🎨 थीम :',
        'login': 'लॉगिन करा',
        'cancel': 'रद्द करा',
        'error': 'त्रुटी',
        'wrong_credentials': 'चुकीचे वापरकर्तानाव किंवा पासवर्ड',
        'please_enter': 'कृपया वापरकर्तानाव आणि पासवर्ड टाका',
        'transactions': 'व्यवहार',
        'sales': 'विक्री',
        'search': 'शोधा',
        'print_bill': '🖨️ बिल प्रिंट करा',
        'bill': 'बिल',
        'date': 'तारीख',
        'type': 'प्रकार',
        'customer': 'ग्राहक',
        'amount': 'रक्कम',
        'notes': 'नोंद',
        'select_transaction': 'कृपया एक व्यवहार निवडा',
        'bill_preview': 'बिल पूर्वावलोकन',
        'success': 'यश',
        'print': 'प्रिंट करा',
        'close': 'बंद करा',
    },
    'en': {  # English
        'login_title': 'Login - Shop Management System',
        'language_select': 'Select Language | भाषा निवड:',
        'username': 'Username:',
        'password': 'Password:',
        'theme': '🎨 Theme:',
        'login': 'Login',
        'cancel': 'Cancel',
        'error': 'Error',
        'wrong_credentials': 'Wrong username or password',
        'please_enter': 'Please enter username and password',
        'transactions': 'Transactions',
        'sales': 'Sales',
        'search': 'Search',
        'print_bill': '🖨️ Print Bill',
        'bill': 'Bill',
        'date': 'Date',
        'type': 'Type',
        'customer': 'Customer',
        'amount': 'Amount',
        'notes': 'Notes',
        'select_transaction': 'Please select a transaction to print',
        'bill_preview': 'Bill Preview',
        'success': 'Success',
        'print': 'Print',
        'close': 'Close',
    }
}

def get_text(key, language='mr'):
    """Get translated text"""
    return TRANSLATIONS.get(language, TRANSLATIONS['mr']).get(key, key)

def get_transaction_type_from_payment(paid_amount, discount_after_amount):
    """
    भुगतान रक्कम के आधार पर transaction type निर्धारित करें:
    - paid_amount == discount_after_amount → "रोख" (Cash)
    - 0 < paid_amount < discount_after_amount → "आंशिक उधारी" (Partial)
    - paid_amount == 0 → "उधारी" (Credit)
    """
    if abs(paid_amount - discount_after_amount) < 0.01:  # Float comparison
        return "रोख"
    elif paid_amount > 0:
        return "आंशिक उधारी"
    else:
        return "उधारी"

GDRIVE_CLIENT_CONFIG = {
    "installed": {
        "client_id":     "YOUR_CLIENT_ID.apps.googleusercontent.com",
        "client_secret": "YOUR_CLIENT_SECRET",
        "auth_uri":      "https://accounts.google.com/o/oauth2/auth",
        "token_uri":     "https://oauth2.googleapis.com/token",
        "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"]
    }
}
GDRIVE_TOKEN_FILE = 'gdrive_token.json'
GDRIVE_SCOPES    = ['https://www.googleapis.com/auth/drive.file',
                    'https://www.googleapis.com/auth/userinfo.email',
                    'openid']
class MarathiNumberProcessor:
    """मराठी अंक प्रोसेस करण्यासाठी हेल्पर क्लास"""
    MARATHI_TO_ENGLISH = {
        '०': '0', '१': '1', '२': '2', '३': '3', '४': '4',
        '५': '5', '६': '6', '७': '7', '८': '8', '९': '9'
    }
    @staticmethod
    def convert_marathi_to_english(text):
        """मराठी अंकांना इंग्रजी अंकांमध्ये रूपांतरित करा"""
        if not text:
            return text
        result = ''
        for char in str(text):
            if char in MarathiNumberProcessor.MARATHI_TO_ENGLISH:
                result += MarathiNumberProcessor.MARATHI_TO_ENGLISH[char]
            else:
                result += char
        return result
    @staticmethod
    def is_marathi_number(char):
        """चार मराठी अंक आहे का ते तपासा"""
        return char in MarathiNumberProcessor.MARATHI_TO_ENGLISH
class EnterKeyFilter(QObject):
    """Enter key event filter for all input widgets"""
    def __init__(self, parent=None, next_widget=None):
        super().__init__(parent)
        self.next_widget = next_widget
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
                if isinstance(obj, QTextEdit) and not obj.isReadOnly():
                    return False
                if self.next_widget and self.next_widget.isEnabled():
                    self.next_widget.setFocus()
                    return True
                else:
                    parent = obj.parent()
                    while parent:
                        if hasattr(parent, 'focusNextPrevChild') and parent.focusNextPrevChild(True):
                            return True
                        parent = parent.parent()
                    return True
            elif event.key() == Qt.Key_Escape:
                parent = obj.parent()
                while parent:
                    if isinstance(parent, QDialog):
                        parent.reject()
                        return True
                    parent = parent.parent()
        return super().eventFilter(obj, event)
class MarathiKeyFilter(QObject):
    """SpinBox च्या internal lineEdit वर install करा - Marathi digit → English digit"""
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            key_text = event.text()
            if key_text and len(key_text) == 1 and ord(key_text) >= 0x966 and ord(key_text) <= 0x96F:
                english_char = MarathiNumberProcessor.MARATHI_TO_ENGLISH[key_text]
                new_event = QKeyEvent(QEvent.Type.KeyPress, ord(english_char), event.modifiers(), english_char)
                QApplication.sendEvent(obj, new_event)
                return True  # original Marathi event block करा
        return False
class HoverStatusFilter(QObject):
    """सर्व widgets वर mouse hover झाल्यावर status bar मध्ये माहिती दाखवा"""
    def __init__(self, statusbar):
        super().__init__()
        self._sb_ref = statusbar  # may be callable (lambda) or direct QStatusBar
        self._default = 'तयार | मराठी अंक: ०,१,२,३,४,५,६,७,८,९ टाइप करता येतात'
    def _sb(self):
        """statusbar मिळवा — callable असल्यास call करा"""
        if callable(self._sb_ref):
            return self._sb_ref()
        return self._sb_ref
    def eventFilter(self, obj, event):
        try:
            sb = self._sb()
            if sb is None:
                return False
            if event.type() == QEvent.Type.Enter:
                msg = self._get_info(obj)
                if msg:
                    sb.showMessage(msg)
            elif event.type() == QEvent.Type.Leave:
                sb.showMessage(self._default)
        except Exception:
            pass
        return False
    def _get_info(self, w):
        tip = w.toolTip() if hasattr(w, 'toolTip') else ''
        if tip and tip.strip():
            return tip.strip()
        if isinstance(w, QPushButton):
            t = w.text().strip()
            return f'🔘 बटन: {t}' if t else '🔘 बटन'
        if isinstance(w, QCheckBox):
            t = w.text().strip()
            s = '✔ चालू' if w.isChecked() else '✘ बंद'
            return f'☑ {t}  [{s}]' if t else f'☑ चेकबॉक्स  [{s}]'
        if isinstance(w, QLineEdit):
            ph = w.placeholderText() if hasattr(w, 'placeholderText') else ''
            return f'✏ इनपुट: {ph}' if ph else '✏ टेक्स्ट बॉक्स'
        if isinstance(w, QTextEdit):
            ph = w.placeholderText() if hasattr(w, 'placeholderText') else ''
            return f'📝 {ph}' if ph else '📝 मल्टिलाइन बॉक्स'
        if isinstance(w, QComboBox):
            cur = w.currentText()
            cnt = w.count()
            return f'🔽 निवड: {cur}  ({cnt} पर्याय)' if cur else '🔽 ड्रॉपडाऊन'
        if isinstance(w, (QSpinBox, QDoubleSpinBox)):
            return f'🔢 संख्या  (min:{w.minimum()}  max:{w.maximum()})'
        if isinstance(w, QDateEdit):
            return f'📅 तारीख: {w.date().toString("dd-MM-yyyy")}'
        if isinstance(w, QTableWidget):
            return f'📋 तक्ता — {w.rowCount()} ओळी × {w.columnCount()} स्तंभ'
        if isinstance(w, QGroupBox):
            t = w.title().strip()
            return f'📦 विभाग: {t}' if t else None
        if isinstance(w, QLabel):
            t = w.text().strip()
            if t and len(t) > 1 and not t.startswith('<'):
                return f'ℹ {t[:70]}'
        if isinstance(w, QTabWidget):
            idx = w.currentIndex()
            t = w.tabText(idx) if idx >= 0 else ''
            return f'📑 टॅब: {t}' if t else '📑 टॅब'
        return None
class BaseLineEdit(QLineEdit):
    """Base class for all line edits with enter key handling and Marathi number support"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ignore_text_change = False
        self.textChanged.connect(self.on_text_changed)
        self.installEventFilter(self.create_event_filter())
    def create_event_filter(self):
        return EnterKeyFilter(self)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            key_text = event.text()
            if key_text and len(key_text) == 1:
                if ord(key_text) >= 0x966 and ord(key_text) <= 0x96F:
                    super().keyPressEvent(event)
                    return
            super().keyPressEvent(event)
    def on_text_changed(self, text):
        """टेक्स्ट बदलल्यावर कॉल होईल"""
        if self.ignore_text_change:
            return
        cursor_pos = self.cursorPosition()
        converted_text = MarathiNumberProcessor.convert_marathi_to_english(text)
        if converted_text != text:
            self.ignore_text_change = True
            self.setText(converted_text)
            self.setCursorPosition(cursor_pos)
            self.ignore_text_change = False
    def text(self):
        """टेक्स्ट रिटर्न करा (इंग्रजी अंकांमध्ये)"""
        return MarathiNumberProcessor.convert_marathi_to_english(super().text())
class BaseComboBox(QComboBox):
    """Base class for all combo boxes with enter key handling and Marathi number support"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.installEventFilter(self.create_event_filter())
        if self.lineEdit():
            self.lineEdit().installEventFilter(self.create_event_filter())
            self.lineEdit().textChanged.connect(self.on_lineedit_text_changed)
            self.lineEdit().ignore_text_change = False
    def create_event_filter(self):
        return EnterKeyFilter(self)
    def on_lineedit_text_changed(self, text):
        """लाइन एडिटमध्ये टेक्स्ट बदलल्यावर"""
        line_edit = self.lineEdit()
        if hasattr(line_edit, 'ignore_text_change') and line_edit.ignore_text_change:
            return
        cursor_pos = line_edit.cursorPosition()
        converted_text = MarathiNumberProcessor.convert_marathi_to_english(text)
        if converted_text != text:
            line_edit.ignore_text_change = True
            line_edit.setText(converted_text)
            line_edit.setCursorPosition(cursor_pos)
            line_edit.ignore_text_change = False
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
    def currentText(self):
        """करंट टेक्स्ट रिटर्न करा (इंग्रजी अंकांमध्ये)"""
        return MarathiNumberProcessor.convert_marathi_to_english(super().currentText())
class BaseSpinBox(QSpinBox):
    """Base class for spin boxes with enter key handling and Marathi number support"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(self.create_event_filter())
        if self.lineEdit():
            self.lineEdit().installEventFilter(self.create_event_filter())
            self._marathi_filter = MarathiKeyFilter(self)
            self.lineEdit().installEventFilter(self._marathi_filter)
    def create_event_filter(self):
        return EnterKeyFilter(self)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
class BaseDoubleSpinBox(QDoubleSpinBox):
    """Base class for double spin boxes with enter key handling and Marathi number support"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(self.create_event_filter())
        if self.lineEdit():
            self.lineEdit().installEventFilter(self.create_event_filter())
            self._marathi_filter = MarathiKeyFilter(self)
            self.lineEdit().installEventFilter(self._marathi_filter)
    def create_event_filter(self):
        return EnterKeyFilter(self)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
class BaseDateEdit(QDateEdit):
    """Base class for date edits with enter key handling"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(self.create_event_filter())
        if self.lineEdit():
            self.lineEdit().installEventFilter(self.create_event_filter())
    def create_event_filter(self):
        return EnterKeyFilter(self)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
class BaseTextEdit(QTextEdit):
    """Base class for text edits with enter key handling"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(self.create_event_filter())
    def create_event_filter(self):
        return EnterKeyFilter(self)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            if not event.modifiers() & Qt.ControlModifier:
                self.focusNextChild()
                return
        super().keyPressEvent(event)
class MarathiLineEdit(BaseLineEdit):
    """मराठी अंक सपोर्ट असलेले LineEdit"""
    pass
class MarathiComboBox(BaseComboBox):
    """मराठी अंक सपोर्ट असलेले ComboBox"""
    pass
class MarathiSpinBox(BaseSpinBox):
    """मराठी अंक सपोर्ट असलेले SpinBox"""
    pass
class MarathiDoubleSpinBox(BaseDoubleSpinBox):
    """मराठी अंक सपोर्ट असलेले DoubleSpinBox"""
    pass
class PlainLineEdit(QLineEdit):
    """साधा TextBox - अप-डाऊन एरो निघून जातील"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(EnterKeyFilter(self))
        self.ignore_text_change = False
        self.textChanged.connect(self.on_text_changed)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            key_text = event.text()
            if key_text and len(key_text) == 1:
                if ord(key_text) >= 0x966 and ord(key_text) <= 0x96F:
                    super().keyPressEvent(event)
                    return
            super().keyPressEvent(event)
    def on_text_changed(self, text):
        """टेक्स्ट बदलल्यावर कॉल होईल"""
        if self.ignore_text_change:
            return
        cursor_pos = self.cursorPosition()
        converted_text = MarathiNumberProcessor.convert_marathi_to_english(text)
        if converted_text != text:
            self.ignore_text_change = True
            self.setText(converted_text)
            self.setCursorPosition(cursor_pos)
            self.ignore_text_change = False
    def text(self):
        """टेक्स्ट रिटर्न करा (इंग्रजी अंकांमध्ये)"""
        return MarathiNumberProcessor.convert_marathi_to_english(super().text())
class NumberLineEdit(PlainLineEdit):
    """Drop-in replacement for QDoubleSpinBox - no up/down arrow key value changes"""
    valueChanged = Signal(float)
    def __init__(self, parent=None):
        super().__init__(parent)
        self._min = 0.0
        self._max = 999999999.0
        self._prefix = ""
        self._suffix = ""
        self._ignore_change = False
        self.textChanged.connect(self._emit_value_changed)
    def _emit_value_changed(self, text):
        if not self._ignore_change:
            self.valueChanged.emit(self.value())
    def value(self):
        text = super().text().strip()
        if self._prefix and text.startswith(self._prefix.strip()):
            text = text[len(self._prefix.strip()):]
        if self._suffix and text.endswith(self._suffix.strip()):
            text = text[:-len(self._suffix.strip())]
        text = text.strip().replace(',', '')
        try:
            return float(text) if text else 0.0
        except:
            return 0.0
    def setValue(self, v):
        try:
            val = float(v)
            self._ignore_change = True
            self.setText(f"{val:.2f}" if val != int(val) else f"{int(val)}")
            self._ignore_change = False
            self.valueChanged.emit(val)
        except:
            self.setText("0")
    def setRange(self, min_val, max_val):
        self._min = float(min_val)
        self._max = float(max_val)
    def setMinimum(self, val):
        self._min = float(val)
    def setMaximum(self, val):
        self._max = float(val)
    def setPrefix(self, prefix):
        self._prefix = prefix
    def setSuffix(self, suffix):
        self._suffix = suffix
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Down):
            event.ignore()
            return
        super().keyPressEvent(event)
class IntNumberLineEdit(PlainLineEdit):
    """Drop-in replacement for QSpinBox - no up/down arrow key value changes"""
    valueChanged = Signal(int)
    def __init__(self, parent=None):
        super().__init__(parent)
        self._min = 0
        self._max = 999999999
        self._ignore_change = False
        self.textChanged.connect(self._emit_value_changed)
    def _emit_value_changed(self, text):
        if not self._ignore_change:
            self.valueChanged.emit(self.value())
    def value(self):
        text = super().text().strip().replace(',', '')
        try:
            return int(float(text)) if text else 0
        except:
            return 0
    def setValue(self, v):
        try:
            self._ignore_change = True
            self.setText(str(int(v)))
            self._ignore_change = False
            self.valueChanged.emit(int(v))
        except:
            self.setText("1")
    def setRange(self, min_val, max_val):
        self._min = int(min_val)
        self._max = int(max_val)
    def setMinimum(self, val):
        self._min = int(val)
    def setMaximum(self, val):
        self._max = int(val)
    def setPrefix(self, prefix):
        pass
    def setSuffix(self, suffix):
        pass
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Down):
            event.ignore()
            return
        super().keyPressEvent(event)
class FocusLineEdit(QLineEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(EnterKeyFilter(self))
        self.ignore_text_change = False
        self.textChanged.connect(self.on_text_changed)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            key_text = event.text()
            if key_text and len(key_text) == 1:
                if ord(key_text) >= 0x966 and ord(key_text) <= 0x96F:
                    super().keyPressEvent(event)
                    return
            super().keyPressEvent(event)
    def on_text_changed(self, text):
        """टेक्स्ट बदलल्यावर कॉल होईल"""
        if self.ignore_text_change:
            return
        cursor_pos = self.cursorPosition()
        converted_text = MarathiNumberProcessor.convert_marathi_to_english(text)
        if converted_text != text:
            self.ignore_text_change = True
            self.setText(converted_text)
            self.setCursorPosition(cursor_pos)
            self.ignore_text_change = False
    def text(self):
        """टेक्स्ट रिटर्न करा (इंग्रजी अंकांमध्ये)"""
        return MarathiNumberProcessor.convert_marathi_to_english(super().text())
class FocusComboBox(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(EnterKeyFilter(self))
        self.setEditable(True)
        if self.lineEdit():
            self.lineEdit().installEventFilter(EnterKeyFilter(self.lineEdit()))
            self.lineEdit().textChanged.connect(self.on_lineedit_text_changed)
            self.lineEdit().ignore_text_change = False
    def on_lineedit_text_changed(self, text):
        """लाइन एडिटमध्ये टेक्स्ट बदलल्यावर"""
        line_edit = self.lineEdit()
        if hasattr(line_edit, 'ignore_text_change') and line_edit.ignore_text_change:
            return
        cursor_pos = line_edit.cursorPosition()
        converted_text = MarathiNumberProcessor.convert_marathi_to_english(text)
        if converted_text != text:
            line_edit.ignore_text_change = True
            line_edit.setText(converted_text)
            line_edit.setCursorPosition(cursor_pos)
            line_edit.ignore_text_change = False
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
    def currentText(self):
        """करंट टेक्स्ट रिटर्न करा (इंग्रजी अंकांमध्ये)"""
        return MarathiNumberProcessor.convert_marathi_to_english(super().currentText())
class FocusSpinBox(QSpinBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(EnterKeyFilter(self))
        if self.lineEdit():
            self._marathi_filter = MarathiKeyFilter(self)
            self.lineEdit().installEventFilter(self._marathi_filter)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
class FocusDoubleSpinBox(QDoubleSpinBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(EnterKeyFilter(self))
        if self.lineEdit():
            self._marathi_filter = MarathiKeyFilter(self)
            self.lineEdit().installEventFilter(self._marathi_filter)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
class FocusDateEdit(QDateEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.installEventFilter(EnterKeyFilter(self))
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.focusNextChild()
        else:
            super().keyPressEvent(event)
class ReadOnlyTableWidget(QTableWidget):
    """सर्व list tables साठी - double click किंवा कोणत्याही प्रकारे cell edit होणार नाही"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
class DatabaseManager:
    def __init__(self):
        self.conn = None
        self.cursor = None
        self.connect_db()
        self.add_hsn_columns_to_tables()
        self.add_missing_columns()  # ही लाइन असावी
        print("DatabaseManager initialized successfully")
    def connect_db(self):
        try:
            self.conn = sqlite3.connect('shop_management.db')
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.execute("PRAGMA encoding = 'UTF-8'")
            self.conn.execute("PRAGMA journal_mode = WAL")
            self.conn.execute("PRAGMA synchronous = NORMAL")
            self.conn.execute("PRAGMA cache_size = 10000")
            self.conn.execute("PRAGMA temp_store = MEMORY")
            self.cursor = self.conn.cursor()
            self.create_tables()
        except Exception as e:
            QMessageBox.critical(None, "Database Error",
                               f"Could not connect to database: {str(e)}\n\nPlease make sure you have write permissions in this folder.")
            sys.exit(1)
    def create_tables(self):
        """Create tables if they don't exist"""
        try:
            self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='products'")
            if self.cursor.fetchone():
                print("✅ Tables already exist, skipping creation")
                return
            print("Creating new tables...")
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY,
                    shop_name TEXT,
                    shop_address TEXT,
                    shop_email TEXT,
                    shop_phone TEXT,
                    gst_no TEXT,
                    pan_no TEXT,
                    invoice_prefix TEXT,
                    backup_path TEXT,
                    gst_rate REAL DEFAULT 18,
                    print_header TEXT,
                    print_footer TEXT,
                    currency_symbol TEXT DEFAULT '₹',
                    date_format TEXT DEFAULT 'DD-MM-YYYY',
                    language TEXT DEFAULT 'mr',
                    font_family TEXT DEFAULT 'Arial',
                    theme TEXT DEFAULT '🌿 हिरवा (डीफॉल्ट)',
                    updated_date TEXT
                )
            ''')
            self.cursor.execute("SELECT COUNT(*) FROM settings")
            if self.cursor.fetchone()[0] == 0:
                self.cursor.execute('''
                    INSERT INTO settings (shop_name, shop_address, shop_phone, gst_rate, invoice_prefix, currency_symbol, theme)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', ('दुकानाचे नाव', 'पत्ता', '1234567890', 18, 'INV', '₹', '🌿 हिरवा (डीफॉल्ट)'))
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    barcode TEXT,
                    product_name TEXT,
                    category TEXT,
                    purchase_price REAL DEFAULT 0,
                    selling_price REAL DEFAULT 0,
                    mrp REAL DEFAULT 0,
                    current_stock INTEGER DEFAULT 0,
                    min_stock INTEGER DEFAULT 5,
                    max_stock INTEGER DEFAULT 999999,
                    gst_rate REAL DEFAULT 18,
                    hsn_code TEXT,
                    unit TEXT,
                    location TEXT,
                    created_date TEXT,
                    updated_date TEXT
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS parties (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    party_type TEXT,
                    name TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    gst_no TEXT,
                    opening_balance REAL DEFAULT 0,
                    current_balance REAL DEFAULT 0,
                    credit_limit REAL DEFAULT 0,
                    created_date TEXT,
                    updated_date TEXT
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS purchases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_no TEXT UNIQUE,
                    supplier_id INTEGER,
                    purchase_date TEXT,
                    subtotal REAL DEFAULT 0,
                    gst_total REAL DEFAULT 0,
                    discount REAL DEFAULT 0,
                    discount_type TEXT DEFAULT '%',
                    grand_total REAL DEFAULT 0,
                    paid_amount REAL DEFAULT 0,
                    balance_amount REAL DEFAULT 0,
                    payment_status TEXT,
                    payment_mode TEXT DEFAULT 'रोख',
                    notes TEXT,
                    created_date TEXT,
                    FOREIGN KEY (supplier_id) REFERENCES parties (id)
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS purchase_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    purchase_id INTEGER,
                    product_id INTEGER,
                    quantity INTEGER DEFAULT 0,
                    purchase_price REAL DEFAULT 0,
                    selling_price REAL DEFAULT 0,
                    mrp REAL DEFAULT 0,
                    gst_rate REAL DEFAULT 18,
                    total REAL DEFAULT 0,
                    FOREIGN KEY (purchase_id) REFERENCES purchases (id),
                    FOREIGN KEY (product_id) REFERENCES products (id)
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    invoice_no TEXT UNIQUE,
                    customer_id INTEGER,
                    sales_date TEXT,
                    subtotal REAL DEFAULT 0,
                    gst_total REAL DEFAULT 0,
                    discount REAL DEFAULT 0,
                    discount_type TEXT DEFAULT '%',
                    grand_total REAL DEFAULT 0,
                    paid_amount REAL DEFAULT 0,
                    balance_amount REAL DEFAULT 0,
                    payment_status TEXT,
                    payment_mode TEXT DEFAULT 'रोख',
                    notes TEXT,
                    created_date TEXT,
                    FOREIGN KEY (customer_id) REFERENCES parties (id)
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS sales_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sales_id INTEGER,
                    product_id INTEGER,
                    quantity INTEGER DEFAULT 0,
                    selling_price REAL DEFAULT 0,
                    mrp REAL DEFAULT 0,
                    gst_rate REAL DEFAULT 18,
                    total REAL DEFAULT 0,
                    FOREIGN KEY (sales_id) REFERENCES sales (id),
                    FOREIGN KEY (product_id) REFERENCES products (id)
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_date TEXT,
                    party_id INTEGER,
                    transaction_type TEXT,
                    transaction_ref TEXT,
                    amount REAL DEFAULT 0,
                    reference_no TEXT,
                    payment_method TEXT,
                    notes TEXT,
                    created_date TEXT,
                    FOREIGN KEY (party_id) REFERENCES parties (id)
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    expense_date TEXT,
                    category TEXT,
                    amount REAL DEFAULT 0,
                    payment_method TEXT,
                    notes TEXT,
                    created_date TEXT,
                    transaction_ref TEXT
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS income (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    income_date TEXT,
                    category TEXT,
                    amount REAL DEFAULT 0,
                    payment_method TEXT,
                    notes TEXT,
                    created_date TEXT,
                    transaction_ref TEXT
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS backups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    backup_date TEXT,
                    backup_path TEXT,
                    backup_size TEXT,
                    status TEXT
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    full_name TEXT,
                    role TEXT DEFAULT 'User',
                    email TEXT,
                    phone TEXT,
                    is_active INTEGER DEFAULT 1,
                    last_login TEXT,
                    created_date TEXT
                )
            ''')
            self.cursor.execute("SELECT COUNT(*) FROM users WHERE username='admin'")
            if self.cursor.fetchone()[0] == 0:
                self.cursor.execute('''
                    INSERT INTO users (username, password, full_name, role, created_date)
                    VALUES (?, ?, ?, ?, ?)
                ''', ('admin', 'admin', 'व्यवस्थापक', 'Admin', datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS default_customer (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT UNIQUE,
                    created_date TEXT
                )
            ''')
            self.cursor.execute("SELECT COUNT(*) FROM default_customer WHERE customer_name='डीफॉल्ट ग्राहक'")
            if self.cursor.fetchone()[0] == 0:
                self.cursor.execute('''
                    INSERT INTO default_customer (customer_name, created_date)
                    VALUES (?, ?)
                ''', ('डीफॉल्ट ग्राहक', datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            self.conn.commit()
            print("✅ All tables created successfully")
            index_queries = [
                "CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sales_date)",
                "CREATE INDEX IF NOT EXISTS idx_sales_customer ON sales(customer_id)",
                "CREATE INDEX IF NOT EXISTS idx_purchase_date ON purchases(purchase_date)",
                "CREATE INDEX IF NOT EXISTS idx_purchase_supplier ON purchases(supplier_id)",
                "CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode)",
                "CREATE INDEX IF NOT EXISTS idx_products_name ON products(product_name)",
                "CREATE INDEX IF NOT EXISTS idx_parties_type ON parties(party_type)",
                "CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date)",
                "CREATE INDEX IF NOT EXISTS idx_sales_items_sale ON sales_items(sales_id)",
                "CREATE INDEX IF NOT EXISTS idx_purchase_items_purchase ON purchase_items(purchase_id)",
            ]
            for idx_q in index_queries:
                try:
                    self.cursor.execute(idx_q)
                except Exception:
                    pass
            self.conn.commit()
            print("✅ Database indexes created")
        except Exception as e:
            print(f"Error creating tables: {e}")
            import traceback
            traceback.print_exc()
            raise
    def add_missing_columns(self):
        """Add missing columns to existing tables safely"""
        try:
            self.cursor.execute("PRAGMA table_info(settings)")
            columns = [column[1] for column in self.cursor.fetchall()]
            print(f"Settings table columns: {columns}")  # Debugging
            if 'updated_date' not in columns:
                try:
                    self.cursor.execute("ALTER TABLE settings ADD COLUMN updated_date TEXT")
                    print("✅ Added updated_date column to settings table")
                except Exception as e:
                    print(f"Could not add updated_date to settings: {e}")
            if 'theme' not in columns:
                try:
                    self.cursor.execute("ALTER TABLE settings ADD COLUMN theme TEXT DEFAULT '🌿 हिरवा (डीफॉल्ट)'")
                    print("✅ Added theme column to settings table")
                except Exception as e:
                    print(f"Could not add theme to settings: {e}")
            self.cursor.execute("PRAGMA table_info(transactions)")
            columns = [column[1] for column in self.cursor.fetchall()]
            if 'transaction_ref' not in columns:
                try:
                    self.cursor.execute("ALTER TABLE transactions ADD COLUMN transaction_ref TEXT")
                    print("✅ Added transaction_ref column to transactions table")
                except Exception as e:
                    print(f"Could not add transaction_ref: {e}")
            # expenses table मध्ये transaction_ref जोडा
            self.cursor.execute("PRAGMA table_info(expenses)")
            exp_columns = [column[1] for column in self.cursor.fetchall()]
            if 'transaction_ref' not in exp_columns:
                try:
                    self.cursor.execute("ALTER TABLE expenses ADD COLUMN transaction_ref TEXT")
                    print("✅ Added transaction_ref column to expenses table")
                except Exception as e:
                    print(f"Could not add transaction_ref to expenses: {e}")
            # income table मध्ये transaction_ref जोडा
            self.cursor.execute("PRAGMA table_info(income)")
            inc_columns = [column[1] for column in self.cursor.fetchall()]
            if 'transaction_ref' not in inc_columns:
                try:
                    self.cursor.execute("ALTER TABLE income ADD COLUMN transaction_ref TEXT")
                    print("✅ Added transaction_ref column to income table")
                except Exception as e:
                    print(f"Could not add transaction_ref to income: {e}")
            index_queries = [
                "CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sales_date)",
                "CREATE INDEX IF NOT EXISTS idx_sales_customer ON sales(customer_id)",
                "CREATE INDEX IF NOT EXISTS idx_purchase_date ON purchases(purchase_date)",
                "CREATE INDEX IF NOT EXISTS idx_purchase_supplier ON purchases(supplier_id)",
                "CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode)",
                "CREATE INDEX IF NOT EXISTS idx_products_name ON products(product_name)",
                "CREATE INDEX IF NOT EXISTS idx_parties_type ON parties(party_type)",
                "CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date)",
                "CREATE INDEX IF NOT EXISTS idx_sales_items_sale ON sales_items(sales_id)",
                "CREATE INDEX IF NOT EXISTS idx_purchase_items_purchase ON purchase_items(purchase_id)",
            ]
            for idx_q in index_queries:
                try:
                    self.cursor.execute(idx_q)
                except Exception:
                    pass
            self.conn.commit()
            print("✅ Missing columns check completed")
        except Exception as e:
            print(f"Error adding missing columns: {e}")
            import traceback
            traceback.print_exc()
    def add_hsn_columns_to_tables(self):
        """Add HSN code columns to purchase_items and sales_items tables if they don't exist"""
        try:
            self.cursor.execute("PRAGMA table_info(purchase_items)")
            columns = [column[1] for column in self.cursor.fetchall()]
            if 'hsn_code' not in columns:
                try:
                    self.cursor.execute("ALTER TABLE purchase_items ADD COLUMN hsn_code TEXT")
                    print("✅ Added hsn_code column to purchase_items table")
                except Exception as e:
                    print(f"Could not add hsn_code to purchase_items: {e}")
            self.cursor.execute("PRAGMA table_info(sales_items)")
            columns = [column[1] for column in self.cursor.fetchall()]
            if 'hsn_code' not in columns:
                try:
                    self.cursor.execute("ALTER TABLE sales_items ADD COLUMN hsn_code TEXT")
                    print("✅ Added hsn_code column to sales_items table")
                except Exception as e:
                    print(f"Could not add hsn_code to sales_items: {e}")
            self.conn.commit()
            print("✅ HSN columns check completed")
        except Exception as e:
            print(f"Error adding HSN columns: {e}")
    def execute_query(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            self.conn.commit()
            return self.cursor
        except Exception as e:
            print(f"Query execution error: {e}")
            raise
    def fetch_all(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()
        except Exception as e:
            print(f"Fetch all error: {e}")
            return []
    def fetch_one(self, query, params=()):
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchone()
        except Exception as e:
            print(f"Fetch one error: {e}")
            return None
    def close(self):
        if self.conn:
            self.conn.close()
class BaseDialog(QDialog):
    """Base dialog class with center positioning"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._center)
    def _center(self):
        center_dialog(self)
def center_dialog(dialog):
    """कोणत्याही dialog ला parent च्या center मध्ये move करा"""
    try:
        parent = dialog.parent()
        if parent:
            pg = parent.window().geometry()
            dg = dialog.geometry()
            x = pg.x() + (pg.width()  - dg.width())  // 2
            y = pg.y() + (pg.height() - dg.height()) // 2
            screen = QApplication.primaryScreen().availableGeometry()
            x = max(screen.x(), min(x, screen.x() + screen.width()  - dg.width()))
            y = max(screen.y(), min(y, screen.y() + screen.height() - dg.height()))
            dialog.move(x, y)
        else:
            screen = QApplication.primaryScreen().availableGeometry()
            dg = dialog.geometry()
            dialog.move(
                screen.x() + (screen.width()  - dg.width())  // 2,
                screen.y() + (screen.height() - dg.height()) // 2
            )
    except Exception:
        pass
class LoginDialog(BaseDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('लॉगिन - दुकान व्यवस्थापन प्रणाली')
        self.setFixedSize(460, 460)
        self.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            QLabel {
                color: #333;
                font-size: 13px;
            }
            QLineEdit, QComboBox {
                padding: 10px 12px;
                border: 2px solid #ddd;
                border-radius: 6px;
                font-size: 14px;
                background-color: white;
                min-height: 18px;
                min-width: 220px;
            }
            QLineEdit:focus, QComboBox:focus {
                border-color: #4CAF50;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px 24px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                min-height: 18px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton#cancelBtn {
                background-color: #f44336;
            }
            QPushButton#cancelBtn:hover {
                background-color: #da190b;
            }
            QCheckBox {
                font-size: 13px;
                spacing: 8px;
            }
        """)
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(30, 20, 30, 20)
        title = QLabel('🏪 दुकान व्यवस्थापन प्रणाली')
        title.setFont(QFont('Arial', 28, QFont.Weight.Bold))  # 28pt - मोठा font
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #4CAF50; margin-bottom: 15px; padding: 10px; font-size: 28px; font-weight: bold;")
        layout.addWidget(title)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("background-color: #ddd; max-height: 1px;")
        layout.addWidget(sep)
        grid_layout = QGridLayout()
        grid_layout.setVerticalSpacing(12)
        grid_layout.setHorizontalSpacing(10)
        grid_layout.setColumnMinimumWidth(0, 100)  # Label column width
        grid_layout.setColumnStretch(1, 1)         # Input column stretch
        username_label = QLabel('वापरकर्तानाव :')
        username_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        grid_layout.addWidget(username_label, 0, 0)
        self.username = QComboBox()
        self.username.setMinimumHeight(38)
        self.username.setEditable(False)
        try:
            db_tmp = DatabaseManager()
            users = db_tmp.fetch_all("SELECT username, full_name FROM users WHERE is_active=1 ORDER BY username")
            db_tmp.close()
            for u in users:
                display = f"{u[0]}  ({u[1]})" if u[1] else u[0]
                self.username.addItem(display, u[0])
        except Exception:
            self.username.addItem("admin", "admin")
        grid_layout.addWidget(self.username, 0, 1)
        password_label = QLabel('पासवर्ड :')
        password_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        grid_layout.addWidget(password_label, 1, 0)
        self.password = FocusLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText('पासवर्ड टाका')
        self.password.setMinimumHeight(38)
        grid_layout.addWidget(self.password, 1, 1)
        theme_label = QLabel('🎨 थीम :')
        theme_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        grid_layout.addWidget(theme_label, 2, 0)
        self.theme_combo = QComboBox()
        self.theme_combo.setMinimumHeight(38)
        self.themes = {
            "🌿 हिरवा (डीफॉल्ट)": {
                "primary": "#4CAF50",
                "primary_dark": "#388E3C",
                "primary_hover": "#45a049",
                "primary_pressed": "#3d8b40",
            },
            "🔵 नीळा": {
                "primary": "#1565C0",
                "primary_dark": "#0D47A1",
                "primary_hover": "#1976D2",
                "primary_pressed": "#0D47A1",
            },
            "🟣 जांभळा": {
                "primary": "#7B1FA2",
                "primary_dark": "#6A1B9A",
                "primary_hover": "#8E24AA",
                "primary_pressed": "#6A1B9A",
            },
            "🔴 लाल": {
                "primary": "#C62828",
                "primary_dark": "#B71C1C",
                "primary_hover": "#D32F2F",
                "primary_pressed": "#B71C1C",
            },
            "🟠 नारंगी": {
                "primary": "#E65100",
                "primary_dark": "#BF360C",
                "primary_hover": "#EF6C00",
                "primary_pressed": "#BF360C",
            },
            "🌊 निळसर-हिरवा (Teal)": {
                "primary": "#00695C",
                "primary_dark": "#004D40",
                "primary_hover": "#00796B",
                "primary_pressed": "#004D40",
            },
            "🌸 गुलाबी": {
                "primary": "#880E4F",
                "primary_dark": "#6A1B9A",
                "primary_hover": "#AD1457",
                "primary_pressed": "#6A1B9A",
            },
            "⚫ गडद (Dark)": {
                "primary": "#263238",
                "primary_dark": "#1C262A",
                "primary_hover": "#37474F",
                "primary_pressed": "#1C262A",
            },
        }
        for theme_name in self.themes.keys():
            self.theme_combo.addItem(theme_name)
        try:
            db = DatabaseManager()
            settings = db.fetch_one("SELECT theme FROM settings WHERE id=1")
            db.close()
            if settings and settings[0]:
                saved_theme = settings[0]
                index = self.theme_combo.findText(saved_theme)
                if index >= 0:
                    self.theme_combo.setCurrentIndex(index)
        except:
            pass
        grid_layout.addWidget(self.theme_combo, 2, 1)
        layout.addLayout(grid_layout)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)
        btn_layout.addStretch()
        login_btn = QPushButton('✔ लॉगिन')
        login_btn.setDefault(True)
        login_btn.clicked.connect(self.check_login)
        login_btn.setMinimumHeight(42)
        login_btn.setMinimumWidth(120)
        cancel_btn = QPushButton('✖ रद्द करा')
        cancel_btn.setObjectName("cancelBtn")
        cancel_btn.setMinimumHeight(42)
        cancel_btn.setMinimumWidth(120)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(login_btn)
        btn_layout.addWidget(cancel_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        forgot_btn = QPushButton('🔑 पासवर्ड विसरलात?')
        forgot_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #2196F3;
                border: none;
                font-size: 12px;
                text-decoration: underline;
                padding: 2px;
            }
            QPushButton:hover { color: #1565C0; }
        """)
        forgot_btn.setCursor(Qt.PointingHandCursor)
        forgot_btn.clicked.connect(self.forgot_password)
        forgot_layout = QHBoxLayout()
        forgot_layout.addStretch()
        forgot_layout.addWidget(forgot_btn)
        forgot_layout.addStretch()
        layout.addLayout(forgot_layout)
        self.setLayout(layout)
        self.password.returnPressed.connect(self.theme_combo.setFocus)
        self.theme_combo.installEventFilter(self)
        self.current_language = "mr"  # Default language


    def eventFilter(self, obj, event):
        """theme_combo वर Enter key दाबल्यावर login करा"""
        if obj == self.theme_combo and event.type() == QEvent.Type.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                self.check_login()
                return True
        return super().eventFilter(obj, event)
    def forgot_password(self):
        """पासवर्ड विसरल्यास - SMTP सेटिंग यूजर व्यवस्थापनात सेट करा"""
        dialog = QDialog(self)
        dialog.setWindowTitle("🔑 पासवर्ड पुनर्प्राप्ती")
        dialog.resize(420, 280)
        dialog.setStyleSheet("""
            QDialog { background-color: #f5f5f5; }
            QLabel { color: #333; font-size: 12px; }
            QLineEdit { padding:8px; border:2px solid #ddd; border-radius:6px;
                font-size:12px; background:white; min-height:16px; }
            QLineEdit:focus { border-color: #2196F3; }
            QGroupBox { font-weight:bold; border:2px solid #ddd; border-radius:6px;
                margin-top:8px; padding-top:8px; background:white; }
            QGroupBox::title { subcontrol-origin:margin; left:10px; padding:0 6px; }
            QPushButton { background-color:#2196F3; color:white; border:none;
                padding:8px 16px; border-radius:5px; font-size:12px; font-weight:bold; }
            QPushButton:hover { background-color:#1976D2; }
            QPushButton#cancelBtn2 { background-color:#9e9e9e; }
            QPushButton#cancelBtn2:hover { background-color:#757575; }
        """)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)
        layout.setContentsMargins(18, 14, 18, 14)
        title_lbl = QLabel("🔑 पासवर्ड पुनर्प्राप्ती")
        title_lbl.setFont(QFont('Arial', 13, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color:#2196F3; font-weight:bold;")
        title_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_lbl)
        info_lbl = QLabel("📌 SMTP सेटिंगसाठी: सेटिंग → यूजर सेटिंग → SMTP सेटिंग")
        info_lbl.setStyleSheet("color:#555; font-size:11px; background:#e3f2fd; padding:6px; border-radius:4px;")
        info_lbl.setWordWrap(True)
        layout.addWidget(info_lbl)
        user_group = QGroupBox("👤 वापरकर्ता")
        user_group.setStyleSheet("QGroupBox{border:2px solid #2196F3;} QGroupBox::title{color:#2196F3;}")
        uf = QFormLayout(user_group)
        uf.setVerticalSpacing(7)
        uf.setLabelAlignment(Qt.AlignRight)
        username_edit = QLineEdit()
        username_edit.setPlaceholderText("वापरकर्तानाव टाका")
        uf.addRow("वापरकर्तानाव:", username_edit)
        layout.addWidget(user_group)
        status_lbl = QLabel("")
        status_lbl.setAlignment(Qt.AlignCenter)
        status_lbl.setStyleSheet("font-size:11px; padding:3px;")
        layout.addWidget(status_lbl)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        def send_password():
            uname = username_edit.text().strip()
            if not uname:
                status_lbl.setText("⚠️ कृपया वापरकर्तानाव टाका")
                status_lbl.setStyleSheet("color:#FF9800; font-size:11px;"); return
            try:
                db_tmp = DatabaseManager()
                user = db_tmp.fetch_one(
                    "SELECT username, password, email, full_name FROM users WHERE username=? AND is_active=1",
                    (uname,))
                db_tmp.close()
                if not user:
                    status_lbl.setText("❌ हा वापरकर्ता आढळला नाही")
                    status_lbl.setStyleSheet("color:#f44336; font-size:11px;"); return
                email_to = user[2] if user[2] else None
                pwd = user[1]; name = user[3] or uname
                if not email_to:
                    QMessageBox.information(dialog, "पासवर्ड माहिती",
                        f"वापरकर्ता: {uname}\nनाव: {name}\nपासवर्ड: {pwd}\n\n"
                        "📌 ईमेल नोंदणीकृत नसल्यामुळे पासवर्ड थेट दाखवला.\nसुरक्षिततेसाठी लवकरच बदला.")
                    return
                smtp_cfg = {}
                try:
                    if os.path.exists('smtp_settings.json'):
                        with open('smtp_settings.json', 'r', encoding='utf-8') as _f:
                            smtp_cfg = json.load(_f)
                except Exception:
                    pass
                h = smtp_cfg.get('host', ''); p = str(smtp_cfg.get('port', 587))
                u = smtp_cfg.get('user', ''); pw_smtp = smtp_cfg.get('password', '')
                if not u or not pw_smtp:
                    QMessageBox.information(dialog, "पासवर्ड",
                        f"वापरकर्ता: {uname}\nईमेल: {email_to}\nपासवर्ड: {pwd}\n\n"
                        "📌 SMTP सेटिंग नाही - पासवर्ड थेट दाखवला.\n"
                        "ईमेलसाठी सेटिंग → यूजर सेटिंग → SMTP सेटिंग भरा.")
                    return
                try:
                    import smtplib
                    from email.mime.text import MIMEText
                    from email.mime.multipart import MIMEMultipart
                    status_lbl.setText("🔄 ईमेल पाठवत आहे...")
                    status_lbl.setStyleSheet("color:#2196F3; font-size:11px;")
                    QApplication.processEvents()
                    msg_e = MIMEMultipart()
                    msg_e['Subject'] = 'दुकान व्यवस्थापन - पासवर्ड पुनर्प्राप्ती'
                    msg_e['From'] = u; msg_e['To'] = email_to
                    body = (f"नमस्कार {name},\n\nतुमचा पासवर्ड:\n"
                            f"वापरकर्तानाव: {uname}\nपासवर्ड: {pwd}\n\n"
                            "सुरक्षिततेसाठी लगेच बदला.\n\nदुकान व्यवस्थापन प्रणाली")
                    msg_e.attach(MIMEText(body, 'plain', 'utf-8'))
                    with smtplib.SMTP(h, int(p), timeout=15) as srv:
                        srv.ehlo(); srv.starttls(); srv.login(u, pw_smtp)
                        srv.send_message(msg_e)
                    status_lbl.setText(f"✅ पासवर्ड {email_to} वर पाठवला!")
                    status_lbl.setStyleSheet("color:#4CAF50; font-size:11px; font-weight:bold;")
                    QMessageBox.information(dialog, "✅ यश", f"पासवर्ड {email_to} वर यशस्वीरीत्या पाठवला!")
                    dialog.accept()
                except Exception as ee:
                    status_lbl.setText(f"❌ ईमेल त्रुटी: {str(ee)[:50]}")
                    status_lbl.setStyleSheet("color:#f44336; font-size:11px;")
                    QMessageBox.warning(dialog, "ईमेल त्रुटी",
                        f"ईमेल पाठवण्यात त्रुटी:\n{str(ee)}\n\n"
                        f"पासवर्ड: {pwd}\nकृपया SMTP सेटिंग तपासा.")
            except Exception as e:
                status_lbl.setText(f"❌ त्रुटी: {str(e)[:50]}")
                status_lbl.setStyleSheet("color:#f44336; font-size:11px;")
        send_btn = QPushButton("📧 पासवर्ड पाठवा")
        send_btn.setMinimumHeight(38); send_btn.clicked.connect(send_password)
        cancel_btn2 = QPushButton("❌ रद्द करा")
        cancel_btn2.setObjectName("cancelBtn2"); cancel_btn2.setMinimumHeight(38)
        cancel_btn2.clicked.connect(dialog.reject)
        btn_row.addWidget(send_btn); btn_row.addWidget(cancel_btn2)
        layout.addLayout(btn_row)
        center_dialog(dialog)
        dialog.exec()
    def check_login(self):
        uname = self.username.currentData() or self.username.currentText().strip()
        if '  (' in uname:
            uname = uname.split('  (')[0].strip()
        pwd   = self.password.text().strip()
        selected_theme = self.theme_combo.currentText()
        if not uname or not pwd:
            show_warning(self, 'त्रुटी', 'वापरकर्तानाव आणि पासवर्ड टाका')
            return
        try:
            db = DatabaseManager()
            user = db.fetch_one(
                "SELECT id, username, is_active, full_name FROM users "
                "WHERE username=? AND password=? AND is_active=1",
                (uname, pwd)
            )
            if user:
                self.logged_in_username = uname
                self.logged_in_fullname = user[3] or uname
                # Default to Marathi since we don't have language selection in login
                self.selected_language = "mr"
                print(f"✅ Language selected and saved: {self.selected_language}")
                try:
                    db.execute_query(
                        "UPDATE users SET last_login=? WHERE username=?",
                        (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), uname)
                    )
                    db.cursor.execute("PRAGMA table_info(settings)")
                    columns = [column[1] for column in db.cursor.fetchall()]
                    if 'theme' not in columns:
                        db.cursor.execute("ALTER TABLE settings ADD COLUMN theme TEXT")
                        db.conn.commit()
                    if 'language' not in columns:
                        db.cursor.execute("ALTER TABLE settings ADD COLUMN language TEXT DEFAULT 'mr'")
                        db.conn.commit()
                    db.execute_query(
                        "UPDATE settings SET theme=?, language=? WHERE id=1",
                        (selected_theme, self.selected_language)
                    )
                except Exception as e:
                    print(f"Error updating user/theme: {e}")
                db.close()
                self.accept()
            else:
                db.close()
                show_warning(self, 'त्रुटी', 'चुकीचे वापरकर्तानाव किंवा पासवर्ड')
        except Exception as e:
            if uname == 'admin' and pwd == 'admin':
                self.logged_in_username = uname
                self.logged_in_fullname = uname
                self.selected_language = "mr" if "मराठी" in selected_language else "en"
                self.accept()
            else:
                show_warning(self, 'त्रुटी', f'लॉगिन त्रुटी: {str(e)}')
class ThermalBillPreviewDialog(BaseDialog):  # <-- BaseDialog वरून इन्हेरिट करा
    def __init__(self, parent, sales_data, items, settings, language='mr'):
        super().__init__(parent)
        self.sales_data = sales_data
        self.items = items
        self.settings = settings
        self.language = language
        
        # DEBUG: Items structure को log करा
        print(f"\n🔍 DEBUG ThermalBillPreviewDialog.__init__:")
        print(f"   Items count: {len(items) if items else 0}")
        if items and len(items) > 0:
            print(f"   First item: {items[0]}")
            print(f"   First item length: {len(items[0])}")
            if len(items[0]) > 7:
                print(f"   item[7]: {items[0][7]}")
            else:
                print(f"   ❌ Item has only {len(items[0])} elements, item[7] doesn't exist!")
        self.print_requested = False

        title_text = "बिल प्रिंट पूर्वावलोकन - 80mm" if language == 'mr' else "Bill Print Preview - 80mm"
        self.setWindowTitle(title_text)
        self.setGeometry(200, 100, 400, 600)
        self.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QTextEdit {
                font-family: 'Courier New', monospace;
                font-size: 10pt;
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 10px;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-size: 12px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton#printBtn {
                background-color: #2196F3;
            }
            QPushButton#printBtn:hover {
                background-color: #1976D2;
            }
            QPushButton#closeBtn {
                background-color: #f44336;
            }
            QPushButton#closeBtn:hover {
                background-color: #d32f2f;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.bill_text = QTextEdit()
        self.bill_text.setReadOnly(True)
        self.bill_text.setFont(QFont('Courier New', 10))
        self.bill_text.setMinimumHeight(500)
        layout.addWidget(self.bill_text)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        print_text = "🖨️ प्रिंट करा" if language == 'mr' else "🖨️ Print"
        close_text = "❌ बंद करा" if language == 'mr' else "❌ Close"

        self.print_btn = QPushButton(print_text)
        self.print_btn.setObjectName("printBtn")
        self.print_btn.clicked.connect(self.accept_print)
        self.print_btn.setMinimumHeight(40)
        btn_layout.addWidget(self.print_btn)
        self.close_btn = QPushButton(close_text)
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.clicked.connect(self.reject)
        self.close_btn.setMinimumHeight(40)
        btn_layout.addWidget(self.close_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        self.generate_bill_content()
    def generate_bill_content(self):
        """bill preview साठी content तयार करा"""
        try:
            s = self.sales_data
            items = self.items
            settings = self.settings
            line_width = 42
            sym = (settings[12] if settings and len(settings) > 12 and settings[12] else '₹')
            content = []
            if settings and settings[10]:
                content.append(settings[10].center(line_width))
                content.append("=" * line_width)
            content.append("=" * line_width)
            shop_name = (settings[1] if settings and settings[1] else 'दुकानाचे नाव')
            content.append(shop_name.center(line_width))
            content.append("=" * line_width)
            if settings:
                if settings[2]:
                    for chunk in [settings[2][i:i+line_width] for i in range(0, len(settings[2]), line_width)]:
                        content.append(chunk.center(line_width))
                if settings[4]:
                    content.append(f"📞 {settings[4]}".center(line_width))
                if settings[5]:
                    content.append(f"GST: {settings[5]}".center(line_width))
            content.append("-" * line_width)
            content.append(f"Invoice : {s[1] if s[1] else '-'}")
            content.append(f"Date    : {s[3] if s[3] else '-'}")
            s_list = list(s)
            customer = s_list[15] if len(s_list) > 15 and s_list[15] else 'Walk-in Customer'
            content.append(f"Customer: {customer}")
            content.append("-" * line_width)
            content.append(f"{'Sr':<3} {'Product':<17} {'Qty':>4} {'Rate':>7} {'Total':>8}")
            content.append("-" * line_width)
            # DEBUG: पहले iteration में सभी items को log करा
            if items and len(items) > 0:
                print(f"\n🔍 DEBUG generate_bill_content - Items Loop:")
                print(f"   Total items: {len(items)}")
                for idx, debug_item in enumerate(items[:2]):  # पहले 2 items
                    print(f"   Item {idx}: {debug_item}")
            
            for i, item in enumerate(items, 1):
                # item[7] = product_name from LEFT JOIN
                try:
                    prod_name = str(item[7] or 'Unknown Product') if len(item) > 7 else f'Product_{item[2]}'
                    qty = float(item[3] or 0) if len(item) > 3 else 0
                    price = float(item[4] or 0) if len(item) > 4 else 0
                    total = float(item[6] or 0) if len(item) > 6 else 0
                    
                    # DEBUG: पहले item में print करा
                    if i == 1:
                        print(f"   Item 1 parsed: prod_name='{prod_name}', qty={qty}, price={price}, total={total}")
                except Exception as e:
                    print(f"   ❌ Error parsing item {i}: {e}")
                    prod_name = f'Item {i}'
                    qty = 0
                    price = 0
                    total = 0
                if len(prod_name) > 17:
                    prod_name = prod_name[:15] + '..'
                content.append(f"{i:<3} {prod_name:<17} {qty:>4.0f} {sym}{price:>6.2f} {sym}{total:>7.2f}")
            content.append("-" * line_width)
            subtotal   = s[4] or 0
            gst_total  = s[5] or 0
            discount   = s[6] or 0
            disc_type  = str(s_list[7]) if len(s_list) > 7 and s_list[7] and str(s_list[7]) not in ('None','nan','') else '%'
            if disc_type not in ('%', '₹'):
                disc_type = '%'
            grand_total= s[8] or 0
            paid       = s[9] or 0
            balance    = s[10] or 0
            pay_mode   = s[12] if len(s) > 12 and s[12] else 'रोख'
            content.append(f"{'एकूण रक्कम':<28}: {sym}{subtotal:>8.2f}")
            content.append(f"{'GST':<28}: {sym}{gst_total:>8.2f}")
            disc_str = f"{discount:.2f}{disc_type}" if discount else "0%"
            content.append(f"{'सवलत':<28}: {disc_str:>9}")
            content.append("=" * line_width)
            content.append(f"{'एकूण देय':<28}: {sym}{grand_total:>8.2f}")
            content.append("=" * line_width)
            content.append(f"{'भरलेली रक्कम':<28}: {sym}{paid:>8.2f}")
            if balance and balance > 0:
                content.append(f"{'शिल्लक':<28}: {sym}{balance:>8.2f}")
            content.append(f"{'देणे पद्धत':<28}: {pay_mode:>9}")
            content.append("=" * line_width)
            if settings and settings[11]:
                content.append("")
                content.append(settings[11].center(line_width))
            content.append("")
            content.append("धन्यवाद! पुन्हा या...".center(line_width))
            content.append("=" * line_width)
            self.bill_text.setPlainText("\n".join(content))
        except Exception as e:
            self.bill_text.setPlainText(f"बिल तयार करताना त्रुटी:\n{str(e)}")
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.accept_print()
        elif event.key() == Qt.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(event)
    def accept_print(self):
        self.print_requested = True
        self.accept()
def show_message(parent, title, text, icon=QMessageBox.Icon.Information, buttons=QMessageBox.StandardButton.Ok):
    """Show centered message box"""
    msg = QMessageBox(parent)
    msg.setWindowTitle(title)
    msg.setText(text)
    msg.setIcon(icon)
    msg.setStandardButtons(buttons)
    msg.setWindowFlags(msg.windowFlags() | Qt.WindowStaysOnTopHint)
    return msg.exec()
def show_info(parent, title, text):
    """Show centered information message"""
    return show_message(parent, title, text, QMessageBox.Icon.Information)
def show_warning(parent, title, text):
    """Show centered warning message"""
    return show_message(parent, title, text, QMessageBox.Icon.Warning)
def show_critical(parent, title, text):
    """Show centered critical message"""
    return show_message(parent, title, text, QMessageBox.Icon.Critical)
def show_question(parent, title, text):
    """Show centered question message"""
    return show_message(parent, title, text, QMessageBox.Icon.Question,
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
def validate_input(value, field_name, field_type='text', min_val=None, max_val=None,
                   required=True, max_len=None, pattern=None):
    """
    इनपुट व्हॅलिडेशन हेल्पर फंक्शन
    Returns: (is_valid: bool, error_message: str)
    """
    import re
    if required and (value is None or str(value).strip() == ''):
        return False, f"'{field_name}' आवश्यक आहे"
    if not required and (value is None or str(value).strip() == ''):
        return True, ""
    val_str = str(value).strip()
    if max_len and len(val_str) > max_len:
        return False, f"'{field_name}' जास्तीत जास्त {max_len} अक्षरे असावीत"
    if field_type == 'number':
        try:
            num = float(val_str.replace(',', ''))
            if min_val is not None and num < min_val:
                return False, f"'{field_name}' किमान {min_val} असावे"
            if max_val is not None and num > max_val:
                return False, f"'{field_name}' जास्तीत जास्त {max_val} असावे"
        except ValueError:
            return False, f"'{field_name}' मध्ये फक्त संख्या असावी"
    elif field_type == 'phone':
        digits_only = re.sub(r'[\s\-\+\(\)]', '', val_str)
        if not digits_only.isdigit():
            return False, f"'{field_name}' मध्ये फक्त अंक असावेत"
        if len(digits_only) < 7 or len(digits_only) > 15:
            return False, f"'{field_name}' 7 ते 15 अंकांचे असावे"
    elif field_type == 'email':
        if not re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', val_str):
            return False, f"'{field_name}' वैध ईमेल पत्ता नाही"
    elif field_type == 'gst':
        if val_str and not re.match(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$', val_str.upper()):
            return False, f"'{field_name}' वैध GST नंबर नाही (उदा: 27AAPFU0939F1ZV)"
    elif field_type == 'pan':
        if val_str and not re.match(r'^[A-Z]{5}[0-9]{4}[A-Z]{1}$', val_str.upper()):
            return False, f"'{field_name}' वैध PAN नंबर नाही (उदा: AAPFU0939F)"
    elif field_type == 'pincode':
        if not re.match(r'^\d{6}$', val_str):
            return False, f"'{field_name}' 6 अंकी पिनकोड असावा"
    if pattern:
        if not re.match(pattern, val_str):
            return False, f"'{field_name}' योग्य फॉर्मॅट नाही"
    return True, ""
def validate_form(fields_config, parent=None):
    """
    Multiple fields validate करा
    fields_config: list of (value, field_name, field_type, ...)
    Returns: (all_valid: bool, first_error: str)
    """
    for cfg in fields_config:
        value = cfg[0]; field_name = cfg[1]
        field_type = cfg[2] if len(cfg) > 2 else 'text'
        kwargs = cfg[3] if len(cfg) > 3 and isinstance(cfg[3], dict) else {}
        is_valid, err_msg = validate_input(value, field_name, field_type, **kwargs)
        if not is_valid:
            return False, err_msg
    return True, ""
class ShopManagementSystem(QMainWindow):
    def __init__(self):
        super().__init__()
        try:
            self.db = DatabaseManager()
            self.current_user = None
            self.current_language = 'mr'  # Default language
            self.cart_items = []
            self.current_product = None
            self.current_sales_product = None
            self.purchase_cart_data = []
            self.sales_cart_data = []
            self.initial_focus_set = False
            self.center()
            self.init_ui()
            self.load_saved_theme()  # <-- ही लाइन जोडा
            self.load_saved_language()  # Language लोड करा
            self.setup_auto_backup()
            self.load_settings()
            self.load_all_combo_data()
            self.refresh_current_tab()
            self.showMaximized()
            self.tabs.currentChanged.connect(self.on_tab_changed)
            self.statusBar().showMessage('मराठी अंक सक्षम - ०,१,२,३,४,५,६,७,८,९ टाइप करा', 5000)
        except Exception as e:
            QMessageBox.critical(None, "Initialization Error",
                               f"Failed to initialize application: {str(e)}")
            sys.exit(1)

    def load_saved_language(self):
        """डेटाबेस से saved language लोड करा"""
        try:
            settings = self.db.fetch_one("SELECT language FROM settings WHERE id=1")
            if settings and settings[0]:
                self.current_language = settings[0]
        except:
            self.current_language = 'mr'
    def load_saved_theme(self):
        """डेटाबेसमधून सेव्ह केलेली थीम लोड करा आणि लागू करा"""
        try:
            settings = self.db.fetch_one("SELECT theme FROM settings WHERE id=1")
            if settings and settings[0]:
                saved_theme = settings[0]
                themes = {
                    "🌿 हिरवा (डीफॉल्ट)": {
                        "primary": "#4CAF50",
                        "primary_dark": "#388E3C",
                        "primary_hover": "#45a049",
                        "primary_pressed": "#3d8b40",
                        "accent": "#2196F3",
                        "header_bg": "#4CAF50",
                        "tab_selected": "#4CAF50",
                        "groupbox_color": "#4CAF50",
                    },
                    "🔵 नीळा": {
                        "primary": "#1565C0",
                        "primary_dark": "#0D47A1",
                        "primary_hover": "#1976D2",
                        "primary_pressed": "#0D47A1",
                        "accent": "#00BCD4",
                        "header_bg": "#1565C0",
                        "tab_selected": "#1565C0",
                        "groupbox_color": "#1565C0",
                    },
                    "🟣 जांभळा": {
                        "primary": "#7B1FA2",
                        "primary_dark": "#6A1B9A",
                        "primary_hover": "#8E24AA",
                        "primary_pressed": "#6A1B9A",
                        "accent": "#E91E63",
                        "header_bg": "#7B1FA2",
                        "tab_selected": "#7B1FA2",
                        "groupbox_color": "#7B1FA2",
                    },
                    "🔴 लाल": {
                        "primary": "#C62828",
                        "primary_dark": "#B71C1C",
                        "primary_hover": "#D32F2F",
                        "primary_pressed": "#B71C1C",
                        "accent": "#FF5722",
                        "header_bg": "#C62828",
                        "tab_selected": "#C62828",
                        "groupbox_color": "#C62828",
                    },
                    "🟠 नारंगी": {
                        "primary": "#E65100",
                        "primary_dark": "#BF360C",
                        "primary_hover": "#EF6C00",
                        "primary_pressed": "#BF360C",
                        "accent": "#FFC107",
                        "header_bg": "#E65100",
                        "tab_selected": "#E65100",
                        "groupbox_color": "#E65100",
                    },
                    "🌊 निळसर-हिरवा (Teal)": {
                        "primary": "#00695C",
                        "primary_dark": "#004D40",
                        "primary_hover": "#00796B",
                        "primary_pressed": "#004D40",
                        "accent": "#26C6DA",
                        "header_bg": "#00695C",
                        "tab_selected": "#00695C",
                        "groupbox_color": "#00695C",
                    },
                    "🌸 गुलाबी": {
                        "primary": "#880E4F",
                        "primary_dark": "#6A1B9A",
                        "primary_hover": "#AD1457",
                        "primary_pressed": "#6A1B9A",
                        "accent": "#E91E63",
                        "header_bg": "#880E4F",
                        "tab_selected": "#880E4F",
                        "groupbox_color": "#880E4F",
                    },
                    "⚫ गडद (Dark)": {
                        "primary": "#263238",
                        "primary_dark": "#1C262A",
                        "primary_hover": "#37474F",
                        "primary_pressed": "#1C262A",
                        "accent": "#00BCD4",
                        "header_bg": "#263238",
                        "tab_selected": "#263238",
                        "groupbox_color": "#455A64",
                    },
                }
                if saved_theme in themes:
                    self.apply_theme(saved_theme, themes[saved_theme])
        except Exception as e:
            print(f"Error loading saved theme: {e}")
    def apply_theme(self, theme_name, theme_data):
        """निवडलेली थीम संपूर्ण app वर लागू करा"""
        try:
            p  = theme_data['primary']
            ph = theme_data['primary_hover']
            pp = theme_data['primary_pressed']
            print(f"Applying theme: {theme_name} with primary color: {p}")  # डीबगसाठी
            def lighten(hex_col, factor=0.85):
                hx = hex_col.lstrip('#')
                r, g, b = int(hx[0:2],16), int(hx[2:4],16), int(hx[4:6],16)
                r2 = min(255, int(r + (255-r)*factor))
                g2 = min(255, int(g + (255-g)*factor))
                b2 = min(255, int(b + (255-b)*factor))
                return f"#{r2:02X}{g2:02X}{b2:02X}"
            tab_hover_bg = lighten(p, 0.75)
            tab_hover_fg = "#333333"
            full_css = f"""
                QMainWindow, QWidget {{
                    background-color: #f5f5f5;
                }}
                QPushButton {{
                    background-color: {p};
                    color: white; border: none;
                    padding: 8px 15px; border-radius: 4px;
                    font-size: 12px; font-weight: bold; min-width: 80px;
                }}
                QPushButton:hover  {{ background-color: {ph}; }}
                QPushButton:pressed {{ background-color: {pp}; }}
                QPushButton:disabled {{ background-color: #cccccc; color: #666; }}
                QTableWidget {{
                    background-color: white; border: 1px solid #ddd;
                    gridline-color: #ddd; selection-background-color: #e3f2fd;
                    alternate-background-color: #fafafa;
                }}
                QTableWidget::item:selected {{ background-color: #e3f2fd; color: black; }}
                QHeaderView::section {{
                    background-color: {p}; color: white;
                    padding: 8px; border: none; font-weight: bold;
                }}
                QTabWidget::pane {{
                    border: 1px solid #ccc; background-color: white; border-radius: 5px;
                }}
                QTabBar::tab {{
                    background-color: #eeeeee;
                    color: #444;
                    border: 1px solid #cccccc;
                    padding: 8px 16px; margin-right: 3px;
                    border-top-left-radius: 5px; border-top-right-radius: 5px;
                    font-size: 12px;
                }}
                QTabBar::tab:selected {{
                    background-color: {p};
                    color: white;
                    border-color: {p};
                    font-weight: bold;
                }}
                QTabBar::tab:hover:!selected {{
                    background-color: {tab_hover_bg};
                    color: {tab_hover_fg};
                    border-color: {p};
                }}
                QGroupBox {{
                    font-weight: bold; border: 2px solid #dddddd;
                    border-radius: 6px; margin-top: 10px;
                    padding-top: 12px; background-color: white;
                }}
                QGroupBox::title {{
                    subcontrol-origin: margin; left: 12px;
                    padding: 0 8px; color: {p};
                }}
                QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit {{
                    padding: 8px; border: 1.5px solid #dddddd;
                    border-radius: 4px; min-height: 20px;
                    background-color: white; color: #222;
                }}
                QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {{
                    border-color: {p}; outline: none;
                }}
                QScrollBar:vertical {{
                    background: #f0f0f0; width: 10px; border-radius: 5px;
                }}
                QScrollBar::handle:vertical {{
                    background: {p}; border-radius: 5px; min-height: 20px;
                }}
                QScrollBar::handle:vertical:hover {{ background: {ph}; }}
                QScrollBar:horizontal {{
                    background: #f0f0f0; height: 10px; border-radius: 5px;
                }}
                QScrollBar::handle:horizontal {{
                    background: {p}; border-radius: 5px; min-width: 20px;
                }}
                QLabel {{ color: #333; }}
                QCheckBox {{ color: #333; }}
                QStatusBar {{
                    background-color: {p}; color: white; padding: 3px;
                }}
                QMenuBar {{
                    background-color: {p}; color: white;
                }}
                QMenuBar::item:selected {{
                    background-color: {ph};
                }}
            """
            QApplication.instance().setStyleSheet(full_css)
            self.setStyleSheet(full_css)
            tab_css = f"""
                QTabWidget::pane {{
                    border: 1px solid #ccc; background-color: white; border-radius: 5px;
                }}
                QTabBar::tab {{
                    background-color: #eeeeee; color: #444;
                    border: 1px solid #cccccc; padding: 8px 16px; margin-right: 3px;
                    border-top-left-radius: 5px; border-top-right-radius: 5px;
                    font-size: 12px;
                }}
                QTabBar::tab:selected {{
                    background-color: {p}; color: white;
                    border-color: {p}; font-weight: bold;
                }}
                QTabBar::tab:hover:!selected {{
                    background-color: {tab_hover_bg}; color: {tab_hover_fg};
                    border-color: {p};
                }}
            """
            for tw in self.findChildren(QTabWidget):
                tw.setStyleSheet(tab_css)
            if hasattr(self, 'shop_name_label'):
                self.shop_name_label.setStyleSheet(
                    f"font-size:20px; font-weight:bold; color:{p}; padding:5px;")
            self.statusBar().setStyleSheet(
                f"QStatusBar {{ background-color:{p}; color:white; padding:4px; }}")
            self.statusBar().showMessage(f"थीम लागू: {theme_name}", 2000)
        except Exception as e:
            print(f"Error applying theme: {e}")
            import traceback
            traceback.print_exc()
    def showEvent(self, event):
        """Window show event - set initial focus"""
        super().showEvent(event)
        if not self.initial_focus_set:
            self.initial_focus_set = True
        QTimer.singleShot(0, self._ensure_statusbar_visible)
    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._ensure_statusbar_visible)
    def changeEvent(self, event):
        super().changeEvent(event)
        QTimer.singleShot(0, self._ensure_statusbar_visible)
    def on_tab_changed(self, index):
        """Refresh current tab when changed and set focus"""
        tab_info = {
            0: ("🏠 डॅशबोर्ड", "आजचे विक्री, खरेदी, स्टॉक आणि एकूण आर्थिक सारांश"),
            1: ("📦 खरेदी",    "माल खरेदी नोंदणी — पुरवठादार, उत्पादन, प्रमाण आणि किंमत"),
            2: ("🛒 विक्री",   "माल विक्री नोंदणी — ग्राहक, उत्पादन, प्रमाण आणि बिल"),
            3: ("📊 स्टॉक",    "उत्पादन साठा व्यवस्थापन — स्टॉक पाहा, बारकोड प्रिंट करा"),
            4: ("💰 खाते",     "आर्थिक व्यवहार — हिशेब, देणे-घेणे आणि खातेवही"),
            5: ("📈 अहवाल",    "विक्री, खरेदी, स्टॉक आणि नफा-तोटा अहवाल"),
            6: ("⚙️ सेटिंग",   "दुकान माहिती, थीम, बॅकअप, प्रिंटर आणि वापरकर्ता सेटिंग"),
        }
        if index in tab_info:
            tab_name, tab_desc = tab_info[index]
            self.statusBar().showMessage(
                f"📑 करंट टॅब: {tab_name}  ─  {tab_desc}", 6000)
        self.refresh_current_tab()
        if index == 1:  # Purchase
            self.purchase_date.setFocus()
        elif index == 2:  # Sales
            self.sales_date.setFocus()
        elif index == 3:  # Stock
            if hasattr(self, 'stock_search'):
                self.stock_search.setFocus()
        elif index == 4:  # Accounts
            if hasattr(self, 'transaction_type_filter'):
                self.transaction_type_filter.setFocus()
        elif index == 5:  # Reports
            if hasattr(self, 'report_type'):
                self.report_type.setFocus()
        elif index == 6:  # Settings
            if hasattr(self, 'shop_name'):
                self.shop_name.setFocus()
        QTimer.singleShot(50, self._ensure_statusbar_visible)
        QTimer.singleShot(200, self._install_hover_filters)
    def logout(self):
        """Logout and return to login screen"""
        reply = QMessageBox.question(
            self, "लॉगआउट",
            "लॉगआउट करायचे का?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                to_email = ''
                try:
                    if hasattr(self, 'backup_email_recipient'):
                        to_email = self.backup_email_recipient.text().strip()
                    if not to_email and os.path.exists('backup_settings.json'):
                        with open('backup_settings.json', 'r', encoding='utf-8') as _f:
                            to_email = json.load(_f).get('backup_email_recipient', '').strip()
                except Exception:
                    pass
                smtp_ready = False
                try:
                    if os.path.exists('smtp_settings.json'):
                        with open('smtp_settings.json', 'r', encoding='utf-8') as _f:
                            sc = json.load(_f)
                        smtp_ready = bool(sc.get('host') and sc.get('user') and sc.get('password'))
                except Exception:
                    pass
                if smtp_ready and to_email:
                    email_reply = QMessageBox.question(
                        self, "📧 Backup Email",
                        f"लॉगआउट करण्यापूर्वी बॅकअप फाईल Email करायची का?\n\n"
                        f"📧 Email: {to_email}",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if email_reply == QMessageBox.StandardButton.Yes:
                        self.send_backup_email(recipient_override=to_email, silent=False)
            except Exception as _le:
                print(f"Logout email prompt error: {_le}")
            try:
                self.backup_timer.stop()
            except:
                pass
            self.close()
            try:
                login = LoginDialog()
                if login.exec() == QDialog.DialogCode.Accepted:
                    logged_user = getattr(login, 'logged_in_username', 'admin')
                    logged_full = getattr(login, 'logged_in_fullname', logged_user)
                    new_window = ShopManagementSystem()
                    new_window.current_user = logged_user
                    new_window.current_user_fullname = logged_full
                    if hasattr(new_window, 'logged_user_label'):
                        new_window.logged_user_label.setText(f"👤 {logged_full} ({logged_user})")
                    new_window.show()
                    import gc
                    gc.collect()
            except Exception as e:
                print(f"Logout error: {e}")
    def center(self):
        """Center the main window on screen"""
        qr = self.frameGeometry()
        cp = QApplication.primaryScreen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())
    def init_ui(self):
        # Shop name को title में set करेंगे load_settings के बाद
        self.setWindowTitle('दुकान व्यवस्थापन प्रणाली')
        self.setGeometry(100, 100, 1400, 800)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f0f0;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 4px;
                font-size: 12px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QTableWidget {
                background-color: white;
                border: 1px solid #ddd;
                gridline-color: #ddd;
                selection-background-color: #e3f2fd;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: black;
            }
            QHeaderView::section {
                background-color: #4CAF50;
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }
            QTabWidget::pane {
                border: 1px solid #ddd;
                background-color: white;
                border-radius: 5px;
            }
            QTabBar::tab {
                background-color: #f0f0f0;
                border: 1px solid #ddd;
                padding: 8px 15px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #4CAF50;
                color: white;
                border-color: #4CAF50;
            }
            QTabBar::tab:hover:!selected {
                background-color: #e0e0e0;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #ddd;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #4CAF50;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                min-height: 20px;
                background-color: white;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QTextEdit:focus {
                border-color: #4CAF50;
                border-width: 2px;
                outline: none;
                box-shadow: 0 0 5px rgba(76, 175, 80, 0.3);
            }
            QLabel {
                color: #333;
            }
            QStatusBar {
                background-color: #4CAF50;
                color: white;
            }
        """)
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        header_layout = QHBoxLayout()
        header_left = QHBoxLayout()
        self.shop_name_label = QLabel('🏪 दुकान व्यवस्थापन प्रणाली')
        self.shop_name_label.setStyleSheet("""
            font-size: 20px;
            font-weight: bold;
            color: #4CAF50;
            padding: 5px;
        """)
        header_left.addWidget(self.shop_name_label)
        header_layout.addLayout(header_left)
        header_layout.addStretch()
        self.date_label = QLabel(datetime.now().strftime('%d-%m-%Y %H:%M:%S'))
        self.date_label.setFont(QFont('Arial', 11))
        self.date_label.setStyleSheet("""
            color: #666;
            padding: 5px 10px;
            background-color: white;
            border-radius: 5px;
            border: 1px solid #ddd;
        """)
        header_layout.addWidget(self.date_label)
        self.logged_user_label = QLabel("👤 admin")
        self.logged_user_label.setFont(QFont('Arial', 10, QFont.Weight.Bold))
        self.logged_user_label.setMinimumHeight(36)
        self.logged_user_label.setStyleSheet("""
            QLabel {
                color: white;
                background-color: #388E3C;
                padding: 6px 14px;
                border-radius: 5px;
                font-size: 12px;
                font-weight: bold;
            }
        """)
        try:
            cu = getattr(self, 'current_user', None)
            cf = getattr(self, 'current_user_fullname', cu)
            if cu:
                self.logged_user_label.setText(f"👤 {cf} ({cu})" if cf and cf != cu else f"👤 {cu}")
        except Exception:
            pass
        header_layout.addWidget(self.logged_user_label)
        logout_btn = QPushButton("🔒 लॉगआउट")
        logout_btn.setFont(QFont('Arial', 10, QFont.Weight.Bold))
        logout_btn.setMinimumHeight(36)
        logout_btn.setMinimumWidth(120)
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 6px 16px;
                border-radius: 5px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
            QPushButton:pressed {
                background-color: #b71c1c;
            }
        """)
        logout_btn.clicked.connect(self.logout)
        header_layout.addWidget(logout_btn)
        main_layout.addLayout(header_layout)
        self.tabs = QTabWidget()
        self.tabs.setFont(QFont('Arial', 10))
        self.tabs.addTab(self.create_dashboard_tab(), "🏠 डॅशबोर्ड")
        self.tabs.addTab(self.create_purchase_tab(), "📦 खरेदी")
        self.tabs.addTab(self.create_sales_tab(), "🛒 विक्री")
        self.tabs.addTab(self.create_stock_tab(), "📊 स्टॉक")
        self.tabs.addTab(self.create_accounts_tab(), "💰 खाते")
        self.tabs.addTab(self.create_reports_tab(), "📈 अहवाल")
        self.tabs.addTab(self.create_settings_tab(), "⚙️ सेटिंग")
        main_layout.addWidget(self.tabs)
        self.statusBar().showMessage('मराठी अंक सक्षम - ०,१,२,३,४,५,६,७,८,९ टाइप करा')
        self.statusBar().setStyleSheet("""
            QStatusBar {
                background-color: #4CAF50;
                color: white;
                padding: 5px;
            }
        """)
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_datetime)
        self.timer.start(1000)
        self._hover_filter = HoverStatusFilter(lambda: self.statusBar())
        QTimer.singleShot(300, self._install_hover_filters)
    def _install_hover_filters(self):
        """सर्व existing + future widgets वर hover filter install करा"""
        try:
            for w in self.findChildren(QWidget):
                w.setMouseTracking(True)
                w.installEventFilter(self._hover_filter)
        except Exception as e:
            print(f'Hover filter install error: {e}')
    def _ensure_statusbar_visible(self):
        """Status bar नेहमी दिसण्यासाठी layout recalculate"""
        try:
            sb = self.statusBar()
            if sb:
                sb.setVisible(True)
                sb.raise_()
                cw = self.centralWidget()
                if cw and cw.layout():
                    cw.layout().activate()
                    cw.layout().invalidate()
                    cw.updateGeometry()
                self.update()
                QApplication.processEvents(0)
        except Exception:
            pass
    def update_datetime(self):
        self.date_label.setText(datetime.now().strftime('%d-%m-%Y %H:%M:%S'))
    def refresh_current_tab(self):
        """Refresh data in current tab and set focus to first field"""
        current_index = self.tabs.currentIndex()
        if current_index == 0:  # Dashboard
            self.update_dashboard()
        elif current_index == 1:  # Purchase
            self.clear_purchase_form()
            self.load_suppliers()
            self.load_categories_for_purchase()
            QTimer.singleShot(100, self.purchase_supplier.setFocus)
        elif current_index == 2:  # Sales
            self.clear_sales_form()
            self.load_customers()
            self.load_categories_for_sales()
            QTimer.singleShot(100, self.sales_customer.setFocus)
        elif current_index == 3:  # Stock
            self.load_stock_data_new()
            self.load_category_data()
            self.load_barcode_products()
            if hasattr(self, 'stock_search'):
                QTimer.singleShot(100, self.stock_search.setFocus)
        elif current_index == 4:  # Accounts
            self.load_accounts_data_new()
            if hasattr(self, 'transaction_type_filter'):
                QTimer.singleShot(100, self.transaction_type_filter.setFocus)
        elif current_index == 5:  # Reports
            if hasattr(self, 'report_type'):
                QTimer.singleShot(100, self.report_type.setFocus)
        elif current_index == 6:  # Settings
            self.load_settings_data()
            self.load_user_data()
            if hasattr(self, 'shop_name'):
                QTimer.singleShot(100, self.shop_name.setFocus)
    def load_settings(self):
        try:
            settings = self.db.fetch_one("SELECT * FROM settings WHERE id=1")
            if settings:
                shop_name = settings[1] or 'दुकान व्यवस्थापन प्रणाली'
                self.shop_name_label.setText(f"🏪 {shop_name}")
                # Window title में shop name जोड़ो
                self.setWindowTitle(f"myShop v2.01 - {shop_name}")
        except Exception as e:
            print(f"Error loading settings: {e}")
    def load_all_combo_data(self):
        try:
            self.load_suppliers()
            self.load_customers()
            self.load_categories_for_purchase()
            self.load_categories_for_sales()
        except Exception as e:
            print(f"Error loading combo data: {e}")
    def load_saved_theme(self):
        """डेटाबेसमधून सेव्ह केलेली थीम लोड करा"""
        try:
            settings = self.db.fetch_one("SELECT theme FROM settings WHERE id=1")
            if settings and settings[0]:
                saved_theme = settings[0]
                themes = {
                    "🌿 हिरवा (डीफॉल्ट)": {
                        "primary": "#4CAF50",
                        "primary_dark": "#388E3C",
                        "primary_hover": "#45a049",
                        "primary_pressed": "#3d8b40",
                        "accent": "#2196F3",
                        "header_bg": "#4CAF50",
                        "tab_selected": "#4CAF50",
                        "groupbox_color": "#4CAF50",
                    },
                    "🔵 नीळा": {
                        "primary": "#1565C0",
                        "primary_dark": "#0D47A1",
                        "primary_hover": "#1976D2",
                        "primary_pressed": "#0D47A1",
                        "accent": "#00BCD4",
                        "header_bg": "#1565C0",
                        "tab_selected": "#1565C0",
                        "groupbox_color": "#1565C0",
                    },
                    "🟣 जांभळा": {
                        "primary": "#7B1FA2",
                        "primary_dark": "#6A1B9A",
                        "primary_hover": "#8E24AA",
                        "primary_pressed": "#6A1B9A",
                        "accent": "#E91E63",
                        "header_bg": "#7B1FA2",
                        "tab_selected": "#7B1FA2",
                        "groupbox_color": "#7B1FA2",
                    },
                    "🔴 लाल": {
                        "primary": "#C62828",
                        "primary_dark": "#B71C1C",
                        "primary_hover": "#D32F2F",
                        "primary_pressed": "#B71C1C",
                        "accent": "#FF5722",
                        "header_bg": "#C62828",
                        "tab_selected": "#C62828",
                        "groupbox_color": "#C62828",
                    },
                    "🟠 नारंगी": {
                        "primary": "#E65100",
                        "primary_dark": "#BF360C",
                        "primary_hover": "#EF6C00",
                        "primary_pressed": "#BF360C",
                        "accent": "#FFC107",
                        "header_bg": "#E65100",
                        "tab_selected": "#E65100",
                        "groupbox_color": "#E65100",
                    },
                    "🌊 निळसर-हिरवा (Teal)": {
                        "primary": "#00695C",
                        "primary_dark": "#004D40",
                        "primary_hover": "#00796B",
                        "primary_pressed": "#004D40",
                        "accent": "#26C6DA",
                        "header_bg": "#00695C",
                        "tab_selected": "#00695C",
                        "groupbox_color": "#00695C",
                    },
                    "🌸 गुलाबी": {
                        "primary": "#880E4F",
                        "primary_dark": "#6A1B9A",
                        "primary_hover": "#AD1457",
                        "primary_pressed": "#6A1B9A",
                        "accent": "#E91E63",
                        "header_bg": "#880E4F",
                        "tab_selected": "#880E4F",
                        "groupbox_color": "#880E4F",
                    },
                    "⚫ गडद (Dark)": {
                        "primary": "#263238",
                        "primary_dark": "#1C262A",
                        "primary_hover": "#37474F",
                        "primary_pressed": "#1C262A",
                        "accent": "#00BCD4",
                        "header_bg": "#263238",
                        "tab_selected": "#263238",
                        "groupbox_color": "#455A64",
                    },
                }
                if saved_theme in themes:
                    self.apply_theme(saved_theme, themes[saved_theme])
        except Exception as e:
            print(f"Error loading saved theme: {e}")
    def setup_auto_backup(self):
        self.backup_timer = QTimer()
        self.backup_timer.timeout.connect(self.auto_backup)
        self.backup_timer.start(3600000)
        self.auto_backup()
    def auto_backup(self):
        """Auto backup to configured path or Desktop fallback"""
        try:
            settings = self.db.fetch_one("SELECT backup_path FROM settings WHERE id=1")
            backup_path = settings[0] if (settings and settings[0] and settings[0].strip()) else ""
            if not backup_path:
                desktop = os.path.join(os.path.expanduser("~"), "Desktop")
                if not os.path.exists(desktop):
                    desktop = os.path.expanduser("~")
                backup_path = os.path.join(desktop, "ShopBackups")
            os.makedirs(backup_path, exist_ok=True)
            db_src = os.path.abspath('shop_management.db')
            if not os.path.exists(db_src):
                print(f"Source DB not found: {db_src}")
                return
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(backup_path, f"backup_{timestamp}.db")
            try:
                self.db.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            except:
                pass
            shutil.copy2(db_src, backup_file)
            if os.path.exists(backup_file):
                size = os.path.getsize(backup_file)
                size_str = f"{size/1024:.2f} KB" if size < 1024*1024 else f"{size/(1024*1024):.2f} MB"
                self.db.execute_query('''
                    INSERT INTO backups (backup_date, backup_path, backup_size, status)
                    VALUES (?, ?, ?, ?)
                ''', (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), backup_file, size_str, 'Success'))
                keep_count = 10
                try:
                    if hasattr(self, 'keep_backups'):
                        keep_count = max(1, self.keep_backups.value())
                except:
                    pass
                backups = self.db.fetch_all("SELECT id, backup_path FROM backups ORDER BY backup_date DESC")
                if len(backups) > keep_count:
                    for backup in backups[keep_count:]:
                        try:
                            if backup[1] and os.path.exists(backup[1]):
                                os.remove(backup[1])
                        except:
                            pass
                        self.db.execute_query("DELETE FROM backups WHERE id = ?", (backup[0],))
                print(f"✅ Backup created: {backup_file} ({size_str})")
                try:
                    _bcfg = {}
                    if os.path.exists('backup_settings.json'):
                        with open('backup_settings.json', 'r', encoding='utf-8') as _ef:
                            _bcfg = json.load(_ef)
                    if _bcfg.get('email_enabled', False):
                        self._silent_auto_email(backup_file, _bcfg.get('backup_email_recipient', ''))
                except Exception as _ae:
                    print(f"Auto email skipped: {_ae}")
        except Exception as e:
            print(f"Backup failed: {e}")
            import traceback
            traceback.print_exc()
    def generate_default_customer(self):
        """Generate default customer name with CUST+Unique ID+Date+Time"""
        try:
            count = self.db.fetch_one("SELECT COUNT(*) FROM parties WHERE party_type='Customer'")[0] + 1
            timestamp = datetime.now().strftime('%d%m%Y%H%M%S')
            customer_name = f"डीफॉल्ट ग्राहक"
            existing = self.db.fetch_one("SELECT id FROM default_customer WHERE customer_name = ?", (customer_name,))
            if not existing:
                self.db.execute_query('''
                    INSERT INTO default_customer (customer_name, created_date)
                    VALUES (?, ?)
                ''', (customer_name, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            return customer_name
        except Exception as e:
            print(f"Error generating default customer: {e}")
            return "डीफॉल्ट ग्राहक"
    def create_dashboard_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)
        today_sales_group = QGroupBox("आजची विक्री")
        today_sales_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #4CAF50;
                border-radius: 10px;
                background-color: white;
            }
            QGroupBox::title {
                color: #4CAF50;
            }
        """)
        today_sales_layout = QVBoxLayout()
        self.today_sales_label = QLabel("₹ 0.00")
        self.today_sales_label.setFont(QFont('Arial', 24, QFont.Weight.Bold))
        self.today_sales_label.setStyleSheet("color: #4CAF50; padding: 10px;")
        self.today_sales_label.setAlignment(Qt.AlignCenter)
        today_sales_layout.addWidget(self.today_sales_label)
        today_sales_group.setLayout(today_sales_layout)
        cards_layout.addWidget(today_sales_group)
        today_purchase_group = QGroupBox("आजची खरेदी")
        today_purchase_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #f44336;
                border-radius: 10px;
                background-color: white;
            }
            QGroupBox::title {
                color: #f44336;
            }
        """)
        today_purchase_layout = QVBoxLayout()
        self.today_purchase_label = QLabel("₹ 0.00")
        self.today_purchase_label.setFont(QFont('Arial', 24, QFont.Weight.Bold))
        self.today_purchase_label.setStyleSheet("color: #f44336; padding: 10px;")
        self.today_purchase_label.setAlignment(Qt.AlignCenter)
        today_purchase_layout.addWidget(self.today_purchase_label)
        today_purchase_group.setLayout(today_purchase_layout)
        cards_layout.addWidget(today_purchase_group)
        stock_value_group = QGroupBox("एकूण स्टॉक मूल्य")
        stock_value_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #2196F3;
                border-radius: 10px;
                background-color: white;
            }
            QGroupBox::title {
                color: #2196F3;
            }
        """)
        stock_value_layout = QVBoxLayout()
        self.stock_value_label = QLabel("₹ 0.00")
        self.stock_value_label.setFont(QFont('Arial', 24, QFont.Weight.Bold))
        self.stock_value_label.setStyleSheet("color: #2196F3; padding: 10px;")
        self.stock_value_label.setAlignment(Qt.AlignCenter)
        stock_value_layout.addWidget(self.stock_value_label)
        stock_value_group.setLayout(stock_value_layout)
        cards_layout.addWidget(stock_value_group)
        dues_group = QGroupBox("एकूण थकबाकी")
        dues_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #FF9800;
                border-radius: 10px;
                background-color: white;
            }
            QGroupBox::title {
                color: #FF9800;
            }
        """)
        dues_layout = QVBoxLayout()
        self.dues_label = QLabel("₹ 0.00")
        self.dues_label.setFont(QFont('Arial', 24, QFont.Weight.Bold))
        self.dues_label.setStyleSheet("color: #FF9800; padding: 10px;")
        self.dues_label.setAlignment(Qt.AlignCenter)
        dues_layout.addWidget(self.dues_label)
        dues_group.setLayout(dues_layout)
        cards_layout.addWidget(dues_group)
        layout.addLayout(cards_layout)
        actions_group = QGroupBox("जलद क्रिया")
        actions_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #9C27B0;
                border-radius: 10px;
                background-color: white;
            }
            QGroupBox::title {
                color: #9C27B0;
            }
        """)
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(10)
        new_sale_btn = QPushButton("🛒 नवीन विक्री")
        new_sale_btn.setMinimumHeight(40)
        new_sale_btn.setStyleSheet("background-color: #4CAF50; font-size: 14px;")
        new_sale_btn.clicked.connect(lambda: self.tabs.setCurrentIndex(2))
        actions_layout.addWidget(new_sale_btn)
        new_purchase_btn = QPushButton("📦 नवीन खरेदी")
        new_purchase_btn.setMinimumHeight(40)
        new_purchase_btn.setStyleSheet("background-color: #2196F3; font-size: 14px;")
        new_purchase_btn.clicked.connect(lambda: self.tabs.setCurrentIndex(1))
        actions_layout.addWidget(new_purchase_btn)
        add_product_btn = QPushButton("➕ नवीन उत्पादन")
        add_product_btn.setMinimumHeight(40)
        add_product_btn.setStyleSheet("background-color: #FF9800; font-size: 14px;")
        add_product_btn.clicked.connect(lambda: self.tabs.setCurrentIndex(3))
        actions_layout.addWidget(add_product_btn)
        actions_group.setLayout(actions_layout)
        layout.addWidget(actions_group)
        # खालील भाग - 50/50 horizontal split
        bottom_split = QHBoxLayout()
        bottom_split.setSpacing(15)
        # डावीकडे - कमी स्टॉक अलर्ट
        low_stock_group = QGroupBox("⚠️ कमी स्टॉक अलर्ट")
        low_stock_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #f44336;
                border-radius: 10px;
                background-color: white;
            }
            QGroupBox::title {
                color: #f44336;
            }
        """)
        low_stock_layout = QVBoxLayout()
        self.low_stock_table = ReadOnlyTableWidget()
        self.low_stock_table.setColumnCount(4)
        self.low_stock_table.setHorizontalHeaderLabels(["उत्पादन", "सध्याचा स्टॉक", "किमान स्टॉक", "कृती"])
        self.low_stock_table.horizontalHeader().setStretchLastSection(True)
        low_stock_layout.addWidget(self.low_stock_table)
        low_stock_group.setLayout(low_stock_layout)
        bottom_split.addWidget(low_stock_group, 1)
        # उजवीकडे - अलीकडील व्यवहार
        recent_group = QGroupBox("📋 अलीकडील व्यवहार")
        recent_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #2196F3;
                border-radius: 10px;
                background-color: white;
            }
            QGroupBox::title {
                color: #2196F3;
            }
        """)
        recent_layout = QVBoxLayout()
        self.recent_table = ReadOnlyTableWidget()
        self.recent_table.setColumnCount(5)
        self.recent_table.setHorizontalHeaderLabels(["तारीख", "प्रकार", "पक्ष", "रक्कम", "स्थिती"])
        self.recent_table.horizontalHeader().setStretchLastSection(True)
        recent_layout.addWidget(self.recent_table)
        recent_group.setLayout(recent_layout)
        bottom_split.addWidget(recent_group, 1)
        layout.addLayout(bottom_split, 1)
        self.update_dashboard()
        return widget
    def update_dashboard(self):
        try:
            today = datetime.now().strftime('%Y-%m-%d')
            today_sales = self.db.fetch_one('''
                SELECT COALESCE(SUM(grand_total), 0) FROM sales
                WHERE DATE(sales_date) = ?
            ''', (today,))
            self.today_sales_label.setText(f"₹ {today_sales[0] if today_sales else 0:,.2f}")
            today_purchases = self.db.fetch_one('''
                SELECT COALESCE(SUM(grand_total), 0) FROM purchases
                WHERE DATE(purchase_date) = ?
            ''', (today,))
            self.today_purchase_label.setText(f"₹ {today_purchases[0] if today_purchases else 0:,.2f}")
            stock_value = self.db.fetch_one('''
                SELECT COALESCE(SUM(purchase_price * current_stock), 0) FROM products
            ''')
            self.stock_value_label.setText(f"₹ {stock_value[0] if stock_value else 0:,.2f}")
            total_dues = self.db.fetch_one('''
                SELECT COALESCE(SUM(current_balance), 0) FROM parties
                WHERE current_balance > 0
            ''')
            self.dues_label.setText(f"₹ {total_dues[0] if total_dues else 0:,.2f}")
            low_stock = self.db.fetch_all('''
                SELECT product_name, current_stock, min_stock, id FROM products
                WHERE current_stock <= min_stock AND min_stock > 0
            ''')
            self.low_stock_table.setRowCount(len(low_stock))
            for i, item in enumerate(low_stock):
                self.low_stock_table.setItem(i, 0, QTableWidgetItem(str(item[0])))
                self.low_stock_table.setItem(i, 1, QTableWidgetItem(str(item[1])))
                self.low_stock_table.setItem(i, 2, QTableWidgetItem(str(item[2])))
                order_btn = QPushButton("📦 ऑर्डर करा")
                order_btn.setStyleSheet("background-color: #FF9800;")
                order_btn.clicked.connect(lambda x=i: self.order_product(x))
                self.low_stock_table.setCellWidget(i, 3, order_btn)
            recent = self.db.fetch_all('''
                SELECT t.transaction_date,
                       CASE WHEN p.party_type = 'Supplier' THEN 'खरेदी' ELSE 'विक्री' END,
                       p.name, t.amount,
                       CASE WHEN t.amount > 0 THEN 'थकबाकी' ELSE 'पेड' END
                FROM transactions t
                JOIN parties p ON t.party_id = p.id
                ORDER BY t.transaction_date DESC LIMIT 10
            ''')
            self.recent_table.setRowCount(len(recent))
            for i, trans in enumerate(recent):
                for j, val in enumerate(trans):
                    item = QTableWidgetItem(str(val))
                    if j == 3:
                        if float(val) > 0:
                            item.setForeground(Qt.red)
                        else:
                            item.setForeground(Qt.green)
                    self.recent_table.setItem(i, j, item)
        except Exception as e:
            print(f"Error updating dashboard: {e}")
    def update_labels_with_marathi_numbers(self):
        """सर्व लेबल्स मराठी अंकांमध्ये अपडेट करा"""
        try:
            if hasattr(self, 'purchase_item_total'):
                text = self.purchase_item_total.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_item_total.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'purchase_item_gst'):
                text = self.purchase_item_gst.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_item_gst.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'purchase_item_grand_total'):
                text = self.purchase_item_grand_total.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_item_grand_total.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'purchase_subtotal'):
                text = self.purchase_subtotal.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_subtotal.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'purchase_total_gst'):
                text = self.purchase_total_gst.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_total_gst.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'purchase_subtotal_with_gst'):
                text = self.purchase_subtotal_with_gst.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_subtotal_with_gst.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'purchase_final_total'):
                text = self.purchase_final_total.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_final_total.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'purchase_balance'):
                text = self.purchase_balance.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.purchase_balance.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_item_total'):
                text = self.sales_item_total.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_item_total.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_item_gst'):
                text = self.sales_item_gst.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_item_gst.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_item_grand_total'):
                text = self.sales_item_grand_total.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_item_grand_total.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_subtotal'):
                text = self.sales_subtotal.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_subtotal.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_total_gst'):
                text = self.sales_total_gst.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_total_gst.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_subtotal_with_gst'):
                text = self.sales_subtotal_with_gst.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_subtotal_with_gst.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_final_total'):
                text = self.sales_final_total.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_final_total.setText(f"₹ {marathi_amount}")
            if hasattr(self, 'sales_balance'):
                text = self.sales_balance.text()
                if '₹' in text:
                    parts = text.split('₹')
                    if len(parts) > 1:
                        amount = parts[1].strip()
                        marathi_amount = MarathiNumberProcessor.convert_english_to_marathi(amount)
                        self.sales_balance.setText(f"₹ {marathi_amount}")
        except Exception as e:
            pass  # सायलेंटली एरर हँडल करा
    def order_product(self, row):
        product = self.low_stock_table.item(row, 0).text()
        show_info(self, "ऑर्डर", f"{product} ची ऑर्डर दिली आहे.")
    def create_purchase_tab(self):
        widget = QWidget()
        main_layout = QHBoxLayout(widget)
        main_layout.setSpacing(10)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(5, 5, 5, 5)
        form_group = QGroupBox("📦 नवीन खरेदी")
        form_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #2196F3;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #2196F3;
            }
        """)
        form_layout = QFormLayout(form_group)
        form_layout.setVerticalSpacing(10)
        form_layout.setLabelAlignment(Qt.AlignRight)
        self.purchase_date = FocusDateEdit()
        self.purchase_date.setDate(QDate.currentDate())
        self.purchase_date.setCalendarPopup(True)
        self.purchase_date.setMinimumHeight(35)
        form_layout.addRow("तारीख:", self.purchase_date)
        self.purchase_supplier = MarathiComboBox()
        self.purchase_supplier.setMinimumHeight(35)
        self.purchase_supplier.setInsertPolicy(QComboBox.InsertAtTop)
        self.purchase_supplier.lineEdit().setPlaceholderText("पुरवठादार निवडा किंवा नाव टाइप करा")
        self.load_suppliers()
        form_layout.addRow("पुरवठादार:", self.purchase_supplier)
        self.purchase_invoice = MarathiLineEdit()
        self.purchase_invoice.setText(self.generate_invoice_no('P'))
        self.purchase_invoice.setReadOnly(True)
        self.purchase_invoice.setMinimumHeight(35)
        form_layout.addRow("इनव्हॉइस क्र.:", self.purchase_invoice)
        self.purchase_barcode = MarathiLineEdit()
        self.purchase_barcode.setPlaceholderText("🔍 बारकोड स्कॅन करा (वैकल्पिक)")
        self.purchase_barcode.setMinimumHeight(35)
        self.purchase_barcode.textChanged.connect(self.search_purchase_product_by_barcode)
        form_layout.addRow("बारकोड:", self.purchase_barcode)
        self.purchase_category = MarathiComboBox()
        self.purchase_category.setMinimumHeight(35)
        self.purchase_category.setInsertPolicy(QComboBox.InsertAtTop)
        self.purchase_category.lineEdit().setPlaceholderText("श्रेणी निवडा किंवा नाव टाइप करा")
        self.purchase_category.currentTextChanged.connect(self.load_products_by_category)
        self.purchase_category.lineEdit().returnPressed.connect(self.add_new_category_from_purchase)
        self.load_categories_for_purchase()
        form_layout.addRow("श्रेणी:", self.purchase_category)
        self.purchase_product_list = MarathiComboBox()
        self.purchase_product_list.setMinimumHeight(35)
        self.purchase_product_list.setInsertPolicy(QComboBox.InsertAtTop)
        self.purchase_product_list.lineEdit().setPlaceholderText("उत्पादन निवडा किंवा नाव टाइप करा")
        self.purchase_product_list.currentTextChanged.connect(self.load_product_details_for_purchase)
        self.purchase_product_list.lineEdit().returnPressed.connect(self.add_new_product_from_purchase)
        form_layout.addRow("उत्पादन:", self.purchase_product_list)
        stock_layout = QHBoxLayout()
        stock_layout.addWidget(QLabel("📊 उपलब्ध स्टॉक:"))
        self.purchase_available_stock = QLabel("0")
        self.purchase_available_stock.setStyleSheet("font-weight: bold; color: #2196F3; font-size: 14px;")
        stock_layout.addWidget(self.purchase_available_stock)
        stock_layout.addStretch()
        form_layout.addRow("", stock_layout)
        self.purchase_price = NumberLineEdit()
        self.purchase_price.setMinimum(0)
        self.purchase_price.setMaximum(999999)
        self.purchase_price.setPrefix("₹ ")
        self.purchase_price.setMinimumHeight(35)
        self.purchase_price.valueChanged.connect(self.calculate_purchase_item_total)
        form_layout.addRow("💰 खरेदी किंमत:", self.purchase_price)
        self.purchase_selling_price = NumberLineEdit()
        self.purchase_selling_price.setMinimum(0)
        self.purchase_selling_price.setMaximum(999999)
        self.purchase_selling_price.setPrefix("₹ ")
        self.purchase_selling_price.setMinimumHeight(35)
        form_layout.addRow("💵 विक्री किंमत:", self.purchase_selling_price)
        gst_hsn_layout = QHBoxLayout()
        gst_hsn_layout.setSpacing(5)
        self.purchase_gst_rate = NumberLineEdit()
        self.purchase_gst_rate.setMinimum(0)
        self.purchase_gst_rate.setMaximum(28)
        self.purchase_gst_rate.setValue(18)
        self.purchase_gst_rate.setSuffix(" %")
        self.purchase_gst_rate.setMinimumHeight(35)
        self.purchase_gst_rate.valueChanged.connect(self.calculate_purchase_item_total)
        self.purchase_gst_rate.setFixedWidth(100)
        gst_hsn_layout.addWidget(self.purchase_gst_rate)
        self.purchase_hsn = MarathiLineEdit()
        self.purchase_hsn.setMinimumHeight(35)
        self.purchase_hsn.setPlaceholderText("HSN कोड एंटर करा")
        gst_hsn_layout.addWidget(self.purchase_hsn)
        form_layout.addRow("GST/HSN:", gst_hsn_layout)
        self.purchase_qty = IntNumberLineEdit()
        self.purchase_qty.setMinimum(1)
        self.purchase_qty.setMaximum(9999)
        self.purchase_qty.setValue(1)
        self.purchase_qty.setMinimumHeight(35)
        self.purchase_qty.valueChanged.connect(self.calculate_purchase_item_total)
        form_layout.addRow("🔢 खरेदी प्रमाण:", self.purchase_qty)
        self.purchase_item_total = QLabel("₹ 0.00")
        self.purchase_item_total.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                padding: 8px;
                background-color: #e8f5e8;
                border-radius: 5px;
                border: 1px solid #4CAF50;
                color: #2e7d32;
            }
        """)
        self.purchase_item_total.setMinimumHeight(40)
        form_layout.addRow("एकूण (उत्पादन):", self.purchase_item_total)
        self.purchase_item_gst = QLabel("₹ 0.00")
        self.purchase_item_gst.setStyleSheet("""
            QLabel {
                font-size: 14px;
                padding: 8px;
                background-color: #fff3e0;
                border-radius: 5px;
                border: 1px solid #FF9800;
                color: #ed6c02;
            }
        """)
        self.purchase_item_gst.setMinimumHeight(35)
        form_layout.addRow("GST रक्कम:", self.purchase_item_gst)
        self.purchase_item_grand_total = QLabel("₹ 0.00")
        self.purchase_item_grand_total.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
                background-color: #e3f2fd;
                border-radius: 5px;
                border: 2px solid #2196F3;
                color: #0b5e9e;
            }
        """)
        self.purchase_item_grand_total.setMinimumHeight(45)
        form_layout.addRow("एकूण + GST:", self.purchase_item_grand_total)
        add_to_cart_btn = QPushButton("➕ खरेदी कार्ट मध्ये जोडा")
        add_to_cart_btn.setMinimumHeight(45)
        add_to_cart_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:pressed {
                background-color: #0b5e9e;
            }
        """)
        add_to_cart_btn.clicked.connect(self.add_to_purchase_cart)
        form_layout.addRow("", add_to_cart_btn)
        left_layout.addWidget(form_group)
        middle_widget = QWidget()
        middle_layout = QVBoxLayout(middle_widget)
        middle_layout.setContentsMargins(5, 5, 5, 5)
        cart_group = QGroupBox("🛒 खरेदी कार्ट")
        cart_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #FF9800;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #FF9800;
            }
        """)
        cart_layout = QVBoxLayout(cart_group)
        self.purchase_cart_table = ReadOnlyTableWidget()
        self.purchase_cart_table.setColumnCount(7)
        self.purchase_cart_table.setHorizontalHeaderLabels(["उत्पादन", "प्रमाण", "किंमत", "GST", "GST रक्कम", "एकूण", "कृती"])
        self.purchase_cart_table.horizontalHeader().setStretchLastSection(True)
        self.purchase_cart_table.setAlternatingRowColors(True)
        self.purchase_cart_table.setSelectionBehavior(QTableWidget.SelectRows)
        cart_layout.addWidget(self.purchase_cart_table)
        middle_layout.addWidget(cart_group)
        clear_btn_layout = QHBoxLayout()
        clear_btn_layout.addStretch()
        clear_purchase_btn = QPushButton("🗑️ कार्ट साफ करा")
        clear_purchase_btn.setMinimumHeight(40)
        clear_purchase_btn.setMinimumWidth(150)
        clear_purchase_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        clear_purchase_btn.clicked.connect(self.clear_purchase_form)
        clear_btn_layout.addWidget(clear_purchase_btn)
        clear_btn_layout.addStretch()
        middle_layout.addLayout(clear_btn_layout)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        summary_group = QGroupBox("🧾 बिल सारांश")
        summary_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 16px;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #4CAF50;
            }
        """)
        summary_layout = QFormLayout(summary_group)
        summary_layout.setVerticalSpacing(12)
        summary_layout.setLabelAlignment(Qt.AlignRight)
        self.purchase_subtotal = QLabel("₹ 0.00")
        self.purchase_subtotal.setStyleSheet("""
            QLabel {
                font-size: 16px;
                padding: 8px;
                background-color: #f5f5f5;
                border-radius: 5px;
                border: 1px solid #ddd;
            }
        """)
        self.purchase_subtotal.setMinimumHeight(35)
        summary_layout.addRow("एकूण रक्कम:", self.purchase_subtotal)
        self.purchase_total_gst = QLabel("₹ 0.00")
        self.purchase_total_gst.setStyleSheet("""
            QLabel {
                font-size: 16px;
                padding: 8px;
                background-color: #fff3e0;
                border-radius: 5px;
                border: 1px solid #FF9800;
                color: #ed6c02;
            }
        """)
        self.purchase_total_gst.setMinimumHeight(35)
        summary_layout.addRow("एकूण GST:", self.purchase_total_gst)
        self.purchase_subtotal_with_gst = QLabel("₹ 0.00")
        self.purchase_subtotal_with_gst.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
                background-color: #e3f2fd;
                border-radius: 5px;
                border: 1px solid #2196F3;
                color: #0b5e9e;
            }
        """)
        self.purchase_subtotal_with_gst.setMinimumHeight(40)
        summary_layout.addRow("एकूण + GST:", self.purchase_subtotal_with_gst)
        line1 = QFrame()
        line1.setFrameShape(QFrame.Shape.HLine)
        line1.setFrameShadow(QFrame.Shadow.Sunken)
        line1.setStyleSheet("background-color: #ddd;")
        summary_layout.addRow("", line1)
        discount_layout = QHBoxLayout()
        self.purchase_discount_value = NumberLineEdit()
        self.purchase_discount_value.setMinimum(0)
        self.purchase_discount_value.setMaximum(999999)
        self.purchase_discount_value.setValue(0)
        self.purchase_discount_value.setMinimumHeight(35)
        self.purchase_discount_value.valueChanged.connect(self.calculate_purchase_final_total)
        discount_layout.addWidget(self.purchase_discount_value)
        self.purchase_discount_type = QComboBox()
        self.purchase_discount_type.addItems(["%", "₹"])
        self.purchase_discount_type.setMinimumHeight(35)
        self.purchase_discount_type.setMaximumWidth(60)
        self.purchase_discount_type.currentTextChanged.connect(self.calculate_purchase_final_total)
        discount_layout.addWidget(self.purchase_discount_type)
        summary_layout.addRow("सवलत:", discount_layout)
        self.purchase_final_total = QLabel("₹ 0.00")
        self.purchase_final_total.setStyleSheet("""
            QLabel {
                font-size: 22px;
                font-weight: bold;
                padding: 12px;
                background-color: #e8f5e8;
                border-radius: 5px;
                border: 2px solid #4CAF50;
                color: #2e7d32;
            }
        """)
        self.purchase_final_total.setMinimumHeight(50)
        summary_layout.addRow("सवलती नंतर:", self.purchase_final_total)
        line2 = QFrame()
        line2.setFrameShape(QFrame.Shape.HLine)
        line2.setFrameShadow(QFrame.Shadow.Sunken)
        line2.setStyleSheet("background-color: #ddd;")
        summary_layout.addRow("", line2)
        self.purchase_paid = NumberLineEdit()
        self.purchase_paid.setMinimum(0)
        self.purchase_paid.setMaximum(999999)
        self.purchase_paid.setPrefix("₹ ")
        self.purchase_paid.setValue(0)
        self.purchase_paid.setMinimumHeight(35)
        self.purchase_paid.valueChanged.connect(self.update_purchase_payment_mode)
        summary_layout.addRow("💵 जमा रक्कम:", self.purchase_paid)
        self.purchase_payment_mode = QComboBox()
        self.purchase_payment_mode.addItems(["रोख", "आंशिक उधारी", "उधारी"])
        self.purchase_payment_mode.setMinimumHeight(35)
        self.purchase_payment_mode.setEnabled(False)
        summary_layout.addRow("पेमेंट मोड:", self.purchase_payment_mode)
        self.purchase_balance = QLabel("₹ 0.00")
        self.purchase_balance.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
                background-color: #ffebee;
                border-radius: 5px;
                border: 1px solid #f44336;
                color: #c62828;
            }
        """)
        self.purchase_balance.setMinimumHeight(40)
        summary_layout.addRow("बाकी रक्कम:", self.purchase_balance)
        right_layout.addWidget(summary_group)
        save_purchase_btn = QPushButton("💾 खरेदी नोंदवा")
        save_purchase_btn.setMinimumHeight(55)
        save_purchase_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
        """)
        save_purchase_btn.clicked.connect(self.save_purchase)
        right_layout.addWidget(save_purchase_btn)
        main_layout.addWidget(left_widget, 35)
        main_layout.addWidget(middle_widget, 40)
        main_layout.addWidget(right_widget, 25)
        return widget
    def update_purchase_payment_mode(self):
        """Update payment mode based on paid amount"""
        try:
            final_total_text = self.purchase_final_total.text().replace('₹ ', '')
            final_total = float(final_total_text) if final_total_text else 0
            paid = self.purchase_paid.value()
            if paid >= final_total:
                self.purchase_payment_mode.setCurrentText("रोख")
            elif paid > 0:
                self.purchase_payment_mode.setCurrentText("आंशिक उधारी")
            else:
                self.purchase_payment_mode.setCurrentText("उधारी")
            self.calculate_purchase_balance()
        except:
            pass
    def load_suppliers(self):
        try:
            suppliers = self.db.fetch_all("SELECT id, name FROM parties WHERE party_type='Supplier' ORDER BY name")
            self.purchase_supplier.clear()
            self.purchase_supplier.addItem("", None)
            for supplier in suppliers:
                self.purchase_supplier.addItem(supplier[1], supplier[0])
        except Exception as e:
            print(f"Error loading suppliers: {e}")
    def load_customers(self):
        try:
            customers = self.db.fetch_all("SELECT id, name FROM parties WHERE party_type='Customer' ORDER BY name")
            self.sales_customer.clear()
            self.sales_customer.addItem("", None)
            for customer in customers:
                self.sales_customer.addItem(customer[1], customer[0])
        except Exception as e:
            print(f"Error loading customers: {e}")
    def load_categories_for_purchase(self):
        try:
            categories = self.db.fetch_all("SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != '' ORDER BY category")
            self.purchase_category.clear()
            self.purchase_category.addItem("", None)
            for cat in categories:
                if cat[0]:
                    self.purchase_category.addItem(cat[0])
        except Exception as e:
            print(f"Error loading categories: {e}")
    def add_new_category_from_purchase(self):
        new_category = self.purchase_category.lineEdit().text().strip()
        if new_category and self.purchase_category.findText(new_category) == -1:
            self.purchase_category.addItem(new_category)
            self.purchase_category.setCurrentText(new_category)
            self.statusBar().showMessage(f"नवीन श्रेणी जोडली: {new_category}", 3000)
    def load_products_by_category(self, category):
        if not category or category == "":
            self.purchase_product_list.clear()
            self.purchase_product_list.addItem("", None)
            return
        try:
            products = self.db.fetch_all('''
                SELECT id, product_name FROM products
                WHERE category = ? ORDER BY product_name
            ''', (category,))
            self.purchase_product_list.clear()
            self.purchase_product_list.addItem("", None)
            for prod in products:
                self.purchase_product_list.addItem(prod[1], prod[0])
        except Exception as e:
            print(f"Error loading products: {e}")
    def load_product_details_for_purchase(self, product_name):
        if not product_name or product_name == "":
            self.purchase_available_stock.setText("0")
            self.purchase_price.setValue(0)
            self.purchase_selling_price.setValue(0)
            self.purchase_gst_rate.setValue(18)
            self.purchase_hsn.clear()
            self.current_product = None
            return
        try:
            product = self.db.fetch_one('''
                SELECT id, purchase_price, selling_price, gst_rate, current_stock, product_name, hsn_code
                FROM products WHERE product_name = ?
            ''', (product_name,))
            if product:
                self.current_product = (product[0], product[5], product[1], product[3], product[2])
                self.purchase_available_stock.setText(str(product[4] or 0))
                self.purchase_price.setValue(product[1] or 0)
                self.purchase_selling_price.setValue(product[2] or 0)
                self.purchase_gst_rate.setValue(product[3] or 18)
                self.purchase_hsn.setText(product[6] or "")
            else:
                self.current_product = None
                self.purchase_available_stock.setText("0")
                self.purchase_price.setValue(0)
                self.purchase_selling_price.setValue(0)
                self.purchase_gst_rate.setValue(18)
                self.purchase_hsn.clear()
        except Exception as e:
            print(f"Error loading product details: {e}")
    def add_new_product_from_purchase(self):
        new_product = self.purchase_product_list.lineEdit().text().strip()
        if new_product:
            category = self.purchase_category.currentText()
            if not category:
                show_warning(self, "सावधान", "कृपया प्रथम श्रेणी निवडा किंवा तयार करा")
                return
            self.add_new_product_dialog_with_preset(category, new_product, is_purchase=True)
    def add_new_product_dialog_with_preset(self, category, product_name, is_purchase=False):
        dialog = QDialog(self)
        dialog.setWindowTitle("नवीन उत्पादन")
        dialog.setFixedSize(500, 420)
        dialog.setStyleSheet("""
            QDialog { background-color: white; }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                padding: 6px; border: 1px solid #ddd;
                border-radius: 4px; min-height: 28px;
            }
            QPushButton {
                background-color: #4CAF50; color: white;
                border: none; padding: 8px 15px;
                border-radius: 4px; font-weight: bold;
            }
            QPushButton:hover { background-color: #45a049; }
            QLabel { font-size: 13px; }
        """)
        main_layout = QVBoxLayout(dialog)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(15, 15, 15, 15)
        form = QGridLayout()
        form.setSpacing(8)
        row = 0
        # बारकोड
        form.addWidget(QLabel("बारकोड:"), row, 0)
        barcode = FocusLineEdit()
        barcode.setPlaceholderText("बारकोड (रिकामे सोडल्यास ऑटो जनरेट)")
        form.addWidget(barcode, row, 1, 1, 3)
        row += 1
        # उत्पादन नाव
        form.addWidget(QLabel("उत्पादन नाव:"), row, 0)
        name = FocusLineEdit()
        name.setText(product_name)
        form.addWidget(name, row, 1, 1, 3)
        row += 1
        # श्रेणी
        form.addWidget(QLabel("श्रेणी:"), row, 0)
        category_edit = FocusLineEdit()
        category_edit.setText(category)
        category_edit.setReadOnly(True)
        form.addWidget(category_edit, row, 1, 1, 3)
        row += 1
        # खरेदी किंमत + विक्री किंमत - एकाच row मध्ये
        form.addWidget(QLabel("खरेदी किंमत:"), row, 0)
        purchase_price = NumberLineEdit()
        purchase_price.setRange(0, 999999)
        purchase_price.setPrefix("₹ ")
        if is_purchase:
            purchase_price.setValue(self.purchase_price.value())
        form.addWidget(purchase_price, row, 1)
        form.addWidget(QLabel("विक्री किंमत:"), row, 2)
        selling_price = NumberLineEdit()
        selling_price.setRange(0, 999999)
        selling_price.setPrefix("₹ ")
        if is_purchase:
            selling_price.setValue(self.purchase_selling_price.value())
        else:
            selling_price.setValue(self.sales_price.value())
        form.addWidget(selling_price, row, 3)
        row += 1
        # सुरुवातीचा स्टॉक + किमान स्टॉक - एकाच row मध्ये
        form.addWidget(QLabel("सुरुवातीचा स्टॉक:"), row, 0)
        current_stock = IntNumberLineEdit()
        current_stock.setRange(0, 99999)
        current_stock.setValue(0)
        form.addWidget(current_stock, row, 1)
        form.addWidget(QLabel("किमान स्टॉक:"), row, 2)
        min_stock = IntNumberLineEdit()
        min_stock.setRange(0, 9999)
        min_stock.setValue(5)
        form.addWidget(min_stock, row, 3)
        row += 1
        # GST दर + HSN कोड
        form.addWidget(QLabel("GST दर:"), row, 0)
        gst_rate = NumberLineEdit()
        gst_rate.setRange(0, 28)
        if is_purchase:
            gst_rate.setValue(self.purchase_gst_rate.value())
        else:
            gst_rate.setValue(self.sales_gst_rate.value())
        gst_rate.setSuffix(" %")
        form.addWidget(gst_rate, row, 1)
        form.addWidget(QLabel("HSN कोड:"), row, 2)
        hsn = FocusLineEdit()
        form.addWidget(hsn, row, 3)
        row += 1
        # एकक + स्थान - एकाच row मध्ये
        form.addWidget(QLabel("एकक:"), row, 0)
        unit = QComboBox()
        unit.addItems(["पीस", "किलो", "ग्रॅम", "लीटर", "मीटर", "बॉक्स", "डझन"])
        form.addWidget(unit, row, 1)
        form.addWidget(QLabel("स्थान:"), row, 2)
        location = FocusLineEdit()
        location.setPlaceholderText("शेल्फ / स्थान")
        form.addWidget(location, row, 3)
        main_layout.addLayout(form)
        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("💾 जतन करा")
        save_btn.setMinimumHeight(38)
        save_btn.clicked.connect(lambda: self.save_new_product_from_purchase(dialog,
            barcode.text() if barcode.text().strip() else None,
            name.text(), category_edit.text(), purchase_price.value(),
            selling_price.value(), current_stock.value(),
            min_stock.value(), gst_rate.value(), hsn.text(), unit.currentText(), location.text()))
        cancel_btn = QPushButton("❌ रद्द करा")
        cancel_btn.setStyleSheet("background-color: #f44336;")
        cancel_btn.setMinimumHeight(38)
        cancel_btn.clicked.connect(dialog.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        main_layout.addLayout(btn_layout)
        # Enter key navigation
        fields = [barcode, name, purchase_price, selling_price,
                  current_stock, min_stock, gst_rate, hsn, unit, location, save_btn]
        for idx, field in enumerate(fields[:-1]):
            next_field = fields[idx + 1]
            if hasattr(field, 'returnPressed'):
                field.returnPressed.connect(lambda nf=next_field: nf.setFocus())
        center_dialog(dialog)
        name.setFocus()
        dialog.exec()
    def save_new_product_from_purchase(self, dialog, barcode, name, category, purchase_price,
                                      selling_price, current_stock, min_stock, gst_rate, hsn, unit, location):
        if not name:
            QMessageBox.warning(dialog, "सावधान", "कृपया उत्पादन नाव एंटर करा")
            return
        try:
            if not barcode:
                barcode = f"PROD{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100,999)}"
            mrp = selling_price * 1.1
            self.db.execute_query('''
                INSERT INTO products (barcode, product_name, category, purchase_price,
                                    selling_price, mrp, current_stock, min_stock,
                                    gst_rate, hsn_code, unit, location, created_date, updated_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (barcode, name, category, purchase_price, selling_price, mrp,
                  current_stock, min_stock, gst_rate, hsn, unit, location,
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            QMessageBox.information(dialog, "यश", "उत्पादन यशस्वीरीत्या जोडले")
            dialog.accept()
            self.load_products_by_category(category)
            self.purchase_product_list.setCurrentText(name)
        except sqlite3.IntegrityError:
            QMessageBox.critical(dialog, "त्रुटी", "हा बारकोड आधीपासून अस्तित्वात आहे")
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"उत्पादन जोडताना त्रुटी: {str(e)}")
    def search_purchase_product_by_barcode(self, barcode):
        if len(barcode) < 3:
            return
        try:
            product = self.db.fetch_one('''
                SELECT id, product_name, purchase_price, gst_rate, selling_price, current_stock, category
                FROM products WHERE barcode = ?
            ''', (barcode,))
            if product:
                category = product[6] or ""
                if category:
                    index = self.purchase_category.findText(category)
                    if index >= 0:
                        self.purchase_category.setCurrentIndex(index)
                    else:
                        self.purchase_category.addItem(category)
                        self.purchase_category.setCurrentText(category)
                self.load_products_by_category(category)
                self.purchase_product_list.setCurrentText(product[1])
                self.current_product = (product[0], product[1], product[2], product[3], product[4])
                self.purchase_available_stock.setText(str(product[5] or 0))
                self.purchase_price.setValue(product[2] or 0)
                self.purchase_selling_price.setValue(product[4] or 0)
                self.purchase_gst_rate.setValue(product[3] or 18)
                self.purchase_barcode.clear()
                self.purchase_qty.setFocus()
                self.statusBar().showMessage(f"उत्पादन सापडले: {product[1]}", 3000)
        except Exception as e:
            print(f"Barcode search error: {e}")
    def calculate_purchase_item_total(self):
        price = self.purchase_price.value()
        qty = self.purchase_qty.value()
        gst_rate = self.purchase_gst_rate.value()
        total = price * qty
        gst_amount = total * gst_rate / 100
        grand_total = total + gst_amount
        self.purchase_item_total.setText(f"₹ {total:.2f}")
        self.purchase_item_gst.setText(f"₹ {gst_amount:.2f}")
        self.purchase_item_grand_total.setText(f"₹ {grand_total:.2f}")
        self.update_labels_with_marathi_numbers()
    def add_to_purchase_cart(self):
        product_name = self.purchase_product_list.currentText()
        if not product_name or product_name == "":
            show_warning(self, "सावधान", "कृपया उत्पादन निवडा किंवा तयार करा")
            return
        if not self.current_product:
            response = show_question(self, "नवीन उत्पादन",
                                     "हे उत्पादन डेटाबेसमध्ये नाही. नवीन उत्पादन जोडायचे का?")
            if response == QMessageBox.StandardButton.Yes:
                self.add_new_product_from_purchase()
            return
        try:
            product_id, name, price, gst, selling_price = self.current_product
            qty = self.purchase_qty.value()
            total = price * qty
            gst_amount = total * gst / 100
            grand_total = total + gst_amount
            for i, item in enumerate(self.purchase_cart_data):
                if item['product_id'] == product_id:
                    response = show_question(self, "अपडेट",
                                                  f"हे उत्पादन आधीपासून कार्टमध्ये आहे. प्रमाण वाढवायचे का?")
                    if response == QMessageBox.StandardButton.Yes:
                        self.purchase_cart_data[i]['qty'] += qty
                        self.purchase_cart_data[i]['total'] += total
                        self.purchase_cart_data[i]['gst_amount'] += gst_amount
                        self.purchase_cart_data[i]['grand_total'] += grand_total
                        self.refresh_purchase_cart_table()
                        self.calculate_purchase_bill_summary()
                    return
            row = self.purchase_cart_table.rowCount()
            self.purchase_cart_table.insertRow(row)
            self.purchase_cart_table.setItem(row, 0, QTableWidgetItem(name))
            self.purchase_cart_table.setItem(row, 1, QTableWidgetItem(str(qty)))
            self.purchase_cart_table.setItem(row, 2, QTableWidgetItem(f"₹ {price:.2f}"))
            self.purchase_cart_table.setItem(row, 3, QTableWidgetItem(f"{gst}%"))
            self.purchase_cart_table.setItem(row, 4, QTableWidgetItem(f"₹ {gst_amount:.2f}"))
            self.purchase_cart_table.setItem(row, 5, QTableWidgetItem(f"₹ {grand_total:.2f}"))
            remove_btn = QPushButton("❌ काढा")
            remove_btn.setStyleSheet("background-color: #f44336;")
            remove_btn.clicked.connect(lambda: self.remove_from_purchase_cart(row))
            self.purchase_cart_table.setCellWidget(row, 6, remove_btn)
            if not hasattr(self, 'purchase_cart_data'):
                self.purchase_cart_data = []
            self.purchase_cart_data.append({
                'product_id': product_id,
                'name': name,
                'qty': qty,
                'price': price,
                'gst': gst,
                'total': total,
                'gst_amount': gst_amount,
                'grand_total': grand_total,
                'selling_price': selling_price,
                'hsn': self.purchase_hsn.text()  # HSN कोड जोडा
            })
            self.calculate_purchase_bill_summary()
            self.purchase_barcode.clear()
            self.purchase_product_list.setCurrentIndex(0)
            self.purchase_price.setValue(0)
            self.purchase_selling_price.setValue(0)
            self.purchase_qty.setValue(1)
            self.purchase_available_stock.setText("0")
            self.purchase_hsn.clear()  # HSN क्लियर करा
            self.current_product = None
            self.statusBar().showMessage(f"{name} कार्टमध्ये जोडले", 3000)
        except Exception as e:
            show_warning(self, "त्रुटी", f"उत्पादन जोडताना त्रुटी: {str(e)}")
    def refresh_purchase_cart_table(self):
        self.purchase_cart_table.setRowCount(0)
        for i, item in enumerate(self.purchase_cart_data):
            row = self.purchase_cart_table.rowCount()
            self.purchase_cart_table.insertRow(row)
            self.purchase_cart_table.setItem(row, 0, QTableWidgetItem(item['name']))
            self.purchase_cart_table.setItem(row, 1, QTableWidgetItem(str(item['qty'])))
            price_text = f"₹ {item['price']:.2f}"
            price_marathi = MarathiNumberProcessor.convert_english_to_marathi(price_text)
            self.purchase_cart_table.setItem(row, 2, QTableWidgetItem(price_marathi))
            gst_text = f"{item['gst']}%"
            gst_marathi = MarathiNumberProcessor.convert_english_to_marathi(gst_text)
            self.purchase_cart_table.setItem(row, 3, QTableWidgetItem(gst_marathi))
            gst_amount_text = f"₹ {item['gst_amount']:.2f}"
            gst_amount_marathi = MarathiNumberProcessor.convert_english_to_marathi(gst_amount_text)
            self.purchase_cart_table.setItem(row, 4, QTableWidgetItem(gst_amount_marathi))
            grand_total_text = f"₹ {item['grand_total']:.2f}"
            grand_total_marathi = MarathiNumberProcessor.convert_english_to_marathi(grand_total_text)
            self.purchase_cart_table.setItem(row, 5, QTableWidgetItem(grand_total_marathi))
            if 'hsn' in item and item['hsn']:
                self.purchase_cart_table.item(row, 0).setToolTip(f"HSN: {item['hsn']}")
            remove_btn = QPushButton("❌ काढा")
            remove_btn.setStyleSheet("background-color: #f44336;")
            remove_btn.clicked.connect(lambda x=i: self.remove_from_purchase_cart(x))
            self.purchase_cart_table.setCellWidget(row, 6, remove_btn)
    def remove_from_purchase_cart(self, row):
        self.purchase_cart_table.removeRow(row)
        if hasattr(self, 'purchase_cart_data') and row < len(self.purchase_cart_data):
            del self.purchase_cart_data[row]
        self.calculate_purchase_bill_summary()
    def calculate_purchase_bill_summary(self):
        try:
            if not hasattr(self, 'purchase_cart_data') or len(self.purchase_cart_data) == 0:
                self.purchase_subtotal.setText("₹ 0.00")
                self.purchase_total_gst.setText("₹ 0.00")
                self.purchase_subtotal_with_gst.setText("₹ 0.00")
                self.purchase_final_total.setText("₹ 0.00")
                self.purchase_paid.setMaximum(0)
                self.purchase_paid.setValue(0)
                return
            subtotal = sum(item['total'] for item in self.purchase_cart_data)
            gst_total = sum(item['gst_amount'] for item in self.purchase_cart_data)
            subtotal_with_gst = subtotal + gst_total
            self.purchase_subtotal.setText(f"₹ {subtotal:.2f}")
            self.purchase_total_gst.setText(f"₹ {gst_total:.2f}")
            self.purchase_subtotal_with_gst.setText(f"₹ {subtotal_with_gst:.2f}")
            self.calculate_purchase_final_total()
        except Exception as e:
            print(f"Error calculating purchase summary: {e}")
    def calculate_purchase_final_total(self):
        try:
            subtotal_with_gst_text = self.purchase_subtotal_with_gst.text().replace('₹ ', '')
            subtotal_with_gst = float(subtotal_with_gst_text) if subtotal_with_gst_text else 0
            discount_value = self.purchase_discount_value.value()
            discount_type = self.purchase_discount_type.currentText()
            if discount_type == "%":
                discount_amount = subtotal_with_gst * discount_value / 100
            else:
                discount_amount = discount_value
            final_total = max(0, subtotal_with_gst - discount_amount)
            self.purchase_final_total.setText(f"₹ {final_total:.2f}")
            self.purchase_paid.setMaximum(final_total)
            if self.purchase_paid.value() == 0:
                self.purchase_paid.setValue(final_total)
            else:
                self.update_purchase_payment_mode()
        except Exception as e:
            print(f"Error calculating final total: {e}")
    def calculate_purchase_balance(self):
        try:
            final_total_text = self.purchase_final_total.text().replace('₹ ', '')
            final_total = float(final_total_text) if final_total_text else 0
            paid = self.purchase_paid.value()
            balance = final_total - paid
            self.purchase_balance.setText(f"₹ {balance:.2f}")
        except Exception as e:
            print(f"Error calculating balance: {e}")
    def save_purchase(self):
        if not hasattr(self, 'purchase_cart_data') or len(self.purchase_cart_data) == 0:
            show_warning(self, "सावधान", "कृपया उत्पादने जोडा")
            return
        supplier_text = self.purchase_supplier.currentText()
        supplier_id = self.purchase_supplier.currentData()
        payment_mode = self.purchase_payment_mode.currentText()
        if payment_mode in ["उधारी", "आंशिक उधारी"] and not supplier_id:
            if not supplier_text or supplier_text.strip() == "":
                show_warning(self, "सावधान", "उधारी खरेदीसाठी पुरवठादार निवडणे आवश्यक आहे")
                return
            response = show_question(self, "नवीन पुरवठादार",
                                          f"'{supplier_text}' हा नवीन पुरवठादार डेटाबेसमध्ये जोडायचा का?")
            if response == QMessageBox.StandardButton.Yes:
                try:
                    self.db.execute_query('''
                        INSERT INTO parties (party_type, name, created_date, updated_date)
                        VALUES (?, ?, ?, ?)
                    ''', ('Supplier', supplier_text.strip(),
                          datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                          datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                    supplier_id = self.db.cursor.lastrowid
                    self.load_suppliers()
                except Exception as e:
                    show_critical(self, "त्रुटी", f"पुरवठादार जोडताना त्रुटी: {str(e)}")
                    return
            else:
                return
        elif not supplier_id and supplier_text:
            try:
                self.db.execute_query('''
                    INSERT INTO parties (party_type, name, created_date, updated_date)
                    VALUES (?, ?, ?, ?)
                ''', ('Supplier', supplier_text.strip(),
                      datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                      datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                supplier_id = self.db.cursor.lastrowid
                self.load_suppliers()
            except Exception as e:
                show_critical(self, "त्रुटी", f"पुरवठादार जोडताना त्रुटी: {str(e)}")
                return
        elif not supplier_id:
            show_warning(self, "सावधान", "कृपया पुरवठादार निवडा किंवा नाव टाइप करा")
            return
        try:
            subtotal = sum(item['total'] for item in self.purchase_cart_data)
            gst_total = sum(item['gst_amount'] for item in self.purchase_cart_data)
            subtotal_with_gst_text = self.purchase_subtotal_with_gst.text().replace('₹ ', '')
            subtotal_with_gst = float(subtotal_with_gst_text) if subtotal_with_gst_text else 0
            discount_value = self.purchase_discount_value.value()
            discount_type = self.purchase_discount_type.currentText()
            if discount_type == "%":
                discount_amount = subtotal_with_gst * discount_value / 100
            else:
                discount_amount = discount_value
            grand_total = max(0, subtotal_with_gst - discount_amount)
            paid = self.purchase_paid.value()
            balance = grand_total - paid
            invoice_no = self.purchase_invoice.text()
            existing = self.db.fetch_one("SELECT id FROM purchases WHERE invoice_no = ?", (invoice_no,))
            if existing:
                invoice_no = self.generate_invoice_no('P', force_new=True)
                self.purchase_invoice.setText(invoice_no)
            self.db.execute_query('''
                INSERT INTO purchases (invoice_no, supplier_id, purchase_date, subtotal,
                                     gst_total, discount, discount_type, grand_total, paid_amount,
                                     balance_amount, payment_status, payment_mode, notes, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                invoice_no,
                supplier_id,
                self.purchase_date.date().toString('yyyy-MM-dd'),
                subtotal,
                gst_total,
                discount_value,
                discount_type,
                grand_total,
                paid,
                balance,
                'Paid' if balance == 0 else 'Pending',
                payment_mode,
                '',
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            purchase_id = self.db.cursor.lastrowid
            for item in self.purchase_cart_data:
                mrp = item.get('selling_price', item['price'] * 1.2) * 1.1
                hsn_code = item.get('hsn', '')
                self.db.execute_query('''
                    INSERT INTO purchase_items (
                        purchase_id, product_id, quantity,
                        purchase_price, selling_price, mrp, gst_rate, total, hsn_code
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    purchase_id,
                    item['product_id'],
                    item['qty'],
                    item['price'],
                    item.get('selling_price', item['price'] * 1.2),
                    mrp,
                    item['gst'],
                    item['total'],
                    hsn_code  # HSN कोड सेव्ह करा
                ))
                if hsn_code:
                    self.db.execute_query('''
                        UPDATE products SET
                            current_stock = current_stock + ?,
                            selling_price = ?,
                            hsn_code = COALESCE(?, hsn_code),  # HSN कोड नसेल तर अपडेट करा
                            updated_date = ?
                        WHERE id = ?
                    ''', (item['qty'], item.get('selling_price', item['price'] * 1.2),
                          hsn_code,
                          datetime.now().strftime('%Y-%m-%d %H:%M:%S'), item['product_id']))
                else:
                    self.db.execute_query('''
                        UPDATE products SET
                            current_stock = current_stock + ?,
                            selling_price = ?,
                            updated_date = ?
                        WHERE id = ?
                    ''', (item['qty'], item.get('selling_price', item['price'] * 1.2),
                          datetime.now().strftime('%Y-%m-%d %H:%M:%S'), item['product_id']))
            if balance > 0:
                self.db.execute_query('''
                    UPDATE parties SET current_balance = current_balance + ?, updated_date = ?
                    WHERE id = ?
                ''', (balance, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), supplier_id))
                transaction_ref = self.generate_transaction_ref('PER')
                self.db.execute_query('''
                    INSERT INTO transactions (transaction_date, party_id, transaction_type, transaction_ref,
                                            amount, reference_no, payment_method, notes, created_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    supplier_id,
                    'खरेदी',
                    transaction_ref,
                    balance,
                    invoice_no,
                    payment_mode,
                    'Purchase on credit',
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ))
            show_info(self, "यश", "खरेदी यशस्वीरीत्या जतन केली")
            self.clear_purchase_form()
            self.update_dashboard()
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                show_critical(self, "त्रुटी", f"इनव्हॉइस क्रमांक {self.purchase_invoice.text()} आधीपासून अस्तित्वात आहे. कृपया पुन्हा प्रयत्न करा.")
                self.purchase_invoice.setText(self.generate_invoice_no('P', force_new=True))
            else:
                show_critical(self, "त्रुटी", f"खरेदी जतन करताना त्रुटी: {str(e)}")
            self.db.conn.rollback()
        except Exception as e:
            show_critical(self, "त्रुटी", f"खरेदी जतन करताना त्रुटी: {str(e)}")
            self.db.conn.rollback()
    def clear_purchase_form(self):
        self.purchase_supplier.setCurrentIndex(0)
        self.purchase_date.setDate(QDate.currentDate())
        self.purchase_invoice.setText(self.generate_invoice_no('P'))
        self.purchase_barcode.clear()
        self.purchase_category.setCurrentIndex(0)
        self.purchase_product_list.clear()
        self.purchase_available_stock.setText("0")
        self.purchase_price.setValue(0)
        self.purchase_selling_price.setValue(0)
        self.purchase_gst_rate.setValue(18)
        self.purchase_hsn.clear()  # HSN क्लियर करा
        self.purchase_qty.setValue(1)
        self.purchase_item_total.setText("₹ 0.00")
        self.purchase_item_gst.setText("₹ 0.00")
        self.purchase_item_grand_total.setText("₹ 0.00")
        self.purchase_cart_table.setRowCount(0)
        self.purchase_cart_data = []
        self.purchase_subtotal.setText("₹ 0.00")
        self.purchase_total_gst.setText("₹ 0.00")
        self.purchase_subtotal_with_gst.setText("₹ 0.00")
        self.purchase_discount_value.setValue(0)
        self.purchase_final_total.setText("₹ 0.00")
        self.purchase_paid.setValue(0)
        self.purchase_balance.setText("₹ 0.00")
        self.purchase_payment_mode.setCurrentIndex(0)
        self.current_product = None
    def create_sales_tab(self):
        widget = QWidget()
        main_layout = QHBoxLayout(widget)
        main_layout.setSpacing(10)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(5, 5, 5, 5)
        form_group = QGroupBox("🛒 नवीन विक्री")
        form_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #4CAF50;
            }
        """)
        form_layout = QFormLayout(form_group)
        form_layout.setVerticalSpacing(10)
        form_layout.setLabelAlignment(Qt.AlignRight)
        self.sales_date = FocusDateEdit()
        self.sales_date.setDate(QDate.currentDate())
        self.sales_date.setCalendarPopup(True)
        self.sales_date.setMinimumHeight(35)
        form_layout.addRow("तारीख:", self.sales_date)
        self.sales_customer = MarathiComboBox()
        self.sales_customer.setEditable(True)
        self.sales_customer.setMinimumHeight(35)
        self.sales_customer.setInsertPolicy(QComboBox.InsertAtTop)
        self.sales_customer.lineEdit().setPlaceholderText("ग्राहक निवडा किंवा नाव टाइप करा")
        self.sales_customer.lineEdit().editingFinished.connect(self.check_and_add_new_customer)
        self.load_customers()
        self.sales_customer.insertItem(0, "डीफॉल्ट ग्राहक", None)
        self.sales_customer.setCurrentIndex(0)
        form_layout.addRow("ग्राहक:", self.sales_customer)
        self.sales_invoice = MarathiLineEdit()
        self.sales_invoice.setText(self.generate_invoice_no('S'))
        self.sales_invoice.setReadOnly(True)
        self.sales_invoice.setMinimumHeight(35)
        form_layout.addRow("इनव्हॉइस क्र.:", self.sales_invoice)
        self.sales_barcode = MarathiLineEdit()
        self.sales_barcode.setPlaceholderText("🔍 बारकोड स्कॅन करा (वैकल्पिक)")
        self.sales_barcode.setMinimumHeight(35)
        self.sales_barcode.textChanged.connect(self.search_sales_product_by_barcode)
        form_layout.addRow("बारकोड:", self.sales_barcode)
        self.sales_category = MarathiComboBox()
        self.sales_category.setMinimumHeight(35)
        self.sales_category.setInsertPolicy(QComboBox.InsertAtTop)
        self.sales_category.lineEdit().setPlaceholderText("श्रेणी निवडा किंवा नाव टाइप करा")
        self.sales_category.currentTextChanged.connect(self.load_products_by_category_for_sales)
        self.sales_category.lineEdit().returnPressed.connect(self.add_new_category_from_sales)
        self.load_categories_for_sales()
        form_layout.addRow("श्रेणी:", self.sales_category)
        self.sales_product_list = MarathiComboBox()
        self.sales_product_list.setMinimumHeight(35)
        self.sales_product_list.setInsertPolicy(QComboBox.InsertAtTop)
        self.sales_product_list.lineEdit().setPlaceholderText("उत्पादन निवडा किंवा नाव टाइप करा")
        self.sales_product_list.currentTextChanged.connect(self.load_product_details_for_sales)
        self.sales_product_list.lineEdit().returnPressed.connect(self.add_new_product_from_sales)
        form_layout.addRow("उत्पादन:", self.sales_product_list)
        stock_layout = QHBoxLayout()
        stock_layout.addWidget(QLabel("📊 उपलब्ध स्टॉक:"))
        self.sales_available_stock = QLabel("0")
        self.sales_available_stock.setStyleSheet("font-weight: bold; color: #f44336; font-size: 14px;")
        stock_layout.addWidget(self.sales_available_stock)
        stock_layout.addStretch()
        form_layout.addRow("", stock_layout)
        self.sales_price = NumberLineEdit()
        self.sales_price.setMinimum(0)
        self.sales_price.setMaximum(999999)
        self.sales_price.setPrefix("₹ ")
        self.sales_price.setMinimumHeight(35)
        self.sales_price.valueChanged.connect(self.calculate_sales_item_total)
        form_layout.addRow("💰 विक्री किंमत:", self.sales_price)
        gst_hsn_layout = QHBoxLayout()
        gst_hsn_layout.setSpacing(5)
        self.sales_gst_rate = NumberLineEdit()
        self.sales_gst_rate.setMinimum(0)
        self.sales_gst_rate.setMaximum(28)
        self.sales_gst_rate.setValue(18)
        self.sales_gst_rate.setSuffix(" %")
        self.sales_gst_rate.setMinimumHeight(35)
        self.sales_gst_rate.valueChanged.connect(self.calculate_sales_item_total)
        self.sales_gst_rate.setFixedWidth(100)
        gst_hsn_layout.addWidget(self.sales_gst_rate)
        self.sales_hsn = MarathiLineEdit()
        self.sales_hsn.setMinimumHeight(35)
        self.sales_hsn.setPlaceholderText("HSN कोड (आपोआप येईल)")
        self.sales_hsn.setReadOnly(True)
        gst_hsn_layout.addWidget(self.sales_hsn)
        form_layout.addRow("GST/HSN:", gst_hsn_layout)
        self.sales_qty = IntNumberLineEdit()
        self.sales_qty.setMinimum(1)
        self.sales_qty.setMaximum(9999)
        self.sales_qty.setValue(1)
        self.sales_qty.setMinimumHeight(35)
        self.sales_qty.valueChanged.connect(self.calculate_sales_item_total)
        form_layout.addRow("🔢 विक्री प्रमाण:", self.sales_qty)
        self.sales_item_total = QLabel("₹ 0.00")
        self.sales_item_total.setStyleSheet("""
            QLabel {
                font-size: 16px;
                font-weight: bold;
                padding: 8px;
                background-color: #e8f5e8;
                border-radius: 5px;
                border: 1px solid #4CAF50;
                color: #2e7d32;
            }
        """)
        self.sales_item_total.setMinimumHeight(40)
        form_layout.addRow("एकूण (उत्पादन):", self.sales_item_total)
        self.sales_item_gst = QLabel("₹ 0.00")
        self.sales_item_gst.setStyleSheet("""
            QLabel {
                font-size: 14px;
                padding: 8px;
                background-color: #fff3e0;
                border-radius: 5px;
                border: 1px solid #FF9800;
                color: #ed6c02;
            }
        """)
        self.sales_item_gst.setMinimumHeight(35)
        form_layout.addRow("GST रक्कम:", self.sales_item_gst)
        self.sales_item_grand_total = QLabel("₹ 0.00")
        self.sales_item_grand_total.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
                background-color: #e3f2fd;
                border-radius: 5px;
                border: 2px solid #2196F3;
                color: #0b5e9e;
            }
        """)
        self.sales_item_grand_total.setMinimumHeight(45)
        form_layout.addRow("एकूण + GST:", self.sales_item_grand_total)
        add_to_cart_btn = QPushButton("➕ विक्री कार्ट मध्ये जोडा")
        add_to_cart_btn.setMinimumHeight(45)
        add_to_cart_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
        """)
        add_to_cart_btn.clicked.connect(self.add_to_sales_cart)
        form_layout.addRow("", add_to_cart_btn)
        left_layout.addWidget(form_group)
        middle_widget = QWidget()
        middle_layout = QVBoxLayout(middle_widget)
        middle_layout.setContentsMargins(5, 5, 5, 5)
        cart_group = QGroupBox("🛒 विक्री कार्ट")
        cart_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #FF9800;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #FF9800;
            }
        """)
        cart_layout = QVBoxLayout(cart_group)
        self.sales_cart_table = ReadOnlyTableWidget()
        self.sales_cart_table.setColumnCount(7)
        self.sales_cart_table.setHorizontalHeaderLabels(["उत्पादन", "प्रमाण", "किंमत", "GST", "GST रक्कम", "एकूण", "कृती"])
        self.sales_cart_table.horizontalHeader().setStretchLastSection(True)
        self.sales_cart_table.setAlternatingRowColors(True)
        self.sales_cart_table.setSelectionBehavior(QTableWidget.SelectRows)
        cart_layout.addWidget(self.sales_cart_table)
        middle_layout.addWidget(cart_group)
        clear_btn_layout = QHBoxLayout()
        clear_btn_layout.addStretch()
        clear_sales_btn = QPushButton("🗑️ कार्ट साफ करा")
        clear_sales_btn.setMinimumHeight(40)
        clear_sales_btn.setMinimumWidth(150)
        clear_sales_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #d32f2f;
            }
        """)
        clear_sales_btn.clicked.connect(self.clear_sales_form)
        clear_btn_layout.addWidget(clear_sales_btn)
        clear_btn_layout.addStretch()
        middle_layout.addLayout(clear_btn_layout)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        summary_group = QGroupBox("🧾 बिल सारांश")
        summary_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 16px;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #4CAF50;
            }
        """)
        summary_layout = QFormLayout(summary_group)
        summary_layout.setVerticalSpacing(12)
        summary_layout.setLabelAlignment(Qt.AlignRight)
        self.sales_subtotal = QLabel("₹ 0.00")
        self.sales_subtotal.setStyleSheet("""
            QLabel {
                font-size: 16px;
                padding: 8px;
                background-color: #f5f5f5;
                border-radius: 5px;
                border: 1px solid #ddd;
            }
        """)
        self.sales_subtotal.setMinimumHeight(35)
        summary_layout.addRow("एकूण रक्कम:", self.sales_subtotal)
        self.sales_total_gst = QLabel("₹ 0.00")
        self.sales_total_gst.setStyleSheet("""
            QLabel {
                font-size: 16px;
                padding: 8px;
                background-color: #fff3e0;
                border-radius: 5px;
                border: 1px solid #FF9800;
                color: #ed6c02;
            }
        """)
        self.sales_total_gst.setMinimumHeight(35)
        summary_layout.addRow("एकूण GST:", self.sales_total_gst)
        self.sales_subtotal_with_gst = QLabel("₹ 0.00")
        self.sales_subtotal_with_gst.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
                background-color: #e3f2fd;
                border-radius: 5px;
                border: 1px solid #2196F3;
                color: #0b5e9e;
            }
        """)
        self.sales_subtotal_with_gst.setMinimumHeight(40)
        summary_layout.addRow("एकूण + GST:", self.sales_subtotal_with_gst)
        line1 = QFrame()
        line1.setFrameShape(QFrame.Shape.HLine)
        line1.setFrameShadow(QFrame.Shadow.Sunken)
        line1.setStyleSheet("background-color: #ddd;")
        summary_layout.addRow("", line1)
        discount_layout = QHBoxLayout()
        self.sales_discount_value = NumberLineEdit()
        self.sales_discount_value.setMinimum(0)
        self.sales_discount_value.setMaximum(999999)
        self.sales_discount_value.setValue(0)
        self.sales_discount_value.setMinimumHeight(35)
        self.sales_discount_value.valueChanged.connect(self.calculate_sales_final_total)
        discount_layout.addWidget(self.sales_discount_value)
        self.sales_discount_type = QComboBox()
        self.sales_discount_type.addItems(["%", "₹"])
        self.sales_discount_type.setMinimumHeight(35)
        self.sales_discount_type.setMaximumWidth(60)
        self.sales_discount_type.currentTextChanged.connect(self.calculate_sales_final_total)
        discount_layout.addWidget(self.sales_discount_type)
        summary_layout.addRow("सवलत:", discount_layout)
        self.sales_final_total = QLabel("₹ 0.00")
        self.sales_final_total.setStyleSheet("""
            QLabel {
                font-size: 22px;
                font-weight: bold;
                padding: 12px;
                background-color: #e8f5e8;
                border-radius: 5px;
                border: 2px solid #4CAF50;
                color: #2e7d32;
            }
        """)
        self.sales_final_total.setMinimumHeight(50)
        summary_layout.addRow("सवलती नंतर:", self.sales_final_total)
        line2 = QFrame()
        line2.setFrameShape(QFrame.Shape.HLine)
        line2.setFrameShadow(QFrame.Shadow.Sunken)
        line2.setStyleSheet("background-color: #ddd;")
        summary_layout.addRow("", line2)
        self.sales_paid = NumberLineEdit()
        self.sales_paid.setMinimum(0)
        self.sales_paid.setMaximum(999999)
        self.sales_paid.setPrefix("₹ ")
        self.sales_paid.setValue(0)
        self.sales_paid.setMinimumHeight(35)
        self.sales_paid.valueChanged.connect(self.update_sales_payment_mode)
        summary_layout.addRow("💵 जमा रक्कम:", self.sales_paid)
        self.sales_payment_mode = QComboBox()
        self.sales_payment_mode.addItems(["रोख", "आंशिक उधारी", "उधारी"])
        self.sales_payment_mode.setMinimumHeight(35)
        self.sales_payment_mode.setEnabled(False)
        summary_layout.addRow("पेमेंट मोड:", self.sales_payment_mode)
        self.sales_balance = QLabel("₹ 0.00")
        self.sales_balance.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
                background-color: #ffebee;
                border-radius: 5px;
                border: 1px solid #f44336;
                color: #c62828;
            }
        """)
        self.sales_balance.setMinimumHeight(40)
        summary_layout.addRow("बाकी रक्कम:", self.sales_balance)
        right_layout.addWidget(summary_group)
        buttons_widget = QWidget()
        buttons_layout = QVBoxLayout(buttons_widget)
        buttons_layout.setContentsMargins(0, 5, 0, 0)
        buttons_layout.setSpacing(8)
        save_sales_btn = QPushButton("💾 विक्री नोंदवा")
        save_sales_btn.setMinimumHeight(55)
        save_sales_btn.setMinimumWidth(250)
        save_sales_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
        """)
        save_sales_btn.clicked.connect(self.save_sales)
        buttons_layout.addWidget(save_sales_btn)
        right_layout.addWidget(buttons_widget)
        main_layout.addWidget(left_widget, 35)
        main_layout.addWidget(middle_widget, 40)
        main_layout.addWidget(right_widget, 25)
        return widget
    def check_and_add_new_customer(self):
        """जेव्हा ग्राहक फील्डमध्ये नवीन नाव टाइप केले जाईल तेव्हा हे फंक्शन कॉल होईल"""
        try:
            customer_text = self.sales_customer.currentText().strip()
            if customer_text and customer_text != "डीफॉल्ट ग्राहक":
                existing = self.db.fetch_one(
                    "SELECT id FROM parties WHERE party_type='Customer' AND name = ?",
                    (customer_text,)
                )
                if not existing:
                    current_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    self.db.execute_query('''
                        INSERT INTO parties (party_type, name, created_date, updated_date)
                        VALUES (?, ?, ?, ?)
                    ''', ('Customer', customer_text, current_date, current_date))
                    self.load_customers()
                    self.sales_customer.setCurrentText(customer_text)
                    self.statusBar().showMessage(f"नवीन ग्राहक जोडला: {customer_text}", 3000)
        except Exception as e:
            print(f"Error adding new customer: {e}")
    def update_sales_payment_mode(self):
        """Update payment mode based on paid amount"""
        try:
            final_total_text = self.sales_final_total.text().replace('₹ ', '')
            final_total = float(final_total_text) if final_total_text else 0
            paid = self.sales_paid.value()
            if paid >= final_total:
                self.sales_payment_mode.setCurrentText("रोख")
            elif paid > 0:
                self.sales_payment_mode.setCurrentText("आंशिक उधारी")
            else:
                self.sales_payment_mode.setCurrentText("उधारी")
            self.calculate_sales_balance()
        except:
            pass
    def load_categories_for_sales(self):
        try:
            categories = self.db.fetch_all("SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != '' ORDER BY category")
            self.sales_category.clear()
            self.sales_category.addItem("", None)
            for cat in categories:
                if cat[0]:
                    self.sales_category.addItem(cat[0])
        except Exception as e:
            print(f"Error loading categories: {e}")
    def add_new_category_from_sales(self):
        new_category = self.sales_category.lineEdit().text().strip()
        if new_category and self.sales_category.findText(new_category) == -1:
            self.sales_category.addItem(new_category)
            self.sales_category.setCurrentText(new_category)
            self.statusBar().showMessage(f"नवीन श्रेणी जोडली: {new_category}", 3000)
    def load_products_by_category_for_sales(self, category):
        if not category or category == "":
            self.sales_product_list.clear()
            self.sales_product_list.addItem("", None)
            return
        try:
            products = self.db.fetch_all('''
                SELECT id, product_name FROM products
                WHERE category = ? ORDER BY product_name
            ''', (category,))
            self.sales_product_list.clear()
            self.sales_product_list.addItem("", None)
            for prod in products:
                self.sales_product_list.addItem(prod[1], prod[0])
        except Exception as e:
            print(f"Error loading products: {e}")
    def load_product_details_for_sales(self, product_name):
        if not product_name or product_name == "":
            self.sales_available_stock.setText("0")
            self.sales_price.setValue(0)
            self.sales_gst_rate.setValue(18)
            self.sales_hsn.clear()
            self.current_sales_product = None
            return
        try:
            product = self.db.fetch_one('''
                SELECT id, selling_price, gst_rate, current_stock, product_name, hsn_code
                FROM products WHERE product_name = ?
            ''', (product_name,))
            if product:
                self.current_sales_product = (product[0], product[4], product[1], product[2], product[3])
                self.sales_available_stock.setText(str(product[3] or 0))
                self.sales_price.setValue(product[1] or 0)
                self.sales_gst_rate.setValue(product[2] or 18)
                self.sales_hsn.setText(product[5] or "")
            else:
                self.current_sales_product = None
                self.sales_available_stock.setText("0")
                self.sales_price.setValue(0)
                self.sales_gst_rate.setValue(18)
                self.sales_hsn.clear()
        except Exception as e:
            print(f"Error loading product details: {e}")
    def add_new_product_from_sales(self):
        new_product = self.sales_product_list.lineEdit().text().strip()
        if new_product:
            category = self.sales_category.currentText()
            if not category:
                show_warning(self, "सावधान", "कृपया प्रथम श्रेणी निवडा किंवा तयार करा")
                return
            self.add_new_product_dialog_with_preset_for_sales(category, new_product)
    def add_new_product_dialog_with_preset_for_sales(self, category, product_name):
        dialog = QDialog(self)
        dialog.setWindowTitle("नवीन उत्पादन")
        dialog.setFixedSize(500, 420)
        dialog.setStyleSheet("""
            QDialog { background-color: white; }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                padding: 6px; border: 1px solid #ddd;
                border-radius: 4px; min-height: 28px;
            }
            QPushButton {
                background-color: #4CAF50; color: white;
                border: none; padding: 8px 15px;
                border-radius: 4px; font-weight: bold;
            }
            QPushButton:hover { background-color: #45a049; }
            QLabel { font-size: 13px; }
        """)
        main_layout = QVBoxLayout(dialog)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(15, 15, 15, 15)
        form = QGridLayout()
        form.setSpacing(8)
        row = 0
        # बारकोड
        form.addWidget(QLabel("बारकोड:"), row, 0)
        barcode = FocusLineEdit()
        barcode.setPlaceholderText("बारकोड (रिकामे सोडल्यास ऑटो जनरेट)")
        form.addWidget(barcode, row, 1, 1, 3)
        row += 1
        # उत्पादन नाव
        form.addWidget(QLabel("उत्पादन नाव:"), row, 0)
        name = FocusLineEdit()
        name.setText(product_name)
        form.addWidget(name, row, 1, 1, 3)
        row += 1
        # श्रेणी
        form.addWidget(QLabel("श्रेणी:"), row, 0)
        category_edit = FocusLineEdit()
        category_edit.setText(category)
        category_edit.setReadOnly(True)
        form.addWidget(category_edit, row, 1, 1, 3)
        row += 1
        # खरेदी किंमत + विक्री किंमत - एकाच row मध्ये
        form.addWidget(QLabel("खरेदी किंमत:"), row, 0)
        purchase_price = NumberLineEdit()
        purchase_price.setRange(0, 999999)
        purchase_price.setPrefix("₹ ")
        purchase_price.setValue(0)
        form.addWidget(purchase_price, row, 1)
        form.addWidget(QLabel("विक्री किंमत:"), row, 2)
        selling_price = NumberLineEdit()
        selling_price.setRange(0, 999999)
        selling_price.setPrefix("₹ ")
        selling_price.setValue(self.sales_price.value())
        form.addWidget(selling_price, row, 3)
        row += 1
        # सुरुवातीचा स्टॉक + किमान स्टॉक - एकाच row मध्ये
        form.addWidget(QLabel("सुरुवातीचा स्टॉक:"), row, 0)
        current_stock = IntNumberLineEdit()
        current_stock.setRange(0, 99999)
        current_stock.setValue(0)
        form.addWidget(current_stock, row, 1)
        form.addWidget(QLabel("किमान स्टॉक:"), row, 2)
        min_stock = IntNumberLineEdit()
        min_stock.setRange(0, 9999)
        min_stock.setValue(5)
        form.addWidget(min_stock, row, 3)
        row += 1
        # GST दर + HSN कोड
        form.addWidget(QLabel("GST दर:"), row, 0)
        gst_rate = NumberLineEdit()
        gst_rate.setRange(0, 28)
        gst_rate.setValue(self.sales_gst_rate.value())
        gst_rate.setSuffix(" %")
        form.addWidget(gst_rate, row, 1)
        form.addWidget(QLabel("HSN कोड:"), row, 2)
        hsn = FocusLineEdit()
        form.addWidget(hsn, row, 3)
        row += 1
        # एकक + स्थान - एकाच row मध्ये
        form.addWidget(QLabel("एकक:"), row, 0)
        unit = QComboBox()
        unit.addItems(["पीस", "किलो", "ग्रॅम", "लीटर", "मीटर", "बॉक्स", "डझन"])
        form.addWidget(unit, row, 1)
        form.addWidget(QLabel("स्थान:"), row, 2)
        location = FocusLineEdit()
        location.setPlaceholderText("शेल्फ / स्थान")
        form.addWidget(location, row, 3)
        main_layout.addLayout(form)
        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("💾 जतन करा")
        save_btn.setMinimumHeight(38)
        save_btn.clicked.connect(lambda: self.save_new_product_from_sales(dialog,
            barcode.text() if barcode.text().strip() else None,
            name.text(), category_edit.text(), purchase_price.value(),
            selling_price.value(), current_stock.value(),
            min_stock.value(), gst_rate.value(), hsn.text(), unit.currentText(), location.text()))
        cancel_btn = QPushButton("❌ रद्द करा")
        cancel_btn.setStyleSheet("background-color: #f44336;")
        cancel_btn.setMinimumHeight(38)
        cancel_btn.clicked.connect(dialog.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        main_layout.addLayout(btn_layout)
        # Enter key navigation
        fields = [barcode, name, purchase_price, selling_price,
                  current_stock, min_stock, gst_rate, hsn, unit, location, save_btn]
        for idx, field in enumerate(fields[:-1]):
            next_field = fields[idx + 1]
            if hasattr(field, 'returnPressed'):
                field.returnPressed.connect(lambda nf=next_field: nf.setFocus())
        center_dialog(dialog)
        name.setFocus()
        dialog.exec()
    def save_new_product_from_sales(self, dialog, barcode, name, category, purchase_price,
                                   selling_price, current_stock, min_stock, gst_rate, hsn, unit, location):
        if not name:
            QMessageBox.warning(dialog, "सावधान", "कृपया उत्पादन नाव एंटर करा")
            return
        try:
            if not barcode:
                barcode = f"PROD{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100,999)}"
            mrp = selling_price * 1.1
            self.db.execute_query('''
                INSERT INTO products (barcode, product_name, category, purchase_price,
                                    selling_price, mrp, current_stock, min_stock,
                                    gst_rate, hsn_code, unit, location, created_date, updated_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (barcode, name, category, purchase_price, selling_price, mrp,
                  current_stock, min_stock, gst_rate, hsn, unit, location,
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            QMessageBox.information(dialog, "यश", "उत्पादन यशस्वीरीत्या जोडले")
            dialog.accept()
            self.load_products_by_category_for_sales(category)
            self.sales_product_list.setCurrentText(name)
        except sqlite3.IntegrityError:
            QMessageBox.critical(dialog, "त्रुटी", "हा बारकोड आधीपासून अस्तित्वात आहे")
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"उत्पादन जोडताना त्रुटी: {str(e)}")
    def search_sales_product_by_barcode(self, barcode):
        if len(barcode) < 3:
            return
        try:
            product = self.db.fetch_one('''
                SELECT id, product_name, selling_price, gst_rate, current_stock, category
                FROM products WHERE barcode = ?
            ''', (barcode,))
            if product:
                category = product[5] or ""
                if category:
                    index = self.sales_category.findText(category)
                    if index >= 0:
                        self.sales_category.setCurrentIndex(index)
                    else:
                        self.sales_category.addItem(category)
                        self.sales_category.setCurrentText(category)
                self.load_products_by_category_for_sales(category)
                self.sales_product_list.setCurrentText(product[1])
                self.current_sales_product = (product[0], product[1], product[2], product[3], product[4])
                self.sales_available_stock.setText(str(product[4] or 0))
                self.sales_price.setValue(product[2] or 0)
                self.sales_gst_rate.setValue(product[3] or 18)
                self.sales_barcode.clear()
                self.sales_qty.setFocus()
                self.statusBar().showMessage(f"उत्पादन सापडले: {product[1]}", 3000)
        except Exception as e:
            print(f"Barcode search error: {e}")
    def calculate_sales_item_total(self):
        price = self.sales_price.value()
        qty = self.sales_qty.value()
        gst_rate = self.sales_gst_rate.value()
        total = price * qty
        gst_amount = total * gst_rate / 100
        grand_total = total + gst_amount
        self.sales_item_total.setText(f"₹ {total:.2f}")
        self.sales_item_gst.setText(f"₹ {gst_amount:.2f}")
        self.sales_item_grand_total.setText(f"₹ {grand_total:.2f}")
    def add_to_sales_cart(self):
        product_name = self.sales_product_list.currentText()
        if not product_name or product_name == "":
            show_warning(self, "सावधान", "कृपया उत्पादन निवडा किंवा तयार करा")
            return
        if not self.current_sales_product:
            response = show_question(self, "नवीन उत्पादन",
                                          "हे उत्पादन डेटाबेसमध्ये नाही. नवीन उत्पादन जोडायचे का?")
            if response == QMessageBox.StandardButton.Yes:
                self.add_new_product_from_sales()
            return
        try:
            product_id, name, price, gst, stock = self.current_sales_product
            qty = self.sales_qty.value()
            if qty > stock:
                show_warning(self, "सावधान", f"फक्त {stock} उत्पादने उपलब्ध आहेत")
                return
            total = price * qty
            gst_amount = total * gst / 100
            grand_total = total + gst_amount
            for i, item in enumerate(self.sales_cart_data):
                if item['product_id'] == product_id:
                    new_qty = item['qty'] + qty
                    if new_qty > stock:
                        show_warning(self, "सावधान", f"एकूण {new_qty} प्रमाण उपलब्ध स्टॉकपेक्षा जास्त आहे")
                        return
                    response = show_question(self, "अपडेट",
                                                  f"हे उत्पादन आधीपासून कार्टमध्ये आहे. प्रमाण वाढवायचे का?")
                    if response == QMessageBox.StandardButton.Yes:
                        self.sales_cart_data[i]['qty'] += qty
                        self.sales_cart_data[i]['total'] += total
                        self.sales_cart_data[i]['gst_amount'] += gst_amount
                        self.sales_cart_data[i]['grand_total'] += grand_total
                        self.refresh_sales_cart_table()
                        self.calculate_sales_bill_summary()
                    return
            row = self.sales_cart_table.rowCount()
            self.sales_cart_table.insertRow(row)
            self.sales_cart_table.setItem(row, 0, QTableWidgetItem(name))
            self.sales_cart_table.setItem(row, 1, QTableWidgetItem(str(qty)))
            self.sales_cart_table.setItem(row, 2, QTableWidgetItem(f"₹ {price:.2f}"))
            self.sales_cart_table.setItem(row, 3, QTableWidgetItem(f"{gst}%"))
            self.sales_cart_table.setItem(row, 4, QTableWidgetItem(f"₹ {gst_amount:.2f}"))
            self.sales_cart_table.setItem(row, 5, QTableWidgetItem(f"₹ {grand_total:.2f}"))
            remove_btn = QPushButton("❌ काढा")
            remove_btn.setStyleSheet("background-color: #f44336;")
            remove_btn.clicked.connect(lambda: self.remove_from_sales_cart(row))
            self.sales_cart_table.setCellWidget(row, 6, remove_btn)
            if not hasattr(self, 'sales_cart_data'):
                self.sales_cart_data = []
            self.sales_cart_data.append({
                'product_id': product_id,
                'name': name,
                'qty': qty,
                'price': price,
                'gst': gst,
                'total': total,
                'gst_amount': gst_amount,
                'grand_total': grand_total,
                'hsn': self.sales_hsn.text()  # HSN कोड जोडा
            })
            self.calculate_sales_bill_summary()
            self.sales_barcode.clear()
            self.sales_product_list.setCurrentIndex(0)
            self.sales_price.setValue(0)
            self.sales_qty.setValue(1)
            self.sales_available_stock.setText("0")
            self.sales_hsn.clear()  # HSN क्लियर करा
            self.current_sales_product = None
            self.statusBar().showMessage(f"{name} कार्टमध्ये जोडले", 3000)
        except Exception as e:
            show_warning(self, "त्रुटी", f"उत्पादन जोडताना त्रुटी: {str(e)}")
    def refresh_sales_cart_table(self):
        self.sales_cart_table.setRowCount(0)
        for i, item in enumerate(self.sales_cart_data):
            row = self.sales_cart_table.rowCount()
            self.sales_cart_table.insertRow(row)
            self.sales_cart_table.setItem(row, 0, QTableWidgetItem(item['name']))
            self.sales_cart_table.setItem(row, 1, QTableWidgetItem(str(item['qty'])))
            self.sales_cart_table.setItem(row, 2, QTableWidgetItem(f"₹ {item['price']:.2f}"))
            self.sales_cart_table.setItem(row, 3, QTableWidgetItem(f"{item['gst']}%"))
            self.sales_cart_table.setItem(row, 4, QTableWidgetItem(f"₹ {item['gst_amount']:.2f}"))
            self.sales_cart_table.setItem(row, 5, QTableWidgetItem(f"₹ {item['grand_total']:.2f}"))
            if 'hsn' in item and item['hsn']:
                self.sales_cart_table.item(row, 0).setToolTip(f"HSN: {item['hsn']}")
            remove_btn = QPushButton("❌ काढा")
            remove_btn.setStyleSheet("background-color: #f44336;")
            remove_btn.clicked.connect(lambda x=i: self.remove_from_sales_cart(x))
            self.sales_cart_table.setCellWidget(row, 6, remove_btn)
    def remove_from_sales_cart(self, row):
        self.sales_cart_table.removeRow(row)
        if hasattr(self, 'sales_cart_data') and row < len(self.sales_cart_data):
            del self.sales_cart_data[row]
        self.calculate_sales_bill_summary()
    def calculate_sales_bill_summary(self):
        try:
            if not hasattr(self, 'sales_cart_data') or len(self.sales_cart_data) == 0:
                self.sales_subtotal.setText("₹ 0.00")
                self.sales_total_gst.setText("₹ 0.00")
                self.sales_subtotal_with_gst.setText("₹ 0.00")
                self.sales_final_total.setText("₹ 0.00")
                self.sales_paid.setMaximum(0)
                self.sales_paid.setValue(0)
                return
            subtotal = sum(item['total'] for item in self.sales_cart_data)
            gst_total = sum(item['gst_amount'] for item in self.sales_cart_data)
            subtotal_with_gst = subtotal + gst_total
            self.sales_subtotal.setText(f"₹ {subtotal:.2f}")
            self.sales_total_gst.setText(f"₹ {gst_total:.2f}")
            self.sales_subtotal_with_gst.setText(f"₹ {subtotal_with_gst:.2f}")
            self.calculate_sales_final_total()
        except Exception as e:
            print(f"Error calculating sales summary: {e}")
    def calculate_sales_final_total(self):
        try:
            subtotal_with_gst_text = self.sales_subtotal_with_gst.text().replace('₹ ', '')
            subtotal_with_gst = float(subtotal_with_gst_text) if subtotal_with_gst_text else 0
            discount_value = self.sales_discount_value.value()
            discount_type = self.sales_discount_type.currentText()
            if discount_type == "%":
                discount_amount = subtotal_with_gst * discount_value / 100
            else:
                discount_amount = discount_value
            final_total = max(0, subtotal_with_gst - discount_amount)
            self.sales_final_total.setText(f"₹ {final_total:.2f}")
            self.sales_paid.setMaximum(final_total)
            if self.sales_paid.value() == 0:
                self.sales_paid.setValue(final_total)
            else:
                self.update_sales_payment_mode()
        except Exception as e:
            print(f"Error calculating final total: {e}")
    def calculate_sales_balance(self):
        try:
            final_total_text = self.sales_final_total.text().replace('₹ ', '')
            final_total = float(final_total_text) if final_total_text else 0
            paid = self.sales_paid.value()
            balance = final_total - paid
            self.sales_balance.setText(f"₹ {balance:.2f}")
        except Exception as e:
            print(f"Error calculating balance: {e}")
    def save_sales(self):
        """विक्री जतन करा"""
        if not hasattr(self, 'sales_cart_data') or len(self.sales_cart_data) == 0:
            show_warning(self, "सावधान", "कृपया उत्पादने जोडा")
            return
        customer_text = self.sales_customer.currentText().strip()
        customer_id = self.sales_customer.currentData()
        payment_mode = self.sales_payment_mode.currentText()
        if self.sales_customer.currentIndex() == 0:
            if payment_mode != "रोख":
                show_warning(self, "सावधान", "डीफॉल्ट ग्राहकास उधारी देता येणार नाही. कृपया वैध ग्राहक निवडा.")
                return
            else:
                customer_id = None
        elif payment_mode != "रोख" and not customer_id:
            if not customer_text:
                show_warning(self, "सावधान", "उधारी विक्रीसाठी ग्राहक नाव आवश्यक आहे")
                return
            existing = self.db.fetch_one(
                "SELECT id FROM parties WHERE party_type='Customer' AND name = ?",
                (customer_text,)
            )
            if existing:
                customer_id = existing[0]
            else:
                try:
                    current_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    self.db.execute_query('''
                        INSERT INTO parties (party_type, name, created_date, updated_date)
                        VALUES (?, ?, ?, ?)
                    ''', ('Customer', customer_text, current_date, current_date))
                    customer_id = self.db.cursor.lastrowid
                    self.load_customers()
                    self.sales_customer.setCurrentText(customer_text)
                    self.statusBar().showMessage(f"नवीन ग्राहक जोडला: {customer_text}", 3000)
                except Exception as e:
                    show_critical(self, "त्रुटी", f"ग्राहक जोडताना त्रुटी: {str(e)}")
                    return
        elif payment_mode != "रोख" and not customer_id:
            show_warning(self, "सावधान", "उधारी विक्रीसाठी ग्राहक निवडणे आवश्यक आहे")
            return
        try:
            subtotal = sum(item['total'] for item in self.sales_cart_data)
            gst_total = sum(item['gst_amount'] for item in self.sales_cart_data)
            subtotal_with_gst_text = self.sales_subtotal_with_gst.text().replace('₹ ', '').replace(',', '')
            try:
                subtotal_with_gst = float(subtotal_with_gst_text) if subtotal_with_gst_text else 0
            except ValueError:
                subtotal_with_gst = 0
            discount_value = self.sales_discount_value.value()
            discount_type = self.sales_discount_type.currentText()
            if discount_type == "%":
                discount_amount = subtotal_with_gst * discount_value / 100
            else:
                discount_amount = discount_value
            grand_total = max(0, subtotal_with_gst - discount_amount)
            paid = self.sales_paid.value()
            balance = grand_total - paid
            if balance == 0:
                payment_status = 'Paid'
            elif paid > 0:
                payment_status = 'Partial'
            else:
                payment_status = 'Pending'
            invoice_no = self.sales_invoice.text()
            existing = self.db.fetch_one("SELECT id FROM sales WHERE invoice_no = ?", (invoice_no,))
            if existing:
                invoice_no = self.generate_invoice_no('S', force_new=True)
                self.sales_invoice.setText(invoice_no)
            self.db.execute_query('''
                INSERT INTO sales (
                    invoice_no, customer_id, sales_date, subtotal,
                    gst_total, discount, discount_type, grand_total,
                    paid_amount, balance_amount, payment_status, payment_mode,
                    notes, created_date
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                invoice_no,
                customer_id,
                self.sales_date.date().toString('yyyy-MM-dd'),
                subtotal,
                gst_total,
                discount_value,
                discount_type,
                grand_total,
                paid,
                balance,
                payment_status,
                payment_mode,
                '',
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            sales_id = self.db.cursor.lastrowid
            for item in self.sales_cart_data:
                product_mrp = self.db.fetch_one("SELECT mrp FROM products WHERE id = ?", (item['product_id'],))
                mrp = product_mrp[0] if product_mrp and product_mrp[0] else item['price'] * 1.1
                hsn_code = item.get('hsn', '')
                self.db.execute_query('''
                    INSERT INTO sales_items (
                        sales_id, product_id, quantity,
                        selling_price, mrp, gst_rate, total, hsn_code
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    sales_id,
                    item['product_id'],
                    item['qty'],
                    item['price'],
                    mrp,
                    item['gst'],
                    item['total'],
                    hsn_code  # HSN कोड सेव्ह करा
                ))
                self.db.execute_query('''
                    UPDATE products SET
                        current_stock = current_stock - ?,
                        updated_date = ?
                    WHERE id = ?
                ''', (
                    item['qty'],
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    item['product_id']
                ))
            # --- Transaction record तयार करा (सर्व विक्री प्रकारांसाठी) ---
            # Invoice_no हेच transaction_ref म्हणून वापरा (सुधारणा ४)
            if balance > 0 and paid > 0:
                # आंशिक उधारी: paid + balance दोन्ही आहे
                trans_type_val = 'विक्री आंशिक उधारी'
            elif balance > 0:
                # पूर्ण उधारी
                trans_type_val = 'विक्री उधारी'
            else:
                # रोख / पूर्ण भरणा
                trans_type_val = 'विक्री रोख'

            if balance > 0 and customer_id:
                # उधारी असल्यास party balance update करा
                self.db.execute_query('''
                    UPDATE parties SET
                        current_balance = current_balance + ?,
                        updated_date = ?
                    WHERE id = ?
                ''', (
                    balance,
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    customer_id
                ))

            # Transaction नोंद - invoice_no हेच transaction_ref (सर्व प्रकारांसाठी)
            self.db.execute_query('''
                INSERT INTO transactions (
                    transaction_date, party_id, transaction_type, transaction_ref,
                    amount, reference_no, payment_method, notes, created_date
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                customer_id,          # None असेल तर वॉक-इन/default ग्राहक
                trans_type_val,
                invoice_no,           # Invoice_no = transaction_ref (सुधारणा ४)
                grand_total,          # एकूण रक्कम
                invoice_no,           # reference_no पण invoice_no
                payment_mode,
                f'{trans_type_val} - {invoice_no}',
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            show_info(self, "यश", "विक्री यशस्वीरीत्या जतन केली")
            sales_data = self.db.fetch_one('''
                SELECT
                    s.id,
                    s.invoice_no,
                    s.customer_id,
                    s.sales_date,
                    s.subtotal,
                    s.gst_total,
                    s.discount,
                    s.discount_type,
                    s.grand_total,
                    s.paid_amount,
                    s.balance_amount,
                    s.payment_status,
                    s.payment_mode,
                    s.notes,
                    s.created_date,
                    COALESCE(p.name, 'वॉक-इन ग्राहक') as customer_name
                FROM sales s
                LEFT JOIN parties p ON s.customer_id = p.id
                WHERE s.id = ?
            ''', (sales_id,))
            items = self.db.fetch_all('''
                SELECT
                    si.*,
                    p.product_name
                FROM sales_items si
                JOIN products p ON si.product_id = p.id
                WHERE si.sales_id = ?
            ''', (sales_id,))
            settings = self.db.fetch_one("SELECT * FROM settings WHERE id=1")
            if settings and sales_data:
                bill_dialog = ThermalBillPreviewDialog(self, sales_data, items, settings)
                result = bill_dialog.exec()
                if result == QDialog.DialogCode.Accepted and bill_dialog.print_requested:
                    self.print_thermal_bill(sales_id)
            self.clear_sales_form()
            self.update_dashboard()
        except sqlite3.IntegrityError as e:
            if "UNIQUE constraint failed" in str(e):
                QMessageBox.critical(
                    self,
                    "त्रुटी",
                    f"इनव्हॉइस क्रमांक {self.sales_invoice.text()} आधीपासून अस्तित्वात आहे. कृपया पुन्हा प्रयत्न करा."
                )
                self.sales_invoice.setText(self.generate_invoice_no('S', force_new=True))
            else:
                QMessageBox.critical(
                    self,
                    "त्रुटी",
                    f"विक्री जतन करताना त्रुटी: {str(e)}"
                )
            self.db.conn.rollback()
        except Exception as e:
            QMessageBox.critical(
                self,
                "त्रुटी",
                f"विक्री जतन करताना त्रुटी: {str(e)}"
            )
            self.db.conn.rollback()
    def print_thermal_bill_simple(self, sales_id):
        """Print bill directly to default printer (simple method)"""
        try:
            print_content = "\n".join(content)
            import tempfile
            import subprocess
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(print_content)
                temp_file = f.name
            if os.name == 'nt':
                subprocess.run(['notepad', '/p', temp_file], check=True)
            else:
                subprocess.run(['lp', temp_file], check=True)
            os.unlink(temp_file)
        except Exception as e:
            show_warning(self, "त्रुटी", f"बिल प्रिंट करताना त्रुटी: {str(e)}")
    def print_thermal_bill(self, sales_id):
        """Print bill directly to thermal printer (no dialog)"""
        try:
            sales = self.db.fetch_one('''
                SELECT
                    s.*,
                    COALESCE(p.name, 'वॉक-इन ग्राहक') as customer_name
                FROM sales s
                LEFT JOIN parties p ON s.customer_id = p.id
                WHERE s.id = ?
            ''', (sales_id,))
            if not sales:
                show_warning(self, "सावधान", "प्रिंट करण्यासाठी विक्री सापडली नाही")
                return
            items = self.db.fetch_all('''
                SELECT si.*, p.product_name
                FROM sales_items si
                JOIN products p ON si.product_id = p.id
                WHERE si.sales_id = ?
            ''', (sales_id,))
            settings = self.db.fetch_one("SELECT * FROM settings WHERE id=1")
            content = []
            line_width = 42  # 80mm थर्मल प्रिंटरसाठी
            if settings:
                content.append("=" * line_width)
                shop_name = str(settings[1] or "दुकानाचे नाव")
                content.append(shop_name.center(line_width))
                content.append("=" * line_width)
                if settings[2]:
                    address = str(settings[2])
                    while len(address) > line_width:
                        content.append(address[:line_width])
                        address = address[line_width:]
                    if address:
                        content.append(address)
                if settings[4]:  # phone
                    content.append(f"📞 {str(settings[4])}".center(line_width))
                if settings[5]:  # gst
                    content.append(f"GST: {str(settings[5])}".center(line_width))
                content.append("-" * line_width)
            invoice_no = str(sales[1] if len(sales) > 1 and sales[1] else '-')
            sales_date = str(sales[3] if len(sales) > 3 and sales[3] else '-')
            content.append(f"Invoice No: {invoice_no}")
            content.append(f"Date      : {sales_date}")
            customer_name = 'वॉक-इन ग्राहक'
            if len(sales) > 16 and sales[16]:
                customer_name = str(sales[16])
            content.append(f"Customer  : {customer_name}")
            content.append("-" * line_width)
            content.append(f"{'Sr':<3} {'Product':<18} {'Qty':>4} {'Rate':>7} {'Total':>7}")
            content.append("-" * line_width)
            for i, item in enumerate(items, 1):
                product_name = str(item[7] or 'Unknown Product') # From JOIN
                if len(product_name) > 18:
                    product_name = product_name[:16] + '..'
                qty = float(item[2] or 0) if item[2] else 0
                price = float(item[3] or 0) if item[3] else 0
                total = float(item[6] or (qty * price)) if len(item) > 6 else (qty * price)
                content.append(f"{i:<3} {product_name:<18} {qty:>4.0f} ₹{price:>6.2f} ₹{total:>7.2f}")
            content.append("-" * line_width)
            subtotal = float(sales[4] or 0) if len(sales) > 4 and sales[4] else 0
            gst_total = float(sales[5] or 0) if len(sales) > 5 and sales[5] else 0
            discount = float(sales[6] or 0) if len(sales) > 6 and sales[6] else 0
            if len(sales) > 7 and sales[7]:
                discount_type = str(sales[7])
                if discount_type not in ['%', '₹']:
                    discount_type = '%'
            else:
                discount_type = '%'
            grand_total = float(sales[8] or 0) if len(sales) > 8 and sales[8] else 0
            paid = float(sales[9] or 0) if len(sales) > 9 and sales[9] else 0
            balance = float(sales[10] or 0) if len(sales) > 10 and sales[10] else 0
            payment_mode = str(sales[12] if len(sales) > 12 and sales[12] else 'रोख')
            content.append(f"{'Subtotal:':<30} ₹{subtotal:>8.2f}")
            content.append(f"{'GST Total:':<30} ₹{gst_total:>8.2f}")
            if discount > 0:
                content.append(f"{'Discount:':<30} {discount:.2f}{discount_type:>9}")
            else:
                content.append(f"{'Discount:':<30} {'0%':>10}")
            content.append("=" * line_width)
            content.append(f"{'Grand Total:':<30} ₹{grand_total:>8.2f}")
            content.append("=" * line_width)
            content.append(f"{'Paid:':<30} ₹{paid:>8.2f}")
            content.append(f"{'Payment Mode:':<30} {payment_mode:>9}")
            if balance > 0:
                content.append(f"{'Balance:':<30} ₹{balance:>8.2f}")
            content.append("=" * line_width)
            if settings and len(settings) > 11 and settings[11]:
                content.append("")
                footer = str(settings[11])
                content.append(footer.center(line_width))
            content.append("")
            content.append("Thank You! Visit Again".center(line_width))
            content.append("=" * line_width)
            print_content = "\n".join(content)
            try:
                if os.name == 'nt':  # Windows
                    self.print_direct_windows(print_content)
                else:
                    self.print_direct_linux(print_content)
                self.statusBar().showMessage(f"बिल प्रिंट केले: {invoice_no}", 3000)
            except Exception as print_err:
                print(f"Printer error: {print_err}")
                msg_box = QMessageBox(self)
                msg_box.setWindowTitle("बिल पूर्वावलोकन")
                msg_box.setText("प्रिंटरशी कनेक्ट होत नाही. बिल खाली दाखवले आहे:")
                msg_box.setDetailedText(print_content)
                msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
                msg_box.exec()
        except Exception as e:
            print(f"Print error: {e}")
            import traceback
            traceback.print_exc()
            show_warning(self, "त्रुटी", f"बिल प्रिंट करताना त्रुटी: {str(e)}")
    def print_direct_windows(self, text):
        """Windows वर थेट प्रिंटरला पाठवा (डायलॉग शिवाय)"""
        import win32print
        import win32ui
        from PIL import Image, ImageWin
        try:
            printer_name = win32print.GetDefaultPrinter()
            hprinter = win32print.OpenPrinter(printer_name)
            try:
                printer_info = win32print.GetPrinter(hprinter, 2)
                print(f"प्रिंटर: {printer_name}")
                hprinter = win32print.OpenPrinter(printer_name)
                win32print.StartDocPrinter(hprinter, 1, ("Bill", None, "RAW"))
                win32print.StartPagePrinter(hprinter)
                raw_data = text.encode('utf-8')
                win32print.WritePrinter(hprinter, raw_data)
                win32print.EndPagePrinter(hprinter)
                win32print.EndDocPrinter(hprinter)
            finally:
                win32print.ClosePrinter(hprinter)
            print("✅ बिल प्रिंट झाले")
        except ImportError:
            print("win32print मॉड्यूल नाही. दुसरी पद्धत वापरत आहे...")
            self.print_direct_alternative(text)
        except Exception as e:
            print(f"Windows प्रिंट एरर: {e}")
            raise
    def print_direct_alternative(self, text):
        """Windows वर प्रिंट करण्याची दुसरी पद्धत (CMD कमांड वापरून)"""
        import tempfile
        import subprocess
        import os
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(text)
                temp_file = f.name
            if os.name == 'nt':
                subprocess.run(['print', '/D:COM3', temp_file], check=False)  # COM3 पोर्ट
                subprocess.run(['print', '/D:USB001', temp_file], check=False)  # USB पोर्ट
                subprocess.run(['print', '/D:LPT1', temp_file], check=False)  # LPT पोर्ट
                os.unlink(temp_file)
        except Exception as e:
            print(f"Alternative print error: {e}")
            raise
    def print_direct_linux(self, text):
        """Linux/Mac वर थेट प्रिंटरला पाठवा"""
        import tempfile
        import subprocess
        import os
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(text)
                temp_file = f.name
            subprocess.run(['lp', temp_file], check=True)
            os.unlink(temp_file)
        except Exception as e:
            print(f"Linux print error: {e}")
            raise
    def clear_sales_form(self):
        self.sales_customer.clear()
        self.load_customers()
        self.sales_customer.insertItem(0, "डीफॉल्ट ग्राहक", None)
        self.sales_customer.setCurrentIndex(0)
        self.sales_date.setDate(QDate.currentDate())
        self.sales_invoice.setText(self.generate_invoice_no('S'))
        self.sales_barcode.clear()
        self.sales_category.setCurrentIndex(0)
        self.sales_product_list.clear()
        self.sales_available_stock.setText("0")
        self.sales_price.setValue(0)
        self.sales_gst_rate.setValue(18)
        self.sales_qty.setValue(1)
        self.sales_item_total.setText("₹ 0.00")
        self.sales_item_gst.setText("₹ 0.00")
        self.sales_item_grand_total.setText("₹ 0.00")
        self.sales_cart_table.setRowCount(0)
        self.sales_cart_data = []
        self.sales_subtotal.setText("₹ 0.00")
        self.sales_total_gst.setText("₹ 0.00")
        self.sales_subtotal_with_gst.setText("₹ 0.00")
        self.sales_discount_value.setValue(0)
        self.sales_final_total.setText("₹ 0.00")
        self.sales_paid.setValue(0)
        self.sales_balance.setText("₹ 0.00")
        self.sales_payment_mode.setCurrentIndex(0)
        self.current_sales_product = None
    def create_stock_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)
        stock_tabs = QTabWidget()
        stock_tabs.setStyleSheet("""
            QTabBar::tab {
                padding: 10px 24px;
                font-size: 13px;
            }
        """)
        stock_list_tab = self.create_stock_list_tab()
        stock_tabs.addTab(stock_list_tab, "📦स्टॉक यादी ")
        category_barcode_tab = self.create_category_barcode_tab()
        stock_tabs.addTab(category_barcode_tab, "🏷️कॅटेगिरी व बारकोड ")
        layout.addWidget(stock_tabs)
        return widget
    def create_stock_list_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        search_layout = QHBoxLayout()
        search_layout.setSpacing(10)
        self.stock_search = FocusLineEdit()
        self.stock_search.setPlaceholderText("🔍 उत्पादन शोधा...")
        self.stock_search.setMinimumHeight(35)
        self.stock_search.textChanged.connect(self.search_stock)
        search_layout.addWidget(self.stock_search)
        self.category_filter = QComboBox()
        self.category_filter.setMinimumHeight(35)
        self.category_filter.addItem("सर्व श्रेणी")
        self.load_categories_for_stock()
        self.category_filter.currentTextChanged.connect(self.filter_stock)
        search_layout.addWidget(self.category_filter)
        add_product_btn = QPushButton("➕ नवीन उत्पादन")
        add_product_btn.setMinimumHeight(35)
        add_product_btn.setStyleSheet("background-color: #4CAF50;")
        add_product_btn.clicked.connect(self.add_new_product_dialog)
        search_layout.addWidget(add_product_btn)
        layout.addLayout(search_layout)
        self.stock_table = ReadOnlyTableWidget()
        self.stock_table.setColumnCount(13)
        self.stock_table.setHorizontalHeaderLabels([
            "क्रमांक", "उत्पादन", "बारकोड", "कॅटेगिरी", "खरेदी किंमत",
            "विक्री किंमत", "GST (%)", "HSN कोड", "किमान स्टॉक",
            "उपलब्ध स्टॉक", "एकूण किंमत", "एडीट", "डिलीट"
        ])
        self.stock_table.horizontalHeader().setStretchLastSection(True)
        self.stock_table.setAlternatingRowColors(True)
        self.stock_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.stock_table.setColumnWidth(0, 60)  # क्रमांक
        self.stock_table.setColumnWidth(1, 150) # उत्पादन
        self.stock_table.setColumnWidth(2, 120) # बारकोड
        self.stock_table.setColumnWidth(3, 100) # कॅटेगिरी
        self.stock_table.setColumnWidth(4, 100) # खरेदी किंमत
        self.stock_table.setColumnWidth(5, 100) # विक्री किंमत
        self.stock_table.setColumnWidth(6, 60)  # GST
        self.stock_table.setColumnWidth(7, 100) # HSN कोड
        self.stock_table.setColumnWidth(8, 90)  # किमान स्टॉक
        self.stock_table.setColumnWidth(9, 100) # उपलब्ध स्टॉक
        self.stock_table.setColumnWidth(10, 100) # एकूण किंमत
        self.stock_table.setColumnWidth(11, 60) # एडीट
        self.stock_table.setColumnWidth(12, 60) # डिलीट
        layout.addWidget(self.stock_table)
        self.load_stock_data_new()
        return widget
    def create_category_barcode_tab(self):
        widget = QWidget()
        main_layout = QHBoxLayout(widget)
        main_layout.setSpacing(15)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(5, 5, 5, 5)
        category_group = QGroupBox("कॅटेगिरी व्यवस्थापन")
        category_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                color: #4CAF50;
            }
        """)
        category_layout = QVBoxLayout(category_group)
        category_search_layout = QHBoxLayout()
        self.category_search = FocusLineEdit()
        self.category_search.setPlaceholderText("🔍 कॅटेगिरी शोधा...")
        self.category_search.setMinimumHeight(35)
        self.category_search.textChanged.connect(self.search_categories)
        category_search_layout.addWidget(self.category_search)
        add_category_btn = QPushButton("➕ नवीन कॅटेगिरी")
        add_category_btn.setMinimumHeight(35)
        add_category_btn.setStyleSheet("background-color: #4CAF50;")
        add_category_btn.clicked.connect(self.add_category_dialog)
        category_search_layout.addWidget(add_category_btn)
        category_layout.addLayout(category_search_layout)
        self.category_table = ReadOnlyTableWidget()
        self.category_table.setColumnCount(5)
        self.category_table.setHorizontalHeaderLabels(["कॅटेगिरी", "उत्पादन संख्या", "एकूण किंमत", "एडीट", "डिलीट"])
        self.category_table.horizontalHeader().setStretchLastSection(True)
        self.category_table.setAlternatingRowColors(True)
        self.category_table.setColumnWidth(0, 150)
        self.category_table.setColumnWidth(1, 100)
        self.category_table.setColumnWidth(2, 100)
        self.category_table.setColumnWidth(3, 50)
        self.category_table.setColumnWidth(4, 50)
        category_layout.addWidget(self.category_table)
        left_layout.addWidget(category_group)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        barcode_group = QGroupBox("बारकोड व्यवस्थापन")
        barcode_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #FF9800;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                color: #FF9800;
            }
        """)
        barcode_layout = QVBoxLayout(barcode_group)
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("फिल्टर:"))
        self.barcode_filter = QComboBox()
        self.barcode_filter.setMinimumHeight(35)
        self.barcode_filter.addItems(["सर्व उत्पादन", "बारकोड असलेले उत्पादन", "बारकोड नसलेले उत्पादन"])
        self.barcode_filter.currentTextChanged.connect(self.filter_barcode_products)
        filter_layout.addWidget(self.barcode_filter)
        filter_layout.addStretch()
        barcode_layout.addLayout(filter_layout)
        product_search_layout = QHBoxLayout()
        self.barcode_product_search = QComboBox()
        self.barcode_product_search.setEditable(True)
        self.barcode_product_search.setMinimumHeight(35)
        self.barcode_product_search.setInsertPolicy(QComboBox.InsertAtTop)
        self.barcode_product_search.lineEdit().setPlaceholderText("उत्पादन शोधा किंवा निवडा")
        self.barcode_product_search.currentTextChanged.connect(self.load_product_for_barcode)
        product_search_layout.addWidget(self.barcode_product_search)
        barcode_layout.addLayout(product_search_layout)
        barcode_input_layout = QHBoxLayout()
        self.barcode_input = FocusLineEdit()
        self.barcode_input.setMinimumHeight(35)
        self.barcode_input.setPlaceholderText("बारकोड एंटर करा")
        barcode_input_layout.addWidget(self.barcode_input)
        generate_barcode_btn = QPushButton("बारकोड जनरेट")
        generate_barcode_btn.setMinimumHeight(35)
        generate_barcode_btn.setStyleSheet("background-color: #2196F3;")
        generate_barcode_btn.clicked.connect(self.generate_barcode_for_product)
        barcode_input_layout.addWidget(generate_barcode_btn)
        barcode_layout.addLayout(barcode_input_layout)
        barcode_btn_layout = QHBoxLayout()
        save_barcode_btn = QPushButton("💾 बारकोड सेव्ह करा")
        save_barcode_btn.setMinimumHeight(40)
        save_barcode_btn.setStyleSheet("background-color: #4CAF50; font-size: 14px;")
        save_barcode_btn.clicked.connect(self.save_barcode_for_product)
        barcode_btn_layout.addWidget(save_barcode_btn)
        print_barcode_btn = QPushButton("🖨️ बारकोड प्रिंट करा")
        print_barcode_btn.setMinimumHeight(40)
        print_barcode_btn.setStyleSheet("background-color: #FF9800; font-size: 14px;")
        print_barcode_btn.clicked.connect(self.print_barcode_for_product)
        barcode_btn_layout.addWidget(print_barcode_btn)
        barcode_layout.addLayout(barcode_btn_layout)
        self.barcode_product_table = ReadOnlyTableWidget()
        self.barcode_product_table.setColumnCount(6)
        self.barcode_product_table.setHorizontalHeaderLabels(["उत्पादन", "बारकोड", "श्रेणी", "किंमत", "स्टॉक", "एडीट"])
        self.barcode_product_table.horizontalHeader().setStretchLastSection(True)
        self.barcode_product_table.setAlternatingRowColors(True)
        barcode_layout.addWidget(self.barcode_product_table)
        right_layout.addWidget(barcode_group)
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([500, 500])
        main_layout.addWidget(splitter)
        self.load_category_data()
        self.load_barcode_products()
        return widget
    def load_categories_for_stock(self):
        try:
            categories = self.db.fetch_all("SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != ''")
            for cat in categories:
                if cat[0]:
                    self.category_filter.addItem(cat[0])
        except Exception as e:
            print(f"Error loading categories: {e}")
    def load_stock_data_new(self, search_term="", category=""):
        try:
            query = '''SELECT id, product_name, barcode, category, purchase_price,
                              selling_price, gst_rate, hsn_code, min_stock, current_stock,
                              (purchase_price * current_stock) as total_value
                       FROM products WHERE 1=1'''
            params = []
            if search_term:
                query += " AND (product_name LIKE ? OR barcode LIKE ?)"
                params.extend([f'%{search_term}%', f'%{search_term}%'])
            if category and category != "सर्व श्रेणी":
                query += " AND category = ?"
                params.append(category)
            query += " ORDER BY product_name"
            products = self.db.fetch_all(query, params)
            self.stock_table.setRowCount(len(products))
            for i, prod in enumerate(products):
                self.stock_table.setItem(i, 0, QTableWidgetItem(str(i+1)))
                self.stock_table.setItem(i, 1, QTableWidgetItem(str(prod[1] or "")))
                self.stock_table.setItem(i, 2, QTableWidgetItem(str(prod[2] or "")))
                self.stock_table.setItem(i, 3, QTableWidgetItem(str(prod[3] or "")))
                price_item = QTableWidgetItem(f"₹ {prod[4] or 0:.2f}")
                self.stock_table.setItem(i, 4, price_item)
                sell_item = QTableWidgetItem(f"₹ {prod[5] or 0:.2f}")
                self.stock_table.setItem(i, 5, sell_item)
                self.stock_table.setItem(i, 6, QTableWidgetItem(f"{prod[6] or 0}%"))
                self.stock_table.setItem(i, 7, QTableWidgetItem(str(prod[7] or "")))
                self.stock_table.setItem(i, 8, QTableWidgetItem(str(prod[8] or 0)))
                stock_item = QTableWidgetItem(str(prod[9] or 0))
                if (prod[9] or 0) <= (prod[8] or 5):
                    stock_item.setBackground(Qt.yellow)
                self.stock_table.setItem(i, 9, stock_item)
                total_item = QTableWidgetItem(f"₹ {prod[10] or 0:.2f}")
                self.stock_table.setItem(i, 10, total_item)
                edit_btn = QPushButton("✏️")
                edit_btn.setStyleSheet("background-color: #2196F3; color: white;")
                edit_btn.clicked.connect(lambda x=prod[0]: self.edit_product_by_id(x))
                self.stock_table.setCellWidget(i, 11, edit_btn)
                delete_btn = QPushButton("🗑️")
                delete_btn.setStyleSheet("background-color: #f44336; color: white;")
                delete_btn.clicked.connect(lambda x=prod[0]: self.delete_product(x))
                self.stock_table.setCellWidget(i, 12, delete_btn)
        except Exception as e:
            print(f"Error loading stock data: {e}")
    def search_stock(self, text):
        self.load_stock_data_new(text, self.category_filter.currentText())
    def filter_stock(self, category):
        self.load_stock_data_new(self.stock_search.text(), category)
    def edit_product_by_id(self, product_id):
        try:
            product = self.db.fetch_one("SELECT * FROM products WHERE id = ?", (product_id,))
            if product:
                dialog = QDialog(self)
                dialog.setWindowTitle("उत्पादन संपादन")
                dialog.setGeometry(300, 300, 450, 500)
                dialog.setStyleSheet("""
                    QDialog {
                        background-color: white;
                    }
                    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                        padding: 8px;
                        border: 1px solid #ddd;
                        border-radius: 4px;
                        min-height: 20px;
                    }
                """)
                layout = QFormLayout(dialog)
                layout.setVerticalSpacing(10)
                barcode_layout = QHBoxLayout()
                edit_barcode_check = QCheckBox("बारकोड बदलू नका")
                edit_barcode_check.setChecked(True)
                barcode_layout.addWidget(edit_barcode_check)
                barcode = FocusLineEdit("")  # Default खाली रखा
                barcode.setEnabled(False)
                barcode_layout.addWidget(barcode)
                layout.addRow("बारकोड:", barcode_layout)
                name = FocusLineEdit(product[2] or "")
                layout.addRow("उत्पादन नाव:", name)
                category = FocusLineEdit(product[3] or "")
                layout.addRow("श्रेणी:", category)
                purchase_price = NumberLineEdit()
                purchase_price.setRange(0, 999999)
                purchase_price.setPrefix("₹ ")
                purchase_price.setValue(product[4] or 0)
                layout.addRow("खरेदी किंमत:", purchase_price)
                selling_price = NumberLineEdit()
                selling_price.setRange(0, 999999)
                selling_price.setPrefix("₹ ")
                selling_price.setValue(product[5] or 0)
                layout.addRow("विक्री किंमत:", selling_price)
                current_stock = IntNumberLineEdit()
                current_stock.setRange(0, 99999)
                current_stock.setValue(product[7] or 0)
                layout.addRow("सध्याचा स्टॉक:", current_stock)
                min_stock = IntNumberLineEdit()
                min_stock.setRange(0, 9999)
                min_stock.setValue(product[8] or 5)
                layout.addRow("किमान स्टॉक:", min_stock)
                gst_rate = NumberLineEdit()
                gst_rate.setRange(0, 28)
                gst_rate.setValue(product[10] or 18)
                gst_rate.setSuffix(" %")
                layout.addRow("GST दर:", gst_rate)
                hsn = FocusLineEdit(product[11] or "")
                layout.addRow("HSN कोड:", hsn)
                unit = FocusLineEdit(product[12] or "")
                layout.addRow("एकक:", unit)
                location = FocusLineEdit(product[13] or "")
                layout.addRow("स्थान:", location)
                buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
                buttons.accepted.connect(lambda: self.save_product_edit_by_id(dialog, product_id,
                    barcode.text() if not edit_barcode_check.isChecked() else product[1],
                    name.text(), category.text(), purchase_price.value(), selling_price.value(),
                    current_stock.value(), min_stock.value(), gst_rate.value(), hsn.text(), unit.text(), location.text()))
                buttons.rejected.connect(dialog.reject)
                layout.addRow(buttons)
                center_dialog(dialog)
                dialog.exec()
        except Exception as e:
            show_warning(self, "त्रुटी", f"उत्पादन संपादित करताना त्रुटी: {str(e)}")
    def save_product_edit_by_id(self, dialog, product_id, barcode, name, category, purchase_price,
                               selling_price, current_stock, min_stock, gst_rate, hsn, unit, location):
        try:
            mrp = selling_price * 1.1
            self.db.execute_query('''
                UPDATE products SET
                    barcode=?,
                    product_name=?,
                    category=?,
                    purchase_price=?,
                    selling_price=?,
                    mrp=?,
                    current_stock=?,
                    min_stock=?,
                    gst_rate=?,
                    hsn_code=?,
                    unit=?,
                    location=?,
                    updated_date=?
                WHERE id=?
            ''', (barcode, name, category, purchase_price, selling_price, mrp, current_stock, min_stock, gst_rate,
                  hsn, unit, location, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), product_id))
            QMessageBox.information(dialog, "यश", "उत्पादन यशस्वीरीत्या अपडेट केले")
            dialog.accept()
            self.load_stock_data_new()
            self.load_category_data()
            self.load_barcode_products()
        except sqlite3.IntegrityError:
            QMessageBox.critical(dialog, "त्रुटी", "हा बारकोड आधीपासून अस्तित्वात आहे")
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"उत्पादन जतन करताना त्रुटी: {str(e)}")
    def delete_product(self, product_id):
        reply = QMessageBox.question(self, "पुष्टी",
            "हे उत्पादन डिलीट करायचे का? यामुळे संबंधित सर्व डेटा डिलीट होईल.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                sales = self.db.fetch_one("SELECT COUNT(*) FROM sales_items WHERE product_id = ?", (product_id,))
                purchases = self.db.fetch_one("SELECT COUNT(*) FROM purchase_items WHERE product_id = ?", (product_id,))
                if (sales and sales[0] > 0) or (purchases and purchases[0] > 0):
                    show_warning(self, "सावधान",
                        "हे उत्पादन विक्री किंवा खरेदीमध्ये वापरले गेले आहे. ते डिलीट करता येणार नाही.")
                    return
                self.db.execute_query("DELETE FROM products WHERE id = ?", (product_id,))
                show_info(self, "यश", "उत्पादन यशस्वीरीत्या डिलीट केले")
                self.load_stock_data_new()
                self.load_category_data()
                self.load_barcode_products()
            except Exception as e:
                show_critical(self, "त्रुटी", f"उत्पादन डिलीट करताना त्रुटी: {str(e)}")
    def load_category_data(self):
        try:
            categories = self.db.fetch_all('''
                SELECT category, COUNT(*) as product_count, COALESCE(SUM(purchase_price * current_stock), 0) as total_value
                FROM products
                WHERE category IS NOT NULL AND category != ''
                GROUP BY category
                ORDER BY category
            ''')
            self.category_table.setRowCount(len(categories))
            for i, cat in enumerate(categories):
                self.category_table.setItem(i, 0, QTableWidgetItem(str(cat[0])))
                self.category_table.setItem(i, 1, QTableWidgetItem(str(cat[1])))
                self.category_table.setItem(i, 2, QTableWidgetItem(f"₹ {cat[2]:.2f}"))
                edit_btn = QPushButton("✏️")
                edit_btn.setStyleSheet("background-color: #2196F3; color: white;")
                edit_btn.clicked.connect(lambda x=cat[0]: self.edit_category(x))
                self.category_table.setCellWidget(i, 3, edit_btn)
                delete_btn = QPushButton("🗑️")
                delete_btn.setStyleSheet("background-color: #f44336; color: white;")
                delete_btn.clicked.connect(lambda x=cat[0]: self.delete_category(x))
                self.category_table.setCellWidget(i, 4, delete_btn)
        except Exception as e:
            print(f"Error loading categories: {e}")
    def search_categories(self, text):
        pass
    def add_category_dialog(self):
        category_name, ok = QInputDialog.getText(self, "नवीन कॅटेगिरी", "कॅटेगिरी नाव:")
        if ok and category_name:
            existing = self.db.fetch_one("SELECT category FROM products WHERE category = ? LIMIT 1", (category_name,))
            if existing:
                show_warning(self, "सावधान", "ही कॅटेगिरी आधीपासून अस्तित्वात आहे")
                return
            try:
                self.db.execute_query('''
                    INSERT INTO products (product_name, category, created_date)
                    VALUES (?, ?, ?)
                ''', ('DUMMY_PRODUCT', category_name, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                self.db.execute_query("DELETE FROM products WHERE product_name = 'DUMMY_PRODUCT' AND category = ?", (category_name,))
                show_info(self, "यश", f"कॅटेगिरी '{category_name}' यशस्वीरीत्या जोडली")
                self.load_category_data()
                self.load_categories_for_stock()
            except Exception as e:
                show_critical(self, "त्रुटी", f"कॅटेगिरी जोडताना त्रुटी: {str(e)}")
    def edit_category(self, old_category):
        new_category, ok = QInputDialog.getText(self, "कॅटेगिरी संपादन", "नवीन नाव:", text=old_category)
        if ok and new_category and new_category != old_category:
            try:
                self.db.execute_query('''
                    UPDATE products SET category = ? WHERE category = ?
                ''', (new_category, old_category))
                show_info(self, "यश", "कॅटेगिरी यशस्वीरीत्या अपडेट केली")
                self.load_category_data()
                self.load_categories_for_stock()
            except Exception as e:
                show_critical(self, "त्रुटी", f"कॅटेगिरी अपडेट करताना त्रुटी: {str(e)}")
    def delete_category(self, category):
        products = self.db.fetch_one("SELECT COUNT(*) FROM products WHERE category = ?", (category,))
        if products and products[0] > 0:
            show_warning(self, "सावधान",
                f"ही कॅटेगिरी रिकामी नाही. यामध्ये {products[0]} उत्पादने आहेत. फक्त रिकामी कॅटेगिरी डिलीट करता येईल.")
            return
        reply = QMessageBox.question(self, "पुष्टी",
            f"कॅटेगिरी '{category}' डिलीट करायची का?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute_query("UPDATE products SET category = NULL WHERE category = ?", (category,))
                show_info(self, "यश", "कॅटेगिरी यशस्वीरीत्या डिलीट केली")
                self.load_category_data()
                self.load_categories_for_stock()
            except Exception as e:
                show_critical(self, "त्रुटी", f"कॅटेगिरी डिलीट करताना त्रुटी: {str(e)}")
    def load_barcode_products(self):
        try:
            products = self.db.fetch_all('''
                SELECT id, product_name, barcode, category, selling_price, current_stock
                FROM products
                ORDER BY product_name
            ''')
            self.barcode_product_search.clear()
            self.barcode_product_search.addItem("", None)
            for prod in products:
                display_text = f"{prod[1]}"
                if prod[2]:
                    display_text += f" (बारकोड: {prod[2]})"
                self.barcode_product_search.addItem(display_text, prod[0])
            self.barcode_product_table.setRowCount(len(products))
            for i, prod in enumerate(products):
                self.barcode_product_table.setItem(i, 0, QTableWidgetItem(str(prod[1] or "")))
                self.barcode_product_table.setItem(i, 1, QTableWidgetItem(str(prod[2] or "")))
                self.barcode_product_table.setItem(i, 2, QTableWidgetItem(str(prod[3] or "")))
                self.barcode_product_table.setItem(i, 3, QTableWidgetItem(f"₹ {prod[4] or 0:.2f}"))
                self.barcode_product_table.setItem(i, 4, QTableWidgetItem(str(prod[5] or 0)))
                edit_btn = QPushButton("✏️ एडीट")
                edit_btn.setStyleSheet("background-color: #FF9800; color: white; font-size:11px;")
                edit_btn.clicked.connect(lambda pid=prod[0], pname=prod[1], pbc=prod[2]: self.edit_barcode_inline(pid, pname, pbc))
                self.barcode_product_table.setCellWidget(i, 5, edit_btn)
        except Exception as e:
            print(f"Error loading barcode products: {e}")
    def filter_barcode_products(self, filter_text):
        try:
            if filter_text == "सर्व उत्पादन":
                condition = ""
                params = []
            elif filter_text == "बारकोड असलेले उत्पादन":
                condition = "WHERE barcode IS NOT NULL AND barcode != ''"
                params = []
            else:  # "बारकोड नसलेले उत्पादन"
                condition = "WHERE (barcode IS NULL OR barcode = '')"
                params = []
            query = f'''
                SELECT id, product_name, barcode, category, selling_price, current_stock
                FROM products
                {condition}
                ORDER BY product_name
            '''
            products = self.db.fetch_all(query, params)
            self.barcode_product_table.setRowCount(len(products))
            for i, prod in enumerate(products):
                self.barcode_product_table.setItem(i, 0, QTableWidgetItem(str(prod[1] or "")))
                self.barcode_product_table.setItem(i, 1, QTableWidgetItem(str(prod[2] or "")))
                self.barcode_product_table.setItem(i, 2, QTableWidgetItem(str(prod[3] or "")))
                self.barcode_product_table.setItem(i, 3, QTableWidgetItem(f"₹ {prod[4] or 0:.2f}"))
                self.barcode_product_table.setItem(i, 4, QTableWidgetItem(str(prod[5] or 0)))
                edit_btn = QPushButton("✏️ एडीट")
                edit_btn.setStyleSheet("background-color: #FF9800; color: white; font-size:11px;")
                edit_btn.clicked.connect(lambda pid=prod[0], pname=prod[1], pbc=prod[2]: self.edit_barcode_inline(pid, pname, pbc))
                self.barcode_product_table.setCellWidget(i, 5, edit_btn)
        except Exception as e:
            print(f"Error filtering barcode products: {e}")
    def load_product_for_barcode(self, product_text):
        product_id = self.barcode_product_search.currentData()
        if product_id:
            product = self.db.fetch_one("SELECT barcode FROM products WHERE id = ?", (product_id,))
            if product:
                self.barcode_input.setText(product[0] or "")
    def generate_barcode_for_product(self):
        barcode = str(random.randint(100000000000, 999999999999))
        self.barcode_input.setText(barcode)
    def save_barcode_for_product(self):
        product_id = self.barcode_product_search.currentData()
        if not product_id:
            show_warning(self, "सावधान", "कृपया उत्पादन निवडा")
            return
        barcode = self.barcode_input.text().strip() if hasattr(self, 'barcode_input') else ""
        try:
            if barcode:
                existing = self.db.fetch_one("SELECT id FROM products WHERE barcode = ? AND id != ?", (barcode, product_id))
                if existing:
                    show_warning(self, "सावधान", "हा बारकोड दुसऱ्या उत्पादनासाठी वापरला आहे")
                    return
            self.db.execute_query(
                'UPDATE products SET barcode = ?, updated_date = ? WHERE id = ?',
                (barcode if barcode else None, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), product_id)
            )
            msg = "बारकोड यशस्वीरीत्या सेव्ह केला" if barcode else "बारकोड काढला गेला (रिकामा जतन)"
            show_info(self, "यश", msg)
            self.load_barcode_products()
        except Exception as e:
            show_critical(self, "त्रुटी", f"बारकोड सेव्ह करताना त्रुटी: {str(e)}")
    def edit_barcode_inline(self, product_id, product_name, current_barcode):
        """बारकोड एडीट - बारकोड काढण्याची सुविधासह"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"बारकोड एडीट - {product_name}")
        dialog.setFixedSize(460, 230)
        dialog.setStyleSheet("""
            QDialog { background-color: white; }
            QLineEdit { padding: 8px; border: 2px solid #ddd; border-radius: 6px; font-size:13px; }
            QLineEdit:focus { border-color: #FF9800; }
            QPushButton { background-color: #FF9800; color: white; border: none;
                padding: 8px 14px; border-radius: 5px; font-size: 12px; font-weight: bold; }
            QPushButton:hover { background-color: #F57C00; }
            QPushButton#cancelBtn { background-color: #9e9e9e; }
            QPushButton#cancelBtn:hover { background-color: #757575; }
            QPushButton#removeBtn { background-color: #f44336; }
            QPushButton#removeBtn:hover { background-color: #d32f2f; }
        """)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.addWidget(QLabel(f"उत्पादन: <b>{product_name}</b>"))
        form = QFormLayout()
        barcode_edit = FocusLineEdit()
        barcode_edit.setText(current_barcode or "")
        barcode_edit.setPlaceholderText("बारकोड टाका (रिकामे = काढा)")
        form.addRow("बारकोड:", barcode_edit)
        layout.addLayout(form)
        hint = QLabel("💡 बारकोड रिकामे ठेवून 'जतन करा' दाबल्यास बारकोड काढला जाईल.")
        hint.setStyleSheet("color:#888; font-size:10px;")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        gen_btn = QPushButton("🎲 ऑटो")
        gen_btn.setStyleSheet("background-color:#2196F3;color:white;border:none;padding:7px 10px;border-radius:5px;font-weight:bold;font-size:11px;")
        gen_btn.clicked.connect(lambda: barcode_edit.setText(str(random.randint(100000000000, 999999999999))))
        btn_row.addWidget(gen_btn)
        save_btn = QPushButton("💾 जतन करा")
        remove_btn = QPushButton("🗑️ बारकोड काढा")
        remove_btn.setObjectName("removeBtn")
        cancel_btn = QPushButton("❌ रद्द करा")
        cancel_btn.setObjectName("cancelBtn")
        cancel_btn.clicked.connect(dialog.reject)
        def save_inline():
            new_bc = barcode_edit.text().strip()
            if new_bc:
                existing = self.db.fetch_one("SELECT id FROM products WHERE barcode=? AND id!=?", (new_bc, product_id))
                if existing:
                    show_warning(dialog, "सावधान", "हा बारकोड दुसऱ्या उत्पादनास वापरला आहे")
                    return
            try:
                self.db.execute_query(
                    "UPDATE products SET barcode=?, updated_date=? WHERE id=?",
                    (new_bc if new_bc else None, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), product_id)
                )
                msg = f"बारकोड अपडेट: {new_bc}" if new_bc else "बारकोड काढला गेला"
                show_info(dialog, "यश", msg)
                dialog.accept()
                self.load_barcode_products()
            except Exception as e:
                show_critical(dialog, "त्रुटी", f"बारकोड जतन करताना त्रुटी: {str(e)}")
        def remove_barcode():
            reply = QMessageBox.question(dialog, "पुष्टी",
                f"'{product_name}' चा बारकोड काढायचा का?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                try:
                    self.db.execute_query(
                        "UPDATE products SET barcode=NULL, updated_date=? WHERE id=?",
                        (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), product_id)
                    )
                    show_info(dialog, "यश", "बारकोड यशस्वीरीत्या काढला")
                    dialog.accept()
                    self.load_barcode_products()
                except Exception as e:
                    show_critical(dialog, "त्रुटी", f"बारकोड काढताना त्रुटी: {str(e)}")
        save_btn.clicked.connect(save_inline)
        remove_btn.clicked.connect(remove_barcode)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(remove_btn)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)
        center_dialog(dialog)
        dialog.exec()
    def print_barcode_for_product(self):
        """बारकोड प्रिंट - HTML Preview डायलॉगसह"""
        product_id = self.barcode_product_search.currentData()
        if not product_id:
            show_warning(self, "सावधान", "कृपया उत्पादन निवडा")
            return
        product = self.db.fetch_one("SELECT product_name, barcode, selling_price FROM products WHERE id = ?", (product_id,))
        if not product:
            show_warning(self, "सावधान", "उत्पादन आढळले नाही")
            return
        if not product[1]:
            show_warning(self, "सावधान", "या उत्पादनासाठी बारकोड नाही.\nप्रथम बारकोड टाका किंवा जनरेट करा.")
            return
        self.show_barcode_print_settings_dialog(product[0], product[1], product[2] or 0)
    def show_barcode_print_settings_dialog(self, product_name, barcode, price):
        """बारकोड प्रिंट - Preview डावीकडे, Settings+Buttons उजवीकडे, वर Product Dropdown"""
        cur = [product_name, barcode, float(price)]  # [0]=name, [1]=barcode, [2]=price
        dialog = QDialog(self)
        dialog.setWindowTitle("🖨️ बारकोड लेबल प्रिंट")
        dialog.resize(1050, 620)
        dialog.setMinimumSize(860, 500)
        dialog.setStyleSheet("""
            QDialog { background-color: #f0f4f8; }
            QGroupBox {
                font-weight: bold; border: 2px solid #e0e0e0;
                border-radius: 7px; margin-top: 9px; padding-top: 9px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 10px;
                padding: 0 7px; color: #FF9800;
            }
            QLabel  { color: #333; font-size: 12px; }
            QSpinBox, QDoubleSpinBox, QComboBox {
                padding: 5px; border: 1.5px solid #ccc;
                border-radius: 4px; font-size: 12px;
                background: white; min-height: 18px;
            }
            QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: #FF9800; }
            QPushButton {
                background-color: #FF9800; color: white; border: none;
                padding: 9px 14px; border-radius: 5px;
                font-size: 12px; font-weight: bold;
            }
            QPushButton:hover  { background-color: #F57C00; }
            QPushButton#printBtn  { background-color: #4CAF50; }
            QPushButton#printBtn:hover  { background-color: #388E3C; }
            QPushButton#thermalBtn { background-color: #9C27B0; }
            QPushButton#thermalBtn:hover { background-color: #7B1FA2; }
            QPushButton#browserBtn { background-color: #2196F3; }
            QPushButton#browserBtn:hover { background-color: #1565C0; }
            QPushButton#cancelBtn { background-color: #9e9e9e; }
            QPushButton#cancelBtn:hover { background-color: #616161; }
        """)
        root_layout = QVBoxLayout(dialog)
        root_layout.setSpacing(6)
        root_layout.setContentsMargins(8, 8, 8, 8)
        top_bar = QFrame()
        top_bar.setStyleSheet("""
            QFrame {
                background: white; border: 2px solid #FF9800;
                border-radius: 7px; padding: 2px;
            }
        """)
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(10, 6, 10, 6)
        top_bar_layout.setSpacing(10)
        prod_icon = QLabel("🏷️")
        prod_icon.setStyleSheet("font-size:16px; border:none; background:transparent;")
        top_bar_layout.addWidget(prod_icon)
        prod_select_lbl = QLabel("<b>उत्पादन निवडा:</b>")
        prod_select_lbl.setStyleSheet("font-size:13px; color:#E65100; border:none; background:transparent;")
        top_bar_layout.addWidget(prod_select_lbl)
        prod_combo = QComboBox()
        prod_combo.setMinimumHeight(34)
        prod_combo.setMinimumWidth(380)
        prod_combo.setEditable(True)
        prod_combo.setInsertPolicy(QComboBox.NoInsert)
        if hasattr(prod_combo, 'completer') and prod_combo.completer():
            prod_combo.completer().setFilterMode(Qt.MatchContains)
            prod_combo.completer().setCaseSensitivity(Qt.CaseInsensitive)
        prod_combo.setStyleSheet("""
            QComboBox {
                padding: 6px 10px; border: 1.5px solid #FF9800;
                border-radius: 5px; font-size: 12px; background: white;
            }
            QComboBox:focus { border-color: #E65100; }
            QComboBox QAbstractItemView {
                border: 2px solid #FF9800; selection-background-color: #FF9800;
                selection-color: white; font-size: 12px;
            }
        """)
        top_bar_layout.addWidget(prod_combo, 1)
        cur_info_lbl = QLabel()
        cur_info_lbl.setStyleSheet(
            "font-size:11px; color:#1B5E20; background:#E8F5E9; "
            "padding:5px 8px; border-radius:5px; border:none;")
        cur_info_lbl.setWordWrap(False)
        top_bar_layout.addWidget(cur_info_lbl)
        root_layout.addWidget(top_bar)
        body_layout = QHBoxLayout()
        body_layout.setSpacing(8)
        root_layout.addLayout(body_layout, 1)
        left_panel = QWidget()
        left_panel.setFixedWidth(235)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)
        size_grp = QGroupBox("📐 लेबल आकार (Thermal Roll)")
        size_grp.setStyleSheet(
            "QGroupBox{border:2px solid #FF9800;} QGroupBox::title{color:#FF9800;}")
        sf = QFormLayout(size_grp)
        sf.setVerticalSpacing(7)
        sf.setLabelAlignment(Qt.AlignRight)
        preset_combo = QComboBox()
        preset_combo.addItems([
            "Custom",
            "38×25 mm  (छोटे)",
            "50×25 mm  (मध्यम)",
            "58×30 mm  (मध्यम+)",
            "60×40 mm  (मोठे)",
            "100×50 mm (XL)",
        ])
        sf.addRow("Preset:", preset_combo)
        size_row = QHBoxLayout()
        width_spin = QDoubleSpinBox()
        width_spin.setRange(20, 150); width_spin.setValue(50)
        width_spin.setSuffix(" mm"); width_spin.setSingleStep(1); width_spin.setDecimals(1)
        height_spin = QDoubleSpinBox()
        height_spin.setRange(10, 100); height_spin.setValue(25)
        height_spin.setSuffix(" mm"); height_spin.setSingleStep(1); height_spin.setDecimals(1)
        size_row.addWidget(QLabel("रु:")); size_row.addWidget(width_spin)
        size_row.addWidget(QLabel("उं:")); size_row.addWidget(height_spin)
        sf.addRow("आकार:", size_row)
        gap_spin = QDoubleSpinBox()
        gap_spin.setRange(0, 10); gap_spin.setValue(2)
        gap_spin.setSuffix(" mm"); gap_spin.setSingleStep(0.5); gap_spin.setDecimals(1)
        sf.addRow("Gap:", gap_spin)
        roll_spin = QDoubleSpinBox()
        roll_spin.setRange(30, 120); roll_spin.setValue(58)
        roll_spin.setSuffix(" mm"); roll_spin.setSingleStep(1); roll_spin.setDecimals(1)
        sf.addRow("Roll रुंदी:", roll_spin)
        copies_spin = QSpinBox()
        copies_spin.setRange(1, 500); copies_spin.setValue(1)
        sf.addRow("लेबल संख्या:", copies_spin)
        cols_spin = QSpinBox()
        cols_spin.setRange(1, 4); cols_spin.setValue(1)
        sf.addRow("स्तंभ:", cols_spin)
        left_layout.addWidget(size_grp)
        content_grp = QGroupBox("🏷️ लेबल मजकूर")
        content_grp.setStyleSheet(
            "QGroupBox{border:2px solid #2196F3;} QGroupBox::title{color:#2196F3;}")
        cf = QFormLayout(content_grp)
        cf.setVerticalSpacing(5)
        show_name_cb = QCheckBox("उत्पादन नाव"); show_name_cb.setChecked(True)
        cf.addRow("", show_name_cb)
        show_price_cb = QCheckBox("किंमत (MRP)"); show_price_cb.setChecked(True)
        cf.addRow("", show_price_cb)
        show_num_cb = QCheckBox("बारकोड नंबर"); show_num_cb.setChecked(True)
        cf.addRow("", show_num_cb)
        font_spin = QSpinBox()
        font_spin.setRange(5, 18); font_spin.setValue(8); font_spin.setSuffix(" pt")
        cf.addRow("फॉन्ट:", font_spin)
        left_layout.addWidget(content_grp)
        left_layout.addStretch()
        body_layout.addWidget(left_panel)
        preview_frame = QFrame()
        preview_frame.setStyleSheet(
            "QFrame { background:white; border:2px solid #ccc; border-radius:7px; }")
        preview_frame_layout = QVBoxLayout(preview_frame)
        preview_frame_layout.setContentsMargins(4, 4, 4, 4)
        preview_frame_layout.setSpacing(3)
        preview_header_lbl = QLabel("🎞️  Barcode Label Preview — Roll वर कसे दिसेल:")
        preview_header_lbl.setStyleSheet(
            "font-weight:bold; font-size:12px; padding:4px 6px; "
            "background:#FFF3E0; border-radius:4px; color:#E65100;")
        preview_frame_layout.addWidget(preview_header_lbl)
        html_preview = QTextEdit()
        html_preview.setReadOnly(True)
        html_preview.setStyleSheet("background:#d8d8d8; border:none; border-radius:4px;")
        preview_frame_layout.addWidget(html_preview, 1)
        preview_status = QLabel("")
        preview_status.setWordWrap(True)
        preview_status.setStyleSheet("font-size:11px; padding:4px; border-radius:4px;")
        preview_frame_layout.addWidget(preview_status)
        body_layout.addWidget(preview_frame, 1)
        right_panel = QWidget()
        right_panel.setFixedWidth(220)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)
        printer_grp = QGroupBox("🖨️ प्रिंटर निवडा")
        printer_grp.setStyleSheet(
            "QGroupBox{border:2px solid #4CAF50;} QGroupBox::title{color:#4CAF50;}")
        pf = QVBoxLayout(printer_grp)
        pf.setSpacing(6)
        pf.setContentsMargins(8, 12, 8, 8)
        search_printer_btn = QPushButton("🔍  प्रिंटर सर्च करा")
        search_printer_btn.setMinimumHeight(34)
        search_printer_btn.setToolTip("सिस्टीमवरील सर्व उपलब्ध प्रिंटर शोधा")
        search_printer_btn.setStyleSheet("""
            QPushButton {
                background-color: #1976D2; color: white;
                border: none; border-radius: 5px;
                font-size: 12px; font-weight: bold; padding: 6px 10px;
            }
            QPushButton:hover { background-color: #1565C0; }
            QPushButton:pressed { background-color: #0D47A1; }
        """)
        pf.addWidget(search_printer_btn)
        printer_search_status = QLabel("⟳ प्रिंटर लोड होत आहे...")
        printer_search_status.setStyleSheet(
            "font-size:10px; color:#555; padding:2px 2px;")
        printer_search_status.setWordWrap(True)
        pf.addWidget(printer_search_status)
        printer_combo = QComboBox()
        printer_combo.addItem("⟳ लोड होत आहे...")
        printer_combo.setMinimumHeight(30)
        printer_combo.setToolTip("सर्च केलेल्या प्रिंटरपैकी एक निवडा")
        pf.addWidget(printer_combo)
        right_layout.addWidget(printer_grp)
        btn_grp = QGroupBox("⚡ प्रिंट")
        btn_grp.setStyleSheet(
            "QGroupBox{border:2px solid #9C27B0;} QGroupBox::title{color:#9C27B0;}")
        btn_layout = QVBoxLayout(btn_grp)
        btn_layout.setSpacing(7)
        thermal_btn = QPushButton("🖨️  थर्मल प्रिंटर — थेट प्रिंट")
        thermal_btn.setObjectName("thermalBtn")
        thermal_btn.setMinimumHeight(40)
        thermal_btn.setToolTip("निवडलेल्या थर्मल प्रिंटरला थेट प्रिंट ऑर्डर पाठवा")
        btn_layout.addWidget(thermal_btn)
        browser_btn = QPushButton("🌐  Browser मध्ये उघडा")
        browser_btn.setObjectName("browserBtn")
        browser_btn.setMinimumHeight(36)
        browser_btn.setToolTip("HTML फाइल browser मध्ये उघडा → Ctrl+P ने print")
        btn_layout.addWidget(browser_btn)
        preview_btn = QPushButton("👁️  Preview रिफ्रेश")
        preview_btn.setMinimumHeight(34)
        btn_layout.addWidget(preview_btn)
        cancel_btn = QPushButton("❌  बंद करा")
        cancel_btn.setObjectName("cancelBtn")
        cancel_btn.setMinimumHeight(34)
        cancel_btn.clicked.connect(dialog.reject)
        btn_layout.addWidget(cancel_btn)
        right_layout.addWidget(btn_grp)
        right_layout.addStretch()
        body_layout.addWidget(right_panel)
        def _barcode_png_b64(bc_val, width_px=180, height_px=46):
            """बारकोड → QPixmap (QPainter) → base64 PNG → data URI"""
            import base64, io
            from PySide6.QtGui import QPixmap, QPainter, QColor
            from PySide6.QtCore import QRectF
            scale = 3
            W = width_px * scale
            H = height_px * scale
            pixmap = QPixmap(W, H)
            pixmap.fill(QColor("white"))
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            h = int(hashlib.md5(bc_val.encode()).hexdigest(), 16)
            n = min(len(bc_val) * 7, 95)
            bw = W / n
            x = 0.0
            for i in range(n):
                bar_w = bw + ((h >> (i % 48)) & 1) * (scale * 0.4)
                color = QColor("#000000") if (i + int(h & 1)) % 2 == 0 else QColor("#ffffff")
                painter.fillRect(QRectF(x, 0, bar_w, H), color)
                x += bar_w
            painter.end()
            from PySide6.QtCore import QBuffer, QIODevice
            buf = QBuffer()
            buf.open(QIODevice.OpenMode.WriteOnly)
            pixmap.save(buf, "PNG")
            png_bytes = buf.data().data()
            b64 = base64.b64encode(png_bytes).decode('ascii')
            return f'data:image/png;base64,{b64}'
        def generate_html():
            pname = cur[0]; pbc = cur[1]; pprice = cur[2]
            w_mm  = width_spin.value()
            h_mm  = height_spin.value()
            gap   = gap_spin.value()
            roll  = roll_spin.value()
            copies = copies_spin.value()
            cols   = cols_spin.value()
            fn     = font_spin.value()
            bc_w = int(w_mm * 3.5)
            bc_h = max(16, int(h_mm * 2.4)
                       - (fn * 2 if show_name_cb.isChecked() else 0)
                       - (fn * 2 if show_price_cb.isChecked() else 0)
                       - (fn * 2 if show_num_cb.isChecked() else 0) - 6)
            bc_data_uri = _barcode_png_b64(pbc, bc_w, max(14, bc_h))
            bc_img_html = (
                f'<div style="width:100%;text-align:center;line-height:1;margin:1px 0;">'
                f'<img src="{bc_data_uri}" '
                f'style="width:100%;height:{max(14,bc_h)}px;display:block;'
                f'image-rendering:pixelated;" alt="barcode"/>'
                f'</div>'
            )
            name_html = (
                f'<div style="font-size:{fn}pt;font-weight:bold;text-align:center;'
                f'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'
                f'line-height:1.15;margin-bottom:1px;">{pname[:32]}</div>'
            ) if show_name_cb.isChecked() else ""
            price_html = (
                f'<div style="font-size:{fn}pt;font-weight:bold;text-align:center;'
                f'color:#c62828;line-height:1.15;">MRP: ₹{pprice:.2f}</div>'
            ) if show_price_cb.isChecked() else ""
            num_html = (
                f'<div style="font-size:{max(5, fn-2)}pt;text-align:center;'
                f'letter-spacing:1.5px;font-family:monospace;line-height:1;">{pbc}</div>'
            ) if show_num_cb.isChecked() else ""
            margin_mm = max(1.0, (roll - cols * w_mm - max(0, cols - 1)) / 2)
            label_style = (
                f'width:{w_mm}mm;height:{h_mm}mm;'
                f'border:1px solid #ccc;'
                f'padding:1mm 1.5mm;box-sizing:border-box;'
                f'display:inline-flex;flex-direction:column;'
                f'justify-content:center;align-items:center;'
                f'overflow:hidden;vertical-align:top;'
                f'background:white;margin-right:1mm;'
                f'box-shadow:0 1px 2px rgba(0,0,0,.12);'
            )
            single = (
                f'<div style="{label_style}">'
                f'{name_html}'
                f'{bc_img_html}'
                f'{num_html}{price_html}'
                f'</div>'
            )
            rows_html = ""
            remaining = copies
            while remaining > 0:
                n_row = min(cols, remaining)
                rows_html += (
                    f'<div style="display:flex;flex-wrap:nowrap;'
                    f'justify-content:flex-start;margin-bottom:{gap}mm;">'
                    f'{single * n_row}</div>\n'
                )
                remaining -= n_row
            total_h = ((copies + cols - 1) // cols) * (h_mm + gap)
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{margin:0;background:#aaa;font-family:Arial,sans-serif;
     display:flex;justify-content:center;padding:8px 0;}}
.roll{{background:#ddd;
       border-left:5px solid #888;border-right:5px solid #888;
       width:{roll}mm;min-height:60mm;
       padding:{margin_mm:.1f}mm;
       box-shadow:4px 0 10px rgba(0,0,0,.35),-4px 0 10px rgba(0,0,0,.35);}}
.roll-hdr{{text-align:center;font-size:8.5pt;color:#666;
           padding:1.5mm 0 2.5mm;border-bottom:1px dashed #aaa;
           margin-bottom:2.5mm;font-family:monospace;}}
.roll-ftr{{margin-top:3mm;padding-top:1.5mm;border-top:1px dashed #aaa;
           text-align:center;font-size:8pt;color:#666;font-family:monospace;}}
@media print{{
  body{{background:white;padding:0;display:block;}}
  .roll{{background:white;border:none;box-shadow:none;
         width:auto;padding:{gap:.1f}mm 0;}}
  .roll-hdr,.roll-ftr{{display:none;}}
  @page{{margin:1mm;size:{roll}mm auto;}}
}}
</style></head><body>
<div class="roll">
  <div class="roll-hdr">
    ══ Thermal Roll {roll:.0f}mm ══ &nbsp;|&nbsp;
    Label {w_mm:.0f}×{h_mm:.0f}mm &nbsp;|&nbsp; Gap {gap:.1f}mm
  </div>
  {rows_html}
  <div class="roll-ftr">
    लेबल: {copies} &nbsp;|&nbsp;
    अंदाजे लांबी: {total_h:.0f}mm (~{total_h/10:.1f}cm)
  </div>
</div>
</body></html>"""
        def generate_print_html():
            """प्रिंटसाठी स्वच्छ HTML — फक्त लेबले, बाकी काहीही नाही"""
            pname = cur[0]; pbc = cur[1]; pprice = cur[2]
            w_mm  = width_spin.value()
            h_mm  = height_spin.value()
            gap   = gap_spin.value()
            roll  = roll_spin.value()
            copies = copies_spin.value()
            cols   = cols_spin.value()
            fn     = font_spin.value()
            bc_w = int(w_mm * 3.5)
            bc_h = max(16, int(h_mm * 2.4)
                       - (fn * 2 if show_name_cb.isChecked() else 0)
                       - (fn * 2 if show_price_cb.isChecked() else 0)
                       - (fn * 2 if show_num_cb.isChecked() else 0) - 6)
            bc_data_uri = _barcode_png_b64(pbc, bc_w, max(14, bc_h))
            bc_img_html = (
                f'<div style="width:100%;text-align:center;line-height:1;margin:1px 0;">'
                f'<img src="{bc_data_uri}" '
                f'style="width:100%;height:{max(14,bc_h)}px;display:block;'
                f'image-rendering:pixelated;" alt="barcode"/>'
                f'</div>'
            )
            name_html = (
                f'<div style="font-size:{fn}pt;font-weight:bold;text-align:center;'
                f'white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'
                f'line-height:1.15;margin-bottom:1px;">{pname[:32]}</div>'
            ) if show_name_cb.isChecked() else ""
            price_html = (
                f'<div style="font-size:{fn}pt;font-weight:bold;text-align:center;'
                f'color:#c62828;line-height:1.15;">MRP: ₹{pprice:.2f}</div>'
            ) if show_price_cb.isChecked() else ""
            num_html = (
                f'<div style="font-size:{max(5, fn-2)}pt;text-align:center;'
                f'letter-spacing:1.5px;font-family:monospace;line-height:1;">{pbc}</div>'
            ) if show_num_cb.isChecked() else ""
            label_style = (
                f'width:{w_mm}mm;height:{h_mm}mm;'
                f'border:0.5px solid #999;'
                f'padding:1mm 1.5mm;box-sizing:border-box;'
                f'display:inline-flex;flex-direction:column;'
                f'justify-content:center;align-items:center;'
                f'overflow:hidden;vertical-align:top;'
                f'background:white;margin-right:1mm;'
            )
            single = (
                f'<div style="{label_style}">'
                f'{name_html}{bc_img_html}{num_html}{price_html}'
                f'</div>'
            )
            rows_html = ""
            remaining = copies
            while remaining > 0:
                n_row = min(cols, remaining)
                rows_html += (
                    f'<div style="display:flex;flex-wrap:nowrap;'
                    f'justify-content:flex-start;margin-bottom:{gap}mm;">'
                    f'{single * n_row}</div>\n'
                )
                remaining -= n_row
            return f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{margin:0;padding:0;background:white;font-family:Arial,sans-serif;}}
</style></head><body>
{rows_html}
</body></html>"""
        def update_preview():
            html_preview.setHtml(generate_html())
            cur_info_lbl.setText(
                f"<b>{cur[0][:28]}</b>  |  "
                f"BC: {cur[1]}  |  ₹{cur[2]:.2f}")
        def load_printers():
            try:
                search_printer_btn.setEnabled(False)
                search_printer_btn.setText("🔄  सर्च होत आहे...")
                printer_search_status.setText("⟳ प्रिंटर शोधत आहे...")
                printer_search_status.setStyleSheet("font-size:10px; color:#1565C0; padding:2px;")
                QApplication.processEvents()
                from PySide6.QtPrintSupport import QPrinterInfo
                printers = QPrinterInfo.availablePrinters()
                default_name = QPrinterInfo.defaultPrinter().printerName()
                printer_combo.clear()
                if not printers:
                    printer_combo.addItem("❌ प्रिंटर आढळला नाही")
                    printer_search_status.setText("❌ कोणताही प्रिंटर आढळला नाही")
                    printer_search_status.setStyleSheet("font-size:10px; color:#c62828; padding:2px;")
                    search_printer_btn.setEnabled(True)
                    search_printer_btn.setText("🔍  प्रिंटर सर्च करा")
                    return
                thermal_idx = -1
                thermal_count = 0
                for pi in printers:
                    name = pi.printerName()
                    is_thermal = any(k in name.lower() for k in
                        ['thermal','zp','zebra','pos','receipt','label','tsc','godex','xp-'])
                    display = f"🖨️ {name}  [Thermal]" if is_thermal else f"🖨 {name}"
                    printer_combo.addItem(display, name)
                    if is_thermal:
                        thermal_count += 1
                        if thermal_idx < 0:
                            thermal_idx = printer_combo.count() - 1
                total = printer_combo.count()
                status_msg = f"✅ {total} प्रिंटर सापडले"
                if thermal_count:
                    status_msg += f"  ({thermal_count} Thermal)"
                printer_search_status.setText(status_msg)
                printer_search_status.setStyleSheet(
                    "font-size:10px; color:#1B5E20; background:#E8F5E9; "
                    "padding:3px 4px; border-radius:3px;")
                if thermal_idx >= 0:
                    printer_combo.setCurrentIndex(thermal_idx)
                else:
                    for i in range(printer_combo.count()):
                        if (printer_combo.itemData(i) or '') == default_name:
                            printer_combo.setCurrentIndex(i); break
            except Exception as ex:
                printer_combo.clear()
                printer_combo.addItem(f"❌ {str(ex)[:35]}")
                printer_search_status.setText(f"❌ त्रुटी: {str(ex)[:50]}")
                printer_search_status.setStyleSheet("font-size:10px; color:#c62828; padding:2px;")
            finally:
                search_printer_btn.setEnabled(True)
                search_printer_btn.setText("🔍  प्रिंटर सर्च करा")
        def load_product_list():
            try:
                products = self.db.fetch_all(
                    "SELECT id, product_name, barcode, selling_price "
                    "FROM products WHERE barcode IS NOT NULL AND barcode != '' "
                    "ORDER BY product_name")
                prod_combo.blockSignals(True)
                prod_combo.clear()
                prod_combo.addItem("— उत्पादन निवडा / बदला —", None)
                for pid, pname, pbc, pprice in products:
                    display = f"{pname}  [{pbc}]"
                    prod_combo.addItem(display, (pname, pbc, float(pprice or 0)))
                for i in range(prod_combo.count()):
                    d = prod_combo.itemData(i)
                    if d and d[1] == cur[1]:
                        prod_combo.setCurrentIndex(i); break
                prod_combo.blockSignals(False)
            except Exception as ex:
                print(f"Product list load error: {ex}")
        def on_product_selected(idx):
            data = prod_combo.itemData(idx)
            if not data:
                return
            pname, pbc, pprice = data
            cur[0] = pname; cur[1] = pbc; cur[2] = pprice
            update_preview()
        prod_combo.currentIndexChanged.connect(on_product_selected)
        def apply_preset(idx):
            presets = {1:(38,25), 2:(50,25), 3:(58,30), 4:(60,40), 5:(100,50)}
            if idx in presets:
                w, h = presets[idx]
                for s in [width_spin, height_spin, gap_spin, roll_spin, copies_spin, cols_spin, font_spin]:
                    s.blockSignals(True)
                width_spin.setValue(w); height_spin.setValue(h)
                roll_spin.setValue(min(58.0, w + 4))
                for s in [width_spin, height_spin, gap_spin, roll_spin, copies_spin, cols_spin, font_spin]:
                    s.blockSignals(False)
                update_preview()
        preset_combo.currentIndexChanged.connect(apply_preset)
        def do_thermal_print():
            idx = printer_combo.currentIndex()
            sel = printer_combo.itemData(idx) or printer_combo.currentText()
            sel = sel.replace("🖨️ ", "").replace("   ", "").strip()
            if not sel or "❌" in sel or "लोड" in sel:
                preview_status.setText("⚠️ कृपया valid प्रिंटर निवडा")
                preview_status.setStyleSheet("color:#E65100;font-size:11px;padding:4px;")
                return
            try:
                from PySide6.QtPrintSupport import QPrinter, QPrinterInfo
                from PySide6.QtCore import QSizeF, QMarginsF
                from PySide6.QtGui import QPageLayout, QPageSize
                w_mm = width_spin.value()
                h_mm = height_spin.value()
                gap  = gap_spin.value()
                cols = cols_spin.value()
                n_copies = copies_spin.value()
                printer = None
                for pi in QPrinterInfo.availablePrinters():
                    if pi.printerName() == sel:
                        printer = QPrinter(pi, QPrinter.PrinterMode.HighResolution); break
                if not printer:
                    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
                    printer.setPrinterName(sel)
                pg_w = w_mm * cols + max(0, cols - 1)
                pg_h = h_mm + gap
                page_size = QPageSize(QSizeF(pg_w, pg_h), QPageSize.Unit.Millimeter)
                layout = QPageLayout(
                    page_size, QPageLayout.Orientation.Portrait,
                    QMarginsF(0.5, 0.5, 0.5, 0.5), QPageLayout.Unit.Millimeter)
                printer.setPageLayout(layout)
                printer.setCopyCount(n_copies)
                preview_status.setText(f"🖨️ '{sel}' वर पाठवत आहे...")
                preview_status.setStyleSheet(
                    "color:#1565C0;font-size:11px;background:#E3F2FD;padding:4px;border-radius:4px;")
                QApplication.processEvents()
                from PySide6.QtWidgets import QTextEdit as _QTE
                print_edit = _QTE()
                print_edit.setHtml(generate_print_html())
                print_edit.print_(printer)
                preview_status.setText(
                    f"✅  {n_copies} लेबल → '{sel}' — यशस्वी!")
                preview_status.setStyleSheet(
                    "color:#1B5E20;font-weight:bold;font-size:11px;"
                    "background:#E8F5E9;padding:4px;border-radius:4px;")
            except Exception as e:
                preview_status.setText(f"❌ प्रिंट त्रुटी: {str(e)[:90]}")
                preview_status.setStyleSheet(
                    "color:#c62828;font-size:11px;padding:4px;background:#FFEBEE;border-radius:4px;")
        def do_browser_print():
            html = generate_print_html()   # स्वच्छ HTML — header/footer नाही
            try:
                import tempfile, subprocess
                tmp = tempfile.NamedTemporaryFile(
                    suffix='.html', delete=False, mode='w', encoding='utf-8')
                tmp.write(html); tmp_path = tmp.name; tmp.close()
                if sys.platform.startswith('win'):
                    os.startfile(tmp_path)
                elif sys.platform.startswith('darwin'):
                    subprocess.Popen(['open', tmp_path])
                else:
                    subprocess.Popen(['xdg-open', tmp_path])
                preview_status.setText(
                    f"✅ Browser मध्ये उघडले → Ctrl+P ने print करा")
                preview_status.setStyleSheet(
                    "color:#1B5E20;font-size:11px;padding:4px;background:#E8F5E9;border-radius:4px;")
            except Exception as e:
                preview_status.setText(f"❌ त्रुटी: {str(e)[:80]}")
                preview_status.setStyleSheet(
                    "color:#c62828;font-size:11px;padding:4px;background:#FFEBEE;")
        preview_btn.clicked.connect(update_preview)
        thermal_btn.clicked.connect(do_thermal_print)
        browser_btn.clicked.connect(do_browser_print)
        search_printer_btn.clicked.connect(load_printers)  # 🔍 सर्च बटन
        for sp in [width_spin, height_spin, gap_spin, roll_spin, copies_spin, cols_spin, font_spin]:
            sp.valueChanged.connect(update_preview)
        for cb in [show_name_cb, show_price_cb, show_num_cb]:
            cb.stateChanged.connect(update_preview)
        QTimer.singleShot(80,  load_printers)
        QTimer.singleShot(100, load_product_list)
        update_preview()
        screen = QApplication.primaryScreen().geometry()
        dialog.move(
            (screen.width()  - dialog.width())  // 2,
            (screen.height() - dialog.height()) // 2)
        dialog.exec()
    def view_product_history(self, product_id):
        try:
            product = self.db.fetch_one("SELECT product_name FROM products WHERE id = ?", (product_id,))
            if not product:
                return
            dialog = QDialog(self)
            dialog.setWindowTitle(f"उत्पादन इतिहास - {product[0]}")
            dialog.setGeometry(200, 200, 700, 400)
            layout = QVBoxLayout(dialog)
            tabs = QTabWidget()
            purchase_widget = QWidget()
            purchase_layout = QVBoxLayout(purchase_widget)
            purchase_table = ReadOnlyTableWidget()
            purchase_table.setColumnCount(5)
            purchase_table.setHorizontalHeaderLabels(["तारीख", "पुरवठादार", "प्रमाण", "किंमत", "एकूण"])
            purchases = self.db.fetch_all('''
                SELECT p.purchase_date, s.name, pi.quantity, pi.purchase_price, pi.total
                FROM purchase_items pi
                JOIN purchases p ON pi.purchase_id = p.id
                LEFT JOIN parties s ON p.supplier_id = s.id
                WHERE pi.product_id = ?
                ORDER BY p.purchase_date DESC
            ''', (product_id,))
            purchase_table.setRowCount(len(purchases))
            for i, pur in enumerate(purchases):
                for j in range(5):
                    purchase_table.setItem(i, j, QTableWidgetItem(str(pur[j] or "")))
            purchase_layout.addWidget(purchase_table)
            tabs.addTab(purchase_widget, "खरेदी इतिहास")
            sales_widget = QWidget()
            sales_layout = QVBoxLayout(sales_widget)
            sales_table = ReadOnlyTableWidget()
            sales_table.setColumnCount(5)
            sales_table.setHorizontalHeaderLabels(["तारीख", "ग्राहक", "प्रमाण", "किंमत", "एकूण"])
            sales = self.db.fetch_all('''
                SELECT s.sales_date, c.name, si.quantity, si.selling_price, si.total
                FROM sales_items si
                JOIN sales s ON si.sales_id = s.id
                LEFT JOIN parties c ON s.customer_id = c.id
                WHERE si.product_id = ?
                ORDER BY s.sales_date DESC
            ''', (product_id,))
            sales_table.setRowCount(len(sales))
            for i, sale in enumerate(sales):
                for j in range(5):
                    sales_table.setItem(i, j, QTableWidgetItem(str(sale[j] or "")))
            sales_layout.addWidget(sales_table)
            tabs.addTab(sales_widget, "विक्री इतिहास")
            layout.addWidget(tabs)
            stock = self.db.fetch_one("SELECT current_stock FROM products WHERE id = ?", (product_id,))
            stock_label = QLabel(f"सध्याचा स्टॉक: {stock[0] if stock else 0}")
            stock_label.setFont(QFont('Arial', 12, QFont.Weight.Bold))
            stock_label.setStyleSheet("color: #4CAF50; padding: 10px;")
            layout.addWidget(stock_label)
            center_dialog(dialog)
            dialog.exec()
        except Exception as e:
            show_warning(self, "त्रुटी", f"इतिहास दाखवताना त्रुटी: {str(e)}")
    def update_stock(self, row):
        try:
            product_id_item = self.stock_table.item(row, 8)
            if not product_id_item:
                return
            product_id = product_id_item.text()
            product_name = self.stock_table.item(row, 1).text()
            current_stock = self.stock_table.item(row, 5).text()
            dialog = QDialog(self)
            dialog.setWindowTitle("स्टॉक अपडेट")
            dialog.setFixedSize(400, 320)
            dialog.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
            dialog.setStyleSheet("""
                QDialog {
                    background-color: white;
                }
                QLabel#titleLabel {
                    font-size: 15px;
                    font-weight: bold;
                    color: #4CAF50;
                    padding: 10px 0;
                }
                QLineEdit, QComboBox {
                    padding: 10px;
                    border: 1.5px solid #ddd;
                    border-radius: 6px;
                    min-height: 22px;
                    font-size: 13px;
                }
                QLineEdit:focus, QComboBox:focus {
                    border-color: #4CAF50;
                }
                QPushButton {
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    padding: 10px 28px;
                    border-radius: 6px;
                    font-size: 13px;
                    font-weight: bold;
                    min-width: 100px;
                }
                QPushButton:hover { background-color: #45a049; }
                QPushButton[text="Cancel"] { background-color: #f44336; }
            """)
            main_v = QVBoxLayout(dialog)
            main_v.setContentsMargins(24, 18, 24, 18)
            main_v.setSpacing(12)
            title_lbl = QLabel("📦 स्टॉक अपडेट")
            title_lbl.setObjectName("titleLabel")
            main_v.addWidget(title_lbl)
            layout = QFormLayout()
            layout.setVerticalSpacing(12)
            layout.setLabelAlignment(Qt.AlignRight)
            prod_lbl = QLabel(product_name)
            prod_lbl.setStyleSheet("font-weight: bold; color: #333;")
            layout.addRow("🏷️ उत्पादन:", prod_lbl)
            curr_lbl = QLabel(str(current_stock))
            curr_lbl.setStyleSheet("font-weight: bold; color: #2196F3; font-size: 14px;")
            layout.addRow("📊 सध्याचा स्टॉक:", curr_lbl)
            new_stock = IntNumberLineEdit()
            new_stock.setRange(0, 99999)
            new_stock.setValue(int(float(current_stock)) if current_stock else 0)
            new_stock.setMinimumHeight(38)
            layout.addRow("🔢 नवीन स्टॉक:", new_stock)
            reason = QComboBox()
            reason.setMinimumHeight(38)
            reason.addItems(["स्टॉक घेतला", "परतावा", "नुकसान", "फिजिकल काउंट", "इतर"])
            reason.setEditable(True)
            layout.addRow("📝 कारण:", reason)
            notes = FocusLineEdit()
            notes.setPlaceholderText("अतिरिक्त नोंदी (वैकल्पिक)")
            notes.setMinimumHeight(38)
            layout.addRow("💬 नोंद:", notes)
            main_v.addLayout(layout)
            main_v.addStretch()
            btn_row = QHBoxLayout()
            btn_row.addStretch()
            ok_btn = QPushButton("✅ जतन करा")
            ok_btn.setMinimumHeight(42)
            ok_btn.clicked.connect(lambda: self.save_stock_update(dialog, product_id, new_stock.value(),
                reason.currentText(), notes.text()))
            cancel_btn = QPushButton("❌ रद्द करा")
            cancel_btn.setMinimumHeight(42)
            cancel_btn.setStyleSheet("background-color: #f44336; color: white; border: none; padding: 10px 28px; border-radius: 6px; font-size: 13px; font-weight: bold;")
            cancel_btn.clicked.connect(dialog.reject)
            btn_row.addWidget(ok_btn)
            btn_row.addWidget(cancel_btn)
            btn_row.addStretch()
            main_v.addLayout(btn_row)
            parent_geo = self.geometry()
            dialog_w, dialog_h = 400, 320
            cx = parent_geo.x() + (parent_geo.width() - dialog_w) // 2
            cy = parent_geo.y() + (parent_geo.height() - dialog_h) // 2
            dialog.move(cx, cy)
            dialog.exec()
        except Exception as e:
            show_warning(self, "त्रुटी", f"स्टॉक अपडेट करताना त्रुटी: {str(e)}")
    def save_stock_update(self, dialog, product_id, new_stock, reason, notes):
        try:
            current = self.db.fetch_one("SELECT current_stock FROM products WHERE id = ?", (product_id,))
            current_stock = current[0] if current else 0
            adjustment = new_stock - current_stock
            self.db.execute_query('''
                UPDATE products SET
                    current_stock = ?,
                    updated_date = ?
                WHERE id = ?
            ''', (new_stock, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), product_id))
            self.db.execute_query('''
                INSERT INTO transactions (transaction_date, transaction_type,
                                        amount, reference_no, payment_method, notes, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'Stock Adjustment',
                adjustment,
                '',
                reason,
                notes,
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            QMessageBox.information(dialog, "यश", "स्टॉक यशस्वीरीत्या अपडेट केला")
            dialog.accept()
            self.load_stock_data_new()
            self.update_dashboard()
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"स्टॉक जतन करताना त्रुटी: {str(e)}")
    def add_new_product_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("नवीन उत्पादन")
        dialog.setFixedSize(500, 420)
        dialog.setStyleSheet("""
            QDialog { background-color: white; }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                padding: 6px; border: 1px solid #ddd;
                border-radius: 4px; min-height: 28px;
            }
            QPushButton {
                background-color: #4CAF50; color: white;
                border: none; padding: 8px 15px;
                border-radius: 4px; font-weight: bold;
            }
            QPushButton:hover { background-color: #45a049; }
            QLabel { font-size: 13px; }
        """)
        main_layout = QVBoxLayout(dialog)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(15, 15, 15, 15)
        form = QGridLayout()
        form.setSpacing(8)
        row = 0
        # बारकोड
        form.addWidget(QLabel("बारकोड:"), row, 0)
        barcode = FocusLineEdit()
        barcode.setPlaceholderText("बारकोड (रिकामे सोडल्यास ऑटो जनरेट)")
        form.addWidget(barcode, row, 1, 1, 3)
        row += 1
        # उत्पादन नाव
        form.addWidget(QLabel("उत्पादन नाव:"), row, 0)
        name = FocusLineEdit()
        name.setPlaceholderText("उत्पादन नाव टाका")
        form.addWidget(name, row, 1, 1, 3)
        row += 1
        # श्रेणी
        form.addWidget(QLabel("श्रेणी:"), row, 0)
        category = FocusLineEdit()
        category.setPlaceholderText("श्रेणी")
        form.addWidget(category, row, 1, 1, 3)
        row += 1
        # खरेदी किंमत + विक्री किंमत - एकाच row मध्ये
        form.addWidget(QLabel("खरेदी किंमत:"), row, 0)
        purchase_price = NumberLineEdit()
        purchase_price.setRange(0, 999999)
        purchase_price.setPrefix("₹ ")
        form.addWidget(purchase_price, row, 1)
        form.addWidget(QLabel("विक्री किंमत:"), row, 2)
        selling_price = NumberLineEdit()
        selling_price.setRange(0, 999999)
        selling_price.setPrefix("₹ ")
        form.addWidget(selling_price, row, 3)
        row += 1
        # सुरुवातीचा स्टॉक + किमान स्टॉक - एकाच row मध्ये
        form.addWidget(QLabel("सुरुवातीचा स्टॉक:"), row, 0)
        current_stock = IntNumberLineEdit()
        current_stock.setRange(0, 99999)
        form.addWidget(current_stock, row, 1)
        form.addWidget(QLabel("किमान स्टॉक:"), row, 2)
        min_stock = IntNumberLineEdit()
        min_stock.setRange(0, 9999)
        min_stock.setValue(5)
        form.addWidget(min_stock, row, 3)
        row += 1
        # GST दर + HSN कोड
        form.addWidget(QLabel("GST दर:"), row, 0)
        gst_rate = NumberLineEdit()
        gst_rate.setRange(0, 28)
        gst_rate.setValue(18)
        gst_rate.setSuffix(" %")
        form.addWidget(gst_rate, row, 1)
        form.addWidget(QLabel("HSN कोड:"), row, 2)
        hsn = FocusLineEdit()
        form.addWidget(hsn, row, 3)
        row += 1
        # एकक + स्थान - एकाच row मध्ये
        form.addWidget(QLabel("एकक:"), row, 0)
        unit = QComboBox()
        unit.addItems(["पीस", "किलो", "ग्रॅम", "लीटर", "मीटर", "बॉक्स", "डझन"])
        form.addWidget(unit, row, 1)
        form.addWidget(QLabel("स्थान:"), row, 2)
        location = FocusLineEdit()
        location.setPlaceholderText("शेल्फ / स्थान")
        form.addWidget(location, row, 3)
        main_layout.addLayout(form)
        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("💾 जतन करा")
        save_btn.setMinimumHeight(38)
        save_btn.clicked.connect(lambda: self.save_new_product(dialog,
            barcode.text() if barcode.text().strip() else None,
            name.text(), category.text(), purchase_price.value(),
            selling_price.value(), current_stock.value(),
            min_stock.value(), gst_rate.value(), hsn.text(), unit.currentText(), location.text()))
        cancel_btn = QPushButton("❌ रद्द करा")
        cancel_btn.setStyleSheet("background-color: #f44336;")
        cancel_btn.setMinimumHeight(38)
        cancel_btn.clicked.connect(dialog.reject)
        btn_layout.addWidget(save_btn)
        btn_layout.addWidget(cancel_btn)
        main_layout.addLayout(btn_layout)
        # Enter key navigation
        fields = [barcode, name, category, purchase_price, selling_price,
                  current_stock, min_stock, gst_rate, hsn, unit, location, save_btn]
        for idx, field in enumerate(fields[:-1]):
            next_field = fields[idx + 1]
            if hasattr(field, 'returnPressed'):
                field.returnPressed.connect(lambda nf=next_field: nf.setFocus())
        center_dialog(dialog)
        name.setFocus()
        dialog.exec()
    def save_new_product(self, dialog, barcode, name, category, purchase_price,
                        selling_price, current_stock, min_stock, gst_rate, hsn, unit, location):
        if not name:
            QMessageBox.warning(dialog, "सावधान", "कृपया उत्पादन नाव एंटर करा")
            return
        try:
            if not barcode:
                barcode = f"PROD{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100,999)}"
            mrp = selling_price * 1.1
            self.db.execute_query('''
                INSERT INTO products (barcode, product_name, category, purchase_price,
                                    selling_price, mrp, current_stock, min_stock,
                                    gst_rate, hsn_code, unit, location, created_date, updated_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (barcode, name, category, purchase_price, selling_price, mrp,
                  current_stock, min_stock, gst_rate, hsn, unit, location,
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            QMessageBox.information(dialog, "यश", "उत्पादन यशस्वीरीत्या जोडले")
            dialog.accept()
            self.load_stock_data_new()
            self.load_category_data()
            self.load_barcode_products()
        except sqlite3.IntegrityError:
            QMessageBox.critical(dialog, "त्रुटी", "हा बारकोड आधीपासून अस्तित्वात आहे")
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"उत्पादन जोडताना त्रुटी: {str(e)}")
    def generate_barcode(self, barcode_field):
        barcode = str(random.randint(100000000000, 999999999999))
        barcode_field.setText(barcode)
    def generate_barcode_dialog(self):
        show_info(self, "माहिती", "बारकोड तयार करण्याची सुविधा लवकरच उपलब्ध होईल")
    def create_accounts_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        accounts_tabs = QTabWidget()
        accounts_tabs.setStyleSheet("""
            QTabBar::tab {
                padding: 10px 24px;
                font-size: 13px;
            }
        """)
        transactions_tab = self.create_transactions_tab()
        accounts_tabs.addTab(transactions_tab, " 📋व्यवहार ")
        credit_transactions_tab = self.create_credit_transactions_tab()
        accounts_tabs.addTab(credit_transactions_tab, " 💰उधारी व्यवहार ")
        manual_credit_tab = self.create_manual_credit_tab()
        accounts_tabs.addTab(manual_credit_tab, " ✏️मॅन्युअल उधारी ")
        income_expense_tab = self.create_income_expense_tab()
        accounts_tabs.addTab(income_expense_tab, " 📊 खर्च-उत्पन्न ")
        accounts_tabs.currentChanged.connect(self._on_accounts_subtab_changed)
        self._accounts_tabs_ref = accounts_tabs
        layout.addWidget(accounts_tabs)
        return widget
    def _on_accounts_subtab_changed(self, index):
        """Accounts sub-tab बदलल्यावर data refresh करा"""
        try:
            if index == 0:
                self.filter_transactions()
            elif index == 1:
                self.load_due_data()
            elif index == 2:
                if hasattr(self, 'load_manual_credit_parties'):
                    self.load_manual_credit_parties()
            elif index == 3:
                if hasattr(self, 'load_income_data'):
                    self.load_income_data()
                if hasattr(self, 'load_expense_data'):
                    self.load_expense_data()
        except Exception as e:
            print(f"Accounts sub-tab refresh error: {e}")
    def create_transactions_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        filter_group = QGroupBox("🔍 व्यवहार शोधा")
        filter_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #2196F3;
                border-radius: 8px;
                background-color: white;
            }
            QGroupBox::title {
                color: #2196F3;
            }
        """)
        filter_layout = QGridLayout(filter_group)
        filter_layout.setSpacing(10)
        filter_layout.addWidget(QLabel("व्यवहार प्रकार:"), 0, 0)
        self.transaction_type_filter = QComboBox()
        self.transaction_type_filter.setMinimumHeight(35)
        self.transaction_type_filter.addItems([
            "सर्व व्यवहार",
            "विक्री",
            "खरेदी",
            "उधारी येणे",
            "उधारी देणे",
            "मॅन्युअल उधारी",
            "खर्च",
            "उत्पन्न"
        ])
        self.transaction_type_filter.setCurrentIndex(0)  # सर्व व्यवहार डीफॉल्ट
        self.transaction_type_filter.currentTextChanged.connect(self.filter_transactions)
        filter_layout.addWidget(self.transaction_type_filter, 0, 1)
        filter_layout.addWidget(QLabel("पासून:"), 1, 0)
        self.transaction_from_date = FocusDateEdit()
        self.transaction_from_date.setDate(QDate.currentDate().addDays(-30))
        self.transaction_from_date.setCalendarPopup(True)
        self.transaction_from_date.setMinimumHeight(35)
        filter_layout.addWidget(self.transaction_from_date, 1, 1)
        filter_layout.addWidget(QLabel("ते:"), 1, 2)
        self.transaction_to_date = FocusDateEdit()
        self.transaction_to_date.setDate(QDate.currentDate())
        self.transaction_to_date.setCalendarPopup(True)
        self.transaction_to_date.setMinimumHeight(35)
        filter_layout.addWidget(self.transaction_to_date, 1, 3)
        refresh_btn = QPushButton("🔄 रिफ्रेश")
        refresh_btn.setMinimumHeight(35)
        refresh_btn.setStyleSheet("background-color: #4CAF50;")
        refresh_btn.clicked.connect(self.load_accounts_data_new)
        filter_layout.addWidget(refresh_btn, 1, 4)
        search_btn = QPushButton("🔍 शोधा")
        search_btn.setMinimumHeight(35)
        search_btn.setStyleSheet("background-color: #2196F3;")
        search_btn.clicked.connect(self.filter_transactions)
        filter_layout.addWidget(search_btn, 1, 5)

        layout.addWidget(filter_group)
        self.transactions_table = ReadOnlyTableWidget()
        self.transactions_table.setColumnCount(9)  # नई column - print button
        self.transactions_table.setHorizontalHeaderLabels([
            "तारीख", "वेळ", "व्यवहार क्रमांक", "प्रकार", "पक्ष", "रक्कम", "पद्धत", "नोंद", "प्रिंट"
        ])
        self.transactions_table.horizontalHeader().setStretchLastSection(False)
        self.transactions_table.setColumnWidth(8, 80)  # Print button column
        self.transactions_table.setAlternatingRowColors(True)
        self.transactions_table.setSortingEnabled(True)
        self.transactions_table.cellClicked.connect(self.handle_transaction_cell_click)
        layout.addWidget(self.transactions_table)
        return widget
    def filter_transactions(self):
        """Filter transactions based on type and date range"""
        try:
            trans_type = self.transaction_type_filter.currentText()
            from_date = self.transaction_from_date.date().toString('yyyy-MM-dd')
            to_date = self.transaction_to_date.date().toString('yyyy-MM-dd')
            transactions = []

            # विक्री प्रकार - DB मध्ये जे types save होतात
            VIKRI_TYPES = ('विक्री रोख', 'विक्री उधारी', 'विक्री आंशिक उधारी')
            # खरेदी प्रकार
            KHAREDI_TYPES = ('खरेदी', 'खरेदी रोख', 'खरेदी उधारी')

            # ===== विक्री =====
            if trans_type in ("सर्व व्यवहार", "विक्री"):
                # Step A: transactions table मधून विक्री records
                vikri_rows = self.db.fetch_all("""
                    SELECT
                        t.transaction_date,
                        t.transaction_ref,
                        t.transaction_type,
                        COALESCE(p.name, 'वॉक-इन ग्राहक') as party_name,
                        t.amount,
                        COALESCE(t.payment_method, '') as payment_method,
                        COALESCE(t.notes, '') as notes,
                        'transaction' as source
                    FROM transactions t
                    LEFT JOIN parties p ON t.party_id = p.id
                    WHERE DATE(t.transaction_date) BETWEEN ? AND ?
                      AND t.transaction_type IN ('विक्री रोख', 'विक्री उधारी', 'विक्री आंशिक उधारी')
                """, [from_date, to_date])
                # transaction_ref (= invoice_no) track करा duplicate टाळण्यासाठी
                seen_invoices = set()
                for r in vikri_rows:
                    transactions.append(r)
                    if r[1]:
                        seen_invoices.add(r[1])

                # Step B: sales table मधून उर्वरित (transaction record नसलेल्या - जुने records)
                fallback_sales = self.db.fetch_all("""
                    SELECT
                        s.created_date as transaction_date,
                        s.invoice_no as transaction_ref,
                        CASE
                            WHEN s.balance_amount > 0 AND s.paid_amount > 0 THEN 'विक्री आंशिक उधारी'
                            WHEN s.balance_amount > 0 THEN 'विक्री उधारी'
                            ELSE 'विक्री रोख'
                        END as transaction_type,
                        COALESCE(p.name, 'वॉक-इन ग्राहक') as party_name,
                        s.grand_total as amount,
                        s.payment_mode as payment_method,
                        s.invoice_no as notes,
                        'sale_fallback' as source
                    FROM sales s
                    LEFT JOIN parties p ON s.customer_id = p.id
                    WHERE DATE(s.sales_date) BETWEEN ? AND ?
                """, [from_date, to_date])
                for r in fallback_sales:
                    if r[1] not in seen_invoices:
                        transactions.append(r)
                        seen_invoices.add(r[1])

            # ===== खरेदी =====
            if trans_type in ("सर्व व्यवहार", "खरेदी"):
                kharedi_rows = self.db.fetch_all("""
                    SELECT
                        t.transaction_date,
                        t.transaction_ref,
                        t.transaction_type,
                        COALESCE(p.name, '') as party_name,
                        t.amount,
                        COALESCE(t.payment_method, '') as payment_method,
                        COALESCE(t.notes, '') as notes,
                        'transaction' as source
                    FROM transactions t
                    LEFT JOIN parties p ON t.party_id = p.id
                    WHERE DATE(t.transaction_date) BETWEEN ? AND ?
                      AND t.transaction_type IN ('खरेदी', 'खरेदी रोख', 'खरेदी उधारी')
                """, [from_date, to_date])
                for r in kharedi_rows:
                    transactions.append(r)

            # ===== उधारी येणे (विक्री उधारी + आंशिक) =====
            if trans_type == "उधारी येणे":
                rows = self.db.fetch_all("""
                    SELECT
                        t.transaction_date,
                        t.transaction_ref,
                        t.transaction_type,
                        COALESCE(p.name, 'वॉक-इन ग्राहक') as party_name,
                        t.amount,
                        COALESCE(t.payment_method, '') as payment_method,
                        COALESCE(t.notes, '') as notes,
                        'transaction' as source
                    FROM transactions t
                    LEFT JOIN parties p ON t.party_id = p.id
                    WHERE DATE(t.transaction_date) BETWEEN ? AND ?
                      AND t.transaction_type IN ('विक्री उधारी', 'विक्री आंशिक उधारी')
                """, [from_date, to_date])
                for r in rows:
                    transactions.append(r)

            # ===== उधारी देणे (खरेदी उधारी + आंशिक) =====
            if trans_type == "उधारी देणे":
                rows = self.db.fetch_all("""
                    SELECT
                        t.transaction_date,
                        t.transaction_ref,
                        t.transaction_type,
                        COALESCE(p.name, '') as party_name,
                        t.amount,
                        COALESCE(t.payment_method, '') as payment_method,
                        COALESCE(t.notes, '') as notes,
                        'transaction' as source
                    FROM transactions t
                    LEFT JOIN parties p ON t.party_id = p.id
                    WHERE DATE(t.transaction_date) BETWEEN ? AND ?
                      AND t.transaction_type IN ('खरेदी', 'खरेदी उधारी', 'खरेदी रोख')
                """, [from_date, to_date])
                for r in rows:
                    transactions.append(r)

            # ===== मॅन्युअल उधारी =====
            if trans_type in ("सर्व व्यवहार", "मॅन्युअल उधारी"):
                rows = self.db.fetch_all("""
                    SELECT
                        t.transaction_date,
                        t.transaction_ref,
                        t.transaction_type,
                        COALESCE(p.name, '') as party_name,
                        t.amount,
                        COALESCE(t.payment_method, '') as payment_method,
                        COALESCE(t.notes, '') as notes,
                        'transaction' as source
                    FROM transactions t
                    LEFT JOIN parties p ON t.party_id = p.id
                    WHERE DATE(t.transaction_date) BETWEEN ? AND ?
                      AND t.transaction_type = 'मॅन्युअल उधारी'
                """, [from_date, to_date])
                for r in rows:
                    transactions.append(r)

            # ===== उधारी परतफेड (CPAY/PPAY) =====
            if trans_type == "सर्व व्यवहार":
                rows = self.db.fetch_all("""
                    SELECT
                        t.transaction_date,
                        t.transaction_ref,
                        t.transaction_type,
                        COALESCE(p.name, '') as party_name,
                        t.amount,
                        COALESCE(t.payment_method, '') as payment_method,
                        COALESCE(t.notes, '') as notes,
                        'transaction' as source
                    FROM transactions t
                    LEFT JOIN parties p ON t.party_id = p.id
                    WHERE DATE(t.transaction_date) BETWEEN ? AND ?
                      AND t.transaction_type NOT IN
                          ('विक्री रोख', 'विक्री उधारी', 'विक्री आंशिक उधारी',
                           'खरेदी', 'खरेदी रोख', 'खरेदी उधारी', 'मॅन्युअल उधारी')
                """, [from_date, to_date])
                for r in rows:
                    transactions.append(r)

            # ===== खर्च =====
            if trans_type in ("सर्व व्यवहार", "खर्च"):
                rows = self.db.fetch_all("""
                    SELECT
                        expense_date || ' 00:00:00' as transaction_date,
                        COALESCE(transaction_ref, '') as transaction_ref,
                        'खर्च' as transaction_type,
                        category as party_name,
                        amount,
                        payment_method,
                        COALESCE(notes, '') as notes,
                        'expense' as source
                    FROM expenses
                    WHERE DATE(expense_date) BETWEEN ? AND ?
                """, [from_date, to_date])
                for r in rows:
                    transactions.append(r)

            # ===== उत्पन्न =====
            if trans_type in ("सर्व व्यवहार", "उत्पन्न"):
                rows = self.db.fetch_all("""
                    SELECT
                        income_date || ' 00:00:00' as transaction_date,
                        COALESCE(transaction_ref, '') as transaction_ref,
                        'उत्पन्न' as transaction_type,
                        category as party_name,
                        amount,
                        payment_method,
                        COALESCE(notes, '') as notes,
                        'income' as source
                    FROM income
                    WHERE DATE(income_date) BETWEEN ? AND ?
                """, [from_date, to_date])
                for r in rows:
                    transactions.append(r)

            # Sort by date (newest first)
            transactions.sort(key=lambda x: x[0] if x[0] else '', reverse=True)

            # Table populate करा
            self.transactions_table.setRowCount(0)
            self.transactions_table.setRowCount(len(transactions))
            total_income = 0
            total_expense = 0

            VIKRI_DISPLAY = {"विक्री रोख", "विक्री उधारी", "विक्री आंशिक उधारी"}
            KHAREDI_DISPLAY = {"खरेदी", "खरेदी रोख", "खरेदी उधारी"}

            for i, trans in enumerate(transactions):
                date_time = trans[0].split(' ') if trans[0] else ['', '']
                self.transactions_table.setItem(i, 0, QTableWidgetItem(date_time[0] if date_time else ""))
                self.transactions_table.setItem(i, 1, QTableWidgetItem(date_time[1] if len(date_time) > 1 else ""))
                self.transactions_table.setItem(i, 2, QTableWidgetItem(trans[1] or ""))

                # प्रकार - color coding
                type_item = QTableWidgetItem(trans[2] or "")
                if trans[2] in VIKRI_DISPLAY or trans[2] == "उत्पन्न":
                    type_item.setForeground(QColor(0, 128, 0))       # हिरवा - उत्पन्न
                elif trans[2] in KHAREDI_DISPLAY or trans[2] == "खर्च":
                    type_item.setForeground(QColor(200, 0, 0))       # लाल - खर्च
                elif trans[2] == "मॅन्युअल उधारी":
                    type_item.setForeground(QColor(128, 0, 128))     # जांभळा
                else:
                    type_item.setForeground(QColor(0, 100, 200))     # निळा - परतफेड इ.
                self.transactions_table.setItem(i, 3, type_item)

                # पक्ष
                self.transactions_table.setItem(i, 4, QTableWidgetItem(trans[3] or ""))

                # रक्कम
                try:
                    amount_val = float(trans[4]) if trans[4] is not None else 0.0
                except (TypeError, ValueError):
                    amount_val = 0.0
                amount_item = QTableWidgetItem(f"₹ {abs(amount_val):.2f}")
                if trans[2] in VIKRI_DISPLAY or trans[2] == "उत्पन्न":
                    amount_item.setForeground(QColor(0, 128, 0))
                    total_income += abs(amount_val)
                elif trans[2] in KHAREDI_DISPLAY or trans[2] == "खर्च":
                    amount_item.setForeground(QColor(200, 0, 0))
                    total_expense += abs(amount_val)
                self.transactions_table.setItem(i, 5, amount_item)

                # पद्धत + नोंद
                self.transactions_table.setItem(i, 6, QTableWidgetItem(trans[5] or ""))
                self.transactions_table.setItem(i, 7, QTableWidgetItem(trans[6] or ""))

                # बिल प्रिंट बटन - फक्त विक्री व्यवहारांसाठी
                self.transactions_table.removeCellWidget(i, 8)
                if trans[2] in VIKRI_DISPLAY:
                    print_btn = QPushButton("🖨️")
                    print_btn.setMaximumWidth(50)
                    print_btn.setToolTip("बिल पुन्हा प्रिंट करा")
                    print_btn.setStyleSheet(
                        "background-color: #FF9800; color: white; border: none; "
                        "padding: 3px 6px; border-radius: 3px; font-size: 14px;"
                    )
                    print_btn.clicked.connect(lambda checked=False, r=i: self.print_bill_from_row(r))
                    self.transactions_table.setCellWidget(i, 8, print_btn)
                else:
                    self.transactions_table.setItem(i, 8, QTableWidgetItem(""))

            self.statusBar().showMessage(
                f"एकूण व्यवहार: {len(transactions)} | "
                f"विक्री/उत्पन्न: ₹ {total_income:.2f} | "
                f"खरेदी/खर्च: ₹ {total_expense:.2f} | "
                f"निव्वळ: ₹ {total_income - total_expense:.2f}"
            )
        except Exception as e:
            print(f"Error filtering transactions: {e}")
            import traceback
            traceback.print_exc()

    def handle_transaction_cell_click(self, row, column):
        """Transaction table मध्ये cell click handle करा"""
        pass  # Print button के लिए अलग handler है

    def print_bill_from_row(self, row):
        """Transactions table मधून बिल print करा - invoice_no = transaction_ref"""
        try:
            lang = getattr(self, 'current_language', 'mr')

            # Column 2 = व्यवहार क्रमांक = invoice_no (सुधारणा ४ नुसार दोन्ही एकच)
            trans_ref_item = self.transactions_table.item(row, 2)
            if not trans_ref_item or not trans_ref_item.text().strip():
                QMessageBox.warning(self, get_text('error', lang), "व्यवहार क्रमांक मिळाला नाही")
                return

            invoice_no = trans_ref_item.text().strip()

            try:
                # थेट invoice_no ने sales lookup करा
                sales_record = self.db.fetch_one(
                    """SELECT s.id, s.invoice_no, s.customer_id, s.sales_date, s.subtotal, s.gst_total,
                              s.discount, s.discount_type, s.grand_total, s.paid_amount, s.balance_amount,
                              s.payment_status, s.payment_mode, s.notes, s.created_date,
                              COALESCE(p.name, 'वॉक-इन ग्राहक') as customer_name
                       FROM sales s
                       LEFT JOIN parties p ON s.customer_id = p.id
                       WHERE s.invoice_no = ?""",
                    (invoice_no,)
                )

                # जर invoice_no ने नाही मिळाले तर reference_no ने try करा (जुने records)
                if not sales_record:
                    trans_record = self.db.fetch_one(
                        "SELECT reference_no FROM transactions WHERE transaction_ref = ? LIMIT 1",
                        (invoice_no,)
                    )
                    if trans_record and trans_record[0]:
                        sales_record = self.db.fetch_one(
                            """SELECT s.id, s.invoice_no, s.customer_id, s.sales_date, s.subtotal, s.gst_total,
                                      s.discount, s.discount_type, s.grand_total, s.paid_amount, s.balance_amount,
                                      s.payment_status, s.payment_mode, s.notes, s.created_date,
                                      COALESCE(p.name, 'वॉक-इन ग्राहक') as customer_name
                               FROM sales s
                               LEFT JOIN parties p ON s.customer_id = p.id
                               WHERE s.invoice_no = ?""",
                            (trans_record[0],)
                        )

                if not sales_record:
                    QMessageBox.warning(self, get_text('error', lang),
                        f"विक्री सापडली नाही: {invoice_no}")
                    return

                sale_id = sales_record[0]

                # Sales items fetch करा
                sale_items = self.db.fetch_all(
                    """SELECT si.id, si.sales_id, si.product_id, si.quantity,
                              si.selling_price, si.gst_rate, si.total,
                              COALESCE(p.product_name, 'Unknown Product') as product_name
                       FROM sales_items si
                       LEFT JOIN products p ON si.product_id = p.id
                       WHERE si.sales_id = ?""",
                    (sale_id,)
                )

                settings = self.db.fetch_one("SELECT * FROM settings WHERE id = 1")
                if not settings:
                    QMessageBox.warning(self, get_text('error', lang), "दुकान माहिती मिळाली नाही")
                    return

                bill_dialog = ThermalBillPreviewDialog(self, sales_record, sale_items, settings, language=lang)
                if bill_dialog.exec() == QDialog.DialogCode.Accepted:
                    self.print_bill_to_printer(sales_record, sale_items, settings)
                    QMessageBox.information(self, get_text('success', lang),
                        "बिल प्रिंटरला पाठवले" if lang == 'mr' else "Bill sent to printer")

            except Exception as e:
                import traceback
                traceback.print_exc()
                QMessageBox.critical(self, get_text('error', lang), f"डेटाबेस त्रुटी: {str(e)}")

        except Exception as e:
            lang = getattr(self, 'current_language', 'mr')
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, get_text('error', lang), f"त्रुटी: {str(e)}")

    def print_transaction_bill(self):
        """Button से print bill करने के लिए (backward compatibility)"""
        selected_row = self.transactions_table.currentRow()
        if selected_row >= 0:
            self.print_bill_from_row(selected_row)
        else:
            lang = getattr(self, 'current_language', 'mr')
            QMessageBox.warning(self, get_text('error', lang),
                              get_text('select_transaction', lang))

    def print_bill_to_printer(self, sales_data, items, settings):
        """बिल प्रिंटरला भेजा"""
        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)

            dialog = QPrintDialog(printer)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            from PySide6.QtGui import QPainter, QFont as QtFont
            painter = QPainter()

            if not painter.begin(printer):
                lang = getattr(self, 'current_language', 'mr')
                QMessageBox.warning(self, get_text('error', lang), "प्रिंटर सुरु करता आला नाही")
                return

            # Print content
            y = 20
            painter.setFont(QtFont("Arial", 12, QtFont.Weight.Bold))
            painter.drawText(20, y, "बिल")
            y += 40

            painter.setFont(QtFont("Arial", 10))
            if settings:
                painter.drawText(20, y, f"दुकान: {settings[1] or ''}")
                y += 20
                painter.drawText(20, y, f"पत्ता: {settings[2] or ''}")
                y += 20

            painter.drawText(20, y, f"तारीख: {sales_data[1] or ''}")
            y += 20
            painter.drawText(20, y, f"बिल नंबर: {sales_data[2] or ''}")
            y += 40

            # Items
            painter.drawText(20, y, "वस्तू")
            y += 20
            for item in items:
                item_line = f"{item[1]} x {item[2]} = {item[5]}"
                painter.drawText(20, y, item_line)
                y += 20

            y += 20
            painter.drawText(20, y, f"एकूण: ₹ {sales_data[4] or 0}")

            painter.end()

        except Exception as e:
            lang = getattr(self, 'current_language', 'mr')
            print(f"Printer error: {e}")
            QMessageBox.critical(self, get_text('error', lang),
                               f"प्रिंटिंग त्रुटी: {str(e)}")

    def create_credit_transactions_tab(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(10)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(5, 5, 5, 5)
        customer_group = QGroupBox("👥 ग्राहक उधारी (येणे)")
        customer_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                background-color: white;
            }
            QGroupBox::title {
                color: #4CAF50;
            }
        """)
        customer_layout = QVBoxLayout(customer_group)
        customer_search_layout = QHBoxLayout()
        self.customer_due_search = FocusLineEdit()
        self.customer_due_search.setPlaceholderText("🔍 ग्राहक शोधा...")
        self.customer_due_search.setMinimumHeight(35)
        self.customer_due_search.textChanged.connect(self.filter_customer_dues)
        customer_search_layout.addWidget(self.customer_due_search)
        customer_date_layout = QHBoxLayout()
        self.customer_due_from = FocusDateEdit()
        self.customer_due_from.setDate(QDate.currentDate().addDays(-30))
        self.customer_due_from.setCalendarPopup(True)
        self.customer_due_from.setMinimumHeight(35)
        customer_date_layout.addWidget(QLabel("पासून:"))
        customer_date_layout.addWidget(self.customer_due_from)
        self.customer_due_to = FocusDateEdit()
        self.customer_due_to.setDate(QDate.currentDate())
        self.customer_due_to.setCalendarPopup(True)
        self.customer_due_to.setMinimumHeight(35)
        customer_date_layout.addWidget(QLabel("ते:"))
        customer_date_layout.addWidget(self.customer_due_to)
        customer_search_btn = QPushButton("🔍 शोधा")
        customer_search_btn.setMinimumHeight(35)
        customer_search_btn.setStyleSheet("background-color: #4CAF50;")
        customer_search_btn.clicked.connect(self.filter_customer_dues)
        customer_date_layout.addWidget(customer_search_btn)
        customer_date_layout.addStretch()
        customer_layout.addLayout(customer_search_layout)
        customer_layout.addLayout(customer_date_layout)
        self.customer_due_table = ReadOnlyTableWidget()
        self.customer_due_table.setColumnCount(5)
        self.customer_due_table.setHorizontalHeaderLabels([
            "नाव", "एकूण उधारी", "मागील जमा", "बाकी", "स्थिती"
        ])
        self.customer_due_table.horizontalHeader().setStretchLastSection(True)
        self.customer_due_table.setAlternatingRowColors(True)
        self.customer_due_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.customer_due_table.doubleClicked.connect(lambda: self.open_due_payment_dialog('Customer'))
        customer_layout.addWidget(self.customer_due_table)
        left_layout.addWidget(customer_group)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        supplier_group = QGroupBox("🏭 पुरवठादार उधारी (देणे)")
        supplier_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #f44336;
                border-radius: 8px;
                background-color: white;
            }
            QGroupBox::title {
                color: #f44336;
            }
        """)
        supplier_layout = QVBoxLayout(supplier_group)
        supplier_search_layout = QHBoxLayout()
        self.supplier_due_search = FocusLineEdit()
        self.supplier_due_search.setPlaceholderText("🔍 पुरवठादार शोधा...")
        self.supplier_due_search.setMinimumHeight(35)
        self.supplier_due_search.textChanged.connect(self.filter_supplier_dues)
        supplier_search_layout.addWidget(self.supplier_due_search)
        supplier_date_layout = QHBoxLayout()
        self.supplier_due_from = FocusDateEdit()
        self.supplier_due_from.setDate(QDate.currentDate().addDays(-30))
        self.supplier_due_from.setCalendarPopup(True)
        self.supplier_due_from.setMinimumHeight(35)
        supplier_date_layout.addWidget(QLabel("पासून:"))
        supplier_date_layout.addWidget(self.supplier_due_from)
        self.supplier_due_to = FocusDateEdit()
        self.supplier_due_to.setDate(QDate.currentDate())
        self.supplier_due_to.setCalendarPopup(True)
        self.supplier_due_to.setMinimumHeight(35)
        supplier_date_layout.addWidget(QLabel("ते:"))
        supplier_date_layout.addWidget(self.supplier_due_to)
        supplier_search_btn = QPushButton("🔍 शोधा")
        supplier_search_btn.setMinimumHeight(35)
        supplier_search_btn.setStyleSheet("background-color: #f44336;")
        supplier_search_btn.clicked.connect(self.filter_supplier_dues)
        supplier_date_layout.addWidget(supplier_search_btn)
        supplier_date_layout.addStretch()
        supplier_layout.addLayout(supplier_search_layout)
        supplier_layout.addLayout(supplier_date_layout)
        self.supplier_due_table = ReadOnlyTableWidget()
        self.supplier_due_table.setColumnCount(5)
        self.supplier_due_table.setHorizontalHeaderLabels([
            "नाव", "एकूण उधारी", "मागील जमा", "बाकी", "स्थिती"
        ])
        self.supplier_due_table.horizontalHeader().setStretchLastSection(True)
        self.supplier_due_table.setAlternatingRowColors(True)
        self.supplier_due_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.supplier_due_table.doubleClicked.connect(lambda: self.open_due_payment_dialog('Supplier'))
        supplier_layout.addWidget(self.supplier_due_table)
        right_layout.addWidget(supplier_group)
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([600, 600])
        layout.addWidget(splitter)
        self.load_due_data()
        return widget
    def load_due_data(self):
        """Load due data for customers and suppliers"""
        try:
            customers = self.db.fetch_all('''
                SELECT
                    p.id,
                    p.name,
                    COALESCE(p.current_balance, 0) as total_due,
                    COALESCE((
                        SELECT SUM(amount) FROM transactions
                        WHERE party_id = p.id AND transaction_type = 'विक्री' AND amount < 0
                    ), 0) as previous_paid,
                    COALESCE(p.credit_limit, 0) as credit_limit
                FROM parties p
                WHERE p.party_type = 'Customer' AND p.current_balance > 0
                ORDER BY p.current_balance DESC
            ''')
            self.customer_due_table.setRowCount(len(customers))
            for i, cust in enumerate(customers):
                self.customer_due_table.setItem(i, 0, QTableWidgetItem(cust[1] or ""))
                self.customer_due_table.setItem(i, 1, QTableWidgetItem(f"₹ {cust[2]:.2f}"))
                self.customer_due_table.setItem(i, 2, QTableWidgetItem(f"₹ {abs(cust[3]):.2f}"))
                balance = cust[2] - abs(cust[3])
                balance_item = QTableWidgetItem(f"₹ {balance:.2f}")
                if balance > cust[4]:
                    balance_item.setForeground(QColor(255, 0, 0))  # Red
                    self.customer_due_table.setItem(i, 4, QTableWidgetItem("⚠️ लिमिट ओलांडली"))
                else:
                    self.customer_due_table.setItem(i, 4, QTableWidgetItem("✓ सामान्य"))
                self.customer_due_table.setItem(i, 3, balance_item)
            suppliers = self.db.fetch_all('''
                SELECT
                    p.id,
                    p.name,
                    COALESCE(p.current_balance, 0) as total_due,
                    COALESCE((
                        SELECT SUM(amount) FROM transactions
                        WHERE party_id = p.id AND transaction_type = 'खरेदी' AND amount < 0
                    ), 0) as previous_paid,
                    COALESCE(p.credit_limit, 0) as credit_limit
                FROM parties p
                WHERE p.party_type = 'Supplier' AND p.current_balance > 0
                ORDER BY p.current_balance DESC
            ''')
            self.supplier_due_table.setRowCount(len(suppliers))
            for i, sup in enumerate(suppliers):
                self.supplier_due_table.setItem(i, 0, QTableWidgetItem(sup[1] or ""))
                self.supplier_due_table.setItem(i, 1, QTableWidgetItem(f"₹ {sup[2]:.2f}"))
                self.supplier_due_table.setItem(i, 2, QTableWidgetItem(f"₹ {abs(sup[3]):.2f}"))
                balance = sup[2] - abs(sup[3])
                balance_item = QTableWidgetItem(f"₹ {balance:.2f}")
                if balance > sup[4]:
                    balance_item.setForeground(QColor(255, 0, 0))  # Red
                    self.supplier_due_table.setItem(i, 4, QTableWidgetItem("⚠️ लिमिट ओलांडली"))
                else:
                    self.supplier_due_table.setItem(i, 4, QTableWidgetItem("✓ सामान्य"))
                self.supplier_due_table.setItem(i, 3, balance_item)
        except Exception as e:
            print(f"Error loading due data: {e}")
    def filter_customer_dues(self):
        """Filter customer dues based on search and date range"""
        try:
            search_text = self.customer_due_search.text()
            from_date = self.customer_due_from.date().toString('yyyy-MM-dd')
            to_date = self.customer_due_to.date().toString('yyyy-MM-dd')
            query = '''
                SELECT
                    p.id,
                    p.name,
                    COALESCE(p.current_balance, 0) as total_due,
                    COALESCE((
                        SELECT SUM(amount) FROM transactions
                        WHERE party_id = p.id AND transaction_type = 'विक्री'
                        AND amount < 0 AND DATE(transaction_date) BETWEEN ? AND ?
                    ), 0) as previous_paid,
                    COALESCE(p.credit_limit, 0) as credit_limit
                FROM parties p
                WHERE p.party_type = 'Customer' AND p.current_balance > 0
            '''
            params = [from_date, to_date]
            if search_text:
                query += " AND p.name LIKE ?"
                params.append(f'%{search_text}%')
            query += " ORDER BY p.current_balance DESC"
            customers = self.db.fetch_all(query, params)
            self.customer_due_table.setRowCount(len(customers))
            for i, cust in enumerate(customers):
                self.customer_due_table.setItem(i, 0, QTableWidgetItem(cust[1] or ""))
                self.customer_due_table.setItem(i, 1, QTableWidgetItem(f"₹ {cust[2]:.2f}"))
                self.customer_due_table.setItem(i, 2, QTableWidgetItem(f"₹ {abs(cust[3]):.2f}"))
                balance = cust[2] - abs(cust[3])
                balance_item = QTableWidgetItem(f"₹ {balance:.2f}")
                if balance > cust[4]:
                    balance_item.setForeground(QColor(255, 0, 0))
                    self.customer_due_table.setItem(i, 4, QTableWidgetItem("⚠️ लिमिट ओलांडली"))
                else:
                    self.customer_due_table.setItem(i, 4, QTableWidgetItem("✓ सामान्य"))
                self.customer_due_table.setItem(i, 3, balance_item)
        except Exception as e:
            print(f"Error filtering customer dues: {e}")
    def filter_supplier_dues(self):
        """Filter supplier dues based on search and date range"""
        try:
            search_text = self.supplier_due_search.text()
            from_date = self.supplier_due_from.date().toString('yyyy-MM-dd')
            to_date = self.supplier_due_to.date().toString('yyyy-MM-dd')
            query = '''
                SELECT
                    p.id,
                    p.name,
                    COALESCE(p.current_balance, 0) as total_due,
                    COALESCE((
                        SELECT SUM(amount) FROM transactions
                        WHERE party_id = p.id AND transaction_type = 'खरेदी'
                        AND amount < 0 AND DATE(transaction_date) BETWEEN ? AND ?
                    ), 0) as previous_paid,
                    COALESCE(p.credit_limit, 0) as credit_limit
                FROM parties p
                WHERE p.party_type = 'Supplier' AND p.current_balance > 0
            '''
            params = [from_date, to_date]
            if search_text:
                query += " AND p.name LIKE ?"
                params.append(f'%{search_text}%')
            query += " ORDER BY p.current_balance DESC"
            suppliers = self.db.fetch_all(query, params)
            self.supplier_due_table.setRowCount(len(suppliers))
            for i, sup in enumerate(suppliers):
                self.supplier_due_table.setItem(i, 0, QTableWidgetItem(sup[1] or ""))
                self.supplier_due_table.setItem(i, 1, QTableWidgetItem(f"₹ {sup[2]:.2f}"))
                self.supplier_due_table.setItem(i, 2, QTableWidgetItem(f"₹ {abs(sup[3]):.2f}"))
                balance = sup[2] - abs(sup[3])
                balance_item = QTableWidgetItem(f"₹ {balance:.2f}")
                if balance > sup[4]:
                    balance_item.setForeground(QColor(255, 0, 0))
                    self.supplier_due_table.setItem(i, 4, QTableWidgetItem("⚠️ लिमिट ओलांडली"))
                else:
                    self.supplier_due_table.setItem(i, 4, QTableWidgetItem("✓ सामान्य"))
                self.supplier_due_table.setItem(i, 3, balance_item)
        except Exception as e:
            print(f"Error filtering supplier dues: {e}")
    def open_due_payment_dialog(self, party_type):
        """Open dialog for due payment"""
        try:
            table = self.customer_due_table if party_type == 'Customer' else self.supplier_due_table
            current_row = table.currentRow()
            if current_row < 0:
                return
            party_name = table.item(current_row, 0).text()
            total_due = float(table.item(current_row, 1).text().replace('₹ ', ''))
            previous_paid = float(table.item(current_row, 2).text().replace('₹ ', ''))
            balance = float(table.item(current_row, 3).text().replace('₹ ', ''))
            if party_type == 'Customer':
                party = self.db.fetch_one("SELECT id FROM parties WHERE name = ? AND party_type = 'Customer'", (party_name,))
            else:
                party = self.db.fetch_one("SELECT id FROM parties WHERE name = ? AND party_type = 'Supplier'", (party_name,))
            if not party:
                return
            dialog = QDialog(self)
            dialog.setWindowTitle(f"उधारी जमा - {party_name}")
            dialog.setGeometry(400, 300, 400, 300)
            dialog.setStyleSheet("""
                QDialog {
                    background-color: white;
                }
                QLineEdit, QDoubleSpinBox, QComboBox {
                    padding: 8px;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    min-height: 20px;
                }
            """)
            layout = QFormLayout(dialog)
            layout.setVerticalSpacing(15)
            layout.addRow("नाव:", QLabel(party_name))
            layout.addRow("एकूण उधारी:", QLabel(f"₹ {total_due:.2f}"))
            layout.addRow("मागील जमा:", QLabel(f"₹ {previous_paid:.2f}"))
            layout.addRow("बाकी:", QLabel(f"₹ {balance:.2f}"))
            amount = NumberLineEdit()
            amount.setRange(0, balance)
            amount.setPrefix("₹ ")
            amount.setValue(balance)
            amount.setMinimumHeight(35)
            layout.addRow("जमा रक्कम:", amount)
            method = QComboBox()
            method.setMinimumHeight(35)
            method.addItems(["रोख", "कार्ड", "UPI", "बँक ट्रान्सफर"])
            layout.addRow("पद्धत:", method)
            notes = FocusLineEdit()
            notes.setMinimumHeight(35)
            notes.setPlaceholderText("नोंदी")
            layout.addRow("नोंद:", notes)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(lambda: self.save_due_payment(dialog, party[0], party_name,
                amount.value(), method.currentText(), notes.text(), party_type))
            buttons.rejected.connect(dialog.reject)
            layout.addRow(buttons)
            center_dialog(dialog)
            dialog.exec()
        except Exception as e:
            show_warning(self, "त्रुटी", f"उधारी जमा डायलॉग उघडताना त्रुटी: {str(e)}")
    def save_due_payment(self, dialog, party_id, party_name, amount, method, notes, party_type):
        """Save due payment"""
        try:
            if amount <= 0:
                QMessageBox.warning(dialog, "सावधान", "कृपया वैध रक्कम एंटर करा")
                return
            self.db.execute_query('''
                UPDATE parties SET
                    current_balance = current_balance - ?,
                    updated_date = ?
                WHERE id = ?
            ''', (amount, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), party_id))
            trans_ref = self.generate_transaction_ref('CPAY' if party_type == 'Customer' else 'PPAY')
            self.db.execute_query('''
                INSERT INTO transactions (transaction_date, party_id, transaction_type, transaction_ref,
                                        amount, payment_method, notes, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                party_id,
                'उधारी जमा',
                trans_ref,
                -amount,
                method,
                notes,
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            QMessageBox.information(dialog, "यश", f"₹ {amount:.2f} यशस्वीरीत्या जमा केले")
            dialog.accept()
            self.load_due_data()
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"उधारी जमा करताना त्रुटी: {str(e)}")
    def create_manual_credit_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        filter_group = QGroupBox("🔍 शोध आणि फिल्टर")
        filter_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #FF9800;
                border-radius: 8px;
                background-color: white;
                padding-top: 12px;
                margin-top: 8px;
            }
            QGroupBox::title {
                color: #FF9800;
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
            }
        """)
        filter_layout = QGridLayout(filter_group)
        filter_layout.setContentsMargins(12, 14, 12, 12)
        filter_layout.setHorizontalSpacing(10)
        filter_layout.setVerticalSpacing(6)
        type_label = QLabel("प्रकार:")
        type_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        type_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        filter_layout.addWidget(type_label, 0, 0)
        self.manual_credit_type = QComboBox()
        self.manual_credit_type.setMinimumHeight(36)
        self.manual_credit_type.setMinimumWidth(130)
        self.manual_credit_type.addItems(["ग्राहक", "पुरवठादार"])
        self.manual_credit_type.currentTextChanged.connect(self.load_manual_credit_parties)
        filter_layout.addWidget(self.manual_credit_type, 0, 1)
        party_label = QLabel("पक्ष:")
        party_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        party_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        filter_layout.addWidget(party_label, 0, 2)
        self.manual_credit_party = QComboBox()
        self.manual_credit_party.setMinimumHeight(36)
        self.manual_credit_party.setMinimumWidth(320)   # मोठा आकार
        self.manual_credit_party.setMaximumWidth(500)
        self.manual_credit_party.setEditable(True)
        self.manual_credit_party.setInsertPolicy(QComboBox.NoInsert)
        self.manual_credit_party.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        filter_layout.addWidget(self.manual_credit_party, 0, 3)
        refresh_btn = QPushButton("🔄 रिफ्रेश")
        refresh_btn.setMinimumHeight(36)
        refresh_btn.setMinimumWidth(100)
        refresh_btn.setStyleSheet("""
            QPushButton {background-color: #4CAF50; color: white; border: none;
                border-radius: 5px; font-size: 12px; font-weight: bold; padding: 6px 14px;}
            QPushButton:hover {background-color: #388E3C;}
        """)
        refresh_btn.clicked.connect(self.load_manual_credit_parties)
        filter_layout.addWidget(refresh_btn, 0, 4)
        filter_layout.setColumnStretch(0, 0)
        filter_layout.setColumnStretch(1, 1)
        filter_layout.setColumnStretch(2, 0)
        filter_layout.setColumnStretch(3, 3)
        filter_layout.setColumnStretch(4, 0)
        layout.addWidget(filter_group)
        self.manual_credit_table = ReadOnlyTableWidget()
        self.manual_credit_table.setColumnCount(4)
        self.manual_credit_table.setHorizontalHeaderLabels([
            "नाव", "सध्याची उधारी", "क्रेडिट लिमिट", "स्थिती"
        ])
        self.manual_credit_table.horizontalHeader().setStretchLastSection(True)
        self.manual_credit_table.setAlternatingRowColors(True)
        self.manual_credit_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.manual_credit_table.doubleClicked.connect(self.open_manual_credit_dialog)
        layout.addWidget(self.manual_credit_table)
        self.load_manual_credit_parties()
        return widget
    def load_manual_credit_parties(self):
        """Load parties for manual credit"""
        try:
            party_type = self.manual_credit_type.currentText()
            db_type = 'Customer' if party_type == 'ग्राहक' else 'Supplier'
            parties = self.db.fetch_all('''
                SELECT name, current_balance, COALESCE(credit_limit, 0)
                FROM parties
                WHERE party_type = ?
                ORDER BY name
            ''', (db_type,))
            self.manual_credit_party.clear()
            self.manual_credit_party.addItem("", None)
            for party in parties:
                self.manual_credit_party.addItem(party[0])
            self.manual_credit_table.setRowCount(len(parties))
            for i, party in enumerate(parties):
                self.manual_credit_table.setItem(i, 0, QTableWidgetItem(party[0] or ""))
                self.manual_credit_table.setItem(i, 1, QTableWidgetItem(f"₹ {party[1] or 0:.2f}"))
                self.manual_credit_table.setItem(i, 2, QTableWidgetItem(f"₹ {party[2] or 0:.2f}"))
                status = "सामान्य"
                if party[1] and party[2] and party[1] > party[2]:
                    status = "⚠️ लिमिट ओलांडली"
                self.manual_credit_table.setItem(i, 3, QTableWidgetItem(status))
        except Exception as e:
            print(f"Error loading manual credit parties: {e}")
    def open_manual_credit_dialog(self):
        """Open dialog for manual credit addition"""
        try:
            current_row = self.manual_credit_table.currentRow()
            if current_row < 0:
                return
            party_name = self.manual_credit_table.item(current_row, 0).text()
            current_due = float(self.manual_credit_table.item(current_row, 1).text().replace('₹ ', ''))
            credit_limit = float(self.manual_credit_table.item(current_row, 2).text().replace('₹ ', ''))
            party_type = self.manual_credit_type.currentText()
            db_type = 'Customer' if party_type == 'ग्राहक' else 'Supplier'
            party = self.db.fetch_one("SELECT id FROM parties WHERE name = ? AND party_type = ?", (party_name, db_type))
            if not party:
                return
            dialog = QDialog(self)
            dialog.setWindowTitle(f"मॅन्युअल उधारी - {party_name}")
            dialog.setGeometry(400, 300, 400, 350)
            dialog.setStyleSheet("""
                QDialog {
                    background-color: white;
                }
                QLineEdit, QDoubleSpinBox, QComboBox {
                    padding: 8px;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    min-height: 20px;
                }
            """)
            layout = QFormLayout(dialog)
            layout.setVerticalSpacing(15)
            layout.addRow("नाव:", QLabel(party_name))
            layout.addRow("सध्याची उधारी:", QLabel(f"₹ {current_due:.2f}"))
            layout.addRow("क्रेडिट लिमिट:", QLabel(f"₹ {credit_limit:.2f}"))
            new_credit = NumberLineEdit()
            new_credit.setRange(0, 999999)
            new_credit.setPrefix("₹ ")
            new_credit.setMinimumHeight(35)
            layout.addRow("नवी उधारी रक्कम:", new_credit)
            total_layout = QHBoxLayout()
            total_layout.addWidget(QLabel("एकूण उधारी (नंतर):"))
            self.manual_credit_total = QLabel("₹ 0.00")
            self.manual_credit_total.setStyleSheet("""
                font-size: 16px;
                font-weight: bold;
                color: #f44336;
                padding: 8px;
                background-color: #ffebee;
                border-radius: 5px;
            """)
            total_layout.addWidget(self.manual_credit_total)
            total_layout.addStretch()
            layout.addRow("", total_layout)
            def update_total():
                new_amount = new_credit.value()
                total = current_due + new_amount
                self.manual_credit_total.setText(f"₹ {total:.2f}")
                if total > credit_limit:
                    self.manual_credit_total.setStyleSheet("""
                        font-size: 16px;
                        font-weight: bold;
                        color: #f44336;
                        padding: 8px;
                        background-color: #ffebee;
                        border-radius: 5px;
                        border: 2px solid #f44336;
                    """)
                else:
                    self.manual_credit_total.setStyleSheet("""
                        font-size: 16px;
                        font-weight: bold;
                        color: #4CAF50;
                        padding: 8px;
                        background-color: #e8f5e8;
                        border-radius: 5px;
                    """)
            new_credit.valueChanged.connect(update_total)
            update_total()
            method = QComboBox()
            method.setMinimumHeight(35)
            method.addItems(["रोख", "कार्ड", "UPI", "बँक ट्रान्सफर"])
            layout.addRow("पद्धत:", method)
            notes = FocusLineEdit()
            notes.setMinimumHeight(35)
            notes.setPlaceholderText("नोंदी")
            layout.addRow("नोंद:", notes)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(lambda: self.save_manual_credit(dialog, party[0], party_name,
                new_credit.value(), method.currentText(), notes.text(), db_type, current_due, credit_limit))
            buttons.rejected.connect(dialog.reject)
            layout.addRow(buttons)
            center_dialog(dialog)
            dialog.exec()
        except Exception as e:
            show_warning(self, "त्रुटी", f"मॅन्युअल उधारी डायलॉग उघडताना त्रुटी: {str(e)}")
    def save_manual_credit(self, dialog, party_id, party_name, amount, method, notes, party_type, current_due, credit_limit):
        """Save manual credit"""
        try:
            if amount <= 0:
                QMessageBox.warning(dialog, "सावधान", "कृपया वैध रक्कम एंटर करा")
                return
            new_total = current_due + amount
            if new_total > credit_limit and credit_limit > 0:
                reply = QMessageBox.question(dialog, "चेतावणी",
                    f"ही रक्कम क्रेडिट लिमिट (₹ {credit_limit:.2f}) ओलांडेल. तरीही सुरू ठेवायचे का?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if reply == QMessageBox.StandardButton.No:
                    return
            self.db.execute_query('''
                UPDATE parties SET
                    current_balance = current_balance + ?,
                    updated_date = ?
                WHERE id = ?
            ''', (amount, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), party_id))
            trans_ref = self.generate_transaction_ref('MAN')
            self.db.execute_query('''
                INSERT INTO transactions (transaction_date, party_id, transaction_type, transaction_ref,
                                        amount, payment_method, notes, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                party_id,
                'मॅन्युअल उधारी',
                trans_ref,
                amount,
                method,
                notes,
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            QMessageBox.information(dialog, "यश", f"₹ {amount:.2f} यशस्वीरीत्या उधारी म्हणून जोडले")
            dialog.accept()
            self.load_manual_credit_parties()
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"मॅन्युअल उधारी जोडताना त्रुटी: {str(e)}")
    def create_income_expense_tab(self):
        """ 📊 खर्च-उत्पन्न टॅब - उभे दोन समान भाग (डावीकडे उत्पन्न, उजवीकडे खर्च) """
        widget = QWidget()
        main_layout = QVBoxLayout(widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        h_layout = QHBoxLayout()
        h_layout.setSpacing(15)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        income_group = QGroupBox("💰 उत्पन्न")
        income_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #4CAF50;
            }
        """)
        income_layout = QVBoxLayout(income_group)
        income_layout.setSpacing(10)
        income_top_panel = QHBoxLayout()
        add_income_btn = QPushButton("➕ उत्पन्न जोडा")
        add_income_btn.setMinimumHeight(35)
        add_income_btn.setMaximumWidth(180)
        add_income_btn.setStyleSheet("background-color: #4CAF50; font-size: 13px; font-weight: bold;")
        add_income_btn.clicked.connect(self.add_income_dialog)
        income_top_panel.addWidget(add_income_btn)
        income_top_panel.addStretch()
        income_layout.addLayout(income_top_panel)
        income_filter_layout = QHBoxLayout()
        income_filter_layout.addWidget(QLabel("पासून:"))
        self.income_from_date = FocusDateEdit()
        self.income_from_date.setDate(QDate.currentDate().addDays(-30))
        self.income_from_date.setCalendarPopup(True)
        self.income_from_date.setMinimumHeight(32)
        income_filter_layout.addWidget(self.income_from_date)
        income_filter_layout.addWidget(QLabel("ते:"))
        self.income_to_date = FocusDateEdit()
        self.income_to_date.setDate(QDate.currentDate())
        self.income_to_date.setCalendarPopup(True)
        self.income_to_date.setMinimumHeight(32)
        income_filter_layout.addWidget(self.income_to_date)
        income_search_btn = QPushButton("🔍 शोधा")
        income_search_btn.setMinimumHeight(32)
        income_search_btn.setMinimumWidth(80)
        income_search_btn.setStyleSheet("background-color: #4CAF50; font-size: 12px;")
        income_search_btn.clicked.connect(self.load_income_data)
        income_filter_layout.addWidget(income_search_btn)
        income_filter_layout.addStretch()
        income_layout.addLayout(income_filter_layout)
        self.income_table = ReadOnlyTableWidget()
        self.income_table.setColumnCount(5)
        self.income_table.setHorizontalHeaderLabels(["तारीख", "श्रेणी", "रक्कम", "पद्धत", "नोंद"])
        self.income_table.horizontalHeader().setStretchLastSection(True)
        self.income_table.setAlternatingRowColors(True)
        income_layout.addWidget(self.income_table)
        income_total_layout = QHBoxLayout()
        income_total_layout.addStretch()
        income_total_layout.addWidget(QLabel("एकूण उत्पन्न:"))
        self.income_total_label = QLabel("₹ 0.00")
        self.income_total_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #4CAF50; padding-right: 10px;")
        income_total_layout.addWidget(self.income_total_label)
        income_layout.addLayout(income_total_layout)
        left_layout.addWidget(income_group)
        h_layout.addWidget(left_widget, 1)  # 1 = समान जागा वाटून घे
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)
        expense_group = QGroupBox("📉 खर्च")
        expense_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #f44336;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #f44336;
            }
        """)
        expense_layout = QVBoxLayout(expense_group)
        expense_layout.setSpacing(10)
        expense_top_panel = QHBoxLayout()
        add_expense_btn = QPushButton("➕ खर्च जोडा")
        add_expense_btn.setMinimumHeight(35)
        add_expense_btn.setMaximumWidth(180)
        add_expense_btn.setStyleSheet("background-color: #f44336; font-size: 13px; font-weight: bold;")
        add_expense_btn.clicked.connect(self.add_expense_dialog)
        expense_top_panel.addWidget(add_expense_btn)
        expense_top_panel.addStretch()
        expense_layout.addLayout(expense_top_panel)
        expense_filter_layout = QHBoxLayout()
        expense_filter_layout.addWidget(QLabel("पासून:"))
        self.expense_from_date = FocusDateEdit()
        self.expense_from_date.setDate(QDate.currentDate().addDays(-30))
        self.expense_from_date.setCalendarPopup(True)
        self.expense_from_date.setMinimumHeight(32)
        expense_filter_layout.addWidget(self.expense_from_date)
        expense_filter_layout.addWidget(QLabel("ते:"))
        self.expense_to_date = FocusDateEdit()
        self.expense_to_date.setDate(QDate.currentDate())
        self.expense_to_date.setCalendarPopup(True)
        self.expense_to_date.setMinimumHeight(32)
        expense_filter_layout.addWidget(self.expense_to_date)
        expense_search_btn = QPushButton("🔍 शोधा")
        expense_search_btn.setMinimumHeight(32)
        expense_search_btn.setMinimumWidth(80)
        expense_search_btn.setStyleSheet("background-color: #f44336; font-size: 12px;")
        expense_search_btn.clicked.connect(self.load_expense_data)
        expense_filter_layout.addWidget(expense_search_btn)
        expense_filter_layout.addStretch()
        expense_layout.addLayout(expense_filter_layout)
        self.expense_table = ReadOnlyTableWidget()
        self.expense_table.setColumnCount(5)
        self.expense_table.setHorizontalHeaderLabels(["तारीख", "श्रेणी", "रक्कम", "पद्धत", "नोंद"])
        self.expense_table.horizontalHeader().setStretchLastSection(True)
        self.expense_table.setAlternatingRowColors(True)
        expense_layout.addWidget(self.expense_table)
        expense_total_layout = QHBoxLayout()
        expense_total_layout.addStretch()
        expense_total_layout.addWidget(QLabel("एकूण खर्च:"))
        self.expense_total_label = QLabel("₹ 0.00")
        self.expense_total_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #f44336; padding-right: 10px;")
        expense_total_layout.addWidget(self.expense_total_label)
        expense_layout.addLayout(expense_total_layout)
        right_layout.addWidget(expense_group)
        h_layout.addWidget(right_widget, 1)  # 1 = समान जागा वाटून घे
        main_layout.addLayout(h_layout)
        self.net_profit_label = QLabel("₹ 0.00")
        self.net_profit_label.hide()
        self.load_income_data()
        self.load_expense_data()
        return widget
    def load_income_data(self):
        """Load income data with date filter"""
        try:
            from_date = self.income_from_date.date().toString('yyyy-MM-dd')
            to_date = self.income_to_date.date().toString('yyyy-MM-dd')
            income = self.db.fetch_all('''
                SELECT income_date, category, amount, payment_method, notes
                FROM income
                WHERE DATE(income_date) BETWEEN ? AND ?
                ORDER BY income_date DESC
            ''', (from_date, to_date))
            self.income_table.setRowCount(len(income))
            total_income = 0
            for i, inc in enumerate(income):
                date_time = inc[0].split(' ') if inc[0] else ['', '']
                self.income_table.setItem(i, 0, QTableWidgetItem(date_time[0]))
                self.income_table.setItem(i, 1, QTableWidgetItem(inc[1] or ""))
                amount_item = QTableWidgetItem(f"₹ {inc[2] or 0:.2f}")
                amount_item.setForeground(QColor(0, 128, 0))
                self.income_table.setItem(i, 2, amount_item)
                self.income_table.setItem(i, 3, QTableWidgetItem(inc[3] or ""))
                self.income_table.setItem(i, 4, QTableWidgetItem(inc[4] or ""))
                total_income += inc[2] or 0
            self.income_total_label.setText(f"₹ {total_income:.2f}")
            self.update_net_profit()
        except Exception as e:
            print(f"Error loading income data: {e}")
    def load_expense_data(self):
        """Load expense data with date filter"""
        try:
            from_date = self.expense_from_date.date().toString('yyyy-MM-dd')
            to_date = self.expense_to_date.date().toString('yyyy-MM-dd')
            expenses = self.db.fetch_all('''
                SELECT expense_date, category, amount, payment_method, notes
                FROM expenses
                WHERE DATE(expense_date) BETWEEN ? AND ?
                ORDER BY expense_date DESC
            ''', (from_date, to_date))
            self.expense_table.setRowCount(len(expenses))
            total_expense = 0
            for i, exp in enumerate(expenses):
                date_time = exp[0].split(' ') if exp[0] else ['', '']
                self.expense_table.setItem(i, 0, QTableWidgetItem(date_time[0]))
                self.expense_table.setItem(i, 1, QTableWidgetItem(exp[1] or ""))
                amount_item = QTableWidgetItem(f"₹ {exp[2] or 0:.2f}")
                amount_item.setForeground(QColor(255, 0, 0))
                self.expense_table.setItem(i, 2, amount_item)
                self.expense_table.setItem(i, 3, QTableWidgetItem(exp[3] or ""))
                self.expense_table.setItem(i, 4, QTableWidgetItem(exp[4] or ""))
                total_expense += exp[2] or 0
            self.expense_total_label.setText(f"₹ {total_expense:.2f}")
            self.update_net_profit()
        except Exception as e:
            print(f"Error loading expense data: {e}")
    def update_net_profit(self):
        """Update net profit/loss"""
        try:
            income_total = float(self.income_total_label.text().replace('₹ ', ''))
            expense_total = float(self.expense_total_label.text().replace('₹ ', ''))
            net = income_total - expense_total
            self.net_profit_label.setText(f"₹ {net:.2f}")
            if net > 0:
                self.net_profit_label.setStyleSheet("""
                    font-size: 18px;
                    font-weight: bold;
                    padding: 10px;
                    background-color: #e8f5e8;
                    border-radius: 5px;
                    border: 2px solid #4CAF50;
                    color: #2e7d32;
                """)
            elif net < 0:
                self.net_profit_label.setStyleSheet("""
                    font-size: 18px;
                    font-weight: bold;
                    padding: 10px;
                    background-color: #ffebee;
                    border-radius: 5px;
                    border: 2px solid #f44336;
                    color: #c62828;
                """)
            else:
                self.net_profit_label.setStyleSheet("""
                    font-size: 18px;
                    font-weight: bold;
                    padding: 10px;
                    background-color: #e3f2fd;
                    border-radius: 5px;
                    border: 2px solid #2196F3;
                """)
        except Exception as e:
            print(f"Error updating net profit: {e}")
    def load_accounts_data_new(self):
        """Load all accounts data"""
        self.filter_transactions()
        self.load_due_data()
        self.load_manual_credit_parties()
        self.load_income_data()
        self.load_expense_data()
    def add_income_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("उत्पन्न जोडा")
        dialog.setGeometry(300, 300, 350, 300)
        dialog.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                min-height: 20px;
            }
        """)
        layout = QFormLayout(dialog)
        layout.setVerticalSpacing(10)
        date = FocusDateEdit()
        date.setDate(QDate.currentDate())
        date.setCalendarPopup(True)
        date.setMinimumHeight(35)
        layout.addRow("तारीख:", date)
        category = QComboBox()
        category.setMinimumHeight(35)
        category.addItems(["विक्री", "व्याज", "भाडे", "कमिशन", "इतर"])
        category.setEditable(True)
        layout.addRow("श्रेणी:", category)
        amount = NumberLineEdit()
        amount.setRange(0, 999999)
        amount.setPrefix("₹ ")
        amount.setMinimumHeight(35)
        layout.addRow("रक्कम:", amount)
        method = QComboBox()
        method.setMinimumHeight(35)
        method.addItems(["रोख", "कार्ड", "UPI", "बँक ट्रान्सफर"])
        layout.addRow("पद्धत:", method)
        notes = FocusLineEdit()
        notes.setMinimumHeight(35)
        layout.addRow("नोंद:", notes)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(lambda: self.save_income_new(dialog,
            date.date().toString('yyyy-MM-dd'), category.currentText(),
            amount.value(), method.currentText(), notes.text()))
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        center_dialog(dialog)
        dialog.exec()
    def save_income_new(self, dialog, date, category, amount, method, notes):
        try:
            is_valid, err = validate_form([
                (category, "उत्पन्न श्रेणी", 'text', {'required': True, 'max_len': 100}),
                (amount, "रक्कम", 'number', {'required': True, 'min_val': 0.01, 'max_val': 9999999}),
            ])
            if not is_valid:
                show_warning(dialog, "व्हॅलिडेशन त्रुटी", err); return
            trans_ref = self.generate_transaction_ref('ERN')
            self.db.execute_query('''
                INSERT INTO income (income_date, category, amount, payment_method, notes, created_date, transaction_ref)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (date, category, amount, method, notes, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), trans_ref))
            QMessageBox.information(dialog, "यश", "उत्पन्न यशस्वीरीत्या जोडले")
            dialog.accept()
            self.load_income_data()
            self.filter_transactions()
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"उत्पन्न जोडताना त्रुटी: {str(e)}")
    def add_expense_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("खर्च जोडा")
        dialog.setGeometry(300, 300, 350, 300)
        dialog.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                min-height: 20px;
            }
        """)
        layout = QFormLayout(dialog)
        layout.setVerticalSpacing(10)
        date = FocusDateEdit()
        date.setDate(QDate.currentDate())
        date.setCalendarPopup(True)
        date.setMinimumHeight(35)
        layout.addRow("तारीख:", date)
        category = QComboBox()
        category.setMinimumHeight(35)
        category.addItems(["भाडे", "वीज बिल", "पगार", "खरेदी", "वाहतूक", "जीएसटी", "इतर"])
        category.setEditable(True)
        layout.addRow("श्रेणी:", category)
        amount = NumberLineEdit()
        amount.setRange(0, 999999)
        amount.setPrefix("₹ ")
        amount.setMinimumHeight(35)
        layout.addRow("रक्कम:", amount)
        method = QComboBox()
        method.setMinimumHeight(35)
        method.addItems(["रोख", "कार्ड", "UPI", "बँक ट्रान्सफर"])
        layout.addRow("पद्धत:", method)
        notes = FocusLineEdit()
        notes.setMinimumHeight(35)
        layout.addRow("नोंद:", notes)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(lambda: self.save_expense_new(dialog,
            date.date().toString('yyyy-MM-dd'), category.currentText(),
            amount.value(), method.currentText(), notes.text()))
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        center_dialog(dialog)
        dialog.exec()
    def save_expense_new(self, dialog, date, category, amount, method, notes):
        try:
            is_valid, err = validate_form([
                (category, "खर्च श्रेणी", 'text', {'required': True, 'max_len': 100}),
                (amount, "रक्कम", 'number', {'required': True, 'min_val': 0.01, 'max_val': 9999999}),
            ])
            if not is_valid:
                show_warning(dialog, "व्हॅलिडेशन त्रुटी", err); return
            trans_ref = self.generate_transaction_ref('EXP')
            self.db.execute_query('''
                INSERT INTO expenses (expense_date, category, amount, payment_method, notes, created_date, transaction_ref)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (date, category, amount, method, notes, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), trans_ref))
            QMessageBox.information(dialog, "यश", "खर्च यशस्वीरीत्या जोडला")
            dialog.accept()
            self.load_expense_data()
            self.filter_transactions()
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"खर्च जोडताना त्रुटी: {str(e)}")
    def receive_payment_dialog(self):
        try:
            parties = self.db.fetch_all('''
                SELECT id, name, current_balance FROM parties
                WHERE current_balance > 0
            ''')
            if not parties:
                show_info(self, "माहिती", "कोणतीही थकबाकी नाही")
                return
            dialog = QDialog(self)
            dialog.setWindowTitle("उधारी जमा")
            dialog.setGeometry(300, 300, 400, 300)
            dialog.setStyleSheet("""
                QDialog {
                    background-color: white;
                }
                QComboBox, QDoubleSpinBox, QLineEdit {
                    padding: 8px;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    min-height: 20px;
                }
            """)
            layout = QFormLayout(dialog)
            layout.setVerticalSpacing(10)
            party_combo = QComboBox()
            party_combo.setMinimumHeight(35)
            party_data = []
            for p in parties:
                party_combo.addItem(f"{p[1]} (₹ {p[2]:.2f})", p[0])
                party_data.append(p)
            layout.addRow("ग्राहक/पुरवठादार:", party_combo)
            balance_label = QLabel()
            balance_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #f44336;")
            layout.addRow("थकबाकी:", balance_label)
            def update_balance():
                party_id = party_combo.currentData()
                for p in party_data:
                    if p[0] == party_id:
                        balance_label.setText(f"₹ {p[2]:.2f}")
                        amount_received.setMaximum(p[2])
                        break
            party_combo.currentIndexChanged.connect(update_balance)
            update_balance()
            amount_received = NumberLineEdit()
            amount_received.setRange(0, 999999)
            amount_received.setPrefix("₹ ")
            amount_received.setMinimumHeight(35)
            layout.addRow("जमा रक्कम:", amount_received)
            method = QComboBox()
            method.addItems(["रोख", "कार्ड", "UPI", "बँक ट्रान्सफर"])
            method.setMinimumHeight(35)
            layout.addRow("पद्धत:", method)
            notes = FocusLineEdit()
            notes.setPlaceholderText("नोंदी")
            notes.setMinimumHeight(35)
            layout.addRow("नोंद:", notes)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
            buttons.accepted.connect(lambda: self.process_receipt(dialog,
                party_combo.currentData(), amount_received.value(),
                method.currentText(), notes.text()))
            buttons.rejected.connect(dialog.reject)
            layout.addRow(buttons)
            center_dialog(dialog)
            dialog.exec()
        except Exception as e:
            show_warning(self, "त्रुटी", f"पेमेंट डायलॉग उघडताना त्रुटी: {str(e)}")
    def process_receipt(self, dialog, party_id, amount, method, notes):
        try:
            if amount <= 0:
                QMessageBox.warning(dialog, "सावधान", "कृपया वैध रक्कम एंटर करा")
                return
            party = self.db.fetch_one("SELECT current_balance, name FROM parties WHERE id = ?", (party_id,))
            if not party:
                return
            new_balance = party[0] - amount if party[0] else -amount
            self.db.execute_query('''
                UPDATE parties SET current_balance = ?, updated_date = ? WHERE id = ?
            ''', (new_balance, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), party_id))
            self.db.execute_query('''
                INSERT INTO transactions (transaction_date, party_id, transaction_type,
                                        amount, reference_no, payment_method, notes, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                party_id,
                'Receipt',
                -amount,
                '',
                method,
                notes,
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
            QMessageBox.information(dialog, "यश", f"₹ {amount:.2f} यशस्वीरीत्या जमा केले")
            dialog.accept()
            self.update_dashboard()
            self.load_accounts_data_new()
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"पेमेंट प्रक्रिया करताना त्रुटी: {str(e)}")
    def create_reports_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(10)
        type_layout = QHBoxLayout()
        type_layout.setSpacing(10)
        type_layout.addWidget(QLabel("📊 अहवाल प्रकार:"))
        self.report_type = QComboBox()
        self.report_type.setMinimumHeight(35)
        self.report_type.setMinimumWidth(200)
        self.report_type.addItems([
            "विक्री अहवाल",
            "खरेदी अहवाल",
            "स्टॉक अहवाल",
            "GST अहवाल",
            "GST रिटर्न फाइलिंग (Excel)",
            "उत्पन्न-खर्च अहवाल",
            "उधारी अहवाल",
            "दैनंदिन अहवाल",
            "नफा-तोटा अहवाल"
        ])
        self.report_type.currentTextChanged.connect(self.on_report_type_changed)
        type_layout.addWidget(self.report_type)
        self.udhari_filter_label = QLabel("उधारी प्रकार:")
        self.udhari_filter_label.setVisible(False)
        type_layout.addWidget(self.udhari_filter_label)
        self.udhari_filter = QComboBox()
        self.udhari_filter.setMinimumHeight(35)
        self.udhari_filter.setMinimumWidth(200)
        self.udhari_filter.addItems(["ग्राहक उधारी (येणे)", "पुरवठादार उधारी (देणे)"])
        self.udhari_filter.setVisible(False)
        type_layout.addWidget(self.udhari_filter)
        type_layout.addWidget(QLabel("पासून:"))
        self.report_from_date = FocusDateEdit()
        self.report_from_date.setDate(QDate.currentDate().addDays(-30))
        self.report_from_date.setCalendarPopup(True)
        self.report_from_date.setMinimumHeight(35)
        type_layout.addWidget(self.report_from_date)
        type_layout.addWidget(QLabel("ते:"))
        self.report_to_date = FocusDateEdit()
        self.report_to_date.setDate(QDate.currentDate())
        self.report_to_date.setCalendarPopup(True)
        self.report_to_date.setMinimumHeight(35)
        type_layout.addWidget(self.report_to_date)
        generate_btn = QPushButton("📊 अहवाल तयार करा")
        generate_btn.setMinimumHeight(35)
        generate_btn.setStyleSheet("background-color: #2196F3;")
        generate_btn.clicked.connect(self.generate_report)
        type_layout.addWidget(generate_btn)
        excel_export_btn = QPushButton("📥 Excel Export")
        excel_export_btn.setMinimumHeight(35)
        excel_export_btn.setStyleSheet("background-color: #4CAF50;")
        excel_export_btn.clicked.connect(self.export_report_to_excel)
        type_layout.addWidget(excel_export_btn)
        print_report_btn = QPushButton("🖨️ अहवाल प्रिंट")
        print_report_btn.setMinimumHeight(35)
        print_report_btn.setStyleSheet("background-color: #FF9800;")
        print_report_btn.clicked.connect(self.print_report_html)
        type_layout.addWidget(print_report_btn)
        layout.addLayout(type_layout)
        self.report_table = ReadOnlyTableWidget()
        self.report_table.setAlternatingRowColors(True)
        self.report_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.report_table)
        self.report_summary = QTextEdit()
        self.report_summary.setMaximumHeight(100)
        self.report_summary.setReadOnly(True)
        self.report_summary.setStyleSheet("""
            QTextEdit {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 10px;
                font-size: 12px;
            }
        """)
        layout.addWidget(self.report_summary)
        return widget
    def on_report_type_changed(self, report_type):
        is_udhari = (report_type == "उधारी अहवाल")
        self.udhari_filter_label.setVisible(is_udhari)
        self.udhari_filter.setVisible(is_udhari)
    def generate_report(self):
        report_type = self.report_type.currentText()
        from_date = self.report_from_date.date().toString('yyyy-MM-dd')
        to_date = self.report_to_date.date().toString('yyyy-MM-dd')
        if report_type == "विक्री अहवाल":
            self.generate_sales_report(from_date, to_date)
        elif report_type == "खरेदी अहवाल":
            self.generate_purchase_report(from_date, to_date)
        elif report_type == "स्टॉक अहवाल":
            self.generate_stock_report()
        elif report_type == "GST अहवाल":
            self.generate_gst_report(from_date, to_date)
        elif report_type == "GST रिटर्न फाइलिंग (Excel)":
            self.generate_gst_return_report(from_date, to_date)
        elif report_type == "उत्पन्न-खर्च अहवाल":
            self.generate_income_expense_report(from_date, to_date)
        elif report_type == "उधारी अहवाल":
            udhari_type = self.udhari_filter.currentText() if hasattr(self, 'udhari_filter') else "ग्राहक उधारी (येणे)"
            self.generate_due_report(udhari_type)
        elif report_type == "दैनंदिन अहवाल":
            self.generate_daily_report(from_date, to_date)
        elif report_type == "नफा-तोटा अहवाल":
            self.generate_profit_loss_report(from_date, to_date)
    def generate_sales_report(self, from_date, to_date):
        try:
            sales = self.db.fetch_all('''
                SELECT s.invoice_no, s.sales_date, p.name, s.grand_total,
                       s.paid_amount, s.balance_amount, s.payment_status, s.payment_mode
                FROM sales s
                LEFT JOIN parties p ON s.customer_id = p.id
                WHERE DATE(s.sales_date) BETWEEN ? AND ?
                ORDER BY s.sales_date DESC
            ''', (from_date, to_date))
            self.report_table.setColumnCount(8)
            self.report_table.setHorizontalHeaderLabels([
                "इनव्हॉइस", "तारीख", "ग्राहक", "एकूण", "दिले", "शिल्लक", "स्थिती", "पद्धत"
            ])
            self.report_table.setRowCount(len(sales))
            total_sales = 0
            total_paid = 0
            total_due = 0
            cash_total = 0
            card_total = 0
            upi_total = 0
            for i, sale in enumerate(sales):
                for j in range(8):
                    value = sale[j] if sale[j] is not None else ""
                    self.report_table.setItem(i, j, QTableWidgetItem(str(value)))
                total_sales += sale[3] or 0
                total_paid += sale[4] or 0
                total_due += sale[5] or 0
                if sale[7] == "रोख":
                    cash_total += sale[3] or 0
                elif sale[7] == "कार्ड":
                    card_total += sale[3] or 0
                elif sale[7] == "UPI":
                    upi_total += sale[3] or 0
            summary = f"एकूण विक्री: ₹ {total_sales:.2f}\n"
            summary += f"एकूण जमा: ₹ {total_paid:.2f}\n"
            summary += f"एकूण थकबाकी: ₹ {total_due:.2f}\n"
            summary += f"रोख: ₹ {cash_total:.2f} | कार्ड: ₹ {card_total:.2f} | UPI: ₹ {upi_total:.2f}\n"
            summary += f"व्यवहार संख्या: {len(sales)}"
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def generate_purchase_report(self, from_date, to_date):
        try:
            purchases = self.db.fetch_all('''
                SELECT p.invoice_no, p.purchase_date, s.name, p.grand_total,
                       p.paid_amount, p.balance_amount, p.payment_status, p.payment_mode
                FROM purchases p
                LEFT JOIN parties s ON p.supplier_id = s.id
                WHERE DATE(p.purchase_date) BETWEEN ? AND ?
                ORDER BY p.purchase_date DESC
            ''', (from_date, to_date))
            self.report_table.setColumnCount(8)
            self.report_table.setHorizontalHeaderLabels([
                "इनव्हॉइस", "तारीख", "पुरवठादार", "एकूण", "दिले", "शिल्लक", "स्थिती", "पद्धत"
            ])
            self.report_table.setRowCount(len(purchases))
            total_purchase = 0
            total_paid = 0
            total_due = 0
            for i, pur in enumerate(purchases):
                for j in range(8):
                    value = pur[j] if pur[j] is not None else ""
                    self.report_table.setItem(i, j, QTableWidgetItem(str(value)))
                total_purchase += pur[3] or 0
                total_paid += pur[4] or 0
                total_due += pur[5] or 0
            summary = f"एकूण खरेदी: ₹ {total_purchase:.2f}\n"
            summary += f"एकूण दिले: ₹ {total_paid:.2f}\n"
            summary += f"एकूण थकबाकी: ₹ {total_due:.2f}\n"
            summary += f"व्यवहार संख्या: {len(purchases)}"
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def generate_stock_report(self):
        try:
            stock = self.db.fetch_all('''
                SELECT product_name, category, current_stock, min_stock,
                       purchase_price, selling_price,
                       (purchase_price * current_stock) as stock_value,
                       location
                FROM products
                ORDER BY product_name
            ''')
            self.report_table.setColumnCount(8)
            self.report_table.setHorizontalHeaderLabels([
                "उत्पादन", "श्रेणी", "स्टॉक", "किमान स्टॉक", "ख.किंमत", "वि.किंमत", "मूल्य", "स्थान"
            ])
            self.report_table.setRowCount(len(stock))
            total_value = 0
            low_stock_count = 0
            total_products = 0
            for i, item in enumerate(stock):
                for j in range(8):
                    value = item[j] if item[j] is not None else ""
                    self.report_table.setItem(i, j, QTableWidgetItem(str(value)))
                total_value += item[6] or 0
                if (item[2] or 0) <= (item[3] or 0):
                    low_stock_count += 1
                    for j in range(8):
                        cell = self.report_table.item(i, j)
                        if cell:
                            cell.setBackground(Qt.yellow)
                if item[2] and item[2] > 0:
                    total_products += 1
            summary = f"एकूण स्टॉक मूल्य: ₹ {total_value:.2f}\n"
            summary += f"एकूण उत्पादने: {len(stock)}\n"
            summary += f"स्टॉक असलेली उत्पादने: {total_products}\n"
            summary += f"कमी स्टॉक असलेली उत्पादने: {low_stock_count}"
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def generate_gst_report(self, from_date, to_date):
        try:
            sales_gst = self.db.fetch_all('''
                SELECT invoice_no, sales_date, customer_id, subtotal, gst_total, grand_total
                FROM sales
                WHERE DATE(sales_date) BETWEEN ? AND ?
            ''', (from_date, to_date))
            purchase_gst = self.db.fetch_all('''
                SELECT invoice_no, purchase_date, supplier_id, subtotal, gst_total, grand_total
                FROM purchases
                WHERE DATE(purchase_date) BETWEEN ? AND ?
            ''', (from_date, to_date))
            self.report_table.setColumnCount(6)
            self.report_table.setHorizontalHeaderLabels([
                "इनव्हॉइस", "तारीख", "पक्ष", "उप-एकूण", "GST", "एकूण"
            ])
            total_rows = len(sales_gst) + len(purchase_gst)
            self.report_table.setRowCount(total_rows)
            row = 0
            total_sales_gst = 0
            total_purchase_gst = 0
            total_sales = 0
            total_purchases = 0
            for sale in sales_gst:
                for j in range(6):
                    value = sale[j] if sale[j] is not None else ""
                    self.report_table.setItem(row, j, QTableWidgetItem(str(value)))
                row += 1
                total_sales_gst += sale[4] or 0
                total_sales += sale[3] or 0
            for pur in purchase_gst:
                for j in range(6):
                    value = pur[j] if pur[j] is not None else ""
                    self.report_table.setItem(row, j, QTableWidgetItem(str(value)))
                row += 1
                total_purchase_gst += pur[4] or 0
                total_purchases += pur[3] or 0
            net_gst = total_sales_gst - total_purchase_gst
            summary = f"एकूण विक्री (GST सह): ₹ {total_sales:.2f}\n"
            summary += f"एकूण विक्री GST: ₹ {total_sales_gst:.2f}\n"
            summary += f"एकूण खरेदी (GST सह): ₹ {total_purchases:.2f}\n"
            summary += f"एकूण खरेदी GST: ₹ {total_purchase_gst:.2f}\n"
            summary += f"निव्वळ GST देय: ₹ {net_gst:.2f}"
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def generate_gst_return_report(self, from_date, to_date):
        """GST रिटर्न फाइलिंग अहवाल - सरकारी फॉर्मॅटमध्ये टेबलमध्ये दाखवा व Excel export"""
        try:
            sales_data = self.db.fetch_all('''
                SELECT s.invoice_no, s.sales_date, p.name, p.gst_no,
                       si.quantity, si.selling_price, si.gst_rate,
                       (si.selling_price * si.quantity) as taxable,
                       (si.selling_price * si.quantity * si.gst_rate / 100) as gst_amt,
                       pr.hsn_code, pr.product_name
                FROM sales s
                LEFT JOIN parties p ON s.customer_id = p.id
                LEFT JOIN sales_items si ON si.sales_id = s.id
                LEFT JOIN products pr ON si.product_id = pr.id
                WHERE DATE(s.sales_date) BETWEEN ? AND ?
                ORDER BY s.sales_date
            ''', (from_date, to_date))
            purchase_data = self.db.fetch_all('''
                SELECT pu.invoice_no, pu.purchase_date, p.name, p.gst_no,
                       pi.quantity, pi.purchase_price, pi.gst_rate,
                       (pi.purchase_price * pi.quantity) as taxable,
                       (pi.purchase_price * pi.quantity * pi.gst_rate / 100) as gst_amt,
                       pr.hsn_code, pr.product_name
                FROM purchases pu
                LEFT JOIN parties p ON pu.supplier_id = p.id
                LEFT JOIN purchase_items pi ON pi.purchase_id = pu.id
                LEFT JOIN products pr ON pi.product_id = pr.id
                WHERE DATE(pu.purchase_date) BETWEEN ? AND ?
                ORDER BY pu.purchase_date
            ''', (from_date, to_date))
            headers = ["इनव्हॉइस नं.", "तारीख", "पक्ष नाव", "GST नं.", "HSN", "प्रमाण",
                       "किंमत", "GST दर%", "करपात्र रक्कम", "GST रक्कम", "प्रकार"]
            self.report_table.setColumnCount(len(headers))
            self.report_table.setHorizontalHeaderLabels(headers)
            all_rows = [(r, "विक्री") for r in sales_data] + [(r, "खरेदी") for r in purchase_data]
            self.report_table.setRowCount(len(all_rows))
            total_sales_taxable = total_sales_gst = 0
            total_purchase_taxable = total_purchase_gst_amt = 0
            for i, (row_data, rtype) in enumerate(all_rows):
                vals = [
                    str(row_data[0] or ""), str(row_data[1] or ""), str(row_data[2] or "नाव नाही"),
                    str(row_data[3] or ""), str(row_data[9] or ""), str(row_data[4] or 0),
                    f"{row_data[5] or 0:.2f}", f"{row_data[6] or 0:.1f}%",
                    f"{row_data[7] or 0:.2f}", f"{row_data[8] or 0:.2f}", rtype
                ]
                for j, v in enumerate(vals):
                    item = QTableWidgetItem(v)
                    if rtype == "विक्री":
                        item.setBackground(QColor("#e8f5e9"))
                    else:
                        item.setBackground(QColor("#fff3e0"))
                    self.report_table.setItem(i, j, item)
                if rtype == "विक्री":
                    total_sales_taxable += row_data[7] or 0
                    total_sales_gst += row_data[8] or 0
                else:
                    total_purchase_taxable += row_data[7] or 0
                    total_purchase_gst_amt += row_data[8] or 0
            net_gst_payable = total_sales_gst - total_purchase_gst_amt
            summary = (
                f"📊 GST रिटर्न फाइलिंग अहवाल: {from_date} ते {to_date}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"GSTR-1 (बाह्य पुरवठा/विक्री):\n"
                f"  करपात्र विक्री: ₹ {total_sales_taxable:.2f}  |  विक्री GST (Output Tax): ₹ {total_sales_gst:.2f}\n"
                f"GSTR-2A (आतील पुरवठा/खरेदी):\n"
                f"  करपात्र खरेदी: ₹ {total_purchase_taxable:.2f}  |  खरेदी GST (Input Tax Credit): ₹ {total_purchase_gst_amt:.2f}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"निव्वळ GST देय (Output - ITC): ₹ {net_gst_payable:.2f}  "
                f"{'(परतावा)' if net_gst_payable < 0 else '(भरावयाचे)'}"
            )
            self.report_summary.setText(summary)
            reply = QMessageBox.question(self, "📥 Excel Export",
                "GST रिटर्न अहवाल तयार झाला!\n\nExcel फाइलमध्ये Export करायचे का?\n(GSTR-1 + GSTR-2A शीट्ससह)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self._export_gst_return_excel(from_date, to_date, sales_data, purchase_data,
                    total_sales_taxable, total_sales_gst, total_purchase_taxable, total_purchase_gst_amt)
        except Exception as e:
            show_critical(self, "त्रुटी", f"GST रिटर्न अहवाल तयार करताना त्रुटी: {str(e)}")
    def _export_gst_return_excel(self, from_date, to_date, sales_data, purchase_data,
                                  ts_taxable, ts_gst, tp_taxable, tp_gst):
        """GST Return Excel Export - GSTR-1 + GSTR-2A + Summary sheets"""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            show_critical(self, "त्रुटी",
                "openpyxl लायब्ररी इन्स्टॉल नाही.\n\nइन्स्टॉल करण्यासाठी:\npip install openpyxl")
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "GST रिटर्न Excel जतन करा",
            f"GST_Return_{from_date}_to_{to_date}.xlsx",
            "Excel Files (*.xlsx)")
        if not filename:
            return
        try:
            wb = openpyxl.Workbook()
            hdr_font = Font(bold=True, size=11, color="FFFFFF")
            hdr_fill_green = PatternFill("solid", fgColor="1B5E20")
            hdr_fill_orange = PatternFill("solid", fgColor="E65100")
            hdr_fill_blue = PatternFill("solid", fgColor="0D47A1")
            row_fill_even = PatternFill("solid", fgColor="E8F5E9")
            row_fill_odd = PatternFill("solid", fgColor="F1F8E9")
            row_fill_e2 = PatternFill("solid", fgColor="FFF3E0")
            row_fill_o2 = PatternFill("solid", fgColor="FFF8E1")
            center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
            thin = Border(left=Side(style='thin'), right=Side(style='thin'),
                          top=Side(style='thin'), bottom=Side(style='thin'))
            def style_header_row(ws, row_num, fill, cols):
                for c in range(1, cols + 1):
                    cell = ws.cell(row=row_num, column=c)
                    cell.font = hdr_font; cell.fill = fill
                    cell.alignment = center_align; cell.border = thin
            def style_data_row(ws, row_num, fill, cols):
                for c in range(1, cols + 1):
                    cell = ws.cell(row=row_num, column=c)
                    cell.fill = fill; cell.border = thin
                    cell.alignment = Alignment(vertical='center')
            ws1 = wb.active; ws1.title = "GSTR-1 विक्री"
            shop = self.db.fetch_one("SELECT shop_name, gst_no FROM settings WHERE id=1")
            ws1['A1'] = f"GSTR-1 - बाह्य पुरवठा (विक्री) अहवाल"
            ws1['A1'].font = Font(bold=True, size=14); ws1.merge_cells('A1:K1')
            ws1['A2'] = f"दुकान: {shop[0] if shop else ''} | GST: {shop[1] if shop else ''}"
            ws1['A2'].font = Font(bold=True, size=11); ws1.merge_cells('A2:K2')
            ws1['A3'] = f"अहवाल कालावधी: {from_date} ते {to_date}"
            ws1.merge_cells('A3:K3')
            gstr1_headers = ["इनव्हॉइस नं.", "तारीख", "ग्राहक नाव", "ग्राहक GST नं.",
                             "HSN कोड", "उत्पादन", "प्रमाण", "विक्री किंमत",
                             "GST दर%", "करपात्र रक्कम", "GST रक्कम"]
            for j, h in enumerate(gstr1_headers, 1):
                ws1.cell(row=5, column=j).value = h
            style_header_row(ws1, 5, hdr_fill_green, len(gstr1_headers))
            for i, row in enumerate(sales_data):
                r = 6 + i
                vals = [row[0], row[1], row[2] or "नाव नाही", row[3] or "",
                        row[9] or "", row[10] or "", row[4] or 0, row[5] or 0,
                        row[6] or 0, round(row[7] or 0, 2), round(row[8] or 0, 2)]
                for j, v in enumerate(vals, 1):
                    ws1.cell(row=r, column=j).value = v
                fill = row_fill_even if i % 2 == 0 else row_fill_odd
                style_data_row(ws1, r, fill, len(gstr1_headers))
            tr = 6 + len(sales_data)
            ws1.cell(row=tr, column=1).value = "एकूण"
            ws1.cell(row=tr, column=10).value = round(ts_taxable, 2)
            ws1.cell(row=tr, column=11).value = round(ts_gst, 2)
            style_header_row(ws1, tr, PatternFill("solid", fgColor="81C784"), len(gstr1_headers))
            ws1.cell(row=tr, column=1).font = Font(bold=True)
            for col_num in range(1, len(gstr1_headers) + 1):
                ws1.column_dimensions[get_column_letter(col_num)].width = 18
            ws1.row_dimensions[5].height = 30
            ws2 = wb.create_sheet("GSTR-2A खरेदी")
            ws2['A1'] = "GSTR-2A - आतील पुरवठा (खरेदी) अहवाल"
            ws2['A1'].font = Font(bold=True, size=14); ws2.merge_cells('A1:K1')
            ws2['A2'] = f"दुकान: {shop[0] if shop else ''} | GST: {shop[1] if shop else ''}"
            ws2['A2'].font = Font(bold=True, size=11); ws2.merge_cells('A2:K2')
            ws2['A3'] = f"अहवाल कालावधी: {from_date} ते {to_date}"
            ws2.merge_cells('A3:K3')
            gstr2_headers = ["इनव्हॉइस नं.", "तारीख", "पुरवठादार नाव", "पुरवठादार GST नं.",
                             "HSN कोड", "उत्पादन", "प्रमाण", "खरेदी किंमत",
                             "GST दर%", "करपात्र रक्कम", "ITC (Input Tax)"]
            for j, h in enumerate(gstr2_headers, 1):
                ws2.cell(row=5, column=j).value = h
            style_header_row(ws2, 5, hdr_fill_orange, len(gstr2_headers))
            for i, row in enumerate(purchase_data):
                r = 6 + i
                vals = [row[0], row[1], row[2] or "नाव नाही", row[3] or "",
                        row[9] or "", row[10] or "", row[4] or 0, row[5] or 0,
                        row[6] or 0, round(row[7] or 0, 2), round(row[8] or 0, 2)]
                for j, v in enumerate(vals, 1):
                    ws2.cell(row=r, column=j).value = v
                fill = row_fill_e2 if i % 2 == 0 else row_fill_o2
                style_data_row(ws2, r, fill, len(gstr2_headers))
            tr2 = 6 + len(purchase_data)
            ws2.cell(row=tr2, column=1).value = "एकूण"
            ws2.cell(row=tr2, column=10).value = round(tp_taxable, 2)
            ws2.cell(row=tr2, column=11).value = round(tp_gst, 2)
            style_header_row(ws2, tr2, PatternFill("solid", fgColor="FFB74D"), len(gstr2_headers))
            for col_num in range(1, len(gstr2_headers) + 1):
                ws2.column_dimensions[get_column_letter(col_num)].width = 18
            ws2.row_dimensions[5].height = 30
            ws3 = wb.create_sheet("GST सारांश")
            ws3['A1'] = "GST रिटर्न सारांश"
            ws3['A1'].font = Font(bold=True, size=16); ws3.merge_cells('A1:C1')
            ws3['A1'].fill = hdr_fill_blue; ws3['A1'].font = Font(bold=True, size=14, color="FFFFFF")
            ws3.column_dimensions['A'].width = 35
            ws3.column_dimensions['B'].width = 25
            ws3.column_dimensions['C'].width = 20
            summary_rows = [
                ("अहवाल कालावधी", f"{from_date} ते {to_date}", ""),
                ("", "", ""),
                ("GSTR-1 - बाह्य पुरवठा (विक्री)", "", ""),
                ("एकूण करपात्र विक्री", f"₹ {ts_taxable:.2f}", ""),
                ("Output Tax (विक्री GST)", f"₹ {ts_gst:.2f}", ""),
                ("", "", ""),
                ("GSTR-2A - आतील पुरवठा (खरेदी)", "", ""),
                ("एकूण करपात्र खरेदी", f"₹ {tp_taxable:.2f}", ""),
                ("Input Tax Credit (ITC)", f"₹ {tp_gst:.2f}", ""),
                ("", "", ""),
                ("━━━━━━━━━━━━━━━━━━━━━━", "━━━━━━━━━━━", ""),
                ("निव्वळ GST देय (Output - ITC)",
                 f"₹ {(ts_gst - tp_gst):.2f}",
                 "परतावा" if (ts_gst - tp_gst) < 0 else "भरावयाचे"),
            ]
            for i, (a, b, c) in enumerate(summary_rows, 3):
                ws3.cell(row=i, column=1).value = a
                ws3.cell(row=i, column=2).value = b
                ws3.cell(row=i, column=3).value = c
                if a and not a.startswith("━"):
                    ws3.cell(row=i, column=1).font = Font(bold=("GST" in a or "ITC" in a or "निव्वळ" in a))
                if a.startswith("━") or a == "निव्वळ GST देय (Output - ITC)":
                    for cc in [1, 2, 3]:
                        ws3.cell(row=i, column=cc).font = Font(bold=True)
                        ws3.cell(row=i, column=cc).fill = PatternFill("solid", fgColor="E3F2FD")
            wb.save(filename)
            show_info(self, "✅ Excel Export यशस्वी!",
                f"GST रिटर्न Excel फाइल तयार झाली!\n\n"
                f"📁 फाइल: {filename}\n\n"
                f"📊 Sheets:\n"
                f"  ✅ GSTR-1 विक्री ({len(sales_data)} नोंदी)\n"
                f"  ✅ GSTR-2A खरेदी ({len(purchase_data)} नोंदी)\n"
                f"  ✅ GST सारांश\n\n"
                f"Output Tax: ₹{ts_gst:.2f} | ITC: ₹{tp_gst:.2f} | देय: ₹{(ts_gst-tp_gst):.2f}")
            try:
                import subprocess, sys
                if sys.platform.startswith('win'):
                    import os; os.startfile(filename)
                elif sys.platform.startswith('darwin'):
                    subprocess.Popen(['open', filename])
                else:
                    subprocess.Popen(['xdg-open', filename])
            except Exception:
                pass
        except Exception as e:
            show_critical(self, "त्रुटी", f"Excel Export करताना त्रुटी: {str(e)}")
    def export_report_to_excel(self):
        """सध्याचा report_table Excel मध्ये export करा"""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            show_critical(self, "त्रुटी", "openpyxl लायब्ररी इन्स्टॉल नाही.\npip install openpyxl")
            return
        tbl = self.report_table
        if tbl.rowCount() == 0:
            show_warning(self, "सावधान", "आधी अहवाल तयार करा")
            return
        report_type = self.report_type.currentText()
        filename, _ = QFileDialog.getSaveFileName(
            self, "Excel Export करा",
            f"Report_{report_type[:15]}_{datetime.now().strftime('%Y%m%d')}.xlsx",
            "Excel Files (*.xlsx)")
        if not filename:
            return
        try:
            wb = openpyxl.Workbook(); ws = wb.active
            ws.title = report_type[:30]
            hdr_font = Font(bold=True, color="FFFFFF")
            hdr_fill = PatternFill("solid", fgColor="1565C0")
            thin = Border(left=Side(style='thin'), right=Side(style='thin'),
                          top=Side(style='thin'), bottom=Side(style='thin'))
            ws['A1'] = f"{report_type} - {datetime.now().strftime('%d/%m/%Y')}"
            ws['A1'].font = Font(bold=True, size=13)
            ws.merge_cells(f'A1:{get_column_letter(tbl.columnCount())}1')
            for col in range(tbl.columnCount()):
                cell = ws.cell(row=2, column=col + 1)
                hdr = tbl.horizontalHeaderItem(col)
                cell.value = hdr.text() if hdr else f"Col{col+1}"
                cell.font = hdr_font; cell.fill = hdr_fill
                cell.alignment = Alignment(horizontal='center')
                cell.border = thin
            for row in range(tbl.rowCount()):
                for col in range(tbl.columnCount()):
                    item = tbl.item(row, col)
                    cell = ws.cell(row=row + 3, column=col + 1)
                    cell.value = item.text() if item else ""
                    cell.border = thin
                    if row % 2 == 0:
                        cell.fill = PatternFill("solid", fgColor="E3F2FD")
            summary_text = self.report_summary.toPlainText()
            if summary_text:
                sr = tbl.rowCount() + 4
                ws.cell(row=sr, column=1).value = "सारांश:"
                ws.cell(row=sr, column=1).font = Font(bold=True)
                for i, line in enumerate(summary_text.split('\n')):
                    ws.cell(row=sr + 1 + i, column=1).value = line
            for col in range(1, tbl.columnCount() + 1):
                ws.column_dimensions[get_column_letter(col)].width = 18
            wb.save(filename)
            show_info(self, "✅ Export यशस्वी!", f"Excel फाइल तयार झाली!\n\n📁 {filename}")
            try:
                import subprocess, sys
                if sys.platform.startswith('win'):
                    import os; os.startfile(filename)
                elif sys.platform.startswith('darwin'):
                    subprocess.Popen(['open', filename])
                else:
                    subprocess.Popen(['xdg-open', filename])
            except Exception:
                pass
        except Exception as e:
            show_critical(self, "त्रुटी", f"Excel Export करताना त्रुटी: {str(e)}")
    def generate_income_expense_report(self, from_date, to_date):
        try:
            income = self.db.fetch_all('''
                SELECT income_date, category, amount, payment_method
                FROM income
                WHERE DATE(income_date) BETWEEN ? AND ?
                ORDER BY income_date
            ''', (from_date, to_date))
            expenses = self.db.fetch_all('''
                SELECT expense_date, category, amount, payment_method
                FROM expenses
                WHERE DATE(expense_date) BETWEEN ? AND ?
                ORDER BY expense_date
            ''', (from_date, to_date))
            self.report_table.setColumnCount(4)
            self.report_table.setHorizontalHeaderLabels([
                "तारीख", "श्रेणी", "रक्कम", "पद्धत"
            ])
            total_rows = len(income) + len(expenses)
            self.report_table.setRowCount(total_rows)
            row = 0
            total_income = 0
            total_expense = 0
            for inc in income:
                items = list(inc)
                items[2] = f"+ ₹ {items[2]:.2f}"
                for j in range(4):
                    item = QTableWidgetItem(str(items[j]))
                    if j == 2:
                        item.setForeground(Qt.green)
                    self.report_table.setItem(row, j, item)
                row += 1
                total_income += inc[2] or 0
            for exp in expenses:
                items = list(exp)
                items[2] = f"- ₹ {items[2]:.2f}"
                for j in range(4):
                    item = QTableWidgetItem(str(items[j]))
                    if j == 2:
                        item.setForeground(Qt.red)
                    self.report_table.setItem(row, j, item)
                row += 1
                total_expense += exp[2] or 0
            net_profit = total_income - total_expense
            summary = f"एकूण उत्पन्न: ₹ {total_income:.2f}\n"
            summary += f"एकूण खर्च: ₹ {total_expense:.2f}\n"
            summary += f"निव्वळ नफा: ₹ {net_profit:.2f}"
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def generate_due_report(self, udhari_type="ग्राहक उधारी (येणे)"):
        try:
            if udhari_type == "ग्राहक उधारी (येणे)":
                party_type_filter = "customer"
                report_title = "ग्राहक उधारी अहवाल (येणे)"
            else:
                party_type_filter = "supplier"
                report_title = "पुरवठादार उधारी अहवाल (देणे)"
            dues = self.db.fetch_all('''
                SELECT p.name, p.party_type, p.current_balance, p.phone, p.gst_no, COALESCE(p.credit_limit, 0)
                FROM parties p
                WHERE p.current_balance > 0 AND p.party_type = ?
                ORDER BY p.current_balance DESC
            ''', (party_type_filter,))
            self.report_table.setColumnCount(6)
            self.report_table.setHorizontalHeaderLabels([
                "नाव", "प्रकार", "उधारी", "फोन", "GST", "क्रेडिट लिमिट"
            ])
            self.report_table.setRowCount(len(dues))
            total_due = 0
            over_limit = 0
            for i, due in enumerate(dues):
                for j in range(6):
                    value = due[j] if due[j] is not None else ""
                    self.report_table.setItem(i, j, QTableWidgetItem(str(value)))
                total_due += due[2] or 0
                if due[2] and due[5] and due[2] > due[5]:
                    over_limit += 1
                    for j in range(6):
                        cell = self.report_table.item(i, j)
                        if cell:
                            cell.setBackground(Qt.red)
                            cell.setForeground(Qt.white)
            summary = f"{report_title}\n"
            summary += f"एकूण उधारी: ₹ {total_due:.2f}\n"
            summary += f"एकूण नोंदी: {len(dues)}\n"
            summary += f"क्रेडिट लिमिट ओलांडलेले: {over_limit}"
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def generate_daily_report(self, from_date, to_date):
        try:
            # केवल transaction दिन fetch करो (सभी दिन नहीं)
            transaction_dates = self.db.fetch_all('''
                SELECT DISTINCT DATE(sales_date) as trans_date FROM sales
                WHERE DATE(sales_date) BETWEEN ? AND ?
                UNION
                SELECT DISTINCT DATE(purchase_date) FROM purchases
                WHERE DATE(purchase_date) BETWEEN ? AND ?
                UNION
                SELECT DISTINCT DATE(income_date) FROM income
                WHERE DATE(income_date) BETWEEN ? AND ?
                UNION
                SELECT DISTINCT DATE(expense_date) FROM expenses
                WHERE DATE(expense_date) BETWEEN ? AND ?
                ORDER BY trans_date DESC
            ''', (from_date, to_date, from_date, to_date, 
                  from_date, to_date, from_date, to_date))
            
            report_data = []
            for date_row in transaction_dates:
                current_date = str(date_row[0])
                
                sales = self.db.fetch_one('''
                    SELECT COALESCE(COUNT(*), 0), COALESCE(SUM(grand_total), 0),
                           COALESCE(SUM(paid_amount), 0)
                    FROM sales WHERE DATE(sales_date) = ?
                ''', (current_date,))
                
                purchases = self.db.fetch_one('''
                    SELECT COALESCE(COUNT(*), 0), COALESCE(SUM(grand_total), 0),
                           COALESCE(SUM(paid_amount), 0)
                    FROM purchases WHERE DATE(purchase_date) = ?
                ''', (current_date,))
                
                income = self.db.fetch_one('''
                    SELECT COALESCE(SUM(amount), 0) FROM income WHERE DATE(income_date) = ?
                ''', (current_date,))
                
                expense = self.db.fetch_one('''
                    SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE DATE(expense_date) = ?
                ''', (current_date,))
                
                report_data.append([
                    current_date,
                    sales[0] if sales else 0,
                    sales[1] if sales else 0,
                    purchases[0] if purchases else 0,
                    purchases[1] if purchases else 0,
                    income[0] if income else 0,
                    expense[0] if expense else 0,
                    (income[0] if income else 0) + (sales[1] if sales else 0) -
                    (expense[0] if expense else 0) - (purchases[1] if purchases else 0)
                ])
            
            self.report_table.setColumnCount(8)
            self.report_table.setHorizontalHeaderLabels([
                "तारीख", "विक्री संख्या", "विक्री रक्कम", "खरेदी संख्या",
                "खरेदी रक्कम", "उत्पन्न", "खर्च", "नफा"
            ])
            self.report_table.setRowCount(len(report_data))
            
            total_sales = 0
            total_purchases = 0
            total_income = 0
            total_expense = 0
            total_profit = 0
            
            for i, data in enumerate(report_data):
                for j in range(8):
                    item = QTableWidgetItem(f"₹ {data[j]:.2f}" if j in [2,4,5,6,7] and isinstance(data[j], (int, float)) else str(data[j]))
                    if j == 7:
                        if data[j] > 0:
                            item.setForeground(Qt.green)
                        elif data[j] < 0:
                            item.setForeground(Qt.red)
                    self.report_table.setItem(i, j, item)
                
                total_sales += data[2]
                total_purchases += data[4]
                total_income += data[5]
                total_expense += data[6]
                total_profit += data[7]
            
            summary = "दैनंदिन अहवाल\n"
            summary += f"एकूण विक्री: ₹ {total_sales:.2f}\n"
            summary += f"एकूण खरेदी: ₹ {total_purchases:.2f}\n"
            summary += f"एकूण उत्पन्न: ₹ {total_income:.2f}\n"
            summary += f"एकूण खर्च: ₹ {total_expense:.2f}\n"
            summary += f"एकूण नफा/तोटा: ₹ {total_profit:.2f}"
            
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def generate_profit_loss_report(self, from_date, to_date):
        try:
            sales_data = self.db.fetch_one('''
                SELECT COALESCE(SUM(grand_total), 0), COALESCE(SUM(gst_total), 0),
                       COALESCE(COUNT(*), 0)
                FROM sales WHERE DATE(sales_date) BETWEEN ? AND ?
            ''', (from_date, to_date))
            purchase_data = self.db.fetch_one('''
                SELECT COALESCE(SUM(grand_total), 0), COALESCE(SUM(gst_total), 0),
                       COALESCE(COUNT(*), 0)
                FROM purchases WHERE DATE(purchase_date) BETWEEN ? AND ?
            ''', (from_date, to_date))
            income_data = self.db.fetch_one('''
                SELECT COALESCE(SUM(amount), 0), COALESCE(COUNT(*), 0)
                FROM income WHERE DATE(income_date) BETWEEN ? AND ?
            ''', (from_date, to_date))
            expense_data = self.db.fetch_one('''
                SELECT COALESCE(SUM(amount), 0), COALESCE(COUNT(*), 0)
                FROM expenses WHERE DATE(expense_date) BETWEEN ? AND ?
            ''', (from_date, to_date))
            self.report_table.setColumnCount(4)
            self.report_table.setHorizontalHeaderLabels(["श्रेणी", "रक्कम", "GST", "व्यवहार"])
            data = [
                ["विक्री", sales_data[0] - sales_data[1], sales_data[1], sales_data[2]],
                ["खरेदी", purchase_data[0] - purchase_data[1], purchase_data[1], purchase_data[2]],
                ["उत्पन्न", income_data[0], 0, income_data[1]],
                ["खर्च", expense_data[0], 0, expense_data[1]],
            ]
            self.report_table.setRowCount(4)
            for i, row in enumerate(data):
                for j in range(4):
                    item = QTableWidgetItem(f"₹ {row[j]:.2f}" if j in [1,2] and isinstance(row[j], (int, float)) else str(row[j]))
                    if i == 0:
                        item.setForeground(Qt.green)
                    elif i == 1:
                        item.setForeground(Qt.red)
                    self.report_table.setItem(i, j, item)
            gross_profit = (sales_data[0] - sales_data[1]) - (purchase_data[0] - purchase_data[1])
            net_profit = gross_profit + income_data[0] - expense_data[0]
            summary = f"एकूण विक्री: ₹ {sales_data[0]:.2f}\n"
            summary += f"एकूण खरेदी: ₹ {purchase_data[0]:.2f}\n"
            summary += f"एकूण उत्पन्न: ₹ {income_data[0]:.2f}\n"
            summary += f"एकूण खर्च: ₹ {expense_data[0]:.2f}\n"
            summary += f"एकूण GST संकलन: ₹ {sales_data[1]:.2f}\n"
            summary += f"एकूण GST भरणा: ₹ {purchase_data[1]:.2f}\n"
            summary += f"एकूण नफा: ₹ {net_profit:.2f}"
            self.report_summary.setText(summary)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल तयार करताना त्रुटी: {str(e)}")
    def _get_pdf_unicode_font(self):
        """PDF साठी Unicode font register करा - Marathi/Devanagari support"""
        font_name = 'UnicodeSans'
        try:
            if font_name in pdfmetrics.getRegisteredFontNames():
                return font_name
        except:
            pass
        font_paths = [
            'C:/Windows/Fonts/mangal.ttf',
            'C:/Windows/Fonts/Mangal.ttf',
            'C:/Windows/Fonts/MANGAL.TTF',
            'C:/Windows/Fonts/mangalb.ttf',
            'C:/Windows/Fonts/MangalRegular.ttf',
            'C:/Windows/Fonts/NotoSansDevanagari-Regular.ttf',
            'C:/Windows/Fonts/NotoSans-Regular.ttf',
            'C:/Windows/Fonts/arial.ttf',
            'C:/Windows/Fonts/Arial.ttf',
            'C:/Windows/Fonts/seguisym.ttf',
            '/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf',
            '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
            '/usr/share/fonts/truetype/freefont/FreeSans.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
            '/usr/share/fonts/mangal/mangal.ttf',
            '/Library/Fonts/Arial.ttf',
            '/System/Library/Fonts/Supplemental/Arial.ttf',
        ]
        script_dir = os.path.dirname(os.path.abspath(__file__))
        for fname in ['mangal.ttf', 'Mangal.ttf', 'MANGAL.TTF', 'NotoSansDevanagari-Regular.ttf',
                      'NotoSans-Regular.ttf', 'FreeSans.ttf', 'DejaVuSans.ttf', 'arial.ttf']:
            font_paths.insert(0, os.path.join(script_dir, 'fonts', fname))
            font_paths.insert(0, os.path.join(script_dir, fname))
        for path in font_paths:
            if os.path.exists(path):
                try:
                    pdfmetrics.registerFont(TTFont(font_name, path))
                    return font_name
                except Exception as e:
                    print(f"Font register error ({path}): {e}")
                    continue
        return None  # fallback - Helvetica वापरावे लागेल
    def _safe_pdf_string(self, text):
        """PDF साठी safe string - Unicode नसल्यास ASCII fallback"""
        if not text:
            return ''
        try:
            return ''.join(c if ord(c) < 128 else '?' for c in str(text))
        except:
            return str(text)
    def export_report_pdf(self):
        try:
            filename, _ = QFileDialog.getSaveFileName(self, "PDF जतन करा", f"{self.report_type.currentText()}.pdf", "PDF Files (*.pdf)")
            if filename:
                c = canvas.Canvas(filename, pagesize=A4)
                width, height = A4
                uni_font = self._get_pdf_unicode_font()
                def set_font(style='normal', size=10):
                    if uni_font:
                        c.setFont(uni_font, size)
                    else:
                        if 'Bold' in style or style == 'bold':
                            c.setFont("Helvetica-Bold", size)
                        else:
                            c.setFont("Helvetica", size)
                def draw_text(x, y, text):
                    if not uni_font:
                        safe = ''
                        for ch in str(text):
                            if ord(ch) < 128:
                                safe += ch
                            elif ch == '₹':
                                safe += 'Rs.'
                            elif ch in '०१२३४५६७८९':
                                safe += str('०१२३४५६७८९'.index(ch))
                            else:
                                safe += ch if ord(ch) < 256 else '?'
                        c.drawString(x, y, safe)
                    else:
                        c.drawString(x, y, str(text))
                set_font('bold', 16)
                report_title = self.report_type.currentText()
                draw_text(50, height - 50, report_title)
                set_font('normal', 10)
                date_text = (f"From: {self.report_from_date.date().toString('dd-MM-yyyy')} "
                            f"To: {self.report_to_date.date().toString('dd-MM-yyyy')}")
                draw_text(50, height - 70, date_text)
                c.line(40, height - 80, width - 40, height - 80)
                y = height - 100
                set_font('bold', 9)
                col_count = self.report_table.columnCount()
                col_width = min(100, (width - 80) / max(col_count, 1))
                for col in range(col_count):
                    header = self.report_table.horizontalHeaderItem(col)
                    if header:
                        draw_text(50 + (col * col_width), y, header.text())
                y -= 5
                c.line(40, y, width - 40, y)
                y -= 15
                set_font('normal', 8)
                for row in range(self.report_table.rowCount()):
                    if y < 60:
                        c.showPage()
                        y = height - 50
                        set_font('normal', 8)
                    for col in range(self.report_table.columnCount()):
                        item = self.report_table.item(row, col)
                        if item:
                            text = item.text()
                            if '₹' in text or col in [1,2,3,4,5]:
                                try:
                                    val = float(text.replace('₹','').replace('Rs.','').replace(',','').strip())
                                    if val > 0:
                                        c.setFillColor(colors.HexColor('#1a7a1a'))
                                    elif val < 0:
                                        c.setFillColor(colors.red)
                                    else:
                                        c.setFillColor(colors.black)
                                except:
                                    c.setFillColor(colors.black)
                            draw_text(50 + (col * col_width), y, text[:25])
                            c.setFillColor(colors.black)
                    y -= 14
                y -= 10
                c.line(40, y + 5, width - 40, y + 5)
                set_font('bold', 11)
                draw_text(50, y - 5, "Summary / सारांश:")
                y -= 20
                set_font('normal', 9)
                for line in self.report_summary.toPlainText().split('\n'):
                    if line.strip():
                        if y < 60:
                            c.showPage()
                            y = height - 50
                            set_font('normal', 9)
                        draw_text(50, y, line)
                        y -= 14
                c.save()
                if uni_font:
                    show_info(self, "यश", f"अहवाल PDF मध्ये जतन केला:\n{filename}")
                else:
                    show_info(self, "यश", f"PDF जतन झाली: {filename}\n\n"
                        "टीप: Unicode font न मिळाल्याने मराठी मजकूर दिसणार नाही.\n"
                        "NotoSans-Regular.ttf किंवा FreeSans.ttf फाइल\n"
                        "program च्या folder मध्ये ठेवा.")
        except Exception as e:
            show_warning(self, "त्रुटी", f"PDF एक्सपोर्ट करताना त्रुटी: {str(e)}")
    def print_report_html(self):
        """अहवाल HTML मध्ये तयार करून browser मध्ये उघडा"""
        try:
            import tempfile
            import webbrowser
            report_title = self.report_type.currentText()
            from_date = self.report_from_date.date().toString('dd-MM-yyyy')
            to_date = self.report_to_date.date().toString('dd-MM-yyyy')
            settings = self.db.fetch_one("SELECT * FROM settings WHERE id=1")
            shop_name = settings[1] if settings and settings[1] else 'दुकान व्यवस्थापन'
            shop_address = settings[2] if settings and settings[2] else ''
            shop_phone = settings[4] if settings and settings[4] else ''
            col_count = self.report_table.columnCount()
            row_count = self.report_table.rowCount()
            headers = []
            for col in range(col_count):
                h = self.report_table.horizontalHeaderItem(col)
                headers.append(h.text() if h else '')
            header_html = ''.join(f'<th>{h}</th>' for h in headers)
            rows_html = ''
            for row in range(row_count):
                bg = '#f9f9f9' if row % 2 == 0 else '#ffffff'
                row_html = f'<tr style="background:{bg}">'
                for col in range(col_count):
                    item = self.report_table.item(row, col)
                    cell_text = item.text() if item else ''
                    row_html += f'<td>{cell_text}</td>'
                row_html += '</tr>'
                rows_html += row_html
            summary_text = self.report_summary.toPlainText().replace('\n', '<br>')
            html = f"""<!DOCTYPE html>
<html lang="mr">
<head>
<meta charset="UTF-8">
<title>{report_title} - {shop_name}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 20px; background: #fff; }}
  .header {{ text-align: center; border-bottom: 2px solid #4CAF50; padding-bottom: 10px; margin-bottom: 15px; }}
  .header h1 {{ color: #4CAF50; margin: 0; font-size: 22px; }}
  .header h2 {{ color: #333; margin: 5px 0; font-size: 16px; }}
  .header p {{ color: #666; margin: 3px 0; font-size: 13px; }}
  .date-range {{ text-align: center; color: #555; margin-bottom: 15px; font-size: 13px; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; font-size: 13px; }}
  th {{ background-color: #4CAF50; color: white; padding: 10px 8px; text-align: left; }}
  td {{ padding: 8px; border-bottom: 1px solid #ddd; }}
  .summary {{ background: #f5f5f5; border: 1px solid #ddd; border-radius: 5px; padding: 12px; margin-top: 10px; font-size: 13px; line-height: 1.8; }}
  .summary h3 {{ color: #4CAF50; margin: 0 0 8px 0; }}
  .print-btn {{ display: block; margin: 20px auto; padding: 12px 30px; background: #4CAF50; color: white; border: none; border-radius: 5px; font-size: 15px; font-weight: bold; cursor: pointer; }}
  .print-btn:hover {{ background: #388E3C; }}
  @media print {{ .print-btn {{ display: none; }} body {{ margin: 5px; }} }}
</style>
</head>
<body>
<div class="header">
  <h1>{shop_name}</h1>
  <h2>{report_title}</h2>
  <p>{shop_address}</p>
  <p>📞 {shop_phone}</p>
</div>
<div class="date-range">📅 कालावधी: {from_date} ते {to_date}</div>
<button class="print-btn" onclick="window.print()">🖨️ प्रिंट करा</button>
<table>
  <thead><tr>{header_html}</tr></thead>
  <tbody>{rows_html}</tbody>
</table>
<div class="summary">
  <h3>📋 सारांश</h3>
  {summary_text}
</div>
<button class="print-btn" onclick="window.print()">🖨️ प्रिंट करा</button>
</body>
</html>"""
            with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
                f.write(html)
                temp_path = f.name
            webbrowser.open(f'file:///{temp_path}')
            self.statusBar().showMessage("✅ अहवाल browser मध्ये उघडला - तेथून प्रिंट करा!", 5000)
        except Exception as e:
            show_warning(self, "त्रुटी", f"अहवाल HTML तयार करताना त्रुटी: {str(e)}")
    def create_settings_tab(self):
        widget = QWidget()
        main_layout = QVBoxLayout(widget)
        main_layout.setSpacing(10)
        settings_tabs = QTabWidget()
        settings_tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #cccccc;
                background-color: white;
                border-radius: 5px;
            }
            QTabBar::tab {
                background-color: #f0f0f0;
                border: 1px solid #cccccc;
                padding: 12px 23px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #4CAF50;
                color: white;
                border-color: #4CAF50;
            }
            QTabBar::tab:hover:!selected {
                background-color: #e0e0e0;
            }
        """)
        shop_tab = self.create_shop_settings_tab()
        settings_tabs.addTab(shop_tab, "🏪 दुकान सेटिंग ")
        printing_tab = self.create_printing_settings_tab()
        settings_tabs.addTab(printing_tab, "🖨️ प्रिंटिंग सेटिंग ")
        backup_tab = self.create_backup_settings_tab()
        settings_tabs.addTab(backup_tab, "💾 बॅकअप सेटिंग ")
        user_tab = self.create_user_settings_tab()
        settings_tabs.addTab(user_tab, "👥 यूजर सेटिंग ")
        help_tab = self.create_about_tab()
        settings_tabs.addTab(help_tab, "ℹ️ आमच्या विषयी ")
        def _on_subtab_changed(idx):
            for delay in (0, 40, 120, 280):
                QTimer.singleShot(delay, self._ensure_statusbar_visible)
            QTimer.singleShot(350, self._install_hover_filters)
            if idx == 1:
                QTimer.singleShot(100, self.load_printing_settings)
            elif idx == 2:
                QTimer.singleShot(100, self.load_backup_settings_from_file)
        settings_tabs.currentChanged.connect(_on_subtab_changed)
        main_layout.addWidget(settings_tabs)
        self.load_settings_data()
        QTimer.singleShot(200, self.load_printing_settings)
        QTimer.singleShot(250, self.load_backup_settings_from_file)
        return widget
    def create_about_tab(self):
        """आमच्या विषयी - Software माहिती व संपर्क"""
        widget = QWidget()
        main_layout = QVBoxLayout(widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)
        
        about_tabs = QTabWidget()
        about_tabs.setStyleSheet("""
            QTabBar::tab { padding: 8px 16px; font-size: 12px; }
            QTabBar::tab:selected { background: #4CAF50; color: white; font-weight: bold; }
        """)
        
        # Software माहिती Tab
        software_tab = QWidget()
        software_layout = QVBoxLayout(software_tab)
        software_layout.setContentsMargins(20, 20, 20, 20)
        software_layout.setSpacing(15)
        
        # Software Info
        info_group = QGroupBox("📱 Software माहिती")
        info_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold; font-size: 14px;
                border: 2px solid #4CAF50; border-radius: 8px;
                margin-top: 10px; padding-top: 10px;
            }
            QGroupBox::title { color: #4CAF50; }
        """)
        info_layout = QFormLayout(info_group)
        
        info_layout.addRow(QLabel("📦 Software नाव:"), QLabel("myShop"))
        info_layout.addRow(QLabel("🔢 आवृत्ती:"), QLabel("v2.01"))
        info_layout.addRow(QLabel("📅 प्रकाशन तारीख:"), QLabel("2026"))
        info_layout.addRow(QLabel("🌐 भाषा:"), QLabel("मराठी"))
        info_layout.addRow(QLabel("💻 Platform:"), QLabel("Windows / Linux / Mac"))
        info_layout.addRow(QLabel("📝 लायसन्स:"), QLabel("Professional"))
        
        software_layout.addWidget(info_group)
        
        features_group = QGroupBox("✨ मुख्य वैशिष्ट्ये")
        features_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold; font-size: 12px;
                border: 2px solid #2196F3; border-radius: 8px;
                margin-top: 10px; padding-top: 10px;
            }
            QGroupBox::title { color: #2196F3; }
        """)
        features_layout = QVBoxLayout(features_group)
        
        features = [
            "✓ पूर्ण विक्री व खरेदी व्यवस्थापन",
            "✓ स्टॉक व इन्व्हेंटरी ट्रॅकिंग",
            "✓ ग्राहक व पुरवठादार व्यवस्थापन",
            "✓ GST गणना व हिशोब",
            "✓ मराठी अंकांचे समर्थन",
            "✓ थर्मल प्रिंटर समर्थन",
            "✓ विस्तृत अहवाल व विश्लेषण",
            "✓ बॅकअप व डेटा सुरक्षा"
        ]
        
        for feature in features:
            features_layout.addWidget(QLabel(feature))
        
        software_layout.addWidget(features_group)
        software_layout.addStretch()
        
        # संपर्क माहिती Tab
        contact_tab = QWidget()
        contact_layout = QVBoxLayout(contact_tab)
        contact_layout.setContentsMargins(20, 20, 20, 20)
        contact_layout.setSpacing(15)
        
        developer_group = QGroupBox("👨‍💻 डेव्हलपर माहिती")
        developer_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold; font-size: 14px;
                border: 2px solid #FF9800; border-radius: 8px;
                margin-top: 10px; padding-top: 10px;
            }
            QGroupBox::title { color: #FF9800; }
        """)
        dev_layout = QFormLayout(developer_group)
        
        dev_layout.addRow(QLabel("👤 डेव्हलपर:"), QLabel("myShop Development Team"))
        dev_layout.addRow(QLabel("📧 ईमेल:"), QLabel("support@myshop.in"))
        dev_layout.addRow(QLabel("📞 फोन:"), QLabel("+91-XXXXXXXXXX"))
        dev_layout.addRow(QLabel("🌐 वेबसाइट:"), QLabel("www.myshop.in"))
        dev_layout.addRow(QLabel("🏢 कंपनी:"), QLabel("myShop Solutions"))
        
        contact_layout.addWidget(developer_group)
        
        support_group = QGroupBox("🆘 समर्थन")
        support_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold; font-size: 12px;
                border: 2px solid #E91E63; border-radius: 8px;
                margin-top: 10px; padding-top: 10px;
            }
            QGroupBox::title { color: #E91E63; }
        """)
        support_layout = QVBoxLayout(support_group)
        
        support_text = QTextEdit()
        support_text.setReadOnly(True)
        support_text.setMaximumHeight(120)
        support_text.setPlainText("""समस्या किंवा सुझाव के लिए हमें संपर्क करें:

📧 Email: support@myshop.in
📞 Phone: +91-XXXXXXXXXX
⏰ समर्थन समय: सोमवार - शुक्रवार, 10 AM - 6 PM

धन्यवाद! myShop का उपयोग करने के लिए।""")
        support_layout.addWidget(support_text)
        
        contact_layout.addWidget(support_group)
        contact_layout.addStretch()
        
        # Add tabs
        about_tabs.addTab(software_tab, "📱 Software माहिती")
        about_tabs.addTab(contact_tab, "📞 संपर्क माहिती")
        
        main_layout.addWidget(about_tabs)
        return widget
    def create_shop_settings_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        two_col_layout = QHBoxLayout()
        two_col_layout.setSpacing(20)
        shop_group = QGroupBox("दुकान माहिती ")
        shop_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #4CAF50;
            }
        """)
        shop_layout = QFormLayout(shop_group)
        shop_layout.setVerticalSpacing(15)
        shop_layout.setLabelAlignment(Qt.AlignRight)
        self.shop_name = FocusLineEdit()
        self.shop_name.setMinimumHeight(35)
        self.shop_name.setPlaceholderText("तुमच्या दुकानाचे नाव")
        shop_layout.addRow("दुकानाचे नाव:", self.shop_name)
        self.shop_address = QTextEdit()
        self.shop_address.setMaximumHeight(80)
        self.shop_address.setPlaceholderText("दुकानाचा पूर्ण पत्ता")
        shop_layout.addRow("पत्ता:", self.shop_address)
        self.shop_phone = FocusLineEdit()
        self.shop_phone.setMinimumHeight(35)
        self.shop_phone.setPlaceholderText("मोबाइल नंबर")
        shop_layout.addRow("फोन:", self.shop_phone)
        self.shop_email = FocusLineEdit()
        self.shop_email.setMinimumHeight(35)
        self.shop_email.setPlaceholderText("ईमेल पत्ता")
        shop_layout.addRow("ईमेल:", self.shop_email)
        self.shop_gst = FocusLineEdit()
        self.shop_gst.setMinimumHeight(35)
        self.shop_gst.setPlaceholderText("GST क्रमांक")
        shop_layout.addRow("GST क्र.:", self.shop_gst)
        self.shop_pan = FocusLineEdit()
        self.shop_pan.setMinimumHeight(35)
        self.shop_pan.setPlaceholderText("PAN क्रमांक")
        shop_layout.addRow("PAN क्र.:", self.shop_pan)
        self.invoice_prefix = FocusLineEdit()
        self.invoice_prefix.setMinimumHeight(35)
        self.invoice_prefix.setPlaceholderText("उदा. INV")
        shop_layout.addRow("इनव्हॉइस उपसर्ग:", self.invoice_prefix)
        self.currency_symbol = FocusLineEdit()
        self.currency_symbol.setMinimumHeight(35)
        self.currency_symbol.setPlaceholderText("उदा. ₹")
        self.currency_symbol.setText("₹")
        shop_layout.addRow("चलन चिन्ह:", self.currency_symbol)
        left_col = QVBoxLayout()
        left_col.addWidget(shop_group)
        left_col.addStretch()
        gst_group = QGroupBox("GST सेटिंग ")
        gst_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #FF9800;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #FF9800;
            }
        """)
        gst_layout = QFormLayout(gst_group)
        gst_layout.setVerticalSpacing(15)
        gst_layout.setLabelAlignment(Qt.AlignRight)
        self.default_gst = NumberLineEdit()
        self.default_gst.setRange(0, 28)
        self.default_gst.setValue(18)
        self.default_gst.setSuffix(" %")
        self.default_gst.setMinimumHeight(35)
        gst_layout.addRow("डीफॉल्ट GST दर:", self.default_gst)
        self.default_hsn = FocusLineEdit()
        self.default_hsn.setMinimumHeight(35)
        self.default_hsn.setPlaceholderText("उदा. 9983")
        gst_layout.addRow("डीफॉल्ट HSN कोड:", self.default_hsn)
        report_group = QGroupBox("GST अहवाल सेटिंग")
        report_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #2196F3;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #2196F3;
            }
        """)
        report_layout = QFormLayout(report_group)
        self.gst_rounding = QCheckBox("GST रक्कम राउंड करा (दोन दशांश स्थळे)")
        self.gst_rounding.setChecked(True)
        report_layout.addRow("", self.gst_rounding)
        self.gst_reminder = QCheckBox("GST फाइलिंग रिमाइंडर दाखवा ")
        self.gst_reminder.setChecked(True)
        report_layout.addRow("", self.gst_reminder)
        right_col = QVBoxLayout()
        right_col.addWidget(gst_group)
        right_col.addWidget(report_group)
        right_col.addStretch()
        two_col_layout.addLayout(left_col, 1)
        two_col_layout.addLayout(right_col, 1)
        layout.addLayout(two_col_layout)
        save_btn = QPushButton("💾 सेटिंग जतन करा")
        save_btn.setMinimumHeight(45)
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)
        return widget
    def create_printing_settings_tab(self):
        """प्रिंटिंग सेटिंग टॅब - डावीकडे सेटिंग्ज, उजवीकडे प्रीव्ह्यू"""
        widget = QWidget()
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout = QHBoxLayout(widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)
        left_inner = QWidget()
        left_layout = QVBoxLayout(left_inner)
        left_layout.setContentsMargins(5, 5, 5, 5)
        left_layout.setSpacing(10)
        print_group = QGroupBox("🖨️ प्रिंटिंग सेटिंग")
        print_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold; font-size: 14px;
                border: 2px solid #9C27B0; border-radius: 8px;
                margin-top: 10px; padding-top: 10px; background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 10px;
                padding: 0 10px 0 10px; color: #9C27B0;
            }
        """)
        print_layout = QFormLayout(print_group)
        print_layout.setVerticalSpacing(12)
        print_layout.setLabelAlignment(Qt.AlignRight)
        printer_row = QHBoxLayout()
        printer_row.setSpacing(8)
        pname_col = QVBoxLayout()
        pname_col.setSpacing(3)
        pname_col.addWidget(QLabel("प्रिंटर नाव:"))
        self.printer_name = QComboBox()
        self.printer_name.setMinimumHeight(34)
        self.printer_name.setEditable(True)
        self.printer_name.addItem("डीफॉल्ट प्रिंटर")
        self.printer_name.setToolTip("वापरायचा प्रिंटर निवडा")
        self.printer_name.currentTextChanged.connect(self.update_bill_preview)
        pname_col.addWidget(self.printer_name)
        printer_row.addLayout(pname_col, 3)
        pport_col = QVBoxLayout()
        pport_col.setSpacing(3)
        pport_col.addWidget(QLabel("पोर्ट:"))
        port_h = QHBoxLayout()
        port_h.setSpacing(4)
        self.printer_port = QComboBox()
        self.printer_port.setMinimumHeight(34)
        self.printer_port.setEditable(True)
        self.printer_port.addItems(["USB001", "COM1", "COM2", "COM3", "COM4", "LPT1", "FILE:"])
        self.printer_port.setCurrentText("USB001")
        self.printer_port.setToolTip("प्रिंटर पोर्ट निवडा")
        port_h.addWidget(self.printer_port)
        detect_btn = QPushButton("🔍")
        detect_btn.setMinimumHeight(34)
        detect_btn.setMaximumWidth(36)
        detect_btn.setToolTip("उपलब्ध पोर्ट शोधा")
        detect_btn.setStyleSheet("QPushButton{background:#2196F3;color:white;border-radius:4px;font-size:14px;padding:0;} QPushButton:hover{background:#1976D2;}")
        detect_btn.clicked.connect(self.detect_printer_ports)
        port_h.addWidget(detect_btn)
        pport_col.addLayout(port_h)
        printer_row.addLayout(pport_col, 2)
        test_btn_col = QVBoxLayout()
        test_btn_col.setSpacing(3)
        test_btn_col.addWidget(QLabel(""))   # label space साठी
        test_print_btn = QPushButton("🧪 टेस्ट प्रिंट")
        test_print_btn.setMinimumHeight(34)
        test_print_btn.setMinimumWidth(110)
        test_print_btn.setMaximumWidth(130)
        test_print_btn.setToolTip("चाचणी बिल प्रिंट करा")
        test_print_btn.setStyleSheet("""
            QPushButton{background-color:#607D8B;color:white;border:none;
                border-radius:4px;font-size:12px;font-weight:bold;padding:4px 8px;}
            QPushButton:hover{background-color:#546E7A;}
            QPushButton:pressed{background-color:#455A64;}
        """)
        test_print_btn.clicked.connect(self.test_print)
        test_btn_col.addWidget(test_print_btn)
        printer_row.addLayout(test_btn_col, 2)
        print_layout.addRow("", printer_row)
        paper_font_row = QHBoxLayout()
        paper_font_row.setSpacing(10)
        paper_col = QVBoxLayout()
        paper_col.setSpacing(3)
        paper_col.addWidget(QLabel("पेपर आकार:"))
        self.paper_size = QComboBox()
        self.paper_size.setMinimumHeight(34)
        self.paper_size.addItems(["थर्मल 80mm (स्टँडर्ड)", "थर्मल 58mm (लहान)", "A4", "A5", "Letter", "कस्टम 14cm x 21cm"])
        self.paper_size.setToolTip("बिल पेपर आकार निवडा")
        self.paper_size.currentTextChanged.connect(self.update_bill_preview)
        paper_col.addWidget(self.paper_size)
        paper_font_row.addLayout(paper_col, 2)
        font_col = QVBoxLayout()
        font_col.setSpacing(3)
        font_col.addWidget(QLabel("फॉन्ट:"))
        font_h = QHBoxLayout()
        font_h.setSpacing(5)
        self.bill_font_family = QComboBox()
        self.bill_font_family.setMinimumHeight(34)
        self.bill_font_family.addItems(["कूरियर न्यू", "एरियल", "तामिळ", "संस-सेरिफ", "मोनोस्पेस"])
        self.bill_font_family.setCurrentText("कूरियर न्यू")
        self.bill_font_family.setToolTip("बिल फॉन्ट निवडा")
        self.bill_font_family.currentTextChanged.connect(self.update_bill_preview)
        font_h.addWidget(self.bill_font_family, 3)
        self.bill_font_size = IntNumberLineEdit()
        self.bill_font_size.setMinimum(6)
        self.bill_font_size.setMaximum(24)
        self.bill_font_size.setValue(10)
        self.bill_font_size.setSuffix("px")
        self.bill_font_size.setMinimumHeight(34)
        self.bill_font_size.setMaximumWidth(60)
        self.bill_font_size.setToolTip("फॉन्ट साइज")
        self.bill_font_size.valueChanged.connect(self.update_bill_preview)
        font_h.addWidget(self.bill_font_size, 1)
        self.bold_font = QCheckBox("बोल्ड")
        self.bold_font.setToolTip("बोल्ड फॉन्ट वापरा")
        self.bold_font.stateChanged.connect(self.update_bill_preview)
        font_h.addWidget(self.bold_font)
        font_col.addLayout(font_h)
        paper_font_row.addLayout(font_col, 3)
        hdr_font_col = QVBoxLayout()
        hdr_font_col.setSpacing(3)
        hdr_font_col.addWidget(QLabel("हेडर px:"))
        self.header_font_size = IntNumberLineEdit()
        self.header_font_size.setMinimum(8)
        self.header_font_size.setMaximum(28)
        self.header_font_size.setValue(14)
        self.header_font_size.setSuffix("px")
        self.header_font_size.setMinimumHeight(34)
        self.header_font_size.setToolTip("हेडर फॉन्ट साइज")
        self.header_font_size.valueChanged.connect(self.update_bill_preview)
        hdr_font_col.addWidget(self.header_font_size)
        paper_font_row.addLayout(hdr_font_col, 1)
        print_layout.addRow("", paper_font_row)
        self.print_header = QTextEdit()
        self.print_header.setMaximumHeight(55)
        self.print_header.setPlaceholderText("दुकानाचे नाव, पत्ता, फोन नंबर")
        self.print_header.setToolTip("बिलाच्या वर दिसणारा मजकूर")
        self.print_header.textChanged.connect(self.update_bill_preview)
        print_layout.addRow("बिल हेडर:", self.print_header)
        self.print_footer = QTextEdit()
        self.print_footer.setMaximumHeight(55)
        self.print_footer.setPlaceholderText("धन्यवाद! पुन्हा भेट द्या...")
        self.print_footer.setToolTip("बिलाच्या खाली दिसणारा मजकूर")
        self.print_footer.textChanged.connect(self.update_bill_preview)
        print_layout.addRow("बिल फूटर:", self.print_footer)
        style_row = QHBoxLayout()
        style_row.setSpacing(8)
        self.bill_style = QComboBox()
        self.bill_style.setMinimumHeight(34)
        self.bill_style.addItems(["स्टँडर्ड", "कॉम्पॅक्ट", "डिटेल्ड"])
        self.bill_style.setToolTip("बिल प्रदर्शन शैली")
        self.bill_style.currentTextChanged.connect(self.update_bill_preview)
        style_row.addWidget(self.bill_style, 3)
        self.print_copies = IntNumberLineEdit()
        self.print_copies.setMinimum(1)
        self.print_copies.setMaximum(5)
        self.print_copies.setValue(1)
        self.print_copies.setPrefix("प्रती:")
        self.print_copies.setMinimumHeight(34)
        self.print_copies.setMaximumWidth(90)
        self.print_copies.setToolTip("किती प्रती प्रिंट कराव्यात")
        style_row.addWidget(self.print_copies, 1)
        print_layout.addRow("बिल स्टाइल:", style_row)
        options_row = QHBoxLayout()
        options_row.setSpacing(16)
        self.print_logo = QCheckBox("🖼 लोगो")
        self.print_logo.setToolTip("बिलावर लोगो प्रिंट करा")
        self.print_logo.stateChanged.connect(self.update_bill_preview)
        options_row.addWidget(self.print_logo)
        self.print_terms = QCheckBox("📋 नियम")
        self.print_terms.setChecked(True)
        self.print_terms.setToolTip("नियम व शर्ती प्रिंट करा")
        self.print_terms.stateChanged.connect(self.update_bill_preview)
        options_row.addWidget(self.print_terms)
        self.print_barcode = QCheckBox("📊 बारकोड")
        self.print_barcode.setToolTip("बिलावर बारकोड प्रिंट करा")
        self.print_barcode.stateChanged.connect(self.update_bill_preview)
        options_row.addWidget(self.print_barcode)
        options_row.addStretch()
        print_layout.addRow("पर्याय:", options_row)
        left_layout.addWidget(print_group)
        save_print_btn = QPushButton("💾 प्रिंटिंग सेटिंग जतन करा")
        save_print_btn.setMinimumHeight(42)
        save_print_btn.setToolTip("सर्व प्रिंटिंग सेटिंग्ज डेटाबेसमध्ये जतन करा")
        save_print_btn.setStyleSheet("""
            QPushButton{background-color:#9C27B0;color:white;border:none;
                border-radius:5px;font-size:14px;font-weight:bold;}
            QPushButton:hover{background-color:#7B1FA2;}
            QPushButton:pressed{background-color:#6A1B9A;}
        """)
        save_print_btn.clicked.connect(self.save_printing_settings)
        left_layout.addWidget(save_print_btn)
        left_scroll = QScrollArea()
        left_scroll.setWidget(left_inner)
        left_scroll.setWidgetResizable(True)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        left_scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        left_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(8)
        preview_group = QGroupBox("👁️ बिल प्रीव्ह्यू")
        preview_group.setStyleSheet("""
            QGroupBox{font-weight:bold;font-size:14px;border:2px solid #4CAF50;
                border-radius:8px;margin-top:10px;padding-top:10px;background-color:white;}
            QGroupBox::title{subcontrol-origin:margin;left:10px;
                padding:0 10px 0 10px;color:#4CAF50;}
        """)
        preview_layout = QVBoxLayout(preview_group)
        toolbar_row = QHBoxLayout()
        toolbar_row.addWidget(QLabel("📄 प्रीव्ह्यू:"))
        toolbar_row.addStretch()
        refresh_btn = QPushButton("🔄 रिफ्रेश")
        refresh_btn.setMinimumHeight(30)
        refresh_btn.setMaximumWidth(100)
        refresh_btn.setToolTip("प्रीव्ह्यू अपडेट करा")
        refresh_btn.setStyleSheet("QPushButton{background:#2196F3;color:white;border-radius:4px;} QPushButton:hover{background:#1976D2;}")
        refresh_btn.clicked.connect(self.update_bill_preview)
        toolbar_row.addWidget(refresh_btn)
        preview_layout.addLayout(toolbar_row)
        self.bill_preview_text = QTextEdit()
        self.bill_preview_text.setReadOnly(True)
        self.bill_preview_text.setMinimumHeight(100)
        self.bill_preview_text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.bill_preview_text.setStyleSheet("""
            QTextEdit{font-family:'Courier New',monospace;background-color:#fafafa;
                border:2px solid #ddd;border-radius:5px;padding:10px;}
        """)
        preview_layout.addWidget(self.bill_preview_text)
        hint_lbl = QLabel("⬆️ वरील सेटिंग्ज बदलल्यास प्रीव्ह्यू आपोआप अपडेट होईल")
        hint_lbl.setStyleSheet("color:#666;font-size:11px;padding:4px;")
        hint_lbl.setAlignment(Qt.AlignCenter)
        preview_layout.addWidget(hint_lbl)
        right_layout.addWidget(preview_group)
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_scroll)
        splitter.addWidget(right_widget)
        splitter.setSizes([440, 440])
        splitter.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(splitter)
        QTimer.singleShot(120, self.update_bill_preview)
        return widget
    def detect_printer_ports(self):
        """सिस्टीमवर उपलब्ध प्रिंटर पोर्ट शोधा"""
        try:
            self.printer_name.clear()
            self.printer_name.addItem("डीफॉल्ट प्रिंटर")
            self.printer_port.clear()
            if os.name == 'nt':
                try:
                    import win32print
                    printers = win32print.EnumPrinters(2)
                    for printer in printers:
                        printer_name = printer[2]
                        self.printer_name.addItem(printer_name)
                    common_ports = ["USB001", "USB002", "USB003", "COM1", "COM2", "COM3", "COM4",
                                   "COM5", "COM6", "COM7", "COM8", "LPT1", "LPT2", "LPT3", "FILE:"]
                    for port in common_ports:
                        self.printer_port.addItem(port)
                    if self.printer_port.count() > 0:
                        self.printer_port.setCurrentIndex(0)
                    show_info(self, "यश", f"प्रिंटर आणि पोर्ट शोधले गेले.\n{self.printer_name.count()-1} प्रिंटर सापडले.")
                except ImportError:
                    common_ports = ["USB001", "COM1", "COM2", "COM3", "LPT1", "FILE:"]
                    for port in common_ports:
                        self.printer_port.addItem(port)
                    show_warning(self, "सूचना", "win32print मॉड्यूल नाही. सामान्य पोर्ट दाखवले.")
            else:
                common_ports = ["USB", "COM", "LPT", "FILE:"]
                for port in common_ports:
                    self.printer_port.addItem(port)
        except Exception as e:
            print(f"Port detection error: {e}")
            show_warning(self, "त्रुटी", f"पोर्ट शोधताना त्रुटी: {str(e)}")
    def test_print(self):
        """टेस्ट बिल प्रिंट करा — Qt print dialog वापरा"""
        try:
            line_width = 42
            test_lines = [
                "=" * line_width,
                "  🧪 टेस्ट प्रिंट  ".center(line_width),
                "=" * line_width,
                "  दुकान व्यवस्थापन प्रणाली  ".center(line_width),
                "-" * line_width,
                f"तारीख : {datetime.now().strftime('%d-%m-%Y  %H:%M')}",
                f"प्रिंटर: {self.printer_name.currentText() if hasattr(self,'printer_name') else 'डीफॉल्ट'}",
                f"पोर्ट  : {self.printer_port.currentText() if hasattr(self,'printer_port') else 'USB001'}",
                f"पेपर  : {self.paper_size.currentText() if hasattr(self,'paper_size') else 'थर्मल 80mm'}",
                "-" * line_width,
                f"{'उत्पादन':<22} {'प्रमाण':>4} {'किंमत':>8}",
                "-" * line_width,
                f"{'टेस्ट उत्पादन १':<22} {'1':>4} {'₹100.00':>8}",
                f"{'टेस्ट उत्पादन २':<22} {'2':>4} {'₹ 50.00':>8}",
                f"{'टेस्ट उत्पादन ३':<22} {'3':>4} {'₹ 30.00':>8}",
                "-" * line_width,
                f"{'एकूण:':<32} {'₹200.00':>8}",
                f"{'GST (18%):':<32} {'₹ 36.00':>8}",
                "=" * line_width,
                f"{'देय रक्कम:':<32} {'₹236.00':>8}",
                "=" * line_width,
                "",
                "  ✅ टेस्ट प्रिंट यशस्वी!  ".center(line_width),
                "  धन्यवाद! पुन्हा भेट द्या  ".center(line_width),
                "=" * line_width,
            ]
            print_text = '\n'.join(test_lines)
            success = self.print_to_printer(print_text, is_test=True)
            if success:
                self.statusBar().showMessage("✅ टेस्ट प्रिंट पाठवली!", 3000)
                show_info(self, "✅ यश", "टेस्ट प्रिंट प्रिंटरला पाठवली गेली!")
            else:
                from PySide6.QtPrintSupport import QPrinter, QPrintDialog
                from PySide6.QtGui import QTextDocument
                printer = QPrinter(QPrinter.PrinterMode.HighResolution)
                printer.setPageSize(QPrinter.PageSize.A4)
                dlg = QPrintDialog(printer, self)
                dlg.setWindowTitle("टेस्ट प्रिंट — प्रिंटर निवडा")
                if dlg.exec() == QDialog.DialogCode.Accepted:
                    doc = QTextDocument()
                    doc.setPlainText(print_text)
                    doc.print_(printer)
                    self.statusBar().showMessage("✅ टेस्ट प्रिंट दिली!", 3000)
                    show_info(self, "✅ यश", "टेस्ट प्रिंट यशस्वीरीत्या दिली!")
        except Exception as e:
            show_critical(self, "त्रुटी", f"टेस्ट प्रिंट करताना त्रुटी: {str(e)}")
    def print_to_printer(self, text, is_test=False):
        """निवडलेल्या प्रिंटर आणि पोर्टवर प्रिंट पाठवा"""
        try:
            printer_name = self.printer_name.currentText()
            printer_port = self.printer_port.currentText()
            print(f"प्रिंट करत आहे - प्रिंटर: {printer_name}, पोर्ट: {printer_port}")
            if os.name == 'nt':
                try:
                    import win32print
                    import win32ui
                    if printer_name and printer_name != "डीफॉल्ट प्रिंटर":
                        printer_handle = win32print.OpenPrinter(printer_name)
                    else:
                        printer_name = win32print.GetDefaultPrinter()
                        printer_handle = win32print.OpenPrinter(printer_name)
                    try:
                        win32print.StartDocPrinter(printer_handle, 1, ("Bill" if not is_test else "Test Print", None, "RAW"))
                        win32print.StartPagePrinter(printer_handle)
                        raw_data = text.encode('utf-8')
                        win32print.WritePrinter(printer_handle, raw_data)
                        win32print.EndPagePrinter(printer_handle)
                        win32print.EndDocPrinter(printer_handle)
                        win32print.ClosePrinter(printer_handle)
                        return True
                    except Exception as e:
                        print(f"win32print error: {e}")
                        win32print.ClosePrinter(printer_handle)
                        raise
                except ImportError:
                    print("win32print नाही, दुसरी पद्धत वापरत आहे...")
                    return self.print_with_command(text, printer_port)
                except Exception as e:
                    print(f"Windows print error: {e}")
                    return self.print_with_command(text, printer_port)
            else:
                return self.print_with_command(text, printer_port)
        except Exception as e:
            print(f"Print error: {e}")
            if not is_test:
                raise
            return False
    def print_with_command(self, text, port):
        """CMD कमांड वापरून प्रिंट करा"""
        import tempfile
        import subprocess
        import os
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write(text)
                temp_file = f.name
            if os.name == 'nt':
                if port.startswith("COM"):
                    cmd = f'copy /b "{temp_file}" {port}'
                    subprocess.run(cmd, shell=True, check=False)
                elif port.startswith("USB"):
                    cmd = f'print /D:{port} "{temp_file}"'
                    subprocess.run(cmd, shell=True, check=False)
                elif port.startswith("LPT"):
                    cmd = f'print /D:{port} "{temp_file}"'
                    subprocess.run(cmd, shell=True, check=False)
                elif port == "FILE:":
                    save_path, _ = QFileDialog.getSaveFileName(self, "फाइल जतन करा", "bill.txt", "Text Files (*.txt)")
                    if save_path:
                        with open(save_path, 'w', encoding='utf-8') as f:
                            f.write(text)
                        show_info(self, "यश", f"फाइल जतन केली: {save_path}")
                else:
                    subprocess.run(['notepad', '/p', temp_file], check=False)
            else:
                subprocess.run(['lp', temp_file], check=False)
            os.unlink(temp_file)
            return True
        except Exception as e:
            print(f"Command print error: {e}")
            return False
    def update_bill_preview(self):
        """बिल सेटिंग्जनुसार प्रीव्ह्यू अपडेट करा"""
        try:
            settings = self.get_current_print_settings()
            content = self.generate_preview_bill_content(settings)
            font_size = self.bill_font_size.value() if hasattr(self, 'bill_font_size') else 10
            font_family = self.bill_font_family.currentText() if hasattr(self, 'bill_font_family') else "कूरियर न्यू"
            font_map = {
                "कूरियर न्यू": "Courier New",
                "एरियल": "Arial",
                "तामिळ": "Tahoma",
                "संस-सेरिफ": "sans-serif",
                "मोनोस्पेस": "monospace"
            }
            actual_font = font_map.get(font_family, "Courier New")
            font_weight = "bold" if hasattr(self, 'bold_font') and self.bold_font.isChecked() else "normal"
            self.bill_preview_text.setStyleSheet(f"""
                QTextEdit {{
                    font-family: '{actual_font}', monospace;
                    font-size: {font_size}pt;
                    font-weight: {font_weight};
                    background-color: #fafafa;
                    border: 2px solid #ddd;
                    border-radius: 5px;
                    padding: 15px;
                    line-height: 1.4;
                }}
            """)
            self.bill_preview_text.setPlainText("\n".join(content))
        except Exception as e:
            print(f"Preview update error: {e}")
            self.bill_preview_text.setPlainText(f"प्रीव्ह्यू तयार करताना त्रुटी:\n{str(e)}")
    def generate_preview_bill_content(self, settings):
        """प्रीव्ह्यूसाठी नमुना बिल कंटेंट तयार करा"""
        paper_size = self.paper_size.currentText() if hasattr(self, 'paper_size') else "थर्मल 80mm (स्टँडर्ड)"
        if "58mm" in paper_size:
            line_width = 32  # छोटा थर्मल
        elif "80mm" in paper_size or "स्टँडर्ड" in paper_size:
            line_width = 42  # मानक थर्मल
        else:
            line_width = 60  # A4/A5
        content = []
        header_text = self.print_header.toPlainText() if hasattr(self, 'print_header') else ""
        if header_text:
            for line in header_text.split('\n'):
                if line.strip():
                    content.append(line.center(line_width))
            content.append("=" * line_width)
        else:
            content.append("=" * line_width)
            content.append("श्री दुकान".center(line_width))
            content.append("मुख्य रस्ता, शहर".center(line_width))
            content.append("📞 ९८७६५४३२१०".center(line_width))
            content.append("=" * line_width)
        content.append(f"बिल क्र.: PREVIEW-001")
        content.append(f"तारीख: {datetime.now().strftime('%d-%m-%Y')}")
        content.append(f"ग्राहक: नमुना ग्राहक")
        content.append("-" * line_width)
        bill_style = self.bill_style.currentText() if hasattr(self, 'bill_style') else "स्टँडर्ड"
        if bill_style == "कॉम्पॅक्ट":
            content.append(f"{'उत्पादन':<15} {'प्र':>3} {'किंमत':>6} {'एकूण':>7}")
            content.append("-" * line_width)
            content.append(f"{'नमुना उत्पादन १':<15} {'२':>3} {'₹५०':>6} {'₹१००':>7}")
            content.append(f"{'नमुना उत्पादन २':<15} {'१':>3} {'₹३०':>6} {'₹३०':>7}")
            content.append(f"{'नमुना उत्पादन ३':<15} {'३':>3} {'₹२०':>6} {'₹६०':>7}")
        elif bill_style == "डिटेल्ड":
            content.append(f"{'क्र.':<3} {'उत्पादन':<18} {'प्रमाण':>5} {'दर':>7} {'GST':>5} {'एकूण':>8}")
            content.append("-" * line_width)
            content.append(f"{'१':<3} {'नमुना उत्पादन १':<18} {'२':>5} {'₹५०.००':>7} {'१८%':>5} {'₹११८.००':>8}")
            content.append(f"{'२':<3} {'नमुना उत्पादन २':<18} {'१':>5} {'₹३०.००':>7} {'१२%':>5} {'₹३३.६०':>8}")
            content.append(f"{'३':<3} {'नमुना उत्पादन ३':<18} {'३':>5} {'₹२०.००':>7} {'५%':>5} {'₹६३.००':>8}")
        else:  # स्टँडर्ड
            content.append(f"{'क्र.':<3} {'उत्पादन':<15} {'प्रमाण':>5} {'दर':>7} {'एकूण':>8}")
            content.append("-" * line_width)
            content.append(f"{'१':<3} {'उत्पादन १':<15} {'२':>5} {'₹५०':>7} {'₹१००':>8}")
            content.append(f"{'२':<3} {'उत्पादन २':<15} {'१':>5} {'₹३०':>7} {'₹३०':>8}")
            content.append(f"{'३':<3} {'उत्पादन ३':<15} {'३':>5} {'₹२०':>7} {'₹६०':>8}")
        content.append("-" * line_width)
        content.append(f"{'उप-एकूण:':<{line_width-15}} {'₹ १९०.००':>15}")
        content.append(f"{'GST (१८%):':<{line_width-15}} {'₹ ३४.२०':>15}")
        if bill_style == "डिटेल्ड":
            content.append(f"{'GST (१२%):':<{line_width-15}} {'₹ ४.०३':>15}")
            content.append(f"{'GST (५%):':<{line_width-15}} {'₹ ३.१५':>15}")
        content.append("=" * line_width)
        content.append(f"{'एकूण देय:':<{line_width-15}} {'₹ २३१.३८':>15}")
        if hasattr(self, 'print_terms') and self.print_terms.isChecked():
            content.append(f"{'सवलत:':<{line_width-15}} {'₹ ०.००':>15}")
        content.append("=" * line_width)
        content.append(f"{'जमा रक्कम:':<{line_width-15}} {'₹ २३१.३८':>15}")
        content.append(f"{'बाकी:':<{line_width-15}} {'₹ ०.००':>15}")
        content.append(f"{'पद्धत:':<{line_width-15}} {'रोख':>15}")
        content.append("=" * line_width)
        footer_text = self.print_footer.toPlainText() if hasattr(self, 'print_footer') else ""
        if footer_text:
            content.append("")
            for line in footer_text.split('\n'):
                if line.strip():
                    content.append(line.center(line_width))
        else:
            content.append("")
            content.append("धन्यवाद! पुन्हा भेट द्या...".center(line_width))
        if hasattr(self, 'print_terms') and self.print_terms.isChecked():
            content.append("")
            content.append("* वस्तू परत घेतली जाणार नाही *".center(line_width))
            content.append("* बिल जतन करून ठेवा *".center(line_width))
        if hasattr(self, 'print_barcode') and self.print_barcode.isChecked():
            content.append("")
            content.append("[|||||||||||||||||||]".center(line_width))
            content.append("    १२३४५६७८९०१२    ".center(line_width))
        content.append("=" * line_width)
        return content
    def get_current_print_settings(self):
        """सध्याच्या प्रिंट सेटिंग्ज मिळवा"""
        settings = {
            'printer': self.printer_name.currentText() if hasattr(self, 'printer_name') else "डीफॉल्ट प्रिंटर",
            'paper_size': self.paper_size.currentText() if hasattr(self, 'paper_size') else "थर्मल 80mm",
            'font_family': self.bill_font_family.currentText() if hasattr(self, 'bill_font_family') else "कूरियर न्यू",
            'font_size': self.bill_font_size.value() if hasattr(self, 'bill_font_size') else 10,
            'header_font_size': self.header_font_size.value() if hasattr(self, 'header_font_size') else 14,
            'bold': self.bold_font.isChecked() if hasattr(self, 'bold_font') else False,
            'header': self.print_header.toPlainText() if hasattr(self, 'print_header') else "",
            'footer': self.print_footer.toPlainText() if hasattr(self, 'print_footer') else "",
            'style': self.bill_style.currentText() if hasattr(self, 'bill_style') else "स्टँडर्ड",
            'copies': self.print_copies.value() if hasattr(self, 'print_copies') else 1,
            'print_logo': self.print_logo.isChecked() if hasattr(self, 'print_logo') else False,
            'print_terms': self.print_terms.isChecked() if hasattr(self, 'print_terms') else False,
            'print_barcode': self.print_barcode.isChecked() if hasattr(self, 'print_barcode') else False
        }
        return settings
    def save_printing_settings(self):
        """प्रिंटिंग सेटिंग्ज जतन करा"""
        try:
            settings = self.get_current_print_settings()
            printing_json = json.dumps(settings, ensure_ascii=False)
            try:
                self.db.execute_query(
                    "UPDATE settings SET print_header=?, print_footer=?, updated_date=? WHERE id=1",
                    (settings.get('header',''), settings.get('footer',''),
                     datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                )
            except Exception:
                try:
                    self.db.execute_query(
                        "UPDATE settings SET print_header=?, print_footer=? WHERE id=1",
                        (settings.get('header',''), settings.get('footer',''))
                    )
                except Exception as db_err:
                    print(f"DB print header save error: {db_err}")
            try:
                with open('printing_settings.json', 'w', encoding='utf-8') as pf:
                    json.dump(settings, pf, ensure_ascii=False, indent=2)
                print("✅ Printing settings saved to JSON")
            except Exception as je:
                print(f"JSON print settings save error: {je}")
            self.statusBar().showMessage("✅ प्रिंटिंग सेटिंग जतन झाली!", 4000)
            show_info(self, "✅ यश",
                "प्रिंटिंग सेटिंग यशस्वीरीत्या जतन केली!\n\n"
                "प्रिंटर: " + settings.get('printer','') + "\n"
                "पेपर: " + settings.get('paper_size','') + "\n"
                "फॉन्ट: " + settings.get('font_family','') + " " + str(settings.get('font_size','')) + "px\n"
                "स्टाइल: " + settings.get('style',''))
        except Exception as e:
            show_critical(self, "त्रुटी", f"प्रिंटिंग सेटिंग जतन करताना त्रुटी: {str(e)}")
    def load_printing_settings(self):
        """Saved printing settings load करा"""
        try:
            if os.path.exists('printing_settings.json'):
                with open('printing_settings.json', 'r', encoding='utf-8') as f:
                    s = json.load(f)
                if hasattr(self, 'printer_name'):
                    idx = self.printer_name.findText(s.get('printer',''))
                    if idx >= 0: self.printer_name.setCurrentIndex(idx)
                if hasattr(self, 'paper_size'):
                    idx = self.paper_size.findText(s.get('paper_size',''))
                    if idx >= 0: self.paper_size.setCurrentIndex(idx)
                if hasattr(self, 'bill_font_family'):
                    idx = self.bill_font_family.findText(s.get('font_family',''))
                    if idx >= 0: self.bill_font_family.setCurrentIndex(idx)
                if hasattr(self, 'bill_font_size'):
                    self.bill_font_size.setValue(s.get('font_size', 10))
                if hasattr(self, 'header_font_size'):
                    self.header_font_size.setValue(s.get('header_font_size', 14))
                if hasattr(self, 'bold_font'):
                    self.bold_font.setChecked(s.get('bold', False))
                if hasattr(self, 'bill_style'):
                    idx = self.bill_style.findText(s.get('style',''))
                    if idx >= 0: self.bill_style.setCurrentIndex(idx)
                if hasattr(self, 'print_copies'):
                    self.print_copies.setValue(s.get('copies', 1))
                if hasattr(self, 'print_logo'):
                    self.print_logo.setChecked(s.get('print_logo', False))
                if hasattr(self, 'print_terms'):
                    self.print_terms.setChecked(s.get('print_terms', True))
                if hasattr(self, 'print_barcode'):
                    self.print_barcode.setChecked(s.get('print_barcode', False))
                print("✅ Printing settings loaded from JSON")
        except Exception as e:
            print(f"Printing settings load error: {e}")
    def load_backup_settings_from_file(self):
        """Saved backup settings JSON मधून load करा"""
        try:
            if os.path.exists('backup_settings.json'):
                with open('backup_settings.json', 'r', encoding='utf-8') as f:
                    s = json.load(f)
                if hasattr(self, 'auto_backup_enabled'):
                    self.auto_backup_enabled.setChecked(s.get('auto_enabled', True))
                if hasattr(self, 'backup_frequency'):
                    self.backup_frequency.setValue(s.get('frequency_hours', 6))
                if hasattr(self, 'keep_backups'):
                    self.keep_backups.setValue(s.get('keep_count', 10))
                if hasattr(self, 'backup_day'):
                    idx = self.backup_day.findText(s.get('backup_day', 'दररोज'))
                    if idx >= 0: self.backup_day.setCurrentIndex(idx)
                if hasattr(self, 'backup_path') and s.get('backup_path'):
                    self.backup_path.setText(s.get('backup_path', ''))
                if hasattr(self, 'backup_email_enabled'):
                    self.backup_email_enabled.setChecked(s.get('email_enabled', False))
                if hasattr(self, 'backup_email_recipient') and s.get('backup_email_recipient'):
                    self.backup_email_recipient.setText(s.get('backup_email_recipient', ''))
                print("✅ Backup settings loaded from JSON")
        except Exception as e:
            print(f"Backup settings load error: {e}")
    def save_backup_settings(self):
        """ऑटो बॅकअप सेटिंग जतन करा"""
        try:
            backup_path     = self.backup_path.text().strip() if hasattr(self, 'backup_path') else ''
            auto_enabled    = self.auto_backup_enabled.isChecked() if hasattr(self, 'auto_backup_enabled') else True
            frequency       = self.backup_frequency.value() if hasattr(self, 'backup_frequency') else 6
            keep            = self.keep_backups.value() if hasattr(self, 'keep_backups') else 10
            backup_day      = self.backup_day.currentText() if hasattr(self, 'backup_day') else 'दररोज'
            email_enabled   = self.backup_email_enabled.isChecked() if hasattr(self, 'backup_email_enabled') else False
            email_recipient = self.backup_email_recipient.text().strip() if hasattr(self, 'backup_email_recipient') else ''
            old_cfg = {}
            try:
                if os.path.exists('backup_settings.json'):
                    with open('backup_settings.json', 'r', encoding='utf-8') as f:
                        old_cfg = json.load(f)
            except:
                pass
            changes = []
            if old_cfg.get('auto_enabled') != auto_enabled:
                changes.append(f"✅ ऑटो बॅकअप: {'सक्रिय' if auto_enabled else 'निष्क्रिय'}")
            if old_cfg.get('frequency_hours') != frequency:
                changes.append(f"✅ वारंवारता: दर {frequency} तास")
            if old_cfg.get('keep_count') != keep:
                changes.append(f"✅ राखून ठेवा: {keep} बॅकअप")
            if old_cfg.get('backup_day') != backup_day:
                changes.append(f"✅ वारंवारता दिवस: {backup_day}")
            if old_cfg.get('backup_path') != backup_path:
                changes.append(f"✅ बॅकअप ठिकाण: {backup_path or 'डीफॉल्ट'}")
            if old_cfg.get('email_enabled') != email_enabled:
                changes.append(f"✅ Auto Email: {'सक्रिय' if email_enabled else 'निष्क्रिय'}")
            if old_cfg.get('backup_email_recipient') != email_recipient and email_recipient:
                changes.append(f"✅ Email ID: {email_recipient}")
            try:
                self.db.execute_query(
                    "UPDATE settings SET backup_path=?, updated_date=? WHERE id=1",
                    (backup_path, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            except Exception:
                try:
                    self.db.execute_query("UPDATE settings SET backup_path=? WHERE id=1", (backup_path,))
                except Exception as db_err:
                    print(f"DB backup path save error: {db_err}")
            backup_cfg = {
                'auto_enabled':           auto_enabled,
                'frequency_hours':        frequency,
                'keep_count':             keep,
                'backup_day':             backup_day,
                'backup_path':            backup_path,
                'email_enabled':          email_enabled,
                'backup_email_recipient': email_recipient,
            }
            try:
                with open('backup_settings.json', 'w', encoding='utf-8') as bsf:
                    json.dump(backup_cfg, bsf, ensure_ascii=False, indent=2)
                print("✅ Backup settings saved")
            except Exception as je:
                print(f"JSON save error: {je}")
            if hasattr(self, 'backup_timer'):
                if auto_enabled:
                    interval_ms = frequency * 3600 * 1000
                    self.backup_timer.setInterval(interval_ms)
                    if not self.backup_timer.isActive():
                        self.backup_timer.start(interval_ms)
                else:
                    self.backup_timer.stop()
            self.statusBar().showMessage("✅ बॅकअप सेटिंग जतन झाली!", 4000)
            msg_text = ("बॅकअप सेटिंग यशस्वीरीत्या जतन झाली!\n\nबदल:\n" + "\n".join(changes)
                        if changes else
                        "बॅकअप सेटिंग जतन झाली!\n\n(कोणताही बदल नाही)")
            show_info(self, "✅ बॅकअप सेटिंग जतन", msg_text)
        except Exception as e:
            show_critical(self, "त्रुटी", f"बॅकअप सेटिंग जतन करताना त्रुटी: {str(e)}")
    def create_backup_settings_tab(self):
        """बॅकअप सेटिंग टॅब - दोन भागांमध्ये विभागलेला"""
        widget = QWidget()
        main_layout = QHBoxLayout(widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(5, 5, 5, 5)
        left_layout.setSpacing(10)
        auto_group = QGroupBox("⚙️ ऑटो बॅकअप सेटिंग")
        auto_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #2196F3;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #2196F3;
            }
        """)
        auto_layout = QFormLayout(auto_group)
        auto_layout.setVerticalSpacing(12)
        auto_layout.setLabelAlignment(Qt.AlignRight)
        enable_freq_row = QHBoxLayout()
        enable_freq_row.setSpacing(10)
        self.auto_backup_enabled = QCheckBox("ऑटो बॅकअप सक्षम करा")
        self.auto_backup_enabled.setChecked(True)
        self.auto_backup_enabled.setStyleSheet("font-size: 13px; font-weight: bold;")
        enable_freq_row.addWidget(self.auto_backup_enabled)
        enable_freq_row.addWidget(QLabel("  वारंवारता:"))
        self.backup_frequency = IntNumberLineEdit()
        self.backup_frequency.setMinimum(1)
        self.backup_frequency.setMaximum(24)
        self.backup_frequency.setValue(6)
        self.backup_frequency.setSuffix(" तास")
        self.backup_frequency.setMinimumHeight(32)
        self.backup_frequency.setMaximumWidth(90)
        enable_freq_row.addWidget(self.backup_frequency)
        self.backup_day = QComboBox()
        self.backup_day.setMinimumHeight(32)
        self.backup_day.addItems(["दररोज", "सोमवार", "मंगळवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"])
        enable_freq_row.addWidget(self.backup_day)
        enable_freq_row.addStretch()
        auto_layout.addRow("", enable_freq_row)
        path_layout = QHBoxLayout()
        path_layout.setSpacing(6)
        self.backup_path = FocusLineEdit()
        self.backup_path.setMinimumHeight(38)
        self.backup_path.setReadOnly(False)
        self.backup_path.setPlaceholderText("📁 फोल्डर निवडा किंवा पाथ टाइप करा...")
        self.backup_path.setStyleSheet(
            "QLineEdit { padding:8px; border:1.5px solid #2196F3; border-radius:5px; font-size:12px; }"
            "QLineEdit:focus { border-color:#1565C0; }")
        path_layout.addWidget(self.backup_path, 1)
        browse_btn = QPushButton("📁 Browse")
        browse_btn.setMinimumHeight(38)
        browse_btn.setMinimumWidth(80)
        browse_btn.setMaximumWidth(80)
        browse_btn.setStyleSheet(
            "QPushButton{background:#607D8B;color:white;border:none;border-radius:5px;"
            "font-size:12px;font-weight:bold;}"
            "QPushButton:hover{background:#546E7A;}")
        browse_btn.clicked.connect(self.select_backup_path)
        path_layout.addWidget(browse_btn)
        auto_layout.addRow("बॅकअप ठिकाण:", path_layout)
        self.keep_backups = IntNumberLineEdit()
        self.keep_backups.setMinimum(1)
        self.keep_backups.setMaximum(50)
        self.keep_backups.setValue(10)
        self.keep_backups.setSuffix(" बॅकअप")
        self.keep_backups.setMinimumHeight(35)
        auto_layout.addRow("राखून ठेवा:", self.keep_backups)
        left_layout.addWidget(auto_group)
        email_bkp_group = QGroupBox("📧 ईमेल बॅकअप सेटिंग")
        email_bkp_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold; font-size: 14px;
                border: 2px solid #E91E63; border-radius: 8px;
                margin-top: 10px; padding-top: 10px; background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin; left: 10px;
                padding: 0 10px 0 10px; color: #E91E63;
            }
        """)
        email_bkp_layout = QVBoxLayout(email_bkp_group)
        email_bkp_layout.setSpacing(10)
        email_bkp_layout.setContentsMargins(10, 14, 10, 10)
        enable_email_row = QHBoxLayout()
        enable_email_row.setSpacing(10)
        self.backup_email_enabled = QCheckBox("Auto Backup Email सक्षम करा")
        self.backup_email_enabled.setStyleSheet("font-size:13px; font-weight:bold;")
        self.backup_email_enabled.setToolTip(
            "हे चालू असल्यास ऑटो बॅकअप होतो तेव्हा आपोआप email पाठवली जाईल")
        enable_email_row.addWidget(self.backup_email_enabled)
        enable_email_row.addStretch()
        email_bkp_layout.addLayout(enable_email_row)
        recip_row = QHBoxLayout()
        recip_row.setSpacing(8)
        recip_lbl = QLabel("पाठवा:")
        recip_lbl.setFixedWidth(55)
        recip_row.addWidget(recip_lbl)
        self.backup_email_recipient = FocusLineEdit()
        self.backup_email_recipient.setMinimumHeight(36)
        self.backup_email_recipient.setPlaceholderText("📧 backup@example.com")
        self.backup_email_recipient.setToolTip("बॅकअप फाईल या email ID वर पाठवली जाईल")
        self.backup_email_recipient.setStyleSheet(
            "QLineEdit{padding:7px;border:1.5px solid #E91E63;border-radius:5px;font-size:12px;}"
            "QLineEdit:focus{border-color:#880E4F;}")
        recip_row.addWidget(self.backup_email_recipient, 1)
        email_bkp_layout.addLayout(recip_row)
        self.email_bkp_smtp_status = QLabel("")
        self.email_bkp_smtp_status.setWordWrap(True)
        self.email_bkp_smtp_status.setStyleSheet("font-size:11px; padding:4px;")
        email_bkp_layout.addWidget(self.email_bkp_smtp_status)
        _smtp_info = QLabel("📌 SMTP सेटिंग: सेटिंग → यूजर व्यवस्थापन → SMTP सेटिंग.")
        _smtp_info.setWordWrap(True)
        _smtp_info.setStyleSheet(
            "color:#1565C0; font-size:11px; background:#E3F2FD;"
            "padding:5px 8px; border-radius:4px;")
        email_bkp_layout.addWidget(_smtp_info)
        left_layout.addWidget(email_bkp_group)
        QTimer.singleShot(300, self._refresh_email_smtp_status)
        save_backup_settings_btn = QPushButton("💾 बॅकअप सेटिंग जतन करा")
        save_backup_settings_btn.setMinimumHeight(44)
        save_backup_settings_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3; color: white;
                border: none; border-radius: 5px;
                font-size: 14px; font-weight: bold;
            }
            QPushButton:hover { background-color: #1565C0; }
            QPushButton:pressed { background-color: #0D47A1; }
        """)
        save_backup_settings_btn.setToolTip("ऑटो बॅकअप सेटिंग डेटाबेसमध्ये जतन करा")
        save_backup_settings_btn.clicked.connect(self.save_backup_settings)
        left_layout.addWidget(save_backup_settings_btn)
        left_layout.addStretch()
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(10)
        ops_group = QGroupBox("🛠️ बॅकअप ऑपरेशन्स")
        ops_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #4CAF50;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #4CAF50;
            }
        """)
        ops_layout = QVBoxLayout(ops_group)
        ops_layout.setSpacing(12)
        btn_row1 = QHBoxLayout()
        btn_row1.setSpacing(10)
        backup_now_btn = QPushButton("📀 आत्ता बॅकअप घ्या")
        backup_now_btn.setMinimumHeight(45)
        backup_now_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        backup_now_btn.clicked.connect(self.manual_backup)
        btn_row1.addWidget(backup_now_btn)
        restore_btn = QPushButton("🔄 डेटा रिस्टोर करा")
        restore_btn.setMinimumHeight(45)
        restore_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        restore_btn.clicked.connect(self.restore_backup)
        btn_row1.addWidget(restore_btn)
        gdrive_manual_btn = QPushButton("📧  Backup Email करा")
        gdrive_manual_btn.setMinimumHeight(45)
        gdrive_manual_btn.setStyleSheet("""
            QPushButton {
                background-color: #E91E63; color: white;
                border: none; border-radius: 5px;
                font-size: 13px; font-weight: bold;
            }
            QPushButton:hover { background-color: #C2185B; }
        """)
        gdrive_manual_btn.setToolTip("आत्ता बॅकअप घेऊन email करा")
        gdrive_manual_btn.clicked.connect(self.send_backup_email)
        btn_row1.addWidget(gdrive_manual_btn)
        ops_layout.addLayout(btn_row1)
        btn_row2 = QHBoxLayout()
        btn_row2.setSpacing(10)
        refresh_btn = QPushButton("🔄 रिफ्रेश")
        refresh_btn.setMinimumHeight(40)
        refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        refresh_btn.clicked.connect(self.load_settings_data)
        btn_row2.addWidget(refresh_btn)
        open_backup_folder_btn = QPushButton("📁 बॅकअप फोल्डर उघडा")
        open_backup_folder_btn.setMinimumHeight(40)
        open_backup_folder_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
        """)
        open_backup_folder_btn.clicked.connect(self.open_backup_folder)
        btn_row2.addWidget(open_backup_folder_btn)
        ops_layout.addLayout(btn_row2)
        right_layout.addWidget(ops_group)
        history_group = QGroupBox("📋 बॅकअप इतिहास")
        history_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #9C27B0;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #9C27B0;
            }
        """)
        history_layout = QVBoxLayout(history_group)
        self.backup_table = ReadOnlyTableWidget()
        self.backup_table.setColumnCount(5)
        self.backup_table.setHorizontalHeaderLabels(["तारीख", "वेळ", "ठिकाण", "आकार", "स्थिती"])
        self.backup_table.horizontalHeader().setStretchLastSection(True)
        self.backup_table.setAlternatingRowColors(True)
        self.backup_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.backup_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.backup_table.setColumnWidth(0, 90)
        self.backup_table.setColumnWidth(1, 70)
        self.backup_table.setColumnWidth(2, 200)
        self.backup_table.setColumnWidth(3, 80)
        self.backup_table.setColumnWidth(4, 60)
        history_layout.addWidget(self.backup_table)
        self.backup_summary = QLabel("")
        self.backup_summary.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #666;
                padding: 5px;
                background-color: #f5f5f5;
                border-radius: 3px;
            }
        """)
        history_layout.addWidget(self.backup_summary)
        right_layout.addWidget(history_group)
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([400, 600])
        main_layout.addWidget(splitter)
        self.load_settings_data()
        return widget
    def _refresh_gdrive_status_label(self):
        """Token file वाचून status label update करा"""
        if not hasattr(self, 'gdrive_status_label'):
            return
        token_file = GDRIVE_TOKEN_FILE
        if not os.path.exists(token_file):
            self.gdrive_status_label.setText("स्थिती: Google Login झालेले नाही")
            self.gdrive_status_label.setStyleSheet(
                "color:#888; font-size:11px; padding:6px; background:#f5f5f5; border-radius:5px;")
            return
        try:
            import json as _j
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            creds = Credentials.from_authorized_user_file(token_file, GDRIVE_SCOPES)
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    with open(token_file, 'w') as _tf:
                        _tf.write(creds.to_json())
                except Exception:
                    pass
            if creds and creds.valid:
                email = ""
                try:
                    with open(token_file, 'r') as _tf:
                        td = _j.load(_tf)
                    email = td.get('id_token', {}) or ""
                    from googleapiclient.discovery import build
                    svc = build('oauth2', 'v2', credentials=creds)
                    info = svc.userinfo().get().execute()
                    email = info.get('email', '')
                except Exception:
                    pass
                lbl = f"✅ Google Login: {email}" if email else "✅ Google Login: Connected"
                if hasattr(self, 'gdrive_email'):
                    self.gdrive_email.setText(email)
                self.gdrive_status_label.setText(lbl)
                self.gdrive_status_label.setStyleSheet(
                    "color:#1B5E20; font-size:12px; font-weight:bold; padding:6px;"
                    "background:#E8F5E9; border-radius:5px;")
            else:
                self.gdrive_status_label.setText("⚠️ Token expired - पुन्हा Login करा")
                self.gdrive_status_label.setStyleSheet(
                    "color:#E65100; font-size:11px; padding:6px; background:#FFF3E0; border-radius:5px;")
        except ImportError:
            self.gdrive_status_label.setText("⚠️ Library नाहीत - pip install google-auth google-api-python-client google-auth-oauthlib")
            self.gdrive_status_label.setStyleSheet(
                "color:#E65100; font-size:11px; padding:6px; background:#FFF3E0; border-radius:5px;")
        except Exception as e:
            self.gdrive_status_label.setText(f"⚠️ {str(e)[:60]}")
            self.gdrive_status_label.setStyleSheet(
                "color:#888; font-size:11px; padding:6px; border-radius:5px;")
    def connect_google_drive(self):
        """End User साठी सोपा Google Login - फक्त browser उघडतो, बाकी सर्व automatic"""
        try:
            try:
                from google_auth_oauthlib.flow import InstalledAppFlow
                from googleapiclient.discovery import build
            except ImportError:
                QMessageBox.warning(self, "Library नाहीत",
                    "Google Drive साठी library नाहीत.\n\n"
                    "एकदाच Terminal / Command Prompt मध्ये चालवा:\n\n"
                    "pip install google-auth google-api-python-client google-auth-oauthlib\n\n"
                    "नंतर पुन्हा Login करा.")
                return
            cid = GDRIVE_CLIENT_CONFIG["installed"]["client_id"]
            if "YOUR_CLIENT_ID" in cid:
                QMessageBox.warning(self, "Developer Setup आवश्यक",
                    "GDRIVE_CLIENT_CONFIG मध्ये अजून Client ID set केलेला नाही.\n\n"
                    "Developer ने:\n"
                    "1. console.cloud.google.com → नवीन Project\n"
                    "2. Google Drive API Enable\n"
                    "3. Credentials → OAuth 2.0 → Desktop App तयार करा\n"
                    "4. client_id आणि client_secret code मध्ये paste करा\n\n"
                    "हे एकदाच करावे लागते. Users ला काहीही करावे लागत नाही.")
                return
            if hasattr(self, 'gdrive_status_label'):
                self.gdrive_status_label.setText("🌐 Browser उघडत आहे - Google account निवडा...")
                self.gdrive_status_label.setStyleSheet(
                    "color:#1565C0; font-size:11px; padding:6px; background:#E3F2FD; border-radius:5px;")
                QApplication.processEvents()
            flow = InstalledAppFlow.from_client_config(GDRIVE_CLIENT_CONFIG, GDRIVE_SCOPES)
            creds = flow.run_local_server(port=0, prompt='select_account',
                                          success_message='✅ Login यशस्वी! हे window बंद करा.')
            with open(GDRIVE_TOKEN_FILE, 'w') as tf:
                tf.write(creds.to_json())
            email = ""
            try:
                svc = build('oauth2', 'v2', credentials=creds)
                info = svc.userinfo().get().execute()
                email = info.get('email', '')
            except Exception:
                pass
            if hasattr(self, 'gdrive_email'):
                self.gdrive_email.setText(email)
            cfg = {}
            try:
                if os.path.exists('backup_settings.json'):
                    with open('backup_settings.json', 'r', encoding='utf-8') as _f:
                        cfg = json.load(_f)
            except Exception:
                pass
            cfg['gdrive_email'] = email
            cfg['gdrive_enabled'] = self.gdrive_enabled.isChecked() if hasattr(self, 'gdrive_enabled') else True
            cfg['gdrive_folder'] = self.gdrive_folder.text().strip() if hasattr(self, 'gdrive_folder') else 'ShopBackups'
            with open('backup_settings.json', 'w', encoding='utf-8') as _f:
                json.dump(cfg, _f, ensure_ascii=False, indent=2)
            self._refresh_gdrive_status_label()
            QMessageBox.information(self, "✅ Google Login यशस्वी",
                f"Google Drive शी यशस्वी जोडणी!\n\n"
                f"📧 Account: {email}\n"
                f"📁 Drive फोल्डर: {cfg.get('gdrive_folder','ShopBackups')}\n\n"
                "आता प्रत्येक बॅकअप आपोआप Google Drive वर जाईल.\n"
                "पुन्हा Login करण्याची गरज नाही.")
        except Exception as e:
            msg = str(e)
            if 'access_denied' in msg.lower():
                QMessageBox.warning(self, "Login रद्द",
                    "Google Login रद्द केले.\nपुन्हा प्रयत्न करायचा असल्यास बटण दाबा.")
            else:
                show_critical(self, "त्रुटी", f"Google Login मध्ये त्रुटी:\n{msg[:200]}")
            if hasattr(self, 'gdrive_status_label'):
                self.gdrive_status_label.setText(f"❌ Login अयशस्वी")
                self.gdrive_status_label.setStyleSheet(
                    "color:#c62828; font-size:11px; padding:6px; border-radius:5px;")
    def google_logout_gdrive(self):
        """Google Drive logout - token काढून टाका"""
        try:
            if os.path.exists(GDRIVE_TOKEN_FILE):
                reply = QMessageBox.question(self, "Google Logout",
                    "Google Drive Logout करायचे?\n\nपुन्हा backup साठी Login करावे लागेल.",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                if reply == QMessageBox.StandardButton.Yes:
                    os.remove(GDRIVE_TOKEN_FILE)
                    if hasattr(self, 'gdrive_email'):
                        self.gdrive_email.clear()
                    self._refresh_gdrive_status_label()
                    QMessageBox.information(self, "Logout", "✅ Google Drive Logout यशस्वी.")
            else:
                QMessageBox.information(self, "Logout", "आधीच Logout आहे.")
        except Exception as e:
            show_critical(self, "त्रुटी", f"Logout मध्ये त्रुटी: {e}")
    def _refresh_email_smtp_status(self):
        """SMTP सेटिंग तपासून status label update करा"""
        if not hasattr(self, 'email_bkp_smtp_status'):
            return
        try:
            smtp_cfg = {}
            if os.path.exists('smtp_settings.json'):
                with open('smtp_settings.json', 'r', encoding='utf-8') as f:
                    smtp_cfg = json.load(f)
            h = smtp_cfg.get('host', '').strip()
            u = smtp_cfg.get('user', '').strip()
            if h and u:
                self.email_bkp_smtp_status.setText(f"✅ SMTP सेट: {u}  (Host: {h})")
                self.email_bkp_smtp_status.setStyleSheet(
                    "font-size:11px;color:#1B5E20;background:#E8F5E9;padding:5px 6px;border-radius:4px;")
            else:
                self.email_bkp_smtp_status.setText(
                    "⚠️ SMTP सेटिंग नाही — सेटिंग → यूजर व्यवस्थापन → SMTP सेटिंग भरा")
                self.email_bkp_smtp_status.setStyleSheet(
                    "font-size:11px;color:#E65100;background:#FFF3E0;padding:5px 6px;border-radius:4px;")
        except Exception as e:
            if hasattr(self, 'email_bkp_smtp_status'):
                self.email_bkp_smtp_status.setText(f"⚠️ {str(e)[:60]}")
    def _silent_auto_email(self, backup_file, to_email):
        """Auto backup नंतर silent background email — कोणतेही UI popup नाही"""
        if not to_email or not backup_file or not os.path.exists(backup_file):
            print("Silent auto email skipped: missing file or recipient")
            return
        import smtplib
        from email.mime.multipart import MIMEMultipart
        from email.mime.base import MIMEBase
        from email.mime.text import MIMEText
        from email import encoders
        try:
            smtp_cfg = {}
            if os.path.exists('smtp_settings.json'):
                with open('smtp_settings.json', 'r', encoding='utf-8') as f:
                    smtp_cfg = json.load(f)
            h = smtp_cfg.get('host', '').strip()
            p = int(smtp_cfg.get('port', 587))
            u = smtp_cfg.get('user', '').strip()
            pw = smtp_cfg.get('password', '').strip()
            if not (h and u and pw):
                print("Silent auto email: SMTP not configured"); return
            shop_name = "दुकान"
            try:
                s = self.db.fetch_one("SELECT shop_name FROM settings WHERE id=1")
                if s and s[0]: shop_name = s[0]
            except Exception:
                pass
            fname = os.path.basename(backup_file)
            fsize = os.path.getsize(backup_file)
            sstr  = f"{fsize/1024:.1f} KB" if fsize < 1024*1024 else f"{fsize/(1024*1024):.2f} MB"
            msg = MIMEMultipart()
            msg['From'] = u; msg['To'] = to_email
            msg['Subject'] = f"📦 {shop_name} — Auto Backup {datetime.now().strftime('%d-%m-%Y %H:%M')}"
            msg.attach(MIMEText(
                f"Auto Backup यशस्वी!\n\nदुकान: {shop_name}\n"
                f"तारीख/वेळ: {datetime.now().strftime('%d-%m-%Y %H:%M')}\n"
                f"फाईल: {fname}  ({sstr})\n\n-- दुकान व्यवस्थापन प्रणाली",
                'plain', 'utf-8'))
            with open(backup_file, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename="{fname}"')
            msg.attach(part)
            if smtp_cfg.get('use_ssl', False):
                import ssl as _ssl
                with smtplib.SMTP_SSL(h, p, context=_ssl.create_default_context(), timeout=20) as srv:
                    srv.login(u, pw); srv.sendmail(u, to_email, msg.as_string())
            else:
                with smtplib.SMTP(h, p, timeout=20) as srv:
                    srv.ehlo(); srv.starttls(); srv.ehlo()
                    srv.login(u, pw); srv.sendmail(u, to_email, msg.as_string())
            print(f"✅ Auto backup email sent → {to_email}")
        except Exception as e:
            print(f"Silent auto email error: {e}")
    def send_backup_email(self, recipient_override=None, silent=False):
        """बॅकअप फाईल email ने पाठवा — SMTP सेटिंग वापरा"""
        import smtplib
        from email.mime.multipart import MIMEMultipart
        from email.mime.base import MIMEBase
        from email.mime.text import MIMEText
        from email import encoders
        smtp_cfg = {}
        try:
            if os.path.exists('smtp_settings.json'):
                with open('smtp_settings.json', 'r', encoding='utf-8') as f:
                    smtp_cfg = json.load(f)
        except Exception as e:
            if not silent: show_critical(self, "SMTP त्रुटी", f"SMTP सेटिंग वाचता आली नाही:\n{e}")
            return False
        smtp_host = smtp_cfg.get('host', '').strip()
        smtp_port = int(smtp_cfg.get('port', 587))
        smtp_user = smtp_cfg.get('user', '').strip()
        smtp_pass = smtp_cfg.get('password', '').strip()
        if not smtp_host or not smtp_user or not smtp_pass:
            if not silent:
                show_warning(self, "SMTP सेटिंग नाही",
                    "SMTP सेटिंग पूर्ण नाही.\n\n"
                    "सेटिंग → यूजर व्यवस्थापन → SMTP सेटिंग मध्ये Host, Email आणि Password भरा.")
            return False
        to_email = recipient_override
        if not to_email and hasattr(self, 'backup_email_recipient'):
            to_email = self.backup_email_recipient.text().strip()
        if not to_email:
            try:
                if os.path.exists('backup_settings.json'):
                    with open('backup_settings.json', 'r', encoding='utf-8') as f:
                        to_email = json.load(f).get('backup_email_recipient', '').strip()
            except Exception:
                pass
        if not to_email:
            if not silent:
                show_warning(self, "Email ID नाही",
                    "बॅकअप पाठवण्यासाठी Email ID द्या.\n\n"
                    "बॅकअप सेटिंग → 'पाठवा' मध्ये Email ID भरा आणि सेटिंग जतन करा.")
            return False
        if not silent:
            self.statusBar().showMessage("🔄 बॅकअप तयार करत आहे...", 0)
            QApplication.processEvents()
        self.auto_backup()
        backup_file = None
        try:
            latest = self.db.fetch_one(
                "SELECT backup_path FROM backups ORDER BY backup_date DESC LIMIT 1")
            if latest and latest[0] and os.path.exists(latest[0]):
                backup_file = latest[0]
        except Exception:
            pass
        if not backup_file:
            if not silent: show_warning(self, "बॅकअप फाईल नाही", "बॅकअप फाईल तयार होऊ शकली नाही.")
            return False
        try:
            shop_name = "दुकान"
            try:
                s = self.db.fetch_one("SELECT shop_name FROM settings WHERE id=1")
                if s and s[0]: shop_name = s[0]
            except Exception:
                pass
            now_str   = datetime.now().strftime('%d-%m-%Y %H:%M')
            file_name = os.path.basename(backup_file)
            file_size = os.path.getsize(backup_file)
            size_str  = (f"{file_size/1024:.1f} KB" if file_size < 1024*1024
                         else f"{file_size/(1024*1024):.2f} MB")
            msg = MIMEMultipart()
            msg['From'] = smtp_user; msg['To'] = to_email
            msg['Subject'] = f"📦 {shop_name} — डेटाबेस बॅकअप {datetime.now().strftime('%d-%m-%Y')}"
            msg.attach(MIMEText(
                f"नमस्कार,\n\nडेटाबेस बॅकअप संलग्न आहे.\n\n"
                f"दुकान: {shop_name}\nतारीख/वेळ: {now_str}\n"
                f"फाईल: {file_name}  ({size_str})\n\n"
                f"धन्यवाद,\nदुकान व्यवस्थापन प्रणाली",
                'plain', 'utf-8'))
            with open(backup_file, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename="{file_name}"')
            msg.attach(part)
            if not silent:
                self.statusBar().showMessage(f"📧 Email पाठवत आहे → {to_email}...", 0)
                QApplication.processEvents()
            if smtp_cfg.get('use_ssl', False):
                import ssl as _ssl
                with smtplib.SMTP_SSL(smtp_host, smtp_port,
                        context=_ssl.create_default_context(), timeout=20) as srv:
                    srv.login(smtp_user, smtp_pass)
                    srv.sendmail(smtp_user, to_email, msg.as_string())
            else:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as srv:
                    srv.ehlo(); srv.starttls(); srv.ehlo()
                    srv.login(smtp_user, smtp_pass)
                    srv.sendmail(smtp_user, to_email, msg.as_string())
            self.statusBar().showMessage(f"✅ Backup Email यशस्वी → {to_email}", 6000)
            if not silent:
                show_info(self, "✅ Backup Email यशस्वी",
                    f"बॅकअप फाईल यशस्वीरीत्या email केली!\n\n"
                    f"📧 पाठवली: {to_email}\n📦 {file_name}  ({size_str})")
            return True
        except smtplib.SMTPAuthenticationError:
            if not silent:
                show_critical(self, "Authentication Error",
                    "Email Authentication Failed!\n\nSMTP User/Password चुकीचे.\n"
                    "Gmail असल्यास App Password वापरा.")
            else:
                print("Backup email auth error")
            return False
        except Exception as e:
            if not silent:
                show_critical(self, "Email त्रुटी", f"Email पाठवताना त्रुटी:\n{str(e)}")
            else:
                print(f"Backup email error: {e}")
            return False
    def test_gdrive_connection(self):
        """Google Drive connection तपासा - actual token verify करा"""
        self._refresh_gdrive_status_label()
    def manual_gdrive_backup(self):
        """Google Drive वर मॅन्युअली बॅकअप अपलोड करा"""
        try:
            latest = None
            try:
                latest = self.db.fetch_one(
                    "SELECT backup_path, backup_date FROM backups ORDER BY backup_date DESC LIMIT 1")
            except Exception:
                pass
            if not latest or not latest[0] or not os.path.exists(latest[0]):
                self.statusBar().showMessage("🔄 बॅकअप तयार करत आहे...", 0)
                QApplication.processEvents()
                self.auto_backup()
                try:
                    latest = self.db.fetch_one(
                        "SELECT backup_path, backup_date FROM backups ORDER BY backup_date DESC LIMIT 1")
                except Exception:
                    pass
            if not latest or not latest[0] or not os.path.exists(latest[0]):
                show_warning(self, "सावधान", "बॅकअप फाइल तयार होऊ शकली नाही.")
                return
            backup_file = latest[0]
            self._show_gdrive_backup_dialog(backup_file)
        except Exception as e:
            show_critical(self, "त्रुटी", f"Google Drive बॅकअपमध्ये त्रुटी:\n{str(e)}")
    def _detect_gdrive_desktop_folder(self):
        """Google Drive Desktop sync folder शोधा"""
        import platform
        candidates = []
        home = os.path.expanduser("~")
        system = platform.system()
        if system == "Windows":
            candidates = [
                os.path.join(home, "Google Drive", "My Drive"),
                os.path.join(home, "Google Drive"),
                "G:\\My Drive",
                "G:\\Google Drive",
                os.path.join(home, "OneDrive"),  # fallback
            ]
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                    r"SOFTWARE\Google\DriveFS")
                val, _ = winreg.QueryValueEx(key, "PerAccountPreferences")
                winreg.CloseKey(key)
            except Exception:
                pass
            for drive_letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
                p = f"{drive_letter}:\\My Drive"
                if os.path.exists(p):
                    candidates.insert(0, p)
        elif system == "Darwin":  # macOS
            candidates = [
                os.path.join(home, "Library", "CloudStorage", "GoogleDrive-" + "*", "My Drive"),
                os.path.join(home, "Google Drive", "My Drive"),
                os.path.join(home, "Google Drive"),
            ]
        else:  # Linux
            candidates = [
                os.path.join(home, "Google Drive", "My Drive"),
                os.path.join(home, "Google Drive"),
                os.path.join(home, "gdrive"),
            ]
        for path in candidates:
            if os.path.exists(path) and os.path.isdir(path):
                return path
        return None
    def _show_gdrive_backup_dialog(self, backup_file):
        """Google Drive manual backup - simple login + upload"""
        fname = os.path.basename(backup_file)
        dialog = QDialog(self)
        dialog.setWindowTitle("☁️ Google Drive बॅकअप")
        dialog.resize(480, 380)
        dialog.setStyleSheet("""
            QDialog { background-color: #f5f5f5; }
            QGroupBox { font-weight:bold; border:2px solid #ddd; border-radius:8px;
                margin-top:8px; padding-top:10px; background:white; }
            QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 8px; }
            QPushButton { background:#4285F4; color:white; border:none;
                padding:10px 16px; border-radius:5px; font-size:12px; font-weight:bold; }
            QPushButton:hover { background:#3367D6; }
            QLabel { color:#333; font-size:12px; }
        """)
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 14, 16, 14)
        title = QLabel("☁️ Google Drive बॅकअप")
        title.setFont(QFont('Arial', 13, QFont.Weight.Bold))
        title.setStyleSheet("color:#4285F4; font-weight:bold;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        file_lbl = QLabel(f"📄 बॅकअप फाइल: <b>{fname}</b>")
        file_lbl.setStyleSheet("color:#555; font-size:11px; background:#e8f5e9; padding:5px; border-radius:4px;")
        layout.addWidget(file_lbl)
        method1_group = QGroupBox("✅ पद्धत १: Google Drive Desktop (सोपी)")
        method1_group.setStyleSheet("QGroupBox{border:2px solid #34A853;} QGroupBox::title{color:#34A853;}")
        m1_layout = QVBoxLayout(method1_group)
        m1_info = QLabel("Google Drive Desktop app इन्स्टॉल असेल तर फाइल Drive फोल्डरमध्ये\ncopy करा - आपोआप sync होईल.")
        m1_info.setStyleSheet("color:#444; font-size:11px;")
        m1_layout.addWidget(m1_info)
        gdrive_path_edit = QLineEdit()
        gdrive_path_edit.setPlaceholderText("Google Drive My Drive फोल्डर path")
        self._detected_gdrive_path = self._detect_gdrive_desktop_folder()
        if self._detected_gdrive_path:
            gdrive_path_edit.setText(self._detected_gdrive_path)
        path_row = QHBoxLayout()
        path_row.addWidget(gdrive_path_edit)
        browse_btn = QPushButton("📁")
        browse_btn.setFixedWidth(40)
        browse_btn.setStyleSheet("background:#607D8B; padding:8px 6px;")
        def browse_gdrive():
            folder = QFileDialog.getExistingDirectory(dialog, "Google Drive My Drive फोल्डर निवडा",
                gdrive_path_edit.text() or os.path.expanduser("~"))
            if folder: gdrive_path_edit.setText(folder)
        browse_btn.clicked.connect(browse_gdrive)
        path_row.addWidget(browse_btn)
        m1_layout.addLayout(path_row)
        m1_status = QLabel("")
        m1_status.setStyleSheet("font-size:11px; padding:3px;")
        m1_layout.addWidget(m1_status)
        copy_btn = QPushButton("📋 Google Drive फोल्डरमध्ये Copy करा")
        copy_btn.setStyleSheet("background:#34A853;")
        def do_copy():
            drive_path = gdrive_path_edit.text().strip()
            if not drive_path or not os.path.exists(drive_path):
                m1_status.setText("❌ फोल्डर path चुकीचा आहे"); return
            try:
                dest_folder = os.path.join(drive_path, "ShopBackups")
                os.makedirs(dest_folder, exist_ok=True)
                shutil.copy2(backup_file, os.path.join(dest_folder, fname))
                m1_status.setText("✅ Copy यशस्वी! Google Drive sync होईल.")
                m1_status.setStyleSheet("color:#34A853; font-size:11px; font-weight:bold;")
            except Exception as ce:
                m1_status.setText(f"❌ {str(ce)[:60]}")
                m1_status.setStyleSheet("color:#f44336; font-size:11px;")
        copy_btn.clicked.connect(do_copy)
        m1_layout.addWidget(copy_btn)
        layout.addWidget(method1_group)
        method2_group = QGroupBox("🔑 पद्धत २: Google Login → API Upload (इंटरनेटद्वारे)")
        method2_group.setStyleSheet("QGroupBox{border:2px solid #4285F4;} QGroupBox::title{color:#4285F4;}")
        m2_layout = QVBoxLayout(method2_group)
        m2_status = QLabel("")
        m2_status.setWordWrap(True)
        m2_status.setStyleSheet("font-size:11px; padding:3px;")
        token_exists = os.path.exists(GDRIVE_TOKEN_FILE)
        if token_exists:
            m2_status.setText("✅ आधीच Login आहे - थेट Upload करा")
            m2_status.setStyleSheet("color:#34A853; font-weight:bold; font-size:11px; padding:4px; background:#e8f5e9; border-radius:4px;")
        else:
            m2_status.setText("ℹ️ पहिल्यांदा: 'Login करा' बटण दाबा → browser मध्ये account निवडा → Allow द्या → Upload करा")
            m2_status.setStyleSheet("color:#1565C0; font-size:11px; padding:4px; background:#E3F2FD; border-radius:4px;")
        m2_layout.addWidget(m2_status)
        api_btn_row = QHBoxLayout()
        login_btn = QPushButton("🔑 Google Login करा")
        login_btn.setFixedHeight(38)
        def do_login():
            dialog.hide()
            self.connect_google_drive()
            dialog.show()
            if os.path.exists(GDRIVE_TOKEN_FILE):
                m2_status.setText("✅ Login यशस्वी! आता Upload करा.")
                m2_status.setStyleSheet("color:#34A853; font-weight:bold; font-size:11px;")
                upload_btn.setEnabled(True)
        login_btn.clicked.connect(do_login)
        api_btn_row.addWidget(login_btn)
        upload_btn = QPushButton("☁️ Upload करा")
        upload_btn.setFixedHeight(38)
        upload_btn.setEnabled(token_exists)
        upload_btn.setStyleSheet("QPushButton{background:#34A853;} QPushButton:disabled{background:#aaa;}")
        def do_api_upload():
            upload_btn.setEnabled(False)
            result = self._api_upload_to_gdrive(backup_file, m2_status)
            upload_btn.setEnabled(True)
            if result:
                QMessageBox.information(dialog, "✅ Upload यशस्वी", result)
        upload_btn.clicked.connect(do_api_upload)
        api_btn_row.addWidget(upload_btn)
        m2_layout.addLayout(api_btn_row)
        layout.addWidget(method2_group)
        close_btn = QPushButton("✖ बंद करा")
        close_btn.setStyleSheet("QPushButton{background:#9e9e9e;} QPushButton:hover{background:#757575;}")
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        center_dialog(dialog)
        dialog.exec()
    def _api_upload_to_gdrive(self, backup_file, status_lbl=None):
        """Google Drive API वापरून upload करा - embedded credentials, no manual setup"""
        def _set_status(msg, color="#333"):
            if status_lbl:
                status_lbl.setText(msg)
                status_lbl.setStyleSheet(f"color:{color}; font-size:11px;")
                QApplication.processEvents()
        try:
            from googleapiclient.discovery import build
            from googleapiclient.http import MediaFileUpload
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            from google_auth_oauthlib.flow import InstalledAppFlow
        except ImportError:
            _set_status("❌ Google API library नाहीत - pip install google-auth google-api-python-client google-auth-oauthlib", "#f44336")
            return None
        token_file = GDRIVE_TOKEN_FILE
        creds = None
        if os.path.exists(token_file):
            try:
                creds = Credentials.from_authorized_user_file(token_file, GDRIVE_SCOPES)
            except Exception:
                creds = None
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    with open(token_file, 'w') as _tf:
                        _tf.write(creds.to_json())
                except Exception:
                    creds = None
            if not creds:
                cid = GDRIVE_CLIENT_CONFIG["installed"]["client_id"]
                if "YOUR_CLIENT_ID" in cid:
                    _set_status("❌ Developer setup आवश्यक - GDRIVE_CLIENT_CONFIG मध्ये client_id नाही", "#f44336")
                    return None
                _set_status("🌐 Google Login आवश्यक - browser उघडत आहे...", "#2196F3")
                QApplication.processEvents()
                try:
                    flow = InstalledAppFlow.from_client_config(GDRIVE_CLIENT_CONFIG, GDRIVE_SCOPES)
                    creds = flow.run_local_server(port=0, prompt='select_account',
                                                  success_message='✅ Login यशस्वी! हे window बंद करा.')
                    with open(token_file, 'w') as _tf:
                        _tf.write(creds.to_json())
                except Exception as ae:
                    _set_status(f"❌ Login त्रुटी: {str(ae)[:60]}", "#f44336")
                    return None
        service = build('drive', 'v3', credentials=creds)
        gdrive_cfg = {}
        try:
            if os.path.exists('backup_settings.json'):
                with open('backup_settings.json', 'r', encoding='utf-8') as _gf:
                    gdrive_cfg = json.load(_gf)
        except Exception:
            pass
        folder_name = gdrive_cfg.get('gdrive_folder', 'ShopBackups')
        fname = os.path.basename(backup_file)
        _set_status(f"🔍 Drive फोल्डर '{folder_name}' शोधत आहे...", "#2196F3")
        q = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        res = service.files().list(q=q, fields="files(id,name)").execute()
        folders = res.get('files', [])
        if folders:
            folder_id = folders[0]['id']
        else:
            fm = {'name': folder_name, 'mimeType': 'application/vnd.google-apps.folder'}
            folder = service.files().create(body=fm, fields='id').execute()
            folder_id = folder.get('id')
        _set_status(f"⬆️ '{fname}' upload करत आहे...", "#2196F3")
        file_meta = {'name': fname, 'parents': [folder_id]}
        media = MediaFileUpload(backup_file, mimetype='application/octet-stream', resumable=True)
        uploaded = service.files().create(body=file_meta, media_body=media, fields='id,name').execute()
        _set_status("✅ Upload यशस्वी!", "#34A853")
        return (f"✅ Google Drive वर Upload यशस्वी!\n\n"
                f"📄 फाइल: {fname}\n"
                f"📁 Drive फोल्डर: {folder_name}\n"
                f"🆔 File ID: {uploaded.get('id', '')}")
    def _silent_gdrive_upload(self, backup_file):
        """Startup/auto-backup: पूर्णपणे silent upload - कोणताही dialog नाही"""
        try:
            gdrive_cfg = {}
            if os.path.exists('backup_settings.json'):
                with open('backup_settings.json', 'r', encoding='utf-8') as _f:
                    gdrive_cfg = json.load(_f)
            drive_path = gdrive_cfg.get('gdrive_desktop_path', '')
            if not drive_path:
                drive_path = self._detect_gdrive_desktop_folder()
            if drive_path and os.path.exists(drive_path):
                folder_name = gdrive_cfg.get('gdrive_folder', 'ShopBackups')
                dest_folder = os.path.join(drive_path, folder_name)
                os.makedirs(dest_folder, exist_ok=True)
                dest = os.path.join(dest_folder, os.path.basename(backup_file))
                shutil.copy2(backup_file, dest)
                print(f"✅ GDrive Desktop sync: {dest}")
                return
            token_file = GDRIVE_TOKEN_FILE
            if not os.path.exists(token_file):
                return  # Token नाही, user login करेपर्यंत skip
            try:
                from googleapiclient.discovery import build
                from googleapiclient.http import MediaFileUpload
                from google.oauth2.credentials import Credentials
                from google.auth.transport.requests import Request
            except ImportError:
                return
            try:
                creds = Credentials.from_authorized_user_file(token_file, GDRIVE_SCOPES)
                if not creds or not creds.valid:
                    if creds and creds.expired and creds.refresh_token:
                        creds.refresh(Request())
                        with open(token_file, 'w') as _tf:
                            _tf.write(creds.to_json())
                    else:
                        return  # Browser login आवश्यक, silent skip
                service = build('drive', 'v3', credentials=creds)
                folder_name = gdrive_cfg.get('gdrive_folder', 'ShopBackups')
                fname = os.path.basename(backup_file)
                q = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
                res = service.files().list(q=q, fields="files(id,name)").execute()
                folders = res.get('files', [])
                folder_id = (folders[0]['id'] if folders else
                             service.files().create(
                                 body={'name': folder_name, 'mimeType': 'application/vnd.google-apps.folder'},
                                 fields='id').execute().get('id'))
                media = MediaFileUpload(backup_file, mimetype='application/octet-stream')
                service.files().create(
                    body={'name': fname, 'parents': [folder_id]},
                    media_body=media, fields='id').execute()
                print(f"✅ GDrive API silent upload: {fname}")
            except Exception as ae:
                print(f"GDrive silent upload skipped: {ae}")
        except Exception as e:
            print(f"GDrive silent: {e}")
    def _upload_latest_backup_to_gdrive(self):
        """Legacy: manual_gdrive_backup मधून redirect"""
        try:
            latest = self.db.fetch_one(
                "SELECT backup_path FROM backups ORDER BY backup_date DESC LIMIT 1")
            if latest and latest[0] and os.path.exists(latest[0]):
                return self._api_upload_to_gdrive(latest[0])
        except Exception:
            pass
        return None
    def create_user_settings_tab(self):
        widget = QWidget()
        main_layout = QHBoxLayout(widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(0)
        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.setHandleWidth(6)
        main_splitter.setStyleSheet(
            "QSplitter::handle { background-color: #cccccc; border-radius: 3px; }")
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(5, 5, 5, 5)
        left_layout.setSpacing(10)
        user_group = QGroupBox("यूजर व्यवस्थापन")
        user_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #f44336;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #f44336;
            }
        """)
        user_layout = QVBoxLayout(user_group)
        btn_layout = QHBoxLayout()
        add_user_btn = QPushButton("➕ नवीन यूजर")
        add_user_btn.setMinimumHeight(40)
        add_user_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        add_user_btn.clicked.connect(self.add_user_dialog)
        btn_layout.addWidget(add_user_btn)
        edit_user_btn = QPushButton("✏️ यूजर संपादन")
        edit_user_btn.setMinimumHeight(40)
        edit_user_btn.setStyleSheet("background-color: #FF9800; color: white;")
        edit_user_btn.clicked.connect(self.edit_user)
        btn_layout.addWidget(edit_user_btn)
        delete_user_btn = QPushButton("🗑️ यूजर डिलीट")
        delete_user_btn.setMinimumHeight(40)
        delete_user_btn.setStyleSheet("background-color: #f44336; color: white;")
        delete_user_btn.clicked.connect(self.delete_user)
        btn_layout.addWidget(delete_user_btn)
        user_layout.addLayout(btn_layout)
        self.user_table = ReadOnlyTableWidget()
        self.user_table.setColumnCount(6)
        self.user_table.setHorizontalHeaderLabels(["यूजरनेम", "नाव", "रोल", "ईमेल", "शेवटचा लॉगिन", "स्थिती"])
        self.user_table.horizontalHeader().setStretchLastSection(True)
        self.user_table.setAlternatingRowColors(True)
        user_layout.addWidget(self.user_table)
        left_layout.addWidget(user_group)
        main_splitter.addWidget(left_widget)
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(5, 5, 5, 5)
        right_layout.setSpacing(0)
        v_splitter = QSplitter(Qt.Vertical)
        v_splitter.setHandleWidth(6)
        v_splitter.setStyleSheet(
            "QSplitter::handle { background-color: #cccccc; border-radius: 3px; }")
        smtp_widget = QWidget()
        smtp_widget_layout = QVBoxLayout(smtp_widget)
        smtp_widget_layout.setContentsMargins(0, 5, 0, 5)
        smtp_group = QGroupBox("📧 SMTP सेटिंग (पासवर्ड पुनर्प्राप्तीसाठी Gmail App Password वापरा)")
        smtp_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                border: 2px solid #FF9800;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #FF9800;
            }
        """)
        smtp_form = QFormLayout(smtp_group)
        smtp_form.setVerticalSpacing(8)
        smtp_form.setLabelAlignment(Qt.AlignRight)
        self.um_smtp_host = FocusLineEdit()
        self.um_smtp_host.setText("smtp.gmail.com")
        self.um_smtp_host.setMinimumHeight(34)
        smtp_form.addRow("SMTP Host:", self.um_smtp_host)
        self.um_smtp_port = FocusLineEdit()
        self.um_smtp_port.setText("587")
        self.um_smtp_port.setMinimumHeight(34)
        smtp_form.addRow("Port:", self.um_smtp_port)
        self.um_smtp_user = FocusLineEdit()
        self.um_smtp_user.setPlaceholderText("yourapp@gmail.com")
        self.um_smtp_user.setMinimumHeight(34)
        smtp_form.addRow("Gmail ईमेल:", self.um_smtp_user)
        self.um_smtp_pass = FocusLineEdit()
        self.um_smtp_pass.setEchoMode(QLineEdit.Password)
        self.um_smtp_pass.setPlaceholderText("App Password (16 अक्षरे)")
        self.um_smtp_pass.setMinimumHeight(34)
        smtp_form.addRow("App Password:", self.um_smtp_pass)
        try:
            if os.path.exists('smtp_settings.json'):
                with open('smtp_settings.json', 'r', encoding='utf-8') as _f:
                    _cfg = json.load(_f)
                self.um_smtp_host.setText(_cfg.get('host', 'smtp.gmail.com'))
                self.um_smtp_port.setText(str(_cfg.get('port', 587)))
                self.um_smtp_user.setText(_cfg.get('user', ''))
                self.um_smtp_pass.setText(_cfg.get('password', ''))
        except Exception:
            pass
        hint_lbl_um = QLabel("💡 App Password: myaccount.google.com → Security → 2-Step → App passwords")
        hint_lbl_um.setStyleSheet("color:#555;font-size:10px;background:#fff8e1;padding:4px;border-radius:3px;")
        hint_lbl_um.setWordWrap(True)
        smtp_form.addRow("", hint_lbl_um)
        self.smtp_um_status = QLabel("")
        self.smtp_um_status.setStyleSheet("font-size:11px; padding:3px;")
        smtp_form.addRow("", self.smtp_um_status)
        smtp_um_btn_row = QHBoxLayout()
        test_smtp_um_btn = QPushButton("🧪 SMTP तपासा")
        test_smtp_um_btn.setMinimumHeight(36)
        test_smtp_um_btn.setStyleSheet(
            "QPushButton{background:#FF9800;color:white;border:none;border-radius:5px;"
            "font-size:12px;font-weight:bold;}QPushButton:hover{background:#F57C00;}")
        def _test_smtp_um():
            h = self.um_smtp_host.text().strip(); p = self.um_smtp_port.text().strip()
            u = self.um_smtp_user.text().strip(); pw = self.um_smtp_pass.text().strip()
            if not all([h, p, u, pw]):
                self.smtp_um_status.setText("⚠️ सर्व SMTP फील्ड भरा")
                self.smtp_um_status.setStyleSheet("color:#FF9800; font-size:11px;")
                return
            self.smtp_um_status.setText("🔄 तपासत आहे...")
            self.smtp_um_status.setStyleSheet("color:#2196F3; font-size:11px;")
            QApplication.processEvents()
            try:
                import smtplib
                with smtplib.SMTP(h, int(p), timeout=10) as srv:
                    srv.ehlo(); srv.starttls(); srv.login(u, pw)
                self.smtp_um_status.setText("✅ SMTP कनेक्शन यशस्वी!")
                self.smtp_um_status.setStyleSheet("color:#4CAF50; font-size:11px; font-weight:bold;")
                self.save_smtp_settings_um()
            except Exception as e:
                self.smtp_um_status.setText(f"❌ SMTP त्रुटी: {str(e)[:50]}")
                self.smtp_um_status.setStyleSheet("color:#f44336; font-size:11px;")
        test_smtp_um_btn.clicked.connect(_test_smtp_um)
        smtp_um_btn_row.addWidget(test_smtp_um_btn)
        save_smtp_um_btn = QPushButton("💾 SMTP जतन करा")
        save_smtp_um_btn.setMinimumHeight(36)
        save_smtp_um_btn.setStyleSheet(
            "QPushButton{background:#607D8B;color:white;border:none;border-radius:5px;"
            "font-size:12px;font-weight:bold;}QPushButton:hover{background:#455A64;}")
        save_smtp_um_btn.clicked.connect(self.save_smtp_settings_um)
        smtp_um_btn_row.addWidget(save_smtp_um_btn)
        smtp_form.addRow("", smtp_um_btn_row)
        smtp_widget_layout.addWidget(smtp_group)
        v_splitter.addWidget(smtp_widget)
        security_widget = QWidget()
        security_widget_layout = QVBoxLayout(security_widget)
        security_widget_layout.setContentsMargins(0, 5, 0, 0)
        security_group = QGroupBox("सिक्युरिटी सेटिंग")
        security_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                border: 2px solid #9C27B0;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #9C27B0;
            }
        """)
        security_layout = QFormLayout(security_group)
        self.password_policy = QCheckBox("पासवर्ड पॉलिसी लागू करा (किमान 8 अक्षरे)")
        security_layout.addRow("", self.password_policy)
        self.two_factor = QCheckBox("दोन-घटक प्रमाणीकरण सक्षम करा")
        security_layout.addRow("", self.two_factor)
        self.session_timeout = IntNumberLineEdit()
        self.session_timeout.setMinimum(5)
        self.session_timeout.setMaximum(120)
        self.session_timeout.setValue(30)
        self.session_timeout.setSuffix(" मिनिटे")
        security_layout.addRow("सेशन टाइमआउट:", self.session_timeout)
        save_security_btn = QPushButton("💾 सिक्युरिटी सेटिंग जतन करा")
        save_security_btn.setMinimumHeight(42)
        save_security_btn.setStyleSheet("""
            QPushButton{background-color:#9C27B0;color:white;border:none;
                border-radius:5px;font-size:13px;font-weight:bold;padding:8px;}
            QPushButton:hover{background-color:#7B1FA2;}
            QPushButton:pressed{background-color:#6A1B9A;}
        """)
        save_security_btn.clicked.connect(self.save_security_settings)
        security_layout.addRow("", save_security_btn)
        security_widget_layout.addWidget(security_group)
        v_splitter.addWidget(security_widget)
        v_splitter.setSizes([500, 500])
        right_layout.addWidget(v_splitter)
        main_splitter.addWidget(right_widget)
        main_splitter.setSizes([1000, 1000])
        main_splitter.setStretchFactor(0, 1)
        main_splitter.setStretchFactor(1, 1)
        main_layout.addWidget(main_splitter)
        self.load_user_data()
        return widget
    def save_security_settings(self):
        """सिक्युरिटी सेटिंग जतन करा"""
        try:
            password_policy = self.password_policy.isChecked() if hasattr(self, 'password_policy') else False
            two_factor = self.two_factor.isChecked() if hasattr(self, 'two_factor') else False
            session_timeout = self.session_timeout.value() if hasattr(self, 'session_timeout') else 30
            security_cfg = {
                'password_policy': password_policy,
                'two_factor': two_factor,
                'session_timeout': session_timeout
            }
            with open('security_settings.json', 'w', encoding='utf-8') as sf:
                json.dump(security_cfg, sf, ensure_ascii=False, indent=2)
            self.statusBar().showMessage("✅ सिक्युरिटी सेटिंग जतन झाली!", 4000)
            policy_str = 'सक्रिय' if password_policy else 'निष्क्रिय'
            two_fa_str = 'सक्रिय' if two_factor else 'निष्क्रिय'
            show_info(self, "✅ यश",
                f"सिक्युरिटी सेटिंग यशस्वीरीत्या जतन केली!\n\n"
                f"पासवर्ड पॉलिसी: {policy_str}\n"
                f"दोन-घटक प्रमाणीकरण: {two_fa_str}\n"
                f"सेशन टाइमआउट: {session_timeout} मिनिटे")
        except Exception as e:
            show_critical(self, "त्रुटी", f"सिक्युरिटी सेटिंग जतन करताना त्रुटी: {str(e)}")
    def add_user_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("नवीन यूजर")
        dialog.setGeometry(400, 300, 450, 400)
        dialog.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLineEdit, QComboBox {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                min-height: 20px;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        layout = QFormLayout(dialog)
        layout.setVerticalSpacing(15)
        username = FocusLineEdit()
        username.setMinimumHeight(35)
        layout.addRow("यूजरनेम:", username)
        fullname = FocusLineEdit()
        fullname.setMinimumHeight(35)
        layout.addRow("पूर्ण नाव:", fullname)
        email = FocusLineEdit()
        email.setMinimumHeight(35)
        layout.addRow("ईमेल:", email)
        phone = FocusLineEdit()
        phone.setMinimumHeight(35)
        layout.addRow("फोन:", phone)
        password = FocusLineEdit()
        password.setEchoMode(QLineEdit.Password)
        password.setMinimumHeight(35)
        layout.addRow("पासवर्ड:", password)
        confirm_password = FocusLineEdit()
        confirm_password.setEchoMode(QLineEdit.Password)
        confirm_password.setMinimumHeight(35)
        layout.addRow("पासवर्ड पुन्हा:", confirm_password)
        role = QComboBox()
        role.setMinimumHeight(35)
        role.addItems(["अॅडमिन", "मॅनेजर", "सेल्समन", "अकाउंटंट"])
        layout.addRow("रोल:", role)
        status = QCheckBox("सक्रिय")
        status.setChecked(True)
        layout.addRow("स्थिती:", status)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(lambda: self.save_new_user(dialog,
            username.text(), fullname.text(), email.text(), phone.text(),
            password.text(), confirm_password.text(), role.currentText(), status.isChecked()))
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        center_dialog(dialog)
        dialog.exec()
    def save_new_user(self, dialog, username, fullname, email, phone, password, confirm, role, status):
        errors = []
        ok, err = validate_input(username, "यूजरनेम", 'text', required=True, max_len=50)
        if not ok: errors.append(err)
        ok, err = validate_input(fullname, "पूर्ण नाव", 'text', required=True, max_len=100)
        if not ok: errors.append(err)
        ok, err = validate_input(password, "पासवर्ड", 'text', required=True)
        if not ok: errors.append(err)
        if email:
            ok, err = validate_input(email, "ईमेल", 'email', required=False)
            if not ok: errors.append(err)
        if phone:
            ok, err = validate_input(phone, "फोन", 'phone', required=False)
            if not ok: errors.append(err)
        if password and confirm and password != confirm:
            errors.append("पासवर्ड जुळत नाहीत")
        if errors:
            QMessageBox.warning(dialog, "व्हॅलिडेशन त्रुटी", "\n".join(errors))
            return
        try:
            existing = self.db.fetch_one("SELECT id FROM users WHERE username = ?", (username,))
            if existing:
                QMessageBox.warning(dialog, "सावधान", "हा यूजरनेम आधीपासून अस्तित्वात आहे")
                return
            self.db.execute_query('''
                INSERT INTO users (username, password, full_name, email, phone, role, is_active, created_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (username.strip(), password, fullname.strip(),
                  email.strip(), phone.strip(), role,
                  1 if status else 0,
                  datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
            QMessageBox.information(dialog, "यश",
                f"✅ यूजर '{username}' यशस्वीरीत्या जोडला!\n"
                f"लॉगिन: {username} / {password}")
            dialog.accept()
            self.load_user_data()
        except Exception as e:
            QMessageBox.critical(dialog, "त्रुटी", f"यूजर जोडताना त्रुटी: {str(e)}")
    def load_user_data(self):
        try:
            users = self.db.fetch_all('''
                SELECT username, full_name, COALESCE(role, ''), COALESCE(email, ''),
                       COALESCE(last_login, ''),
                       CASE WHEN is_active = 1 THEN 'सक्रिय' ELSE 'निष्क्रिय' END
                FROM users ORDER BY username
            ''')
            self.user_table.setRowCount(len(users))
            for i, user in enumerate(users):
                for j in range(6):
                    value = user[j] if user[j] is not None else ""
                    self.user_table.setItem(i, j, QTableWidgetItem(str(value)))
        except Exception as e:
            print(f"Error loading users: {e}")
    def edit_user(self):
        current_row = self.user_table.currentRow()
        if current_row < 0:
            show_warning(self, "सावधान", "कृपया संपादन करण्यासाठी यूजर निवडा")
            return
        uname_item = self.user_table.item(current_row, 0)
        if not uname_item:
            return
        uname = uname_item.text()
        user = self.db.fetch_one(
            "SELECT id, username, full_name, email, phone, role, is_active "
            "FROM users WHERE username=?", (uname,))
        if not user:
            show_warning(self, "सावधान", "यूजर सापडला नाही")
            return
        self._show_edit_user_dialog(user)
    def _show_edit_user_dialog(self, user):
        """यूजर संपादन dialog"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"यूजर संपादन — {user[1]}")
        dialog.setFixedSize(460, 500)
        dialog.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        dialog.setStyleSheet(
            "QDialog { background-color: white; }"
            "QLineEdit, QComboBox {"
            "  padding:9px; border:1.5px solid #ddd; border-radius:5px;"
            "  min-height:22px; font-size:13px; }"
            "QLineEdit:focus { border-color:#4CAF50; }"
            "QLabel { font-size:13px; color:#333; }"
        )
        vbox = QVBoxLayout(dialog)
        vbox.setContentsMargins(24, 18, 24, 18)
        vbox.setSpacing(14)
        title_lbl = QLabel(f"✏️ यूजर संपादन: {user[1]}")
        title_lbl.setStyleSheet(
            "font-size:15px; font-weight:bold; color:#4CAF50; padding:4px 0 8px 0;")
        vbox.addWidget(title_lbl)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color:#eee;")
        vbox.addWidget(sep)
        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)
        fullname_e = FocusLineEdit()
        fullname_e.setText(user[2] or "")
        fullname_e.setMinimumHeight(38)
        form.addRow("पूर्ण नाव *:", fullname_e)
        email_e = FocusLineEdit()
        email_e.setText(user[3] or "")
        email_e.setMinimumHeight(38)
        form.addRow("ईमेल:", email_e)
        phone_e = FocusLineEdit()
        phone_e.setText(user[4] or "")
        phone_e.setMinimumHeight(38)
        form.addRow("फोन:", phone_e)
        role_e = QComboBox()
        role_e.setMinimumHeight(38)
        role_e.addItems(["Admin", "अॅडमिन", "मॅनेजर", "सेल्समन", "अकाउंटंट"])
        cur_role = user[5] or "Admin"
        idx = role_e.findText(cur_role)
        role_e.setCurrentIndex(idx if idx >= 0 else 0)
        form.addRow("रोल:", role_e)
        new_pwd_e = FocusLineEdit()
        new_pwd_e.setEchoMode(QLineEdit.Password)
        new_pwd_e.setMinimumHeight(38)
        new_pwd_e.setPlaceholderText("रिकामे सोडल्यास बदलणार नाही")
        form.addRow("नवीन पासवर्ड:", new_pwd_e)
        confirm_e = FocusLineEdit()
        confirm_e.setEchoMode(QLineEdit.Password)
        confirm_e.setMinimumHeight(38)
        confirm_e.setPlaceholderText("पासवर्ड पुन्हा टाका")
        form.addRow("पासवर्ड पुष्टी:", confirm_e)
        active_chk = QCheckBox("सक्रिय यूजर")
        active_chk.setChecked(bool(user[6]))
        form.addRow("स्थिती:", active_chk)
        vbox.addLayout(form)
        vbox.addStretch()
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("color:#eee;")
        vbox.addWidget(sep2)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        save_btn = QPushButton("💾 जतन करा")
        save_btn.setMinimumHeight(42)
        save_btn.setMinimumWidth(130)
        save_btn.setStyleSheet(
            "QPushButton{background:#4CAF50;color:white;border:none;"
            "border-radius:5px;font-size:13px;font-weight:bold;}"
            "QPushButton:hover{background:#388E3C;}")
        cancel_btn = QPushButton("❌ रद्द करा")
        cancel_btn.setMinimumHeight(42)
        cancel_btn.setMinimumWidth(120)
        cancel_btn.setStyleSheet(
            "QPushButton{background:#f44336;color:white;border:none;"
            "border-radius:5px;font-size:13px;font-weight:bold;}"
            "QPushButton:hover{background:#c62828;}")
        save_btn.clicked.connect(lambda: self._save_user_edit(
            dialog, user[0],
            fullname_e.text(), email_e.text(), phone_e.text(),
            role_e.currentText(), new_pwd_e.text(),
            confirm_e.text(), active_chk.isChecked()))
        cancel_btn.clicked.connect(dialog.reject)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(cancel_btn)
        btn_row.addStretch()
        vbox.addLayout(btn_row)
        pg = self.geometry()
        dialog.move(pg.x() + (pg.width() - 460) // 2,
                    pg.y() + (pg.height() - 500) // 2)
        dialog.exec()
    def _save_user_edit(self, dialog, user_id, fullname, email, phone,
                        role, new_pwd, confirm_pwd, is_active):
        """यूजर edit DB मध्ये जतन करा"""
        if not fullname.strip():
            QMessageBox.warning(dialog, "सावधान", "पूर्ण नाव आवश्यक आहे")
            return
        if new_pwd and new_pwd != confirm_pwd:
            QMessageBox.warning(dialog, "सावधान",
                "पासवर्ड जुळत नाहीत — कृपया पुन्हा टाका")
            return
        try:
            if new_pwd.strip():
                self.db.execute_query(
                    "UPDATE users SET full_name=?, email=?, phone=?, "
                    "role=?, password=?, is_active=? WHERE id=?",
                    (fullname.strip(), email.strip(), phone.strip(),
                     role, new_pwd.strip(), 1 if is_active else 0, user_id))
            else:
                self.db.execute_query(
                    "UPDATE users SET full_name=?, email=?, phone=?, "
                    "role=?, is_active=? WHERE id=?",
                    (fullname.strip(), email.strip(), phone.strip(),
                     role, 1 if is_active else 0, user_id))
            QMessageBox.information(
                dialog, "यश", "✅ यूजर यशस्वीरीत्या अपडेट केला!")
            dialog.accept()
            self.load_user_data()
        except Exception as e:
            QMessageBox.critical(
                dialog, "त्रुटी", f"यूजर अपडेट करताना त्रुटी: {str(e)}")
    def delete_user(self):
        current_row = self.user_table.currentRow()
        if current_row < 0:
            show_warning(self, "सावधान", "कृपया यूजर निवडा")
            return
        username = self.user_table.item(current_row, 0).text()
        if username == 'admin':
            show_warning(self, "सावधान", "अॅडमिन यूजर डिलीट करू शकत नाही")
            return
        reply = QMessageBox.question(self, "पुष्टी",
            f"{username} यूजर डिलीट करायचा का?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute_query("DELETE FROM users WHERE username = ?", (username,))
                show_info(self, "यश", "यूजर डिलीट केला")
                self.load_user_data()
            except Exception as e:
                show_critical(self, "त्रुटी", f"यूजर डिलीट करताना त्रुटी: {str(e)}")
    def save_smtp_settings_um(self):
        """SMTP सेटिंग smtp_settings.json मध्ये जतन करा"""
        try:
            cfg = {
                'host': self.um_smtp_host.text().strip() if hasattr(self, 'um_smtp_host') else 'smtp.gmail.com',
                'port': int(self.um_smtp_port.text().strip() or 587) if hasattr(self, 'um_smtp_port') else 587,
                'user': self.um_smtp_user.text().strip() if hasattr(self, 'um_smtp_user') else '',
                'password': self.um_smtp_pass.text().strip() if hasattr(self, 'um_smtp_pass') else ''
            }
            with open('smtp_settings.json', 'w', encoding='utf-8') as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
            if hasattr(self, 'smtp_um_status'):
                self.smtp_um_status.setText("✅ SMTP सेटिंग जतन झाली!")
                self.smtp_um_status.setStyleSheet("color:#4CAF50; font-size:11px; font-weight:bold;")
            self.statusBar().showMessage("✅ SMTP सेटिंग जतन झाली!", 3000)
        except Exception as e:
            if hasattr(self, 'smtp_um_status'):
                self.smtp_um_status.setText(f"❌ SMTP जतन त्रुटी: {str(e)[:40]}")
                self.smtp_um_status.setStyleSheet("color:#f44336; font-size:11px;")
    def add_role_dialog(self):
        pass  # रोल व्यवस्थापन काढले - SMTP सेटिंग वापरा
    def test_print(self):
        show_info(self, "माहिती", "टेस्ट प्रिंट पाठवला")
    def restore_backup(self):
        """Backup file वरून data restore करा - progress दाखवा"""
        filename, _ = QFileDialog.getOpenFileName(self, "बॅकअप फाइल निवडा", "", "Database Files (*.db)")
        if not filename:
            return
        reply = QMessageBox.question(self, "पुष्टी",
            "रिस्टोर केल्यास सध्याचा डेटा ओव्हरराईट होईल. सुरू ठेवायचे का?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            test_conn = sqlite3.connect(filename)
            test_cur = test_conn.cursor()
            counts = {}
            tables = ['products', 'parties', 'purchases', 'purchase_items', 'sales',
                      'sales_items', 'transactions', 'expenses', 'income']
            for table in tables:
                try:
                    test_cur.execute(f"SELECT COUNT(*) FROM {table}")
                    counts[table] = test_cur.fetchone()[0]
                except:
                    counts[table] = 0
            file_size = os.path.getsize(filename)
            size_str = f"{file_size/1024:.2f} KB" if file_size < 1024*1024 else f"{file_size/(1024*1024):.2f} MB"
            test_conn.close()
            info_lines = [
                f"📁 फाइल: {os.path.basename(filename)}",
                f"📦 आकार: {size_str}",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
                "📊 बॅकअप मधील डेटा:",
                f"  • उत्पादने: {counts.get('products', 0)} नोंदी",
                f"  • पक्ष (ग्राहक/पुरवठादार): {counts.get('parties', 0)} नोंदी",
                f"  • खरेदी: {counts.get('purchases', 0)} नोंदी",
                f"  • खरेदी वस्तू: {counts.get('purchase_items', 0)} नोंदी",
                f"  • विक्री: {counts.get('sales', 0)} नोंदी",
                f"  • विक्री वस्तू: {counts.get('sales_items', 0)} नोंदी",
                f"  • व्यवहार: {counts.get('transactions', 0)} नोंदी",
                f"  • खर्च: {counts.get('expenses', 0)} नोंदी",
                f"  • उत्पन्न: {counts.get('income', 0)} नोंदी",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
                "हा सर्व डेटा रिस्टोर होईल. सुरू ठेवायचे का?"
            ]
            confirm_reply = QMessageBox.question(
                self, "डेटा माहिती - रिस्टोर पुष्टी",
                "\n".join(info_lines),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if confirm_reply != QMessageBox.StandardButton.Yes:
                return
            try:
                self.db.close()
            except:
                pass
            safety_backup = f"shop_management_before_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            try:
                if os.path.exists('shop_management.db'):
                    shutil.copy2('shop_management.db', safety_backup)
            except:
                pass
            shutil.copy2(filename, 'shop_management.db')
            self.db = DatabaseManager()
            restored_counts = {}
            for table in tables:
                try:
                    result = self.db.fetch_one(f"SELECT COUNT(*) FROM {table}")
                    restored_counts[table] = result[0] if result else 0
                except:
                    restored_counts[table] = 0
            self.load_settings()
            self.load_all_combo_data()
            self.update_dashboard()
            self.refresh_current_tab()
            success_lines = [
                "✅ डेटा यशस्वीरीत्या रिस्टोर झाला!",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
                "📊 रिस्टोर झालेला डेटा:",
                f"  • उत्पादने: {restored_counts.get('products', 0)} नोंदी ✅",
                f"  • पक्ष: {restored_counts.get('parties', 0)} नोंदी ✅",
                f"  • खरेदी: {restored_counts.get('purchases', 0)} नोंदी ✅",
                f"  • विक्री: {restored_counts.get('sales', 0)} नोंदी ✅",
                f"  • व्यवहार: {restored_counts.get('transactions', 0)} नोंदी ✅",
                f"  • खर्च: {restored_counts.get('expenses', 0)} नोंदी ✅",
                f"  • उत्पन्न: {restored_counts.get('income', 0)} नोंदी ✅",
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
                f"💾 जुन्या डेटाची safety backup: {safety_backup}"
            ]
            show_info(self, "रिस्टोर यशस्वी", "\n".join(success_lines))
        except sqlite3.DatabaseError:
            show_critical(self, "त्रुटी", "निवडलेली फाइल valid database नाही. योग्य backup file निवडा.")
        except Exception as e:
            try:
                self.db = DatabaseManager()
            except:
                pass
            show_critical(self, "त्रुटी", f"रिस्टोर करताना त्रुटी: {str(e)}")
    def load_settings_data(self):
        try:
            settings = self.db.fetch_one("SELECT * FROM settings WHERE id=1")
            if settings:
                self.shop_name.setText(settings[1] or "")
                self.shop_address.setText(settings[2] or "")
                self.shop_phone.setText(settings[3] or "")
                self.shop_email.setText(settings[4] or "")
                self.shop_gst.setText(settings[5] or "")
                self.shop_pan.setText(settings[6] or "")
                self.invoice_prefix.setText(settings[7] or "")
                self.backup_path.setText(settings[8] or "")
                self.default_gst.setValue(settings[9] or 18)
                self.print_header.setText(settings[10] or "")
                self.print_footer.setText(settings[11] or "")
                if len(settings) > 12:
                    self.currency_symbol.setText(settings[12] or "₹")
            backups = self.db.fetch_all('''
                SELECT backup_date, backup_path, backup_size, status
                FROM backups ORDER BY backup_date DESC LIMIT 10
            ''')
            self.backup_table.setRowCount(len(backups))
            for i, backup in enumerate(backups):
                dt_str = str(backup[0] or "")
                dt_parts = dt_str.split(' ')
                date_val = dt_parts[0] if dt_parts else ""
                time_val = dt_parts[1] if len(dt_parts) > 1 else ""
                self.backup_table.setItem(i, 0, QTableWidgetItem(date_val))
                self.backup_table.setItem(i, 1, QTableWidgetItem(time_val))
                self.backup_table.setItem(i, 2, QTableWidgetItem(str(backup[1] or "")))
                self.backup_table.setItem(i, 3, QTableWidgetItem(str(backup[2] or "")))
                self.backup_table.setItem(i, 4, QTableWidgetItem(str(backup[3] or "")))
        except Exception as e:
            print(f"Error loading settings: {e}")
    def save_settings(self):
        try:
            shop_name = self.shop_name.text().strip() if hasattr(self, 'shop_name') else ""
            shop_phone = self.shop_phone.text().strip() if hasattr(self, 'shop_phone') else ""
            shop_email = self.shop_email.text().strip() if hasattr(self, 'shop_email') else ""
            gst_no = self.shop_gst.text().strip() if hasattr(self, 'shop_gst') else ""
            pan_no = self.shop_pan.text().strip() if hasattr(self, 'shop_pan') else ""
            errors = []
            if not shop_name:
                errors.append("दुकानाचे नाव आवश्यक आहे")
            if shop_phone:
                ok, err = validate_input(shop_phone, "फोन नंबर", 'phone', required=False)
                if not ok: errors.append(err)
            if shop_email:
                ok, err = validate_input(shop_email, "ईमेल", 'email', required=False)
                if not ok: errors.append(err)
            if gst_no:
                ok, err = validate_input(gst_no, "GST नंबर", 'gst', required=False)
                if not ok: errors.append(err)
            if pan_no:
                ok, err = validate_input(pan_no, "PAN नंबर", 'pan', required=False)
                if not ok: errors.append(err)
            if errors:
                show_warning(self, "व्हॅलिडेशन त्रुटी", "\n".join(errors))
                return
            try:
                self.db.execute_query('''
                    UPDATE settings SET
                        shop_name=?, shop_address=?, shop_phone=?,
                        shop_email=?, gst_no=?, pan_no=?, invoice_prefix=?,
                        backup_path=?, gst_rate=?, print_header=?, print_footer=?,
                        currency_symbol=?, updated_date=?
                    WHERE id=1
                ''', (
                    self.shop_name.text(),
                    self.shop_address.toPlainText(),
                    self.shop_phone.text(),
                    self.shop_email.text(),
                    self.shop_gst.text(),
                    self.shop_pan.text(),
                    self.invoice_prefix.text(),
                    self.backup_path.text(),
                    self.default_gst.value(),
                    self.print_header.toPlainText(),
                    self.print_footer.toPlainText(),
                    self.currency_symbol.text(),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ))
            except Exception:
                self.db.execute_query('''
                    UPDATE settings SET
                        shop_name=?, shop_address=?, shop_phone=?,
                        shop_email=?, gst_no=?, pan_no=?, invoice_prefix=?,
                        backup_path=?, gst_rate=?, print_header=?, print_footer=?,
                        currency_symbol=?
                    WHERE id=1
                ''', (
                    self.shop_name.text(),
                    self.shop_address.toPlainText(),
                    self.shop_phone.text(),
                    self.shop_email.text(),
                    self.shop_gst.text(),
                    self.shop_pan.text(),
                    self.invoice_prefix.text(),
                    self.backup_path.text(),
                    self.default_gst.value(),
                    self.print_header.toPlainText(),
                    self.print_footer.toPlainText(),
                    self.currency_symbol.text()
                ))
            show_info(self, "यश", "सेटिंग यशस्वीरीत्या जतन केली")
            self.load_settings()
        except Exception as e:
            show_critical(self, "त्रुटी", f"सेटिंग जतन करताना त्रुटी: {str(e)}")
    def select_backup_path(self):
        path = QFileDialog.getExistingDirectory(self, "बॅकअप ठिकाण निवडा")
        if path:
            self.backup_path.setText(path)
            try:
                self.db.execute_query(
                    "UPDATE settings SET backup_path=? WHERE id=1", (path,))
                self.statusBar().showMessage(
                    f"✅ बॅकअप ठिकाण जतन: {path}", 5000)
            except Exception as e:
                print(f"Backup path save error: {e}")
    def save_backup_path(self):
        """Backup path टाइप करून किंवा Browse करून दिलेला path DB मध्ये जतन करा"""
        path = self.backup_path.text().strip()
        if not path:
            show_warning(self, "सावधान", "कृपया बॅकअप ठिकाण निवडा किंवा टाइप करा")
            return
        if not os.path.isdir(path):
            try:
                os.makedirs(path, exist_ok=True)
            except Exception as e:
                show_critical(self, "त्रुटी",
                    f"फोल्डर तयार करता आला नाही:\n{str(e)}")
                return
        try:
            self.db.execute_query(
                "UPDATE settings SET backup_path=? WHERE id=1", (path,))
            show_info(self, "यश",
                f"✅ बॅकअप ठिकाण यशस्वीरीत्या जतन केले!\n\n📁 {path}")
            self.statusBar().showMessage(f"बॅकअप ठिकाण: {path}", 6000)
        except Exception as e:
            show_critical(self, "त्रुटी", f"जतन करताना त्रुटी: {str(e)}")
    def open_backup_folder(self):
        """Backup folder file manager मध्ये उघडा"""
        path = self.backup_path.text().strip()
        if not path:
            try:
                settings = self.db.fetch_one(
                    "SELECT backup_path FROM settings WHERE id=1")
                path = (settings[0] or "").strip() if settings else ""
            except Exception:
                path = ""
        if not path:
            path = os.path.join(os.path.expanduser("~"), "Desktop", "ShopBackups")
        if not os.path.isdir(path):
            show_warning(self, "सावधान",
                f"फोल्डर सापडला नाही:\n{path}\n\nप्रथम बॅकअप ठिकाण निवडा.")
            return
        import subprocess, platform, sys
        try:
            if sys.platform == 'win32':
                os.startfile(path)
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', path])
            else:
                subprocess.Popen(['xdg-open', path])
        except Exception as e:
            show_info(self, "माहिती", f"📁 फोल्डर:\n{path}")
    def manual_backup(self):
        self.auto_backup()
        try:
            settings = self.db.fetch_one("SELECT backup_path FROM settings WHERE id=1")
            path = settings[0] if settings and settings[0] else ""
            if not path:
                desktop = os.path.join(os.path.expanduser("~"), "Desktop", "ShopBackups")
                path = desktop
            show_info(self, "बॅकअप यशस्वी",
                f"✅ बॅकअप यशस्वीरीत्या घेतला!\n\n📁 ठिकाण: {path}")
        except:
            show_info(self, "यश", "बॅकअप यशस्वीरीत्या घेतला")
        self.load_settings_data()
    def add_new_customer_dialog(self):
        self.add_party_dialog('Customer')
    def generate_invoice_no(self, prefix, force_new=False):
        try:
            settings = self.db.fetch_one("SELECT invoice_prefix FROM settings WHERE id=1")
            inv_prefix = settings[0] if settings and settings[0] else "INV"
            if prefix == 'P':
                count = self.db.fetch_one("SELECT COUNT(*) FROM purchases")[0] + 1
            else:
                count = self.db.fetch_one("SELECT COUNT(*) FROM sales")[0] + 1
            invoice_no = f"{inv_prefix}-{prefix}{count:06d}"
            if force_new:
                timestamp = datetime.now().strftime('%H%M%S')
                invoice_no = f"{inv_prefix}-{prefix}{count:06d}-{timestamp}"
            return invoice_no
        except:
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            return f"INV-{prefix}{timestamp}"
    def generate_transaction_ref(self, prefix):
        """Generate unique transaction reference"""
        try:
            count = self.db.fetch_one("SELECT COUNT(*) FROM transactions")[0] + 1
            timestamp = datetime.now().strftime('%d%m%Y%H%M%S')
            return f"{prefix}{count:06d}{timestamp}"
        except:
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            return f"{prefix}{timestamp}"
    def apply_theme(self, theme_name, theme_data):
        """निवडलेली थीम संपूर्ण app वर लागू करा"""
        try:
            p  = theme_data['primary']
            ph = theme_data['primary_hover']
            pp = theme_data['primary_pressed']
            print(f"Applying theme: {theme_name} with primary color: {p}")  # डीबगसाठी
            def lighten(hex_col, factor=0.85):
                hx = hex_col.lstrip('#')
                r, g, b = int(hx[0:2],16), int(hx[2:4],16), int(hx[4:6],16)
                r2 = min(255, int(r + (255-r)*factor))
                g2 = min(255, int(g + (255-g)*factor))
                b2 = min(255, int(b + (255-b)*factor))
                return f"#{r2:02X}{g2:02X}{b2:02X}"
            tab_hover_bg = lighten(p, 0.75)
            tab_hover_fg = "#333333"
            full_css = f"""
                QMainWindow, QWidget {{
                    background-color: #f5f5f5;
                }}
                QPushButton {{
                    background-color: {p};
                    color: white; border: none;
                    padding: 8px 15px; border-radius: 4px;
                    font-size: 12px; font-weight: bold; min-width: 80px;
                }}
                QPushButton:hover  {{ background-color: {ph}; }}
                QPushButton:pressed {{ background-color: {pp}; }}
                QPushButton:disabled {{ background-color: #cccccc; color: #666; }}
                QTableWidget {{
                    background-color: white; border: 1px solid #ddd;
                    gridline-color: #ddd; selection-background-color: #e3f2fd;
                    alternate-background-color: #fafafa;
                }}
                QTableWidget::item:selected {{ background-color: #e3f2fd; color: black; }}
                QHeaderView::section {{
                    background-color: {p}; color: white;
                    padding: 8px; border: none; font-weight: bold;
                }}
                QTabWidget::pane {{
                    border: 1px solid #ccc; background-color: white; border-radius: 5px;
                }}
                QTabBar::tab {{
                    background-color: #eeeeee;
                    color: #444;
                    border: 1px solid #cccccc;
                    padding: 8px 16px; margin-right: 3px;
                    border-top-left-radius: 5px; border-top-right-radius: 5px;
                    font-size: 12px;
                }}
                QTabBar::tab:selected {{
                    background-color: {p};
                    color: white;
                    border-color: {p};
                    font-weight: bold;
                }}
                QTabBar::tab:hover:!selected {{
                    background-color: {tab_hover_bg};
                    color: {tab_hover_fg};
                    border-color: {p};
                }}
                QGroupBox {{
                    font-weight: bold; border: 2px solid #dddddd;
                    border-radius: 6px; margin-top: 10px;
                    padding-top: 12px; background-color: white;
                }}
                QGroupBox::title {{
                    subcontrol-origin: margin; left: 12px;
                    padding: 0 8px; color: {p};
                }}
                QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit {{
                    padding: 8px; border: 1.5px solid #dddddd;
                    border-radius: 4px; min-height: 20px;
                    background-color: white; color: #222;
                }}
                QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {{
                    border-color: {p}; outline: none;
                }}
                QScrollBar:vertical {{
                    background: #f0f0f0; width: 10px; border-radius: 5px;
                }}
                QScrollBar::handle:vertical {{
                    background: {p}; border-radius: 5px; min-height: 20px;
                }}
                QScrollBar::handle:vertical:hover {{ background: {ph}; }}
                QScrollBar:horizontal {{
                    background: #f0f0f0; height: 10px; border-radius: 5px;
                }}
                QScrollBar::handle:horizontal {{
                    background: {p}; border-radius: 5px; min-width: 20px;
                }}
                QLabel {{ color: #333; }}
                QCheckBox {{ color: #333; }}
                QStatusBar {{
                    background-color: {p}; color: white; padding: 3px;
                }}
                QMenuBar {{
                    background-color: {p}; color: white;
                }}
                QMenuBar::item:selected {{
                    background-color: {ph};
                }}
            """
            QApplication.instance().setStyleSheet(full_css)
            self.setStyleSheet(full_css)
            tab_css = f"""
                QTabWidget::pane {{
                    border: 1px solid #ccc; background-color: white; border-radius: 5px;
                }}
                QTabBar::tab {{
                    background-color: #eeeeee; color: #444;
                    border: 1px solid #cccccc; padding: 8px 16px; margin-right: 3px;
                    border-top-left-radius: 5px; border-top-right-radius: 5px;
                    font-size: 12px;
                }}
                QTabBar::tab:selected {{
                    background-color: {p}; color: white;
                    border-color: {p}; font-weight: bold;
                }}
                QTabBar::tab:hover:!selected {{
                    background-color: {tab_hover_bg}; color: {tab_hover_fg};
                    border-color: {p};
                }}
            """
            for tw in self.findChildren(QTabWidget):
                tw.setStyleSheet(tab_css)
            if hasattr(self, 'shop_name_label'):
                self.shop_name_label.setStyleSheet(
                    f"font-size:20px; font-weight:bold; color:{p}; padding:5px;")
            self.statusBar().setStyleSheet(
                f"QStatusBar {{ background-color:{p}; color:white; padding:4px; }}")
            self.statusBar().showMessage(f"थीम लागू: {theme_name}", 2000)
        except Exception as e:
            print(f"Error applying theme: {e}")
            import traceback
            traceback.print_exc()
def reset_database():
    """Reset the database with correct schema"""
    db_path = 'shop_management.db'
    if os.path.exists(db_path):
        backup_path = f'backup_before_fix_{datetime.now().strftime("%Y%m%d_%H%M%S")}.db'
        shutil.copy2(db_path, backup_path)
        print(f" Backup created: {backup_path}")
        print(" Please check this backup file if you need old data")
        os.remove(db_path)
        print(" Old database deleted")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute('''
        CREATE TABLE settings (
            id INTEGER PRIMARY KEY,
            shop_name TEXT,
            shop_address TEXT,
            shop_email TEXT,
            shop_phone TEXT,
            gst_no TEXT,
            pan_no TEXT,
            invoice_prefix TEXT,
            backup_path TEXT,
            gst_rate REAL DEFAULT 18,
            print_header TEXT,
            print_footer TEXT,
            currency_symbol TEXT DEFAULT '₹',
            date_format TEXT DEFAULT 'DD-MM-YYYY',
            language TEXT DEFAULT 'mr',
            font_family TEXT DEFAULT 'Arial'
        )
    ''')
    cursor.execute('''
        INSERT INTO settings (shop_name, shop_address, shop_phone, gst_rate, invoice_prefix, currency_symbol)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('दुकानाचे नाव', 'पत्ता', '1234567890', 18, 'INV', '₹'))
    conn.commit()
    conn.close()
    print("✅ New database created successfully with correct schema")
    print("✅ Default admin user: admin / admin")
    print("✅ You can now restart the application")
def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet("""
        QComboBox {
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            min-height: 20px;
            background-color: white;
            color: #333333;
        }
        QComboBox:hover {
            border-color: #4CAF50;
        }
        QComboBox QAbstractItemView {
            background-color: white;
            border: 2px solid #4CAF50;
            border-radius: 4px;
            selection-background-color: #4CAF50;
            selection-color: white;
            outline: none;
        }
        QComboBox QAbstractItemView::item {
            padding: 8px 10px;
            min-height: 25px;
            color: #333333;
            background-color: white;
        }
        QComboBox QAbstractItemView::item:hover {
            background-color: #e8f5e8;
            color: #2e7d32;
        }
        QComboBox QAbstractItemView::item:selected {
            background-color: #4CAF50;
            color: white;
        }
    """)
    app.setFont(QFont('Arial', 9))
    try:
        print("Starting Shop Management System...")
        license_valid, license_message = LicenseChecker.check_and_show_license()
        if not license_valid:
            print("License validation failed")
            sys.exit(0)
        login = LoginDialog()
        if login.exec() == QDialog.DialogCode.Accepted:
            logged_user = getattr(login, 'logged_in_username', 'admin')
            logged_full = getattr(login, 'logged_in_fullname', logged_user)
            selected_lang = getattr(login, 'selected_language', 'mr')
            window = ShopManagementSystem()
            window.current_user = logged_user
            window.current_user_fullname = logged_full
            window.current_language = selected_lang  # Language को window मध्ये set करा
            print(f"✅ Window language set to: {window.current_language}")
            if hasattr(window, 'logged_user_label'):
                window.logged_user_label.setText(f"👤 {logged_full} ({logged_user})")
            window.show()
            sys.exit(app.exec())
        else:
            sys.exit()
    except Exception as e:
        QMessageBox.critical(None, "Fatal Error",
                           f"Application failed to start: {str(e)}\n\nPlease check if you have write permissions in this folder.")
        sys.exit(1)
if __name__ == '__main__':
    main()
