import flet as ft
from src.core.database import get_session
from src.models.entities import Motor, Orcamento, ItemOrcamento
from src.repositories.preco_peca_repo import PrecoPecaRepository
from src.repositories.preco_servico_repo import PrecoServicoRepository

class OrcamentoForm(ft.Column):
    def __init__(self, page: ft.Page, on_save_success):
        super().__init__(spacing=15, expand=True, scroll=ft.ScrollMode.AUTO)
        self.pg = page
        self.on_save_success = on_save_success
        
        self.editando_orcamento_id = None
        self.motores_disponiveis = []
        self.pecas_disponiveis = []
        self.itens_temporarios_pecas = []

        # Campo de texto para digitar o nome do cliente
        self.txt_busca_cliente = ft.TextField(
            label="Digitar nome do Cliente (Busca rápida)", 
            hint_text="Ex: Saaet, João...",
            expand=1, 
            border_color=ft.Colors.BLUE_400,
            on_change=self.ao_digitar_cliente
        )

        self.drop_motores = ft.Dropdown(label="Selecione o Motor", expand=2, border_color=ft.Colors.BLUE_600)
        self.drop_motores.on_change = self.ao_selecionar_motor
        
        self.txt_detalhes_motor = ft.Text("Digite o nome do cliente ou selecione um motor.", color=ft.Colors.GREY_400, italic=True)
        
        # --- SEÇÃO: REBOBINAMENTO (opcional; motor já entra no PDF pelo cadastro) ---
        self.lbl_rebobinamento = ft.Text(
            "Rebobinamento (opcional)",
            size=15,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLUE_200,
        )
        self.txt_ajuda_rebobinamento = ft.Text(
            "Os dados do motor (modelo, potência, tensão, fases, polos) vão no orçamento/PDF "
            "só por estar cadastrado. Inclua rebobinamento apenas se for cobrado.",
            size=12,
            color=ft.Colors.GREY_400,
            italic=True,
        )
        self.switch_rebobinar = ft.Switch(
            label="Incluir rebobinamento (buscar preço da tabela)",
            value=False,
            active_color=ft.Colors.BLUE_400,
        )
        self.switch_rebobinar.on_change = self.recalcular_mao_de_obra

        self.txt_valor_rebobinamento = ft.TextField(
            label="Valor Rebobinamento (R$) — deixe 0,00 se não houver",
            value="0.00",
            width=280,
            border_color=ft.Colors.BLUE_400,
            text_align=ft.TextAlign.RIGHT,
            input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9.]*$", replacement_string=""),
        )
        self.txt_valor_rebobinamento.on_change = self.ao_mudar_valor_manual

        # --- NOVO BLOCO: MÃO DE OBRA GERAL / SERVIÇOS ADICIONAIS ---
        self.txt_desc_mao_de_obra = ft.TextField(
            label="Descrição da Mão de Obra Geral",
            hint_text="Ex: Trocar Retentores, aneis oring, vedação, limpeza, desmontagem e montagem...",
            multiline=True, min_lines=2, max_lines=3, border_color=ft.Colors.BLUE_400, expand=True
        )
        self.txt_valor_mao_de_obra = ft.TextField(
            label="Valor Mão de Obra Geral (R$)", value="0.00", width=200, border_color=ft.Colors.BLUE_400,
            text_align=ft.TextAlign.RIGHT, input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9.]*$", replacement_string="")
        )
        self.txt_valor_mao_de_obra.on_change = self.ao_mudar_valor_manual

        # --- SEÇÃO: PEÇAS ---
        self.txt_busca_peca = ft.TextField(
            label="Buscar peça",
            hint_text="Digite o nome da peça...",
            expand=True,
            border_color=ft.Colors.GREY_700,
            prefix_icon=ft.Icons.SEARCH,
            on_change=self.ao_digitar_peca,
        )
        self.drop_pecas = ft.Dropdown(
            label="Peça/Componente",
            expand=True,
            border_color=ft.Colors.GREY_700,
            hint_text="Selecione na lista filtrada",
        )
        
        self.txt_qtd_peca = ft.TextField(
            value="1", width=50, text_align=ft.TextAlign.CENTER, 
            border_color=ft.Colors.GREY_700, content_padding=0,
            input_filter=ft.InputFilter(allow=True, regex_string=r"^[0-9]*$", replacement_string="")
        )
        self.btn_menos = ft.IconButton(ft.Icons.REMOVE, on_click=self.subtrair_qtd, icon_size=18)
        self.btn_mais = ft.IconButton(ft.Icons.ADD, on_click=self.somar_qtd, icon_size=18)
        
        self.row_quantidade = ft.Row([
            ft.Text("Qtd:", size=14), self.btn_menos, self.txt_qtd_peca, self.btn_mais
        ], spacing=0, alignment=ft.MainAxisAlignment.START)

        self.btn_add_peca = ft.IconButton(ft.Icons.ADD_CIRCLE, icon_color=ft.Colors.GREEN_400, icon_size=36, on_click=self.adicionar_peca_lista)
        
        self.table_itens_pecas = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Descrição")), ft.DataColumn(ft.Text("Qtd")),
                ft.DataColumn(ft.Text("Unidade")), ft.DataColumn(ft.Text("Total")), ft.DataColumn(ft.Text("Ações"))
            ], rows=[]
        )

        self.txt_total_pecas = ft.Text("Total Peças: R$ 0.00", size=14, color=ft.Colors.GREY_400)
        self.txt_total_geral = ft.Text("VALOR TOTAL: R$ 0.00", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_400)
        self.txt_obs = ft.TextField(label="Observações / Condições de Pagamento", multiline=True, min_lines=2, max_lines=3, border_color=ft.Colors.GREY_700)

        self.btn_cancelar_edicao = ft.TextButton(
            "Cancelar Edição", icon=ft.Icons.CANCEL, icon_color=ft.Colors.RED_400, 
            visible=False, on_click=self.cancelar_edicao_ativa
        )

        self.btn_salvar = ft.Button(
            "Salvar e Emitir Orçamento", icon=ft.Icons.SAVE, bgcolor=ft.Colors.GREEN_700, color=ft.Colors.WHITE, height=45, on_click=self.salvar_orcamento_completo
        )

        self.controls = [
            ft.Text("Montador de Orçamentos Automático", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
            ft.Divider(color=ft.Colors.GREY_800),
            
            ft.Row([self.txt_busca_cliente, self.drop_motores], spacing=10),

            ft.Container(
                content=ft.Column([
                    ft.Text("Motor selecionado", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_200),
                    self.txt_detalhes_motor,
                ]),
                padding=10,
                bgcolor=ft.Colors.GREY_900,
                border_radius=5,
            ),

            ft.Divider(height=10, color=ft.Colors.GREY_800),

            self.lbl_rebobinamento,
            self.txt_ajuda_rebobinamento,
            ft.Row(
                [self.switch_rebobinar, self.txt_valor_rebobinamento],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),

            ft.Divider(height=10, color=ft.Colors.GREY_800),

            ft.Text(
                "Mão de Obra Geral / Serviços Adicionais",
                size=15,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.BLUE_200,
            ),
            ft.Row(
                [self.txt_desc_mao_de_obra, self.txt_valor_mao_de_obra],
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.END,
            ),

            ft.Divider(height=10, color=ft.Colors.GREY_800),

            ft.Text("Peças e componentes", size=15, weight=ft.FontWeight.BOLD),
            ft.Row([self.txt_busca_peca, self.drop_pecas], spacing=10),
            ft.Row([self.row_quantidade, self.btn_add_peca], alignment=ft.MainAxisAlignment.START, vertical_alignment="center"),
            ft.Container(content=ft.ListView([self.table_itens_pecas], expand=True), height=180),
            ft.Divider(height=10, color=ft.Colors.GREY_800),
            self.txt_obs,
            ft.Row([
                ft.Column([self.txt_total_pecas, self.txt_total_geral]),
                ft.Row([self.btn_cancelar_edicao, self.btn_salvar], spacing=10)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment="center")
        ]
        
        self.carregar_dados_iniciais()

    def ao_digitar_cliente(self, e):
        self.atualizar_dropdown_motores(self.txt_busca_cliente.value)
        self.drop_motores.value = None
        self.txt_detalhes_motor.value = "Selecione um motor da lista filtrada."
        self.txt_detalhes_motor.color = ft.Colors.GREY_400
        self.recalcular_mao_de_obra(None)
        self.pg.update()

    def atualizar_dropdown_motores(self, texto_filtro=""):
        self.drop_motores.options.clear()
        termo = (texto_filtro or "").lower().strip()
        
        for m in self.motores_disponiveis:
            if termo and termo not in (m.cliente or "").lower():
                continue
            if termo:
                texto_display = f"{m.marca} ({m.cv} CV, {m.polos}) - OS: {m.id}"
            else:
                texto_display = f"{m.cliente} -> {m.marca} ({m.cv} CV)"
                
            self.drop_motores.options.append(ft.dropdown.Option(key=str(m.id), text=texto_display))
        
        try:
            self.drop_motores.update()
        except Exception:
            # Controle ainda não montado na página (chamada no __init__)
            pass

    def somar_qtd(self, e):
        try:
            atual = int(self.txt_qtd_peca.value) if self.txt_qtd_peca.value else 0
            self.txt_qtd_peca.value = str(atual + 1)
        except ValueError:
            self.txt_qtd_peca.value = "1"
        self.pg.update()

    def subtrair_qtd(self, e):
        try:
            atual = int(self.txt_qtd_peca.value) if self.txt_qtd_peca.value else 2
            if atual > 1:
                self.txt_qtd_peca.value = str(atual - 1)
        except ValueError:
            self.txt_qtd_peca.value = "1"
        self.pg.update()

    def carregar_dados_iniciais(self):
        with get_session() as session:
            from sqlmodel import select
            self.motores_disponiveis = session.exec(select(Motor).where(Motor.is_active == True)).all()
        self.pecas_disponiveis = PrecoPecaRepository.get_all()
        self.atualizar_dropdown_motores()
        self.atualizar_dropdown_pecas()

    def ao_digitar_peca(self, e):
        self.atualizar_dropdown_pecas(self.txt_busca_peca.value)
        self.drop_pecas.value = None
        self.pg.update()

    def atualizar_dropdown_pecas(self, filtro: str = ""):
        """Filtra peças pelo nome digitado (mesmo padrão da busca de cliente)."""
        termo = (filtro or "").strip().lower()
        pecas = sorted(self.pecas_disponiveis, key=lambda p: (p.nome or "").lower())
        if termo:
            pecas = [p for p in pecas if termo in (p.nome or "").lower()]

        self.drop_pecas.options.clear()
        for p in pecas:
            self.drop_pecas.options.append(
                ft.dropdown.Option(key=str(p.id), text=f"{p.nome} (R$ {p.preco_unitario:.2f})")
            )

        # Se só sobrou uma peça, já seleciona automaticamente
        if len(pecas) == 1:
            self.drop_pecas.value = str(pecas[0].id)
        elif self.drop_pecas.value and not any(str(p.id) == self.drop_pecas.value for p in pecas):
            self.drop_pecas.value = None

    def _texto_detalhes_motor(self, motor: Motor) -> str:
        modelo = motor.modelo or motor.tipo or "—"
        return (
            f"{motor.marca or '—'} | Modelo: {modelo} | "
            f"{motor.cv or '—'} CV | Tensão: {motor.tensao or '—'} | "
            f"{motor.fases or '—'} | {motor.polos or '—'}"
            + (f" | RPM: {motor.rpm}" if motor.rpm else "")
        )

    def ao_selecionar_motor(self, e):
        if not self.drop_motores.value:
            return
        motor_id = int(self.drop_motores.value)
        motor = next((m for m in self.motores_disponiveis if m.id == motor_id), None)
        if motor:
            self.txt_detalhes_motor.value = self._texto_detalhes_motor(motor)
            self.txt_detalhes_motor.color = ft.Colors.WHITE

            if not self.txt_busca_cliente.value:
                self.txt_busca_cliente.value = motor.cliente
                self.txt_busca_cliente.update()
                self.atualizar_dropdown_motores(motor.cliente)
                self.drop_motores.value = str(motor.id)
                self.drop_motores.update()

            self.recalcular_mao_de_obra(None)

    def recalcular_mao_de_obra(self, e):
        if not self.drop_motores.value:
            return
        if self.switch_rebobinar.value:
            motor_id = int(self.drop_motores.value)
            motor = next((m for m in self.motores_disponiveis if m.id == motor_id), None)
            if motor:
                preco_servico = self.buscar_preco_rebobinagem(motor.cv, motor.fases, motor.polos)
                if preco_servico:
                    self.txt_valor_rebobinamento.value = f"{preco_servico.preco_rebobinagem:.2f}"
                else:
                    self.txt_valor_rebobinamento.value = "0.00"
                    base = self._texto_detalhes_motor(motor)
                    self.txt_detalhes_motor.value = (
                        f"{base}\n(Aviso: preço de rebobinamento não encontrado na tabela.)"
                    )
                    self.txt_detalhes_motor.color = ft.Colors.ORANGE_400
        else:
            # Sem rebobinamento: zera o valor; dados do motor seguem no PDF pelo cadastro.
            self.txt_valor_rebobinamento.value = "0.00"

        self.txt_valor_rebobinamento.update()
        self.txt_detalhes_motor.update()
        self.atualizar_totais_tela()

    def buscar_preco_rebobinagem(self, cv, fases, polos):
        cv_norm = (cv or "").replace(",", ".")
        for s in PrecoServicoRepository.get_all():
            if (s.cv or "").replace(",", ".") == cv_norm and s.fases == fases and s.polos == polos:
                return s
        return None

    def ao_mudar_valor_manual(self, e):
        self.atualizar_totais_tela()

    def obter_valor_rebobinamento_seguro(self):
        try: return float(self.txt_valor_rebobinamento.value)
        except ValueError: return 0.0

    def obter_valor_mo_seguro(self):
        try: return float(self.txt_valor_mao_de_obra.value)
        except ValueError: return 0.0

    def adicionar_peca_lista(self, e):
        if not self.drop_pecas.value: return
        qtd_str = self.txt_qtd_peca.value.strip() if self.txt_qtd_peca.value else ""
        qtd = int(qtd_str) if qtd_str.isdigit() else 1
        if qtd <= 0: return
        
        peca_id = int(self.drop_pecas.value)
        peca = next((p for p in self.pecas_disponiveis if p.id == peca_id), None)
        if peca:
            self.itens_temporarios_pecas.append({"nome": peca.nome, "qtd": qtd, "preco_uni": peca.preco_unitario, "total": peca.preco_unitario * qtd})
            self.txt_qtd_peca.value = "1"
            self.drop_pecas.value = None
            self.txt_busca_peca.value = ""
            self.atualizar_dropdown_pecas()
            self.txt_qtd_peca.update()
            self.txt_busca_peca.update()
            self.drop_pecas.update()
            self.atualizar_totais_tela()

    def remover_peca_lista(self, idx):
        self.itens_temporarios_pecas.pop(idx)
        self.atualizar_totais_tela()

    def atualizar_totais_tela(self):
        self.table_itens_pecas.rows.clear()
        total_pecas = 0.0
        for i, item in enumerate(self.itens_temporarios_pecas):
            total_pecas += item["total"]
            self.table_itens_pecas.rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text(item["nome"])), ft.DataCell(ft.Text(str(item["qtd"]))),
                ft.DataCell(ft.Text(f"R$ {item['preco_uni']:.2f}")), ft.DataCell(ft.Text(f"R$ {item['total']:.2f}")),
                ft.DataCell(ft.IconButton(ft.Icons.DELETE_FOREVER, icon_color=ft.Colors.RED_400, on_click=lambda e, idx=i: self.remover_peca_lista(idx)))
            ]))
        
        # Centraliza o calculo total na entidade Orcamento.
        orcamento_preview = Orcamento(
            motor_id=0,
            motor_descricao="",
            cliente_nome="",
            valor_rebobinamento=self.obter_valor_rebobinamento_seguro(),
            valor_mao_de_obra=self.obter_valor_mo_seguro(),
            valor_pecas=total_pecas,
        )
        total_geral = orcamento_preview.calcular_total()
        self.txt_total_pecas.value = f"Total Peças: R$ {total_pecas:.2f}"
        self.txt_total_geral.value = f"VALOR TOTAL: R$ {total_geral:.2f}"
        self.pg.update()

    def carregar_orcamento_para_edicao(self, orcamento_id):
        try:
            with get_session() as session:
                from sqlmodel import select
                orcamento = session.get(Orcamento, orcamento_id)
                if not orcamento: return
                
                self.editando_orcamento_id = orcamento_id
                
                motor = next((m for m in self.motores_disponiveis if m.id == orcamento.motor_id), None)
                if motor:
                    self.txt_busca_cliente.value = motor.cliente
                    self.txt_busca_cliente.update()
                    self.atualizar_dropdown_motores(motor.cliente)
                    self.drop_motores.value = str(orcamento.motor_id)

                    self.txt_detalhes_motor.value = self._texto_detalhes_motor(motor)
                    self.txt_detalhes_motor.color = ft.Colors.WHITE

                self.txt_valor_rebobinamento.value = f"{orcamento.valor_rebobinamento:.2f}"
                self.txt_desc_mao_de_obra.value = orcamento.descricao_mao_de_obra or ""
                self.txt_valor_mao_de_obra.value = f"{orcamento.valor_mao_de_obra:.2f}"

                # Rebobinamento é opcional; switch só liga se o valor salvo for > 0
                self.switch_rebobinar.value = (orcamento.valor_rebobinamento or 0) > 0.01
                self.txt_obs.value = orcamento.observacoes or ""
                
                itens = session.exec(select(ItemOrcamento).where(ItemOrcamento.orcamento_id == orcamento_id)).all()
                self.itens_temporarios_pecas.clear()
                for item in itens:
                    self.itens_temporarios_pecas.append({
                        "nome": item.descricao, "qtd": item.quantidade,
                        "preco_uni": item.preco_unitario, "total": item.preco_total
                    })
                
                self.btn_salvar.text = "Atualizar Orçamento"
                self.btn_salvar.bgcolor = ft.Colors.BLUE_700
                self.btn_cancelar_edicao.visible = True
                self.atualizar_totais_tela()
        except Exception as ex:
            self.txt_detalhes_motor.value = f"Erro ao carregar orçamento: {ex}"
            self.txt_detalhes_motor.color = ft.Colors.RED_400
            self.pg.update()

    def cancelar_edicao_ativa(self, e):
        self.editando_orcamento_id = None
        self.itens_temporarios_pecas.clear()

        self.txt_valor_rebobinamento.value = "0.00"
        self.switch_rebobinar.value = False
        self.txt_desc_mao_de_obra.value = ""
        self.txt_valor_mao_de_obra.value = "0.00"
        self.txt_obs.value = ""

        self.txt_busca_cliente.value = ""
        self.txt_busca_cliente.update()
        self.atualizar_dropdown_motores()

        self.txt_busca_peca.value = ""
        self.pecas_disponiveis = PrecoPecaRepository.get_all()
        self.atualizar_dropdown_pecas()
        self.drop_pecas.value = None

        self.drop_motores.value = None
        self.txt_detalhes_motor.value = "Digite o nome do cliente ou selecione um motor."
        self.txt_detalhes_motor.color = ft.Colors.GREY_400
        self.btn_salvar.text = "Salvar e Emitir Orçamento"
        self.btn_salvar.bgcolor = ft.Colors.GREEN_700
        self.btn_cancelar_edicao.visible = False
        self.atualizar_totais_tela()

    def salvar_orcamento_completo(self, e):
        if not self.drop_motores.value:
            self.txt_detalhes_motor.value = "⚠️ ERRO: Selecione um motor primeiro!"
            self.txt_detalhes_motor.color = ft.Colors.RED_400
            self.pg.update()
            return

        motor_id = int(self.drop_motores.value)
        motor = next((m for m in self.motores_disponiveis if m.id == motor_id), None)
        if not motor:
            return

        valor_rebo_final = self.obter_valor_rebobinamento_seguro()
        valor_mo_final = self.obter_valor_mo_seguro()
        desc_mo_final = self.txt_desc_mao_de_obra.value
        total_pecas = sum(item["total"] for item in self.itens_temporarios_pecas)

        # Rebobinamento não é obrigatório: basta peças e/ou mão de obra (ou rebobinamento).
        if valor_rebo_final <= 0 and valor_mo_final <= 0 and total_pecas <= 0:
            self.txt_detalhes_motor.value = (
                "⚠️ Inclua ao menos peças, mão de obra ou rebobinamento. "
                "O motor já fica no orçamento/PDF pelo cadastro."
            )
            self.txt_detalhes_motor.color = ft.Colors.ORANGE_400
            self.pg.update()
            return
        
        try:
            with get_session() as session:
                from sqlmodel import select
                if self.editando_orcamento_id:
                    orcamento_db = session.get(Orcamento, self.editando_orcamento_id)
                    if orcamento_db:
                        orcamento_db.motor_id = motor.id
                        orcamento_db.motor_descricao = f"{motor.marca} {motor.modelo or motor.tipo or ''} ({motor.cv}CV)"
                        orcamento_db.cliente_nome = motor.cliente
                        
                        # Aloca os novos campos correspondentes
                        orcamento_db.valor_rebobinamento = valor_rebo_final
                        orcamento_db.descricao_mao_de_obra = desc_mo_final
                        orcamento_db.valor_mao_de_obra = valor_mo_final
                        
                        orcamento_db.valor_pecas = total_pecas
                        orcamento_db.valor_total = orcamento_db.calcular_total()
                        orcamento_db.observacoes = self.txt_obs.value
                        session.add(orcamento_db)
                        session.commit()
                        
                        itens_antigos = session.exec(select(ItemOrcamento).where(ItemOrcamento.orcamento_id == self.editando_orcamento_id)).all()
                        for item in itens_antigos: session.delete(item)
                        session.commit()
                    orcamento_id_vinculo = self.editando_orcamento_id
                else:
                    novo_orcamento = Orcamento(
                        motor_id=motor.id, motor_descricao=f"{motor.marca} {motor.modelo or motor.tipo or ''} ({motor.cv}CV)",
                        cliente_nome=motor.cliente, 
                        valor_rebobinamento=valor_rebo_final,
                        descricao_mao_de_obra=desc_mo_final,
                        valor_mao_de_obra=valor_mo_final,
                        valor_pecas=total_pecas,
                        observacoes=self.txt_obs.value, 
                        status="Pendente"
                    )
                    novo_orcamento.valor_total = novo_orcamento.calcular_total()
                    session.add(novo_orcamento)
                    session.commit()
                    session.refresh(novo_orcamento)
                    orcamento_id_vinculo = novo_orcamento.id
                
                for item in self.itens_temporarios_pecas:
                    item_db = ItemOrcamento(
                        orcamento_id=orcamento_id_vinculo, descricao=item["nome"], quantidade=item["qtd"],
                        preco_unitario=item["preco_uni"], preco_total=item["total"]
                    )
                    session.add(item_db)
                session.commit()
                
            self.cancelar_edicao_ativa(None)
            self.txt_detalhes_motor.value = "✅ Orçamento guardado com sucesso!"
            self.txt_detalhes_motor.color = ft.Colors.GREEN_400
            self.pg.update()
            
            if self.on_save_success:
                self.on_save_success(orcamento_id_vinculo, motor.cliente)
                
        except Exception as ex:
            self.txt_detalhes_motor.value = f"❌ Erro na operação: {str(ex)}"
            self.txt_detalhes_motor.color = ft.Colors.RED_400
            self.pg.update()
