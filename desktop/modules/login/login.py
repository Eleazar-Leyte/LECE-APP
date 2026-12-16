"""Login multiempresa: la selección vive en la misma ventana."""
import os
from dotenv import load_dotenv
from PyQt6.QtCore import Qt, QThread, QTimer
from PyQt6.QtWidgets import QLabel, QComboBox, QPushButton, QLineEdit, QApplication
from desktop.modules.login.auth_client import AuthClient, AuthError, SessionContext, build_session, selection_options
from desktop.modules.login.login_ui import LoginUI
from desktop.modules.menu_admin import MenuAdmin

load_dotenv()


class Login:
    def __init__(self):
        self.login = LoginUI()
        self.usuario_actual = None
        self.menu_controller = None
        self._busy = False
        self._retired_controllers = []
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
        self._prune_retired()
        if self._retired_controllers:
            self.login.error_mesage.setText("Espera a que terminen las tareas de la sesión anterior.")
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
        self._install_context(context)
        self.login.close()

    def is_current(self, context):
        return self.usuario_actual is context and bool(context.get("access_token"))

    def _install_context(self, data):
        # Construir antes de sustituir la sesión: un fallo de UI conserva la anterior.
        context = SessionContext(data, self)
        menu = MenuAdmin(context, activate=False)
        old_context = self.usuario_actual
        self.usuario_actual = context
        menu.activate()
        if old_context is not None and old_context is not context:
            old_context.invalidate()

    def register_menu(self, menu):
        """También lo llaman los menús recreados por los módulos heredados."""
        if not self.is_current(menu.usuario_actual):
            return False
        old = self.menu_controller
        self.menu_controller = menu
        if old is not None and old is not menu:
            controller = getattr(old, "win", None)
            if controller is not None:
                self._retired_controllers.append(controller)
            old.deactivate()
            QTimer.singleShot(0, self._prune_retired)
        return True

    @staticmethod
    def _running_worker(controller):
        # Los controladores existentes guardan sus QThreads en atributos o listas.
        def running(value, depth=0):
            if isinstance(value, QThread):
                try:
                    return value.isRunning()
                except RuntimeError:
                    return False
            if depth < 2 and isinstance(value, (list, tuple, set, dict)):
                values = value.values() if isinstance(value, dict) else value
                return any(running(item, depth + 1) for item in values)
            return False
        return any(running(value) for value in vars(controller).values())

    def _prune_retired(self):
        self._retired_controllers[:] = [c for c in self._retired_controllers
                                        if self._running_worker(c)]

    def can_transition(self, menu):
        """No cambiar de sesión con otras ventanas o tareas conocidas abiertas."""
        if menu is not self.menu_controller or not self.is_current(menu.usuario_actual):
            return False
        self._prune_retired()
        if self._retired_controllers:
            return False
        controller = getattr(menu, "win", None)
        if controller is not None and self._running_worker(controller):
            return False
        return not any(w is not menu.ui and w.isVisible() and w.isWindow()
                       and w.windowType() not in (Qt.WindowType.ToolTip, Qt.WindowType.Popup)
                       for w in QApplication.topLevelWidgets())

    def switch_session(self, menu, data):
        if not self.can_transition(menu):
            raise AuthError("Cierra las ventanas y espera a que terminen las tareas antes de cambiar de empresa.")
        self._install_context(data)

    def end_session(self, menu, message=""):
        if menu is not self.menu_controller or not self.is_current(menu.usuario_actual):
            return
        context = self.usuario_actual
        self.usuario_actual = None
        self.menu_controller = None
        context.invalidate()
        self._cancel_selection()
        self.login.ln_user.clear()
        self.login.show()
        self.login.raise_()
        self.login.activateWindow()
        self.login.ln_user.setFocus()
        self.login.error_mesage.setText(message)
        menu.deactivate()

