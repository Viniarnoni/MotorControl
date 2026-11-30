import os
import sys
import re
import subprocess
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from sqlmodel import select
from src.core.database import get_session
from src.core.money import ZERO, format_money, money
from src.core.paths import get_logo_path, get_orcamentos_dir
from src.models.entities import Orcamento, ItemOrcamento, Motor, Cliente
from src.repositories.config_repo import ConfigRepository

class PDFService:
    @staticmethod
    def _buscar_cliente(session, orcamento: Orcamento, motor: Motor | None):
        """Prefere cliente_id (orçamento → motor); fallback por igualdade de nome."""
        cliente_id = getattr(orcamento, "cliente_id", None) or (
            getattr(motor, "cliente_id", None) if motor else None
        )
        if cliente_id:
            cliente = session.get(Cliente, cliente_id)
            if cliente:
                return cliente

        nome_cliente = orcamento.cliente_nome or (motor.cliente if motor else None)
        if not nome_cliente or not str(nome_cliente).strip():
            return None
        nome_alvo = str(nome_cliente).strip().lower()
        for cliente in session.exec(select(Cliente)).all():
            if cliente.nome and cliente.nome.strip().lower() == nome_alvo:
                return cliente
        return None

    @staticmethod
    def _texto_ou_placeholder(valor: str | None, placeholder: str) -> str:
        if not valor:
            return placeholder
        limpo = valor.strip()
        if not limpo or limpo == "000.000.000-00":
            return placeholder
        return limpo

    @staticmethod
    def _nome_arquivo_seguro(nome: str) -> str:
        """Remove caracteres inválidos para nome de arquivo no Windows."""
        limpo = re.sub(r'[<>:"/\\|?*]', "", (nome or "").strip())
        limpo = re.sub(r"\s+", "_", limpo)
        return limpo or "Cliente"

    @staticmethod
    def gerar_pdf(orcamento_id: int) -> str:
        pasta_saida = get_orcamentos_dir()
        pasta_saida.mkdir(parents=True, exist_ok=True)
        dados_empresa = ConfigRepository.get_company_data()
        
        with get_session() as session:
            orcamento = session.get(Orcamento, orcamento_id)
            if not orcamento:
                raise Exception("Orçamento não localizado no banco de dados.")
            
            motor = session.get(Motor, orcamento.motor_id)
            itens_pecas = session.exec(select(ItemOrcamento).where(ItemOrcamento.orcamento_id == orcamento_id)).all()
            cliente = PDFService._buscar_cliente(session, orcamento, motor)

            cliente_nome = orcamento.cliente_nome or "Cliente"
            # Extrai dados do cliente enquanto a sessão está aberta
            cliente_gov_id = cliente.gov_id if cliente else None
            cliente_endereco = cliente.endereco if cliente else None
            cliente_numero = cliente.numero if cliente else None
            cliente_bairro = cliente.bairro if cliente else None
            cliente_cidade = cliente.cidade if cliente else None
            cliente_estado = cliente.estado if cliente else None
            cliente_telefone = cliente.telefone if cliente else None

        data_geracao = datetime.now().strftime("%d-%m-%Y")
        nome_seguro = PDFService._nome_arquivo_seguro(cliente_nome)
        arquivo_pdf = pasta_saida / f"Orcamento_{nome_seguro}_{data_geracao}.pdf"
        if arquivo_pdf.exists():
            arquivo_pdf = pasta_saida / f"Orcamento_{nome_seguro}_{data_geracao}_{orcamento_id}.pdf"
        
        doc = SimpleDocTemplate(
            str(arquivo_pdf), pagesize=A4,
            rightMargin=35, leftMargin=35, topMargin=35, bottomMargin=35
        )
        story = []
        styles = getSampleStyleSheet()
        
        # Cabeçalho centralizado
        estilo_cabecalho_titulo = ParagraphStyle('CabecalhoTitulo', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=16, leading=20, alignment=1, spaceAfter=2)
        estilo_cabecalho_texto = ParagraphStyle('CabecalhoTexto', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, leading=12, alignment=1, spaceAfter=2)
        estilo_cabecalho_endereco = ParagraphStyle('CabecalhoEndereco', parent=styles['Normal'], fontName='Helvetica', fontSize=9, leading=12, alignment=1, spaceAfter=0)
        estilo_orcamento = ParagraphStyle('OrcamentoTitulo', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=14, leading=18, alignment=1, spaceAfter=15)
        
        estilo_texto = ParagraphStyle('TextoDoc', parent=styles['Normal'], fontName='Helvetica', fontSize=10, leading=14)
        estilo_negrito = ParagraphStyle('NegritoDoc', parent=estilo_texto, fontName='Helvetica-Bold')
        estilo_tabela_centro = ParagraphStyle('TabCentro', parent=estilo_texto, alignment=1)
        estilo_tabela_dir = ParagraphStyle('TabDir', parent=estilo_texto, alignment=2)
        
        # --- CABEÇALHO (logo + dados da empresa centralizados) ---
        logo_path = get_logo_path()
        if logo_path:
            logo = RLImage(str(logo_path), width=78, height=78)
            logo.hAlign = "CENTER"
            story.append(logo)
            story.append(Spacer(1, 6))

        story.append(Paragraph(dados_empresa["empresa_nome"], estilo_cabecalho_titulo))
        story.append(Paragraph(dados_empresa["empresa_linha_1"], estilo_cabecalho_texto))
        story.append(Paragraph(dados_empresa["empresa_linha_2"], estilo_cabecalho_endereco))

        story.append(Spacer(1, 12))
        story.append(Paragraph("ORÇAMENTO", estilo_orcamento))
        
        # --- DADOS DO CLIENTE ---
        cnpj_cpf = PDFService._texto_ou_placeholder(cliente_gov_id, "________________")
        endereco = PDFService._texto_ou_placeholder(cliente_endereco, "__________________________________")
        numero = PDFService._texto_ou_placeholder(cliente_numero, "____")
        telefone = PDFService._texto_ou_placeholder(cliente_telefone, "________________")
        cidade = PDFService._texto_ou_placeholder(cliente_cidade, "________________")
        bairro = PDFService._texto_ou_placeholder(cliente_bairro, "________________")
        estado = PDFService._texto_ou_placeholder(cliente_estado, "____")

        dados_cliente = [
            [Paragraph(f"<b>Para:</b> {cliente_nome}", estilo_texto), Paragraph(f"<b>CNPJ/CPF:</b> {cnpj_cpf}", estilo_texto), ""],
            [Paragraph(f"<b>Endereço:</b> {endereco}", estilo_texto), Paragraph(f"<b>nº:</b> {numero}", estilo_texto), Paragraph(f"<b>Tel:</b> {telefone}", estilo_texto)],
            [Paragraph(f"<b>Cidade:</b> {cidade}", estilo_texto), Paragraph(f"<b>Bairro:</b> {bairro}", estilo_texto), Paragraph(f"<b>Estado:</b> {estado}", estilo_texto)]
        ]
        tabela_cliente = Table(dados_cliente, colWidths=[240, 140, 145])
        tabela_cliente.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(tabela_cliente)
        story.append(Spacer(1, 12))

        # --- DADOS DO MOTOR (sempre no PDF, independente de rebobinamento) ---
        estilo_secao = ParagraphStyle(
            'SecaoMotor', parent=estilo_negrito, fontSize=11, spaceAfter=6
        )
        story.append(Paragraph("Dados do motor", estilo_secao))

        if motor:
            modelo_pdf = motor.modelo or motor.tipo or "—"
            dados_motor = [
                [
                    Paragraph(f"<b>Marca:</b> {motor.marca or '—'}", estilo_texto),
                    Paragraph(f"<b>Modelo:</b> {modelo_pdf}", estilo_texto),
                    Paragraph(f"<b>Potência:</b> {motor.cv or '—'} CV", estilo_texto),
                ],
                [
                    Paragraph(f"<b>Tensão:</b> {motor.tensao or '—'}", estilo_texto),
                    Paragraph(f"<b>Fases:</b> {motor.fases or '—'}", estilo_texto),
                    Paragraph(f"<b>Polos:</b> {motor.polos or '—'}", estilo_texto),
                ],
                [
                    Paragraph(f"<b>RPM:</b> {motor.rpm or '—'}", estilo_texto),
                    Paragraph("", estilo_texto),
                    Paragraph("", estilo_texto),
                ],
            ]
        else:
            dados_motor = [[
                Paragraph(
                    f"<b>Descrição:</b> {orcamento.motor_descricao or '—'}",
                    estilo_texto,
                ),
                Paragraph("", estilo_texto),
                Paragraph("", estilo_texto),
            ]]

        tabela_motor = Table(dados_motor, colWidths=[175, 175, 175])
        tabela_motor.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.black),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(tabela_motor)
        story.append(Spacer(1, 15))

        # --- TABELA DE ITENS (MÃO DE OBRA E PEÇAS) ---
        dados_tabela_pecas = [
            [
                Paragraph("<b>Quant.:</b>", estilo_texto),
                Paragraph("<b>DESCRIÇÃO</b>", estilo_texto),
                Paragraph("<b>Unitário</b>", estilo_tabela_centro),
                Paragraph("<b>TOTAL</b>", estilo_tabela_centro)
            ]
        ]

        valor_rebobinagem = money(orcamento.valor_rebobinamento)
        if valor_rebobinagem < money("0.01"):
            valor_rebobinagem = ZERO

        # 1. BLOCO DE REBOBINAGEM (opcional — só se houver valor)
        if valor_rebobinagem > ZERO:
            descricao_rebo = "Rebobinamento de motor elétrico"
            if motor:
                partes = []
                if motor.fases:
                    partes.append(str(motor.fases))
                if motor.marca:
                    partes.append(f"marca {motor.marca}")
                modelo_pdf = motor.modelo or motor.tipo
                if modelo_pdf:
                    partes.append(f"mod. {modelo_pdf}")
                if motor.cv:
                    partes.append(f"{motor.cv} CV")
                if partes:
                    descricao_rebo = f"Rebobinamento de motor elétrico ({', '.join(partes)})"
            elif orcamento.motor_descricao:
                descricao_rebo = f"Rebobinamento: {orcamento.motor_descricao}"

            dados_tabela_pecas.append([
                Paragraph("1", estilo_texto),
                Paragraph(descricao_rebo, estilo_texto),
                Paragraph(format_money(valor_rebobinagem), estilo_tabela_dir),
                Paragraph(format_money(valor_rebobinagem), estilo_tabela_dir)
            ])
            dados_tabela_pecas.append([
                Paragraph("", estilo_texto), Paragraph("", estilo_texto),
                Paragraph("", estilo_texto), Paragraph("", estilo_texto)
            ])

        # 2. BLOCO DE PEÇAS E COMPONENTES
        for item in itens_pecas:
            dados_tabela_pecas.append([
                Paragraph(str(item.quantidade), estilo_texto),
                Paragraph(item.descricao, estilo_texto),
                Paragraph(format_money(item.preco_unitario), estilo_tabela_dir),
                Paragraph(format_money(item.preco_total), estilo_tabela_dir)
            ])
            # Pula uma linha em branco após cada peça para manter o espaçamento do modelo
            dados_tabela_pecas.append([
                Paragraph("", estilo_texto), Paragraph("", estilo_texto), Paragraph("", estilo_texto), Paragraph("", estilo_texto)
            ])

        # 3. BLOCO EXCLUSIVO DE MÃO DE OBRA GERAL
        if money(orcamento.valor_mao_de_obra) > ZERO:
            # Modificação: Pega o texto digitado no formulário ou usa um padrão se estiver vazio
            desc_mao_de_obra = orcamento.descricao_mao_de_obra if orcamento.descricao_mao_de_obra else "Mão de Obra Geral / Serviços de Montagem"
            
            dados_tabela_pecas.append([
                Paragraph("", estilo_texto),
                Paragraph(desc_mao_de_obra, estilo_texto),
                Paragraph(format_money(orcamento.valor_mao_de_obra), estilo_tabela_dir),
                Paragraph(format_money(orcamento.valor_mao_de_obra), estilo_tabela_dir)
            ])
            # Pula uma linha em branco após a mão de obra
            dados_tabela_pecas.append([
                Paragraph("", estilo_texto), Paragraph("", estilo_texto), Paragraph("", estilo_texto), Paragraph("", estilo_texto)
            ])
            
        # Preenche o restante da tabela com linhas vazias até atingir a estrutura fixa visual
        linhas_atuais = len(dados_tabela_pecas)
        for _ in range(max(0, 15 - linhas_atuais)):
            dados_tabela_pecas.append([
                Paragraph("", estilo_texto), Paragraph("", estilo_texto), Paragraph("", estilo_texto), Paragraph("", estilo_texto)
            ])

        tabela_pecas = Table(dados_tabela_pecas, colWidths=[50, 295, 90, 90])
        tabela_pecas.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('TOPPADDING', (0,0), (-1,-1), 5),
        ]))
        story.append(tabela_pecas)
        story.append(Spacer(1, 20))
        
        # --- RODAPÉ ---
        data_str = datetime.now().strftime("%d/%m/%Y")
        dados_rodape = [
            [
                Paragraph(f"<b>Data:</b> {data_str}", estilo_texto),
                Paragraph(f"<b>Ass:</b> {dados_empresa['empresa_assinatura']}", estilo_tabela_centro),
                Paragraph(f"<b>TOTAL: {format_money(orcamento.calcular_total())}</b>", estilo_tabela_dir)
            ]
        ]
        tabela_rodape = Table(dados_rodape, colWidths=[150, 225, 150])
        tabela_rodape.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        story.append(tabela_rodape)
        
        doc.build(story)
        return str(arquivo_pdf.resolve())

    @staticmethod
    def abrir_pdf(caminho: str):
        if sys.platform == "win32":
            os.startfile(caminho)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", caminho])
        else:
            subprocess.Popen(["xdg-open", caminho])

    @staticmethod
    def enviar_whatsapp(caminho_pdf: str, nome_cliente: str, telefone: str = ""):
        """Abre o chat do WhatsApp usando link universal (wa.me) resolvendo telefones vazios."""
        import urllib.parse
        import webbrowser
        from src.models.entities import Cliente

        if not telefone or str(telefone).strip() == "":
            try:
                with get_session() as session:
                    # Preferência: match por nome (WhatsApp ainda recebe só o nome)
                    nome_alvo = nome_cliente.strip().lower() if nome_cliente else ""
                    for c in session.exec(select(Cliente)).all():
                        nome_db = c.nome.strip().lower() if c.nome else ""
                        if nome_db == nome_alvo:
                            telefone = c.telefone
                            break
            except Exception:
                pass

        mensagem = f"Olá, {nome_cliente}! Segue o orçamento solicitado."
        mensagem_codificada = urllib.parse.quote(mensagem)
        
        telefone_limpo = "".join(filter(str.isdigit, str(telefone))) if telefone else ""
        
        if telefone_limpo:
            if not telefone_limpo.startswith("55") and len(telefone_limpo) >= 10:
                telefone_limpo = f"55{telefone_limpo}"
            url_whatsapp = f"https://wa.me/{telefone_limpo}?text={mensagem_codificada}"
        else:
            url_whatsapp = f"https://web.whatsapp.com/send?text={mensagem_codificada}"
        
        webbrowser.open(url_whatsapp)
        
        if sys.platform == "win32":
            subprocess.Popen(f'explorer /select,"{Path(caminho_pdf).resolve()}"')
        else:
            os.startfile(Path(caminho_pdf).parent.resolve())
