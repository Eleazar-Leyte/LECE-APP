"""Login multiempresa: la selección vive en la misma ventana."""
import os
from dotenv import load_dotenv
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QComboBox, QPushButton, QLineEdit
from desktop.modules.login.auth_client import AuthClient, AuthError, build_session, selection_options
from desktop.modules.login.login_ui import LoginUI
from desktop.modules.menu_admin import MenuAdmin

load_dotenv()


class Login:
    def __init__(self):
        self.login = LoginUI()
        self.usuario_actual = None
        self.menu_controller = None
        self._busy = False
        self._selection_token = None
        self.auth_client = AuthClient(os.getenv("API_URL", "http://localhost:8000"))
        self.api_url = f"{self.auth_client.base_url}/login"
        self.login.error_mesage.setTextFormat(Qt.TextFormat.PlainText)
        self.login.error_mesage.clear()
        self._setup_selection()
        self.initGUI()
        self.login.show()

    def _setup_selection(self):
        layout = self.login.layout()
        # LoginUI actual: cada etiqueta precede su campo de texto.
        self._credential_widgets = [self.login.ln_user, self.login.ln_password]
        for field in (self.login.ln_user, self.login.ln_password):
            label = layout.itemAt(layout.indexOf(field) - 1).widget()
            if isinstance(label, QLabel):
                self._credential_widgets.append(label)
        self.company_label = QLabel("Empresa con la que deseas trabajar:")
        self.company_label.setWordWrap(True)
        self.company_label.setTextFormat(Qt.TextFormat.PlainText)
        self.company_combo = QComboBox()
        self.company_combo.setMinimumHeight(42)
        self.company_combo.setStyleSheet('''QComboBox {font: 11pt "MS Shell Dlg 2"; color: #333333; background: #f9f9f9; border: 1px solid #cccccc; border-radius: 6px; padding: 7px;} QComboBox:focus {border: 2px solid #00afff;} QComboBox QAbstractItemView {background: white; color: #333333; selection-background-color: #00afff; selection-color: white;}''')
        self.company_role = QLabel("")
        self.company_role.setWordWrap(True)
        self.company_role.setTextFormat(Qt.TextFormat.PlainText)
        self.company_role.setStyleSheet("color: #013B3D; font-size: 10pt;")
        self.cancel_selection = QPushButton("Volver al inicio de sesión")
        self.cancel_selection.setStyleSheet("QPushButton {background: transparent; color: #013B3D; font-size: 10pt; padding: 5px;} QPushButton:hover {color: #0084be;}")
        self._selection_widgets = [self.company_label, self.company_combo, self.company_role, self.cancel_selection]
        pos = layout.indexOf(self.login.error_mesage)
        for widget in self._selection_widgets:
            layout.insertWidget(pos, widget)
            pos += 1
            widget.hide()
        self.company_combo.currentIndexChanged.connect(self._update_company_role)
        self.cancel_selection.clicked.connect(self._cancel_selection)

    def initGUI(self):
        self.login.btn_acceder.clicked.connect(self.ingresar)

    def _update_company_role(self):
        company = self.company_combo.currentData()
        self.company_role.setText(f'Rol: {company["rol"]}' if isinstance(company, dict) else "")

    def _set_busy(self, busy):
        self._busy = busy
        self.login.btn_acceder.setEnabled(not busy)
        self.login.btn_acceder.setText("Validando..." if busy else ("Continuar" if self._selection_token else "Acceder"))
        self.login.ln_user.setEnabled(not busy)
        self.login.ln_password.setEnabled(not busy)
        self.company_combo.setEnabled(not busy)
        self.cancel_selection.setEnabled(not busy)

    def _clear_password(self):
        self.login.ln_password.clear()
        if self.login.ln_password.echoMode() != QLineEdit.EchoMode.Password:
            self.login.toggle_password_visibility()

    def _cancel_selection(self):
        self._selection_token = None
        self.company_combo.clear()
        for widget in self._selection_widgets:
            widget.hide()
        for widget in self._credential_widgets:
            widget.show()
        self.login.lbl_title.setText("Inicio de Sesión")
        self.login.error_mesage.clear()
        self._clear_password()
        self._set_busy(False)
        self.login.ln_password.setFocus()

    def ingresar(self):
        if self._busy:
            return
        if self._selection_token:
            self._select_company()
        elif len(self.login.ln_user.text().strip()) < 2:
            self.login.error_mesage.setText("Ingrese un usuario válido")
            self.login.ln_user.setFocus()
        elif len(self.login.ln_password.text()) < 2:
            self.login.error_mesage.setText("Ingrese una contraseña válida")
            self.login.ln_password.setFocus()
        else:
            self.aurhenticate_api()

    def aurhenticate_api(self):
        if self._busy:
            return
        self._set_busy(True)
        self.login.error_mesage.clear()
        self.usuario_actual = None
        try:
            try:
                data = self.auth_client.login(self.login.ln_user.text().strip(), self.login.ln_password.text())
            finally:
                self._clear_password()
            self.handle_successful_login(data)
        except AuthError as exc:
            self.login.error_mesage.setText(str(exc))
        except Exception:
            self.login.error_mesage.setText("No se pudo abrir la sesión. Intenta nuevamente.")
        finally:
            self._set_busy(False)

    def handle_successful_login(self, data):
        if data.get("requires_empresa_selection") is True:
            token, companies = selection_options(data)
            self._selection_token = token
            self.company_combo.clear()
            for company in companies:
                self.company_combo.addItem(company["empresa_nombre"], company)
            for widget in self._credential_widgets:
                widget.hide()
            for widget in self._selection_widgets:
                widget.show()
            self.login.lbl_title.setText("Seleccionar empresa")
            self.company_combo.setFocus()
            return
        self._open_menu(data)

    def _select_company(self):
        self._set_busy(True)
        self.login.error_mesage.clear()
        try:
            company = self.company_combo.currentData()
            if not isinstance(company, dict):
                raise AuthError("Selecciona una empresa válida.")
            selected = company["empresa_id"]
            data = self.auth_client.select_company(self._selection_token, selected)
            self._open_menu(data, selected)
        except AuthError as exc:
            self._cancel_selection()
            self.login.error_mesage.setText(str(exc))
        except Exception:
            self._cancel_selection()
            self.login.error_mesage.setText("No se pudo abrir la sesión. Intenta nuevamente.")
        finally:
            self._set_busy(False)

    def _open_menu(self, data, expected_company=None):
        context = build_session(data, expected_company)
        # Verificación real del Bearer antes de abrir una ventana protegida.
        self.auth_client.verify_session(context)
        self._selection_token = None
        self.menu_controller = MenuAdmin(context)
        self.usuario_actual = context
        self.login.close()
