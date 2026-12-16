"""Menú principal de LECE-APP. Presentación; no realiza solicitudes HTTP."""
import base64
from html import escape

from PyQt6.QtCore import Qt, QPointF, QTimer
from PyQt6.QtGui import QFont, QPalette, QPixmap, QPainter, QPainterPath, QPen, QColor
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QFrame, QGridLayout, QPushButton, QLabel,
    QVBoxLayout, QHBoxLayout, QScrollArea, QSizePolicy, QComboBox,
)
from desktop.modules.ajustes.settings_manager import SettingsManager


def _theme(palette):
    """Adaptar el menú al tema activo sin cambiar el tema de QApplication."""
    c = palette.color(QPalette.ColorRole.Window)
    dark = (0.2126 * c.red() + 0.7152 * c.green() + 0.0722 * c.blue()) < 128
    if dark:
        return dict(canvas="#292929", panel="#303030", field="#252525",
                    card="#2C2C2C", border="#444444", text="#F2F2F2",
                    muted="#B9B9B9", accent="#9BD46A", hover="#363D34",
                    focus="#90C965", button="#454545", button_hover="#555555",
                    disabled="#929292", selected="#3B5033")
    return dict(canvas="#F5F6F7", panel="#FFFFFF", field="#FFFFFF",
                card="#FFFFFF", border="#DCE1E5", text="#20252A",
                muted="#56616B", accent="#356B28", hover="#F0F6EE",
                focus="#477D34", button="#EDF0F2", button_hover="#DFE5E9",
                disabled="#737B82", selected="#DCEBD7")


class CompanyComboBox(QComboBox):
    """Selector nativo de Qt con indicador discreto, sin recursos externos."""
    def __init__(self, colors, parent=None):
        super().__init__(parent)
        self._colors = colors
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Empresa activa")
        self.setAccessibleDescription("Selecciona otra empresa autorizada para cambiar la sesión.")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(42)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(12)
        self.setMaxVisibleItems(10)
        self.setStyleSheet(f"""
            QComboBox {{ background: {colors['field']}; color: {colors['text']};
                border: 1px solid {colors['border']}; border-radius: 7px;
                padding: 5px 32px 5px 12px; font-size: 11pt; }}
            QComboBox:hover {{ border-color: {colors['focus']}; }}
            QComboBox:focus {{ border: 2px solid {colors['focus']}; }}
            QComboBox:disabled {{ color: {colors['disabled']}; }}
            QComboBox::drop-down {{ subcontrol-origin: padding;
                subcontrol-position: top right; width: 28px; border: none; }}
            QComboBox::down-arrow {{ image: none; width: 0px; height: 0px; }}
            QComboBox QAbstractItemView {{ background: {colors['panel']};
                color: {colors['text']}; border: 1px solid {colors['border']};
                selection-background-color: {colors['selected']};
                selection-color: {colors['text']}; padding: 4px; outline: 0; }}
            QComboBox QAbstractItemView::item {{ min-height: 32px; padding: 4px 8px; }}
        """)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(self._colors["muted"] if self.isEnabled() else self._colors["disabled"]), 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        x, y = self.width() - 17.0, self.height() / 2.0
        path = QPainterPath(QPointF(x - 4.5, y - 2.0))
        path.lineTo(x, y + 2.5)
        path.lineTo(x + 4.5, y - 2.0)
        painter.drawPath(path)
        painter.end()


class MainMenuUI(QMainWindow):
    """Mantiene la interfaz pública usada por MenuAdmin y los demás módulos."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Inicio - LECE-APP")
        self.setMinimumSize(800, 600)
        self.colors = _theme(self.palette())
        c = self.colors
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setCentralWidget(self.scroll_area)

        self.central_container = QWidget()
        self.central_container.setObjectName("menu_canvas")
        self.central_container.setStyleSheet(f"QWidget#menu_canvas {{ background: {c['canvas']}; }}")
        self.scroll_area.setWidget(self.central_container)
        self.main_layout = QVBoxLayout(self.central_container)
        self.main_layout.setContentsMargins(24, 24, 24, 18)
        self.main_layout.setSpacing(20)

        # Encabezado: identidad arriba, acciones abajo. Sin duplicar empresa.
        self.header = QFrame()
        self.header.setObjectName("session_header")
        self.header.setStyleSheet(f"QFrame#session_header {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 12px; }}")
        self.header_layout = QVBoxLayout(self.header)
        self.header_layout.setContentsMargins(20, 18, 20, 18)
        self.header_layout.setSpacing(14)
        self.main_layout.addWidget(self.header)

        section = QLabel("Módulos")
        section.setStyleSheet(f"color: {c['text']}; font-size: 15pt; font-weight: 600;")
        self.main_layout.addWidget(section)
        self.cards_widget = QWidget()
        self.cards_layout = QGridLayout(self.cards_widget)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setHorizontalSpacing(14)
        self.cards_layout.setVerticalSpacing(14)
        self.main_layout.addWidget(self.cards_widget)
        self.main_layout.addStretch(1)

        self.footer = QLabel("LECE-APP · Sistema de gestión empresarial")
        self.footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.footer.setStyleSheet(f"color: {c['muted']}; font-size: 9pt;")
        self.main_layout.addWidget(self.footer)

        # Nombres conservados para MenuAdmin.
        self.user_icon_label = None
        self.user_info_label = None
        self.btn_logout = None
        self.company_combo = None
        self.company_status = None
        self.company_selector = None
        self.menu_cards = []
        self._columns = 0
        self._reflow_timer = QTimer(self)
        self._reflow_timer.setSingleShot(True)
        self._reflow_timer.timeout.connect(self.rearrange_cards)

    def _avatar(self, name):
        c = self.colors
        label = QLabel()
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setFixedSize(52, 52)
        # Iniciales como alternativa cuando la foto falta o no es válida.
        initials = "".join(word[0].upper() for word in str(name).split()[:2]) or "U"
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setText(initials)
        label.setStyleSheet(f"background: {c['selected']}; color: {c['accent']}; border-radius: 26px; font-size: 16pt; font-weight: bold;")
        try:
            config = SettingsManager.cargar_config() or {}
            photo = config.get("perfil_b64")
            if photo:
                image = QPixmap()
                if image.loadFromData(base64.b64decode(photo)) and not image.isNull():
                    target = QPixmap(52, 52)
                    target.fill(Qt.GlobalColor.transparent)
                    scaled = image.scaled(52, 52, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                          Qt.TransformationMode.SmoothTransformation)
                    painter = QPainter(target)
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                    clip = QPainterPath()
                    clip.addEllipse(0, 0, 52, 52)
                    painter.setClipPath(clip)
                    painter.drawPixmap((52 - scaled.width()) // 2, (52 - scaled.height()) // 2, scaled)
                    painter.end()
                    label.setPixmap(target)
                    label.setStyleSheet("background: transparent;")
        except (ValueError, TypeError, OSError, AttributeError):
            pass  # Una foto dañada no debe impedir abrir el menú.
        return label

    def setup_header(self, user_name, user_role, user_area, user_company=None,
                     global_admin=False, allow_switch=False):
        c = self.colors
        # Contenedor por reconstrucción: elimina también los layouts anidados.
        while self.header_layout.count():
            item = self.header_layout.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()

        identity = QWidget()
        identity_row = QHBoxLayout(identity)
        identity_row.setContentsMargins(0, 0, 0, 0)
        identity_row.setSpacing(14)
        self.lbl_avatar = self._avatar(user_name)
        self.user_icon_label = self.lbl_avatar
        identity_row.addWidget(self.lbl_avatar, 0, Qt.AlignmentFlag.AlignVCenter)
        text_panel = QWidget()
        text_layout = QVBoxLayout(text_panel)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(4)
        self.user_info_label = QLabel()
        self.user_info_label.setTextFormat(Qt.TextFormat.RichText)
        self.user_info_label.setText(f"Bienvenido, <span style='color:{c['accent']}'>{escape(str(user_name))}</span>")
        self.user_info_label.setStyleSheet(f"color: {c['text']}; font-size: 17pt; font-weight: 600;")
        self.user_info_label.setWordWrap(True)
        text_layout.addWidget(self.user_info_label)
        detail = QLabel(f"Área: {user_area or 'Sin área asignada'}  |  Rol: {user_role}")
        detail.setTextFormat(Qt.TextFormat.PlainText)
        detail.setWordWrap(True)
        detail.setStyleSheet(f"color: {c['muted']}; font-size: 10pt;")
        text_layout.addWidget(detail)
        if global_admin:
            global_label = QLabel("Administración global")
            global_label.setStyleSheet(f"color: {c['muted']}; font-size: 9pt;")
            text_layout.addWidget(global_label)
        identity_row.addWidget(text_panel, 1)
        self.header_layout.addWidget(identity)

        # Acciones: el estado ocupa la línea de la etiqueta, sin saltos de altura.
        action_panel = QWidget()
        action_layout = QHBoxLayout(action_panel)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(12)
        self.company_selector = QWidget()
        selector_layout = QVBoxLayout(self.company_selector)
        selector_layout.setContentsMargins(0, 0, 0, 0)
        selector_layout.setSpacing(6)
        caption_row = QHBoxLayout()
        caption_row.setSpacing(8)
        company_label = QLabel("Empresa activa")
        company_label.setStyleSheet(f"color: {c['muted']}; font-size: 9pt; font-weight: 600;")
        caption_row.addWidget(company_label)
        caption_row.addStretch(1)
        self.company_status = QLabel("")
        self.company_status.setTextFormat(Qt.TextFormat.PlainText)
        self.company_status.setStyleSheet(f"color: {c['accent']}; font-size: 9pt;")
        self.company_status.setAccessibleName("Estado del cambio de empresa")
        self.company_status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        caption_row.addWidget(self.company_status)
        selector_layout.addLayout(caption_row)
        self.company_combo = CompanyComboBox(c)
        self.company_combo.setObjectName("company_combo")
        company_label.setBuddy(self.company_combo)
        selector_layout.addWidget(self.company_combo)
        # MenuAdmin siempre llena el combo y conecta activated; para una sola
        # empresa se conserva oculto y se muestra el valor sin falsa interacción.
        self.company_combo.setVisible(bool(allow_switch))
        if not allow_switch:
            current = QLabel(str(user_company or "Sin empresa"))
            current.setTextFormat(Qt.TextFormat.PlainText)
            current.setWordWrap(True)
            current.setMinimumHeight(42)
            current.setStyleSheet(f"color: {c['text']}; font-size: 11pt; font-weight: 600; padding: 5px 12px; background: {c['field']}; border: 1px solid {c['border']}; border-radius: 7px;")
            selector_layout.addWidget(current)
        action_layout.addWidget(self.company_selector, 1)

        self.btn_logout = QPushButton("Cerrar sesión")
        self.btn_logout.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_logout.setMinimumHeight(42)
        self.btn_logout.setStyleSheet(f"""
            QPushButton {{ color: {c['text']}; background: {c['button']};
                border: 1px solid {c['border']}; border-radius: 7px;
                padding: 5px 18px; font-size: 10pt; font-weight: 600; }}
            QPushButton:hover {{ background: {c['button_hover']}; }}
            QPushButton:focus {{ border: 2px solid {c['focus']}; }}
            QPushButton:disabled {{ color: {c['disabled']}; }}
        """)
        action_layout.addWidget(self.btn_logout, 0, Qt.AlignmentFlag.AlignBottom)
        self.header_layout.addWidget(action_panel)

    def add_menu_card(self, icon, title, description, card_id):
        c = self.colors
        card = QPushButton()
        card.setObjectName(f"card_{card_id}")
        card.setAccessibleName(title)
        card.setAccessibleDescription(description)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        card.setMinimumHeight(146)
        card.setStyleSheet(f"""
            QPushButton {{ background: {c['card']}; border: 1px solid {c['border']};
                border-radius: 10px; text-align: center; }}
            QPushButton:hover {{ background: {c['hover']}; border-color: {c['focus']}; }}
            QPushButton:focus {{ border: 2px solid {c['focus']}; }}
            QPushButton:pressed {{ background: {c['selected']}; }}
            QPushButton:disabled {{ background: {c['panel']}; border-color: {c['border']}; }}
            QPushButton:disabled QLabel {{ color: {c['disabled']}; }}
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Emoji", 25))
        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {c['text']}; font-size: 11pt; font-weight: 600;")
        desc_label = QLabel(description)
        desc_label.setStyleSheet(f"color: {c['muted']}; font-size: 9pt;")
        for label in (icon_label, title_label, desc_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            # Los clics sobre texto e icono también llegan al QPushButton.
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            layout.addWidget(label)
        self.menu_cards.append(card)
        self.rearrange_cards(force=True)
        return card

    def calculate_columns(self):
        # Ancho de viewport, no el ancho provisional del widget recién creado.
        width = self.scroll_area.viewport().width() - 48
        return max(1, min(4, (width + 14) // (218 + 14)))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_reflow_timer"):
            self._reflow_timer.start(0)

    def showEvent(self, event):
        super().showEvent(event)
        self._reflow_timer.start(0)

    def rearrange_cards(self, force=False):
        columns = self.calculate_columns()
        if not force and self._columns == columns:
            return
        self._columns = columns
        while self.cards_layout.count():
            self.cards_layout.takeAt(0)
        for column in range(4):
            self.cards_layout.setColumnStretch(column, 1 if column < columns else 0)
        for i, card in enumerate(self.menu_cards):
            row, col = divmod(i, columns)
            self.cards_layout.addWidget(card, row, col)
