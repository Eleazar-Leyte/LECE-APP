"""Vista de gestión operativa, compatible con la paleta del menú principal."""
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFrame,
    QLabel, QPushButton, QComboBox, QCheckBox, QLineEdit, QTableWidget,
    QHeaderView, QAbstractItemView, QSplitter, QScrollArea, QFormLayout, QTextEdit)
from desktop.modules.inicio import _theme
from .personal_client import FIELDS


class PersonalUI(QMainWindow):
    return_requested = pyqtSignal()

    def __init__(self, context):
        super().__init__()
        self.setWindowTitle("Personal operativo — LECE-APP")
        self.setMinimumSize(820, 560)
        self.busy = False
        self.allow_close = False
        c = _theme(self.palette())
        self.setStyleSheet(f"""
            QMainWindow, QWidget#canvas {{ background: {c['canvas']}; color: {c['text']}; }}
            QFrame#panel {{ background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 12px; }}
            QLabel {{ color: {c['text']}; background: transparent; }}
            QLabel#muted {{ color: {c['muted']}; }}
            QLabel#heading {{ font-size: 20pt; font-weight: 600; }}
            QLabel#section {{ font-size: 13pt; font-weight: 600; }}
            QPushButton, QComboBox, QLineEdit, QTextEdit {{ background: {c['field']}; color: {c['text']};
                border: 1px solid {c['border']}; border-radius: 7px; padding: 7px 10px; }}
            QPushButton {{ min-height: 24px; }}
            QPushButton:hover {{ background: {c['hover']}; }}
            QPushButton#primary {{ background: #356B28; color: white; border: 1px solid #356B28; font-weight: 600; }}
            QPushButton#primary:hover {{ background: #427E33; }}
            QPushButton:focus, QComboBox:focus, QLineEdit:focus, QTextEdit:focus {{ border: 2px solid {c['focus']}; }}
            QPushButton:disabled, QComboBox:disabled, QLineEdit:disabled {{ color: {c['disabled']}; background: {c['button']}; }}
            QTableWidget {{ background: {c['panel']}; color: {c['text']}; alternate-background-color: {c['canvas']};
                gridline-color: {c['border']}; border: 1px solid {c['border']}; border-radius: 8px;
                selection-background-color: {c['selected']}; selection-color: {c['text']}; }}
            QHeaderView::section {{ background: {c['button']}; color: {c['text']}; border: none; padding: 9px; font-weight: 600; }}
            QComboBox QAbstractItemView {{ background: {c['panel']}; color: {c['text']}; selection-background-color: {c['selected']}; }}
            QCheckBox {{ color: {c['text']}; }}
            QScrollArea {{ border: none; background: transparent; }}
        """)
        canvas = QWidget(); canvas.setObjectName("canvas"); self.setCentralWidget(canvas)
        root = QVBoxLayout(canvas); root.setContentsMargins(24, 20, 24, 16); root.setSpacing(14)
        header = QFrame(); header.setObjectName("panel"); h = QHBoxLayout(header); h.setContentsMargins(18,14,18,14)
        info = QVBoxLayout(); info.setSpacing(4)
        info.addWidget(self.label("Personal operativo", "heading"))
        info.addWidget(self.label(f"Empresa activa: {context['empresa_nombre']}  ·  {context['rol']}  ·  {context.get('area_name') or 'Sin área asignada'}", "muted"))
        h.addLayout(info, 1); self.btn_regresar = self.button("Volver al menú"); h.addWidget(self.btn_regresar)
        root.addWidget(header)
        filters = QFrame(); filters.setObjectName("panel"); f = QVBoxLayout(filters); f.setContentsMargins(16,12,16,12)
        f.addWidget(self.label("Consulta de personal", "section"))
        row = QHBoxLayout(); row.setSpacing(10)
        self.str_area = QComboBox(); self.str_cope = QComboBox(); self.inactive = QCheckBox("Incluir bajas")
        for title, control in (("Área", self.str_area), ("COPE", self.str_cope)):
            col = QVBoxLayout(); label = self.label(title, "muted"); label.setBuddy(control); col.addWidget(label); col.addWidget(control); row.addLayout(col, 1)
        self.btn_buscar = self.button("Consultar", True); row.addWidget(self.inactive); row.addWidget(self.btn_buscar); f.addLayout(row)
        root.addWidget(filters)
        actions = QHBoxLayout()
        self.btn_agregar = self.button("+ Nuevo personal", True); self.btn_editar = self.button("Editar / detalle"); self.btn_estado = self.button("Dar de baja")
        self.btn_sincronizar = self.button("Actualizar catálogos")
        for b in (self.btn_agregar,self.btn_editar,self.btn_estado,self.btn_sincronizar): actions.addWidget(b)
        actions.addStretch(); root.addLayout(actions)
        self.splitter = QSplitter(Qt.Orientation.Horizontal); root.addWidget(self.splitter,1)
        self.tablapersonal = QTableWidget(0,8); self.tablapersonal.setHorizontalHeaderLabels(["ID","Nombre completo","Puesto","Área","COPE","Exp. Cobre","Exp. F.O.","Estado"])
        self.tablapersonal.setAlternatingRowColors(True); self.tablapersonal.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tablapersonal.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.tablapersonal.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tablapersonal.verticalHeader().hide(); self.tablapersonal.verticalHeader().setDefaultSectionSize(34)
        self.tablapersonal.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.tablapersonal.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        for col,width in enumerate([62,220,150,100,100,100,100,90]): self.tablapersonal.setColumnWidth(col,width)
        self.splitter.addWidget(self.tablapersonal)
        panel = QFrame(); panel.setObjectName("panel"); panel.setMinimumWidth(330); p=QVBoxLayout(panel); p.setContentsMargins(16,12,16,12)
        self.form_title=self.label("Nuevo personal", "section"); p.addWidget(self.form_title); p.addWidget(self.label("* Campos obligatorios", "muted"))
        scroll=QScrollArea(); scroll.setWidgetResizable(True); inner=QWidget(); form=QFormLayout(inner); form.setContentsMargins(0,4,4,4); form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.inputs={}
        for key,(label,limit,required) in FIELDS.items():
            if key == "cope": continue
            field=QTextEdit() if key=="direccion" else QLineEdit()
            if key=="direccion": field.setFixedHeight(72); field.setAcceptRichText(False)
            elif limit: field.setMaxLength(limit)
            self.inputs[key]=field; form.addRow(label+(" *" if required else ""),field)
        self.str_puesto_form=QComboBox(); self.str_area_form=QComboBox(); self.str_cope_form=QComboBox()
        for label,field in (("Puesto *",self.str_puesto_form),("Área *",self.str_area_form),("COPE *",self.str_cope_form)): form.addRow(label,field)
        scroll.setWidget(inner); p.addWidget(scroll,1)
        self.form_error=self.label("", "muted"); p.addWidget(self.form_error)
        buttons=QHBoxLayout(); self.btn_cancelar_form=self.button("Cancelar"); self.btn_guardar_form=self.button("Guardar",True); buttons.addWidget(self.btn_cancelar_form); buttons.addWidget(self.btn_guardar_form); p.addLayout(buttons)
        self.form_panel=panel; self.splitter.addWidget(panel); self.splitter.setStretchFactor(0,1); panel.hide()
        footer=QHBoxLayout(); self.status=self.label("Cargando…", "muted"); footer.addWidget(self.status,1)
        self.btn_leyaut=self.button("Plantilla Excel"); self.btn_cargarexcel=self.button("Importar Excel"); self.btn_descargarexcel=self.button("Exportar Excel")
        for b in (self.btn_leyaut,self.btn_cargarexcel,self.btn_descargarexcel): footer.addWidget(b)
        root.addLayout(footer)

    @staticmethod
    def label(text,name=""):
        label=QLabel(text); label.setTextFormat(Qt.TextFormat.PlainText); label.setWordWrap(True); label.setObjectName(name); return label

    @staticmethod
    def button(text,primary=False):
        button=QPushButton(text); button.setCursor(Qt.CursorShape.PointingHandCursor); button.setMinimumHeight(40)
        if primary: button.setObjectName("primary")
        return button

    def closeEvent(self,event):
        if self.allow_close:
            event.accept()
        else:
            event.ignore()
            if not self.busy: QTimer.singleShot(0, self.return_requested.emit)
