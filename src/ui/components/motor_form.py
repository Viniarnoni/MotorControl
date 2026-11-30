import flet as ft
import re
import os
import shutil
import tkinter as tk
from tkinter import filedialog
from datetime import datetime, date
from src.models.entities import Motor
from src.repositories.motor_repo import MotorRepository, MotorRepositoryError
from src.repositories.cliente_repo import ClienteRepository

class MotorFormModal:
    def __init__(self, page: ft.Page, on_success):
        self.page = page
        self.on_success = on_success
        self.motor_em_edicao = None
        self.caminho_foto_atual = None
        
        self.txt_marca = ft.TextField(label='Marca *', hint_text='Ex: WEG, Dancor', border_color=ft.Colors.GREY_700, expand=True)
        self.txt_modelo = ft.TextField(
            label='Modelo *',
            hint_text='Ex: W22, IP55',
            border_color=ft.Colors.GREY_700,
            expand=True,
        )
        
        self.txt_cv = ft.TextField(
            label='Potência (CV)',
            hint_text='Ex: 1/2, 1.5, 1,5, 2',
            border_color=ft.Colors.GREY_700,
            input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9\/\.,]*$", replacement_string=""),
            expand=True,
        )
        
        self.txt_rpm = ft.TextField(label='Rotação (RPM)', hint_text='Ex: 3500, 1750', border_color=ft.Colors.GREY_700, max_length=4, input_filter=ft.NumbersOnlyInputFilter(), expand=True)
        
        self.dropdown_tensao = ft.Dropdown(
            label='Tensão/Voltagem',
            border_color=ft.Colors.GREY_700, expand=True,
            options=[
                ft.dropdown.Option('110'),
                ft.dropdown.Option('220'),
                ft.dropdown.Option('110/220'),
                ft.dropdown.Option('220/380'),
            ],
        )
        
        self.dropdown_fases = ft.Dropdown(
            label='Fases / Rede *',
            border_color=ft.Colors.GREY_700, expand=True,
            value="Monofásico/Bifásico",
            options=[ft.dropdown.Option('Monofásico/Bifásico'), ft.dropdown.Option('Trifásico')]
        )
        
        self.dropdown_polos = ft.Dropdown(
            label='Polos *',
            border_color=ft.Colors.GREY_700, expand=True,
            value="2 Polos",
            options=[ft.dropdown.Option('2 Polos'), ft.dropdown.Option('4 Polos'), ft.dropdown.Option('6 Polos'), ft.dropdown.Option('8 Polos')]
        )
        
        self.txt_problema = ft.TextField(label='Problema relatado', multiline=True, min_lines=2, border_color=ft.Colors.GREY_700)
        
        hoje_br = date.today().strftime("%d/%m/%Y")
        self.txt_data_entrada = ft.TextField(label='Data de Entrada', value=hoje_br, border_color=ft.Colors.GREY_700, expand=True)
        
        self.date_picker = ft.DatePicker(on_change=self.mudar_data, first_date=datetime(2020, 1, 1), last_date=datetime(2030, 12, 31))
        self.btn_calendario = ft.IconButton(icon=ft.Icons.CALENDAR_MONTH, icon_color=ft.Colors.BLUE_400, on_click=self.abrir_calendario)
        
        self.btn_foto = ft.Button("Anexar Foto", icon=ft.Icons.CAMERA_ALT, bgcolor=ft.Colors.GREY_800, color=ft.Colors.WHITE, on_click=self.escolher_foto_nativo)
        self.btn_salvar_modal = ft.Button('Salvar no Banco', bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE, on_click=self.salvar_motor)
        self.texto_foto = ft.Text("Nenhuma foto selecionada", size=12, color=ft.Colors.GREY_400)
        self.img_preview = ft.Image(src="", width=120, height=120, fit="contain", visible=False, border_radius=8)
        
        self.dropdown_cliente = ft.Dropdown(label='Selecione o Cliente *', border_color=ft.Colors.BLUE_700, options=[])
        self._clientes_por_chave: dict[str, object] = {}
        self.CLIENTE_BALCAO_KEY = "balcao"
        
        self.modal = ft.AlertDialog(
            title=ft.Text('Novo motor', weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=600, height=620,
                content=ft.ListView([
                    self.dropdown_cliente,
                    ft.Row([self.txt_marca, self.txt_modelo], spacing=10),
                    ft.Row([self.txt_cv, self.txt_rpm], spacing=10),
                    ft.Row([self.dropdown_tensao, self.dropdown_fases], spacing=10),
                    self.dropdown_polos,
                    ft.Row([self.txt_data_entrada, self.btn_calendario], alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    self.txt_problema,
                    ft.Divider(color=ft.Colors.GREY_800),
                    ft.Row([
                        ft.Column([self.btn_foto, self.texto_foto], spacing=5, expand=True),
                        self.img_preview
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER)
                ], spacing=15)
            ),
            actions=[ft.TextButton('Cancelar', on_click=self.fechar_modal)],
            actions_alignment=ft.MainAxisAlignment.END
        )
        self.modal.actions.append(self.btn_salvar_modal)

    def carregar_clientes_no_dropdown(self):
        clientes = ClienteRepository.get_all_active()
        self._clientes_por_chave = {self.CLIENTE_BALCAO_KEY: None}
        opcoes = [
            ft.dropdown.Option(key=self.CLIENTE_BALCAO_KEY, text="Cliente Padrão Balcão")
        ]
        for c in clientes:
            chave = str(c.id)
            self._clientes_por_chave[chave] = c
            opcoes.append(ft.dropdown.Option(key=chave, text=c.nome))
        self.dropdown_cliente.options = opcoes

    def _resolver_cliente_selecionado(self):
        """Retorna (cliente_id|None, nome_exibicao)."""
        chave = self.dropdown_cliente.value
        if not chave or chave == self.CLIENTE_BALCAO_KEY:
            return None, "Cliente Padrão Balcão"
        cliente = self._clientes_por_chave.get(chave)
        if cliente is None:
            return None, chave
        return cliente.id, cliente.nome

    def _chave_dropdown_para_motor(self, motor) -> str:
        if getattr(motor, "cliente_id", None):
            chave = str(motor.cliente_id)
            if chave in self._clientes_por_chave:
                return chave
        nome = (motor.cliente or "").strip()
        for chave, cliente in self._clientes_por_chave.items():
            if cliente is not None and (cliente.nome or "").strip() == nome:
                return chave
        if nome == "Cliente Padrão Balcão" or not nome:
            return self.CLIENTE_BALCAO_KEY
        return self.CLIENTE_BALCAO_KEY

    def abrir_calendario(self, e):
        if self.date_picker not in self.page.overlay:
            self.page.overlay.append(self.date_picker)
        self.date_picker.open = True
        self.page.update()

    def mudar_data(self, e):
        if self.date_picker.value:
            if isinstance(self.date_picker.value, str):
                dt = datetime.fromisoformat(self.date_picker.value.replace("Z", ""))
                self.txt_data_entrada.value = dt.strftime("%d/%m/%Y")
            else:
                self.txt_data_entrada.value = self.date_picker.value.strftime("%d/%m/%Y")
            self.page.update()

    def escolher_foto_nativo(self, e):
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        caminho_selecionado = filedialog.askopenfilename(title="Selecione a foto", filetypes=[("Imagens", "*.png;*.jpg;*.jpeg;*.webp")])
        root.destroy()
        if caminho_selecionado:
            pasta_destino = os.path.join(os.getcwd(), "assets", "fotos")
            os.makedirs(pasta_destino, exist_ok=True)
            nome_arquivo = os.path.basename(caminho_selecionado)
            caminho_final = os.path.join(pasta_destino, nome_arquivo)
            shutil.copy(caminho_selecionado, caminho_final)
            self.caminho_foto_atual = os.path.abspath(caminho_final)
            self.texto_foto.value = f"Foto anexada: {nome_arquivo}"
            self.texto_foto.color = ft.Colors.GREEN_400
            self.img_preview.src = self.caminho_foto_atual
            self.img_preview.visible = True
            self.page.update()

    def fechar_modal(self, e=None):
        self.modal.open = False
        self.page.update()

    def limpar_campos(self):
        for txt in [self.txt_marca, self.txt_modelo, self.txt_cv, self.txt_rpm, self.txt_problema]:
            txt.value = ''
        self.dropdown_tensao.value = None
        self.dropdown_fases.value = "Monofásico/Bifásico"
        self.dropdown_polos.value = "2 Polos"
        self.dropdown_cliente.value = self.CLIENTE_BALCAO_KEY
        self.caminho_foto_atual = None
        self.texto_foto.value = "Nenhuma foto selecionada"
        self.texto_foto.color = ft.Colors.GREY_400
        self.img_preview.visible = False
        self.img_preview.src = ""
        self.txt_data_entrada.value = date.today().strftime("%d/%m/%Y")

    def abrir_para_novo(self):
        self.motor_em_edicao = None
        self.modal.title.value = 'Novo motor'
        self.btn_salvar_modal.text = 'Salvar no Banco'
        self.btn_salvar_modal.bgcolor = ft.Colors.BLUE_700
        self.dropdown_cliente.disabled = False
        self.txt_marca.disabled = False
        self.txt_modelo.disabled = False
        self.limpar_campos()
        self.carregar_clientes_no_dropdown()
        
        if self.modal not in self.page.overlay:
            self.page.overlay.append(self.modal)
        self.modal.open = True
        self.page.update()

    def abrir_para_editar(self, motor):
        self.motor_em_edicao = motor
        self.modal.title.value = 'Editar motor'
        self.btn_salvar_modal.text = 'Salvar Alterações'
        self.btn_salvar_modal.bgcolor = ft.Colors.ORANGE_700
        self.dropdown_cliente.disabled = True
        self.txt_marca.disabled = True
        self.txt_modelo.disabled = False
        self.carregar_clientes_no_dropdown()
        
        self.txt_marca.value = motor.marca
        # Modelo no lugar do antigo Equipamento/Tipo (fallback para registros antigos)
        self.txt_modelo.value = motor.modelo or motor.tipo or ''
        self.txt_cv.value = str(motor.cv or '')
        self.txt_rpm.value = re.sub(r"[^0-9]", "", str(motor.rpm or ''))
        
        tensao_suja = str(motor.tensao or '')
        opcoes_tensao = [opt.key for opt in self.dropdown_tensao.options]
        self.dropdown_tensao.value = tensao_suja if tensao_suja in opcoes_tensao else None
        
        self.dropdown_fases.value = motor.fases if motor.fases else "Monofásico/Bifásico"
        self.dropdown_polos.value = motor.polos if motor.polos else "2 Polos"
        
        self.dropdown_cliente.value = self._chave_dropdown_para_motor(motor)

        self.txt_problema.value = motor.problema_relatado
        
        if motor.data_entrada:
            if isinstance(motor.data_entrada, str):
                dt = datetime.strptime(motor.data_entrada.split(" ")[0], "%Y-%m-%d")
                self.txt_data_entrada.value = dt.strftime("%d/%m/%Y")
            else:
                self.txt_data_entrada.value = motor.data_entrada.strftime("%d/%m/%Y")
        else:
            self.txt_data_entrada.value = date.today().strftime("%d/%m/%Y")
        
        self.caminho_foto_atual = motor.caminho_foto
        if self.caminho_foto_atual and os.path.exists(self.caminho_foto_atual):
            self.texto_foto.value = f"Foto atual: {os.path.basename(self.caminho_foto_atual)}"
            self.texto_foto.color = ft.Colors.GREEN_400
            self.img_preview.src = os.path.abspath(self.caminho_foto_atual)
            self.img_preview.visible = True
        else:
            self.texto_foto.value = "Nenhuma foto selecionada"
            self.texto_foto.color = ft.Colors.GREY_400
            self.img_preview.visible = False
            
        if self.modal not in self.page.overlay:
            self.page.overlay.append(self.modal)
        self.modal.open = True
        self.page.update()

    @staticmethod
    def _normalizar_cv(valor: str | None) -> str | None:
        if not valor:
            return None
        limpo = valor.strip().replace(",", ".")
        return limpo or None

    def salvar_motor(self, e):
        if not self.txt_modelo.value or not self.txt_marca.value or not self.dropdown_cliente.value:
            self.page.snack_bar = ft.SnackBar(ft.Text('Por favor, preencha Cliente, Marca e Modelo!'), bgcolor=ft.Colors.ORANGE_800)
            self.page.snack_bar.open = True
            self.page.update()
            return
            
        tensao_final = str(self.dropdown_tensao.value or '')
        modelo_final = self.txt_modelo.value.strip()
        cv_final = self._normalizar_cv(self.txt_cv.value)
        try:
            data_objeto = datetime.strptime(self.txt_data_entrada.value, "%d/%m/%Y").date()
        except ValueError:
            self.page.snack_bar = ft.SnackBar(ft.Text('Formato de data inválido! Use DD/MM/AAAA'), bgcolor=ft.Colors.RED_700)
            self.page.snack_bar.open = True
            self.page.update()
            return

        cliente_id, cliente_nome = self._resolver_cliente_selecionado()

        if self.motor_em_edicao:
            # Mantém tipo sincronizado com modelo (coluna ainda usada no banco)
            self.motor_em_edicao.tipo = modelo_final
            self.motor_em_edicao.marca = self.txt_marca.value
            self.motor_em_edicao.modelo = modelo_final
            self.motor_em_edicao.cv = cv_final
            self.motor_em_edicao.rpm = self.txt_rpm.value
            self.motor_em_edicao.tensao = tensao_final
            self.motor_em_edicao.fases = self.dropdown_fases.value
            self.motor_em_edicao.polos = self.dropdown_polos.value
            self.motor_em_edicao.problema_relatado = self.txt_problema.value
            self.motor_em_edicao.data_entrada = data_objeto
            self.motor_em_edicao.cliente = cliente_nome
            self.motor_em_edicao.cliente_id = cliente_id
            if self.caminho_foto_atual:
                self.motor_em_edicao.caminho_foto = self.caminho_foto_atual

            try:
                MotorRepository.update(self.motor_em_edicao)
            except MotorRepositoryError as ex:
                self.page.snack_bar = ft.SnackBar(
                    ft.Text(str(ex)), bgcolor=ft.Colors.ORANGE_800
                )
                self.page.snack_bar.open = True
                self.page.update()
                return
            msg_sucesso, cor_snack = 'Alterações salvas com sucesso!', ft.Colors.ORANGE_800
        else:
            novo = Motor(
                tipo=modelo_final,
                marca=self.txt_marca.value,
                modelo=modelo_final,
                cv=cv_final,
                rpm=self.txt_rpm.value,
                tensao=tensao_final,
                fases=self.dropdown_fases.value,
                polos=self.dropdown_polos.value,
                problema_relatado=self.txt_problema.value,
                caminho_foto=self.caminho_foto_atual,
                data_entrada=data_objeto,
                cliente=cliente_nome,
                cliente_id=cliente_id,
            )
            try:
                MotorRepository.create(novo)
            except MotorRepositoryError as ex:
                self.page.snack_bar = ft.SnackBar(
                    ft.Text(str(ex)), bgcolor=ft.Colors.ORANGE_800
                )
                self.page.snack_bar.open = True
                self.page.update()
                return
            msg_sucesso, cor_snack = 'Motor registrado com sucesso!', ft.Colors.GREEN_700
        
        self.fechar_modal()
        self.page.snack_bar = ft.SnackBar(ft.Text(msg_sucesso), bgcolor=cor_snack)
        self.page.snack_bar.open = True
        if self.on_success:
            self.on_success()
