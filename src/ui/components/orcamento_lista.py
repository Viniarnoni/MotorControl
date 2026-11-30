import flet as ft
from src.core.money import format_money
from src.services.orcamento_service import OrcamentoService, OrcamentoServiceError

_CORES_FT = {
    "ORANGE_700": ft.Colors.ORANGE_700,
    "GREEN_700": ft.Colors.GREEN_700,
    "BLUE_700": ft.Colors.BLUE_700,
    "RED_700": ft.Colors.RED_700,
}


class OrcamentoLista(ft.Column):
    def __init__(self, page: ft.Page, on_edit_requested, emitir_whatsapp_callback, emitir_pdf_callback):
        super().__init__(spacing=15, expand=True)
        self.pg = page
        self.on_edit_requested = on_edit_requested
        self.emitir_whatsapp_callback = emitir_whatsapp_callback
        self.emitir_pdf_callback = emitir_pdf_callback

        self.txt_busca = ft.TextField(
            label="Buscar por cliente ou descrição do motor...", expand=True, border_color=ft.Colors.GREY_700,
            on_change=self.filtrar_orcamentos, prefix_icon=ft.Icons.SEARCH
        )
        self.lista_orcamentos_ui = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)

        self.controls = [
            ft.Text("Histórico de Orçamentos do Sistema", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
            ft.Divider(color=ft.Colors.GREY_800),
            ft.Row([self.txt_busca]),
            ft.Container(content=self.lista_orcamentos_ui, expand=True)
        ]

        self.carregar_historico_db()

    def filtrar_orcamentos(self, e):
        self.carregar_historico_db()

    def carregar_historico_db(self):
        self.lista_orcamentos_ui.controls.clear()
        termo = self.txt_busca.value or ""
        try:
            orcamentos = OrcamentoService.listar(termo)

            if not orcamentos:
                self.lista_orcamentos_ui.controls.append(
                    ft.Text("Nenhum orçamento emitido.", color=ft.Colors.GREY_500, italic=True)
                )

            for o in orcamentos:
                cor_status = _CORES_FT.get(
                    OrcamentoService.cor_status(o.status), ft.Colors.RED_700
                )

                itens_status = [
                    ft.PopupMenuItem(
                        content=ft.Text(status),
                        icon=icone,
                        on_click=lambda e, oid=o.id, st=status: self.mudar_status_orcamento(oid, st),
                    )
                    for status, icone in (
                        ("Aprovado", ft.Icons.CHECK),
                        ("Pendente", ft.Icons.HOURGLASS_EMPTY),
                        ("Reprovado", ft.Icons.CLOSE),
                        ("Finalizado", ft.Icons.DONE_ALL),
                    )
                ]

                card = ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Row([
                                ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.BLUE_400, size=28),
                                ft.Column([
                                    ft.Text(f"Cliente: {o.cliente_nome}", weight=ft.FontWeight.BOLD, size=15),
                                    ft.Text(f"Motor: {o.motor_descricao}", color=ft.Colors.GREY_400, size=13),
                                ], spacing=2)
                            ], spacing=10),
                            ft.Row([
                                ft.PopupMenuButton(
                                    content=ft.Container(
                                        content=ft.Text(
                                            (o.status or "").upper(),
                                            color=ft.Colors.WHITE,
                                            size=11,
                                            weight=ft.FontWeight.BOLD,
                                        ),
                                        bgcolor=cor_status, padding=5, border_radius=4
                                    ),
                                    items=itens_status,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.CHAT, icon_color=ft.Colors.GREEN_500, tooltip="Enviar via WhatsApp",
                                    on_click=lambda e, oid=o.id, nome=o.cliente_nome: self.emitir_whatsapp_callback(oid, nome)
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.PRINT, icon_color=ft.Colors.GREEN_400, tooltip="Gerar PDF / Imprimir",
                                    on_click=lambda e, oid=o.id: self.emitir_pdf_callback(oid)
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.CREATE, icon_color=ft.Colors.BLUE_400, tooltip="Editar Orçamento",
                                    on_click=lambda e, oid=o.id: self.on_edit_requested(oid)
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_400, tooltip="Excluir Orçamento",
                                    on_click=lambda e, oid=o.id: self.excluir_orcamento(oid)
                                )
                            ], spacing=5)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Divider(color=ft.Colors.GREY_800, height=10),
                        ft.Row([
                            ft.Text(f"Mão de Obra: {format_money(o.valor_mao_de_obra)}", color=ft.Colors.GREY_400, size=12),
                            ft.Text(f"Peças: {format_money(o.valor_pecas)}", color=ft.Colors.GREY_400, size=12),
                            ft.Text(f"TOTAL: {format_money(o.valor_total)}", color=ft.Colors.GREEN_400, weight=ft.FontWeight.BOLD, size=14),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                    ]),
                    bgcolor=ft.Colors.GREY_900, padding=15, border_radius=6
                )
                self.lista_orcamentos_ui.controls.append(card)
        except Exception as ex:
            self.lista_orcamentos_ui.controls.append(ft.Text(f"Erro: {str(ex)}", color=ft.Colors.RED_400))
        self.pg.update()

    def mudar_status_orcamento(self, orcamento_id, novo_status):
        try:
            OrcamentoService.mudar_status(orcamento_id, novo_status)
            self.carregar_historico_db()
        except OrcamentoServiceError as ex:
            self.pg.snack_bar = ft.SnackBar(
                ft.Text(str(ex)),
                bgcolor=ft.Colors.ORANGE_800,
            )
            self.pg.snack_bar.open = True
            self.pg.update()
        except Exception as ex:
            self.pg.snack_bar = ft.SnackBar(
                ft.Text(f"Erro ao mudar status: {ex}"),
                bgcolor=ft.Colors.RED_700,
            )
            self.pg.snack_bar.open = True
            self.pg.update()

    def excluir_orcamento(self, orcamento_id):
        def fechar_dialogo_exclusao(e):
            dialogo_exclusao.open = False
            self.pg.update()

        def confirmar_exclusao(e):
            dialogo_exclusao.open = False
            self.pg.update()
            try:
                OrcamentoService.excluir(orcamento_id)
                self.carregar_historico_db()
            except Exception as ex:
                self.pg.snack_bar = ft.SnackBar(
                    ft.Text(f"Erro ao excluir orçamento: {ex}"),
                    bgcolor=ft.Colors.RED_700,
                )
                self.pg.snack_bar.open = True
                self.pg.update()

        dialogo_exclusao = ft.AlertDialog(
            title=ft.Text("Confirmar Exclusão", weight=ft.FontWeight.BOLD, color=ft.Colors.RED_400),
            content=ft.Text("Tem certeza que deseja excluir este orçamento? Esta ação não pode ser desfeita."),
            actions=[
                ft.TextButton("Cancelar", on_click=fechar_dialogo_exclusao),
                ft.Button("Sim, excluir", on_click=confirmar_exclusao, bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

        self.pg.overlay.append(dialogo_exclusao)
        dialogo_exclusao.open = True
        self.pg.update()
