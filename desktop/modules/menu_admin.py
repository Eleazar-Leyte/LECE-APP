from PyQt6.QtCore import QObject, QTimer, QThread, QEvent, pyqtSlot
from PyQt6.QtWidgets import QMessageBox
from desktop.modules.login.auth_client import AuthClient, AuthError, SessionInvalidError, token_expired_for_ui
from .inicio import MainMenuUI
from desktop.modules.Almacenes.almacen import AlmacenController
from desktop.modules.A_P_Operativo.personal import Personal
from desktop.modules.Produccion.produccion_controler import ProduccionController
from desktop.modules.Montaje.montaje_controlador import MontajeController
from desktop.modules.reportes.reportes import ReportesController
from desktop.modules.ajustes.ajustes import AjustesController
from desktop.modules.usuarios.usuarios import UsuariosController
from desktop.modules.A_P_Administrativo.personal_admin import PersonalAdminController


class CompanySwitchWorker(QThread):
    """Ejecuta HTTP fuera del hilo GUI; solo devuelve datos, no toca widgets."""
    def __init__(self, context, empresa_id, parent=None):
        super().__init__(parent)
        self.context = dict(context)
        self.empresa_id = empresa_id
        self.candidate = None
        self.error = None
        self.source_invalid = False

    def run(self):
        try:
            client = AuthClient(self.context["api_base_url"])
            # POST revalida origen y destino. El cliente verifica el nuevo JWT con GET /me.
            self.candidate = client.switch_company(self.context, self.empresa_id)
        except AuthError as exc:
            self.error = str(exc)
            # Un rechazo del destino no implica que la sesión de origen esté revocada.
            try:
                client.verify_session(self.context)
            except AuthError as original:
                self.source_invalid = isinstance(original, SessionInvalidError) or original.status_code in (401, 403)
                if self.source_invalid:
                    self.error = str(original)
            except Exception:
                pass
        except Exception:
            self.error = "No se pudo completar el cambio de empresa. Intenta nuevamente."
        finally:
            self.context.clear()


class MenuAdmin(QObject):
    def __init__(self, usuario_actual, activate=True):
        super().__init__()
        self.usuario_actual = usuario_actual
        self.owner = getattr(usuario_actual, "owner", None)
        self.ui = MainMenuUI()
        self.win = None
        self._busy = False
        self._switch_worker = None
        self.auth_client = AuthClient(usuario_actual.get("api_base_url", "http://localhost:8000"))
        self._expiry_timer = QTimer(self)
        self._expiry_timer.setInterval(15000)
        self._expiry_timer.timeout.connect(self._check_expiry)
        # Mostrar la ventana después de construir su encabezado y tarjetas.

        # Configurar UI con datos del usuario
        self.setup_ui()

        # Conectar señales
        self.ui.btn_logout.clicked.connect(self.logout)
        self.ui.company_combo.activated.connect(self._on_company_selected)
        self.ui.installEventFilter(self)
        if activate:
            self.activate()

    def activate(self):
        if self.owner is not None and not self.owner.is_current(self.usuario_actual):
            return
        if not self.usuario_actual.get("access_token"):
            return
        self.ui.show()
        if self.owner is not None:
            self.owner.register_menu(self)
        self._expiry_timer.start()

    def deactivate(self):
        self._expiry_timer.stop()
        self.ui.close()

    def _is_current(self):
        return self.owner is not None and self.owner.is_current(self.usuario_actual) and self.owner.menu_controller is self

    def _check_expiry(self):
        # Solo UX: leer exp sin verificar no otorga acceso. FastAPI siempre valida.
        if not self.ui.isVisible() or not self._is_current() or self._busy:
            return
        if token_expired_for_ui(self.usuario_actual.get("access_token")):
            self.owner.end_session(self, "Tu sesión expiró. Inicia sesión nuevamente.")

    def _verify_current(self):
        if not self._is_current():
            return False
        try:
            self.auth_client.verify_session(self.usuario_actual)
            return True
        except AuthError as exc:
            if isinstance(exc, SessionInvalidError) or exc.status_code in (401, 403):
                self.owner.end_session(self, str(exc))
            else:
                QMessageBox.warning(self.ui, "Sesión", str(exc))
            return False

    def _can_transition(self):
        if self._is_current() and self.owner.can_transition(self):
            return True
        QMessageBox.information(self.ui, "Sesión", "Cierra las otras ventanas y espera a que terminen las tareas en curso.")
        return False

    def eventFilter(self, obj, event):
        # No destruir el QThread ni cerrar la última ventana durante una transición.
        if obj is self.ui and event.type() == QEvent.Type.Close and self._switch_worker is not None:
            event.ignore()
            return True
        return super().eventFilter(obj, event)

    def _restore_company_selection(self):
        combo = self.ui.company_combo
        index = combo.findData(self.usuario_actual.get("empresa_id"))
        combo.setCurrentIndex(index)

    def _set_switch_busy(self, busy):
        self._busy = busy
        self.ui.company_combo.setEnabled(not busy)
        self.ui.btn_logout.setEnabled(not busy)
        for card in self.ui.menu_cards:
            card.setEnabled(not busy)
        self.ui.company_status.setText("Cambiando empresa…" if busy else "")

    @pyqtSlot(int)
    def _on_company_selected(self, index):
        selected_id = self.ui.company_combo.itemData(index)
        # La empresa activa sigue siendo la anterior hasta completar el cambio.
        self._restore_company_selection()
        if self._busy or selected_id == self.usuario_actual.get("empresa_id"):
            return
        allowed = {c["empresa_id"] for c in self.usuario_actual.get("empresas", [])}
        if type(selected_id) is not int or selected_id not in allowed:
            return
        if not self._can_transition():
            return
        if token_expired_for_ui(self.usuario_actual.get("access_token")):
            self.owner.end_session(self, "Tu sesión expiró. Inicia sesión nuevamente.")
            return
        self._set_switch_busy(True)
        print("[Desktop][Empresa] Validando cambio en segundo plano.", flush=True)
        try:
            self._switch_worker = CompanySwitchWorker(self.usuario_actual, selected_id, self)
            self._switch_worker.finished.connect(self._finish_company_switch)
            self._switch_worker.start()
        except Exception:
            worker, self._switch_worker = self._switch_worker, None
            if worker is not None:
                worker.deleteLater()
            self._set_switch_busy(False)
            QMessageBox.warning(self.ui, "Cambio de empresa", "No se pudo iniciar el cambio de empresa.")

    @pyqtSlot()
    def _finish_company_switch(self):
        # finished se entrega en el hilo GUI. El worker ya no realiza peticiones.
        worker, self._switch_worker = self._switch_worker, None
        if worker is None:
            return
        candidate, error, invalid = worker.candidate, worker.error, worker.source_invalid
        worker.candidate = None
        worker.deleteLater()
        self._set_switch_busy(False)
        if not self._is_current():
            return
        if invalid:
            self.owner.end_session(self, error or "La sesión fue invalidada.")
            return
        if candidate is not None:
            try:
                self.owner.switch_session(self, candidate)
                print("[Desktop][Empresa] Cambio de empresa completado.", flush=True)
                return
            except AuthError as exc:
                error = str(exc)
            except Exception:
                error = "No se pudo actualizar el menú de la empresa seleccionada."
        self._restore_company_selection()
        if token_expired_for_ui(self.usuario_actual.get("access_token")):
            self.owner.end_session(self, "Tu sesión expiró. Inicia sesión nuevamente.")
        else:
            QMessageBox.warning(self.ui, "Cambio de empresa", error or "No se pudo completar el cambio.")

    def setup_ui(self):
        """Configura la interfaz con datos del usuario"""
        # Configurar encabezado
        self.ui.setup_header(
            user_name=self.usuario_actual["name"],
            user_role=self.usuario_actual["rol"],
            user_area=self.usuario_actual.get("area_name") or "Sin área asignada",
            user_company=self.usuario_actual.get("empresa_nombre") or "Sin empresa",
            global_admin=self.usuario_actual.get("es_admin_global", False),
            allow_switch=self.owner is not None and len(self.usuario_actual.get("empresas", [])) > 1
        )

        # La lista proviene del último login/cambio validado por FastAPI.
        # Solo sirve para presentar opciones: el backend decide si autoriza el cambio.
        for company in self.usuario_actual.get("empresas", []):
            self.ui.company_combo.addItem(company["empresa_nombre"], company["empresa_id"])
        self._restore_company_selection()

        # Añadir tarjetas de menú según el rol
        menu_items = self.get_menu_items_by_role()

        for item in menu_items:
            card = self.ui.add_menu_card(
                icon=item["icon"],
                title=item["title"],
                description=item["desc"],
                card_id=item["id"]
            )
            card.clicked.connect(
                lambda _, i=item["id"]: self.handle_menu_click(i))

    def get_menu_items_by_role(self):
        """Devuelve los ítems de menú según el rol del usuario"""
        base_items = [
            {"id": "personal", "icon": "👷", "title": "Personal",
             "desc": "Gestión del personal operativo", "roles": ["Admin", "Personal Administrativo"]},
            {"id": "personal_admin", "icon": "💼", "title": "Personal Administrativo",
             "desc": "Gestión de oficinas y supervisores", "roles": ["Admin"]},
            {"id": "almacen", "icon": "📦", "title": "Almacén",
             "desc": "Gestión de inventario y materiales", "roles": ["Admin", "Personal Técnico"]},
            {"id": "produccion", "icon": "🏭", "title": "Producción",
             "desc": "Seguimiento de procesos productivos", "roles": ["Admin", "Personal Técnico"]},
            {"id": "montaje", "icon": "🔧", "title": "Montaje",
             "desc": "Gestión de ensamblaje final", "roles": ["Admin", "Personal Técnico"]},
            {"id": "reportes", "icon": "📊", "title": "Reportes",
             "desc": "Generar análisis detallados", "roles": ["Admin", "Personal Administrativo"]},
            {"id": "config", "icon": "⚙️", "title": "Configuración",
             "desc": "Ajustes del sistema", "roles": ["Admin"]},
            {"id": "users", "icon": "👤", "title": "Usuarios",
             "desc": "Ajustes del usuarios", "roles": ["Admin"]}
        ]

        # Filtrar por rol del usuario actual
        return [item for item in base_items
                if self.usuario_actual["rol"] in item["roles"]]

    def handle_menu_click(self, menu_id):
        """Maneja el clic en una tarjeta de menú"""
        if self._busy or menu_id not in {item["id"] for item in self.get_menu_items_by_role()}:
            return
        if self.owner is not None and not self._verify_current():
            return
        self._expiry_timer.stop()
        # Ocultar sin cerrar la última ventana antes de construir el módulo.
        self.ui.hide()

        try:
            if menu_id == "personal":
                self.win = Personal(self.usuario_actual)
            elif menu_id == "personal_admin":
                self.win = PersonalAdminController(self.usuario_actual)
            elif menu_id == "almacen":
                self.win = AlmacenController(self.usuario_actual)
            elif menu_id == "produccion":
                self.win = ProduccionController(self.usuario_actual)
            elif menu_id == "montaje":
                self.win = MontajeController(self.usuario_actual)
            elif menu_id == "reportes":
                self.win = ReportesController(self.usuario_actual)
            elif menu_id == "config":
                self.win = AjustesController(self.usuario_actual)
            elif menu_id == "users":
                self.win = UsuariosController(self.usuario_actual)
        except Exception:
            self.ui.show()
            self._expiry_timer.start()
            QMessageBox.warning(self.ui, "Módulo", "No se pudo abrir el módulo.")

    def logout(self):
        """Cierra la sesión local; el servidor conserva su política de JWT."""
        if self.owner is None:
            self.deactivate()
        elif not self._busy and self._can_transition():
            self.owner.end_session(self)
