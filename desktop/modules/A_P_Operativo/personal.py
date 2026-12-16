"""Controlador operativo: una tarea de red a la vez, interfaz no bloqueante."""
from PyQt6.QtCore import QObject, QThread, QTimer, Qt, pyqtSlot
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QTableWidgetItem
from desktop.modules.login.auth_client import AuthError, SessionInvalidError, token_expired_for_ui
from .personal_client import PersonalClient, validate_record, read_excel, write_excel
from .personal_ui import PersonalUI


class PersonalWorker(QThread):
    def __init__(self, context, operation, parent=None):
        super().__init__(parent)
        self.context = dict(context)
        self.operation = operation
        self.result = None
        self.error = None
        self.invalid = False

    def run(self):
        try:
            self.result = self.operation(PersonalClient(self.context))
        except SessionInvalidError as exc:
            self.invalid, self.error = True, str(exc)
        except (AuthError, ValueError) as exc:
            self.error = str(exc)
        except Exception:
            self.error = "No se pudo completar la operación. Comprueba los datos o el archivo seleccionado."
        finally:
            self.context.clear()
            self.operation = None


class Personal(QObject):
    def __init__(self, usuario_actual):
        super().__init__()
        self.usuario_actual = usuario_actual
        self.owner = getattr(usuario_actual,"owner",None)
        if usuario_actual.get("rol") not in ("Admin","Personal Administrativo") or not usuario_actual.get("access_token"):
            raise AuthError("No se permite administrar personal operativo.")
        self.personal = PersonalUI(usuario_actual)
        self.ui = self.personal
        self.catalogs = {"areas":{},"puestos":{},"copes":{}}
        self.rows = []
        self.worker = None
        self.callback = None
        self.edit_id = None
        self.p = self.personal
        p=self.p
        p.btn_regresar.clicked.connect(self.regresar); p.return_requested.connect(self.regresar)
        p.btn_buscar.clicked.connect(self.buscar); p.btn_sincronizar.clicked.connect(self.load_catalogs)
        p.str_area.currentIndexChanged.connect(self.filter_area_changed); p.str_cope.currentIndexChanged.connect(self.clear_table)
        p.inactive.toggled.connect(self.clear_table)
        p.btn_agregar.clicked.connect(self.new_record); p.btn_editar.clicked.connect(self.edit_record); p.btn_estado.clicked.connect(self.change_status)
        p.tablapersonal.itemSelectionChanged.connect(self.update_actions); p.tablapersonal.cellDoubleClicked.connect(lambda *_: self.edit_record())
        p.str_area_form.currentIndexChanged.connect(self.form_area_changed)
        p.btn_guardar_form.clicked.connect(self.save); p.btn_cancelar_form.clicked.connect(self.cancel_form)
        p.btn_leyaut.clicked.connect(lambda: self.export_file(True)); p.btn_descargarexcel.clicked.connect(lambda: self.export_file(False)); p.btn_cargarexcel.clicked.connect(self.import_file)
        p.showMaximized(); self.update_actions(); QTimer.singleShot(0,self.load_catalogs)
        self.expiry_timer = QTimer(self)
        self.expiry_timer.setInterval(15000)
        self.expiry_timer.timeout.connect(self.check_expiry)
        self.expiry_timer.start()

    def check_expiry(self):
        if self.worker is None and self.p.isVisible() and (not self.current() or token_expired_for_ui(self.usuario_actual.get("access_token"))):
            self.expire("La sesión expiró. Inicia sesión nuevamente.")

    def current(self):
        return bool(self.usuario_actual.get("access_token")) and (self.owner is None or self.owner.is_current(self.usuario_actual))

    def expire(self,message):
        self.expiry_timer.stop()
        self.rows.clear()
        if self.owner is not None and self.owner.is_current(self.usuario_actual):
            self.owner.end_session(self.owner.menu_controller,message)
        else:
            QMessageBox.warning(self.p,"Sesión",message)
        self.p.allow_close=True; self.p.close()

    def start(self,label,operation,callback):
        if self.worker is not None: return
        if not self.current() or token_expired_for_ui(self.usuario_actual.get("access_token")):
            self.expire("La sesión expiró. Inicia sesión nuevamente."); return
        self.p.busy=True; self.p.status.setText(label); self.callback=callback
        self.worker=PersonalWorker(self.usuario_actual,operation,self)
        self.worker.finished.connect(self.finished)
        self.update_actions(); self.worker.start()

    @pyqtSlot()
    def finished(self):
        worker,self.worker=self.worker,None
        callback,self.callback=self.callback,None
        self.p.busy=False
        result,error,invalid=worker.result,worker.error,worker.invalid
        worker.result=None; worker.deleteLater()
        if invalid or not self.current():
            self.expire(error or "La sesión ya no está activa."); return
        if error:
            self.p.status.setText(error)
            if self.p.form_panel.isVisible(): self.p.form_error.setText(error)
        else:
            try: callback(result)
            except Exception: self.p.status.setText("No fue posible presentar el resultado. Actualiza la consulta.")
        self.update_actions()

    def selected(self):
        row=self.p.tablapersonal.currentRow()
        if not self.p.tablapersonal.selectedItems(): return None
        return self.rows[row] if 0<=row<len(self.rows) else None

    def update_actions(self):
        p=self.p; idle=not p.busy; form=p.form_panel.isVisible(); ready=bool(self.catalogs['areas']) and bool(self.catalogs['puestos']); row=self.selected()
        for w in (p.str_area,p.str_cope,p.inactive,p.btn_buscar,p.btn_sincronizar,p.btn_agregar,p.btn_editar,p.btn_estado,p.btn_cargarexcel,p.btn_descargarexcel,p.btn_leyaut,p.tablapersonal): w.setEnabled(idle and not form)
        p.btn_regresar.setEnabled(idle)
        p.btn_buscar.setEnabled(idle and not form and p.str_area.currentData() is not None and bool(p.str_cope.currentText()))
        p.btn_agregar.setEnabled(idle and not form and ready); p.btn_cargarexcel.setEnabled(idle and not form and ready)
        p.btn_editar.setEnabled(idle and not form and row is not None); p.btn_estado.setEnabled(idle and not form and row is not None)
        p.btn_estado.setText("Reactivar" if row and not row.get("estado") else "Dar de baja")
        p.btn_descargarexcel.setEnabled(idle and not form and bool(self.rows)); p.form_panel.setEnabled(idle)

    def load_catalogs(self):
        self.start("Cargando catálogos de la empresa…",lambda api:api.catalogs(),self.show_catalogs)

    def show_catalogs(self,data):
        self.catalogs=data; self.clear_table(); combo=self.p.str_area
        old=combo.currentData(); combo.blockSignals(True); combo.clear()
        for ident,name in data['areas'].items(): combo.addItem(name,ident)
        idx=combo.findData(old); combo.setCurrentIndex(idx if idx>=0 else 0); combo.blockSignals(False)
        self.filter_area_changed(); self.p.status.setText("Selecciona área y COPE para consultar." if data['areas'] else "No hay áreas autorizadas.")

    def clear_table(self,*_):
        self.rows=[]; self.p.tablapersonal.setRowCount(0); self.p.status.setText("Consulta para actualizar los resultados."); self.update_actions()

    def filter_area_changed(self,*_):
        combo=self.p.str_cope; combo.blockSignals(True); combo.clear(); combo.addItems(self.catalogs['copes'].get(self.p.str_area.currentData(),[])); combo.blockSignals(False); self.clear_table()

    def buscar(self):
        area=self.p.str_area.currentData(); cope=self.p.str_cope.currentText(); inactive=self.p.inactive.isChecked()
        if area is None or not cope: return
        self.clear_table(); self.start("Consultando personal…",lambda api:api.records(area,cope,inactive),self.show_rows)

    def show_rows(self,rows):
        self.rows=rows; table=self.p.tablapersonal; table.blockSignals(True); table.setRowCount(len(rows)); table.clearSelection()
        for i,r in enumerate(rows):
            values=[r['id'], ' '.join(r.get(k) or '' for k in ('apellido_paterno','apellido_materno','nombre')),self.catalogs['puestos'].get(r['id_puesto'],f"Puesto {r['id_puesto']}"),self.catalogs['areas'].get(r['id_area'],str(r['id_area'])),r['cope'],r.get('expediente_tecnico_cobre'),r.get('expediente_tecnico_fo'),"Activo" if r['estado'] else "Baja"]
            for j,v in enumerate(values): table.setItem(i,j,QTableWidgetItem(str(v) if v is not None else ""))
        table.blockSignals(False); self.p.status.setText(f"{len(rows)} registros" if rows else "No hay registros para estos filtros.")

    def form_area_changed(self,*_):
        self.p.str_cope_form.clear(); self.p.str_cope_form.addItems(self.catalogs['copes'].get(self.p.str_area_form.currentData(),[]))

    def open_form(self,record=None):
        p=self.p; record=record or {}; self.edit_id=record.get('id'); p.form_title.setText("Editar personal" if self.edit_id else "Nuevo personal"); p.form_error.clear()
        for key,field in p.inputs.items():
            text=record.get(key) or ""
            if key=='direccion': field.setPlainText(text)
            else: field.setText(text)
        for combo,items,target in ((p.str_puesto_form,self.catalogs['puestos'],record.get('id_puesto')),(p.str_area_form,self.catalogs['areas'],record.get('id_area',p.str_area.currentData()))):
            combo.blockSignals(True); combo.clear(); combo.addItem("Seleccionar…",None)
            for ident,name in items.items(): combo.addItem(name,ident)
            idx=combo.findData(target); combo.setCurrentIndex(max(0,idx)); combo.blockSignals(False)
        self.form_area_changed(); cope=record.get('cope',p.str_cope.currentText()); p.str_cope_form.setCurrentIndex(p.str_cope_form.findText(cope))
        p.form_panel.show(); p.splitter.setSizes([max(420,p.width()-420),390]); self.update_actions(); p.inputs['apellido_paterno'].setFocus()

    def new_record(self):
        if self.worker is None: self.open_form()

    def edit_record(self):
        row=self.selected()
        if row and not self.p.form_panel.isVisible(): self.start("Cargando detalle…",lambda api:api.detail(row['id']),self.open_form)

    def cancel_form(self):
        self.p.form_panel.hide(); self.edit_id=None; self.update_actions()

    def save(self):
        raw={k:(w.toPlainText() if k=='direccion' else w.text()) for k,w in self.p.inputs.items()}
        raw.update(id_area=self.p.str_area_form.currentData(),id_puesto=self.p.str_puesto_form.currentData(),cope=self.p.str_cope_form.currentText())
        try: data=validate_record(raw,self.catalogs)
        except ValueError as exc: self.p.form_error.setText(str(exc)); return
        ident=self.edit_id; self.p.form_error.clear()
        self.start("Guardando personal…",lambda api:api.save(data,ident),lambda _:self.saved(data))

    def saved(self,data):
        self.cancel_form(); self.p.str_area.setCurrentIndex(self.p.str_area.findData(data['id_area'])); self.p.str_cope.setCurrentIndex(self.p.str_cope.findText(data['cope'])); self.buscar()

    def change_status(self):
        row=self.selected()
        if not row: return
        active=not row['estado']; action="reactivar" if active else "dar de baja"
        if QMessageBox.question(self.p,"Confirmar estado",f"¿Deseas {action} al registro {row['id']}?" + (" Sus sesiones vinculadas pueden quedar invalidadas." if not active else ""),QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            self.start("Actualizando estado…",lambda api:api.set_status(row['id'],active),lambda _:self.buscar())

    def import_file(self):
        path,_=QFileDialog.getOpenFileName(self.p,"Importar personal","","Excel (*.xlsx)")
        if not path: return
        if QMessageBox.question(self.p,"Confirmar importación",f"Se agregarán registros a {self.usuario_actual['empresa_nombre']}. La importación no actualiza registros existentes. ¿Continuar?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        catalogs=self.catalogs
        self.start("Validando e importando Excel…",lambda api:api.import_records(read_excel(path,catalogs)),lambda _:self.buscar())

    def export_file(self,template):
        if not template and QMessageBox.question(self.p,"Exportar datos personales","El archivo contiene datos personales. Guárdalo solo en una ubicación autorizada. ¿Continuar?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        path,_=QFileDialog.getSaveFileName(self.p,"Guardar Excel","plantilla_personal.xlsx" if template else "personal_operativo.xlsx","Excel (*.xlsx)")
        if not path: return
        if not path.lower().endswith('.xlsx'): path+='.xlsx'
        rows=[] if template else list(self.rows)
        self.start("Preparando Excel…",lambda api:write_excel(path,rows,template),lambda _:self.p.status.setText("Archivo Excel guardado."))

    def regresar(self):
        if self.worker is not None: return
        if self.p.form_panel.isVisible() and QMessageBox.question(self.p,"Cerrar formulario","¿Descartar los cambios no guardados?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes: return
        if not self.current(): self.expire("La sesión ya no está activa."); return
        from desktop.modules.menu_admin import MenuAdmin
        self.menuadmin=MenuAdmin(self.usuario_actual); self.expiry_timer.stop(); self.rows.clear(); self.p.allow_close=True; self.p.close()
