import io
import os
from datetime import date, datetime

import pandas as pd
import streamlit as st
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


# ============================================================
# CONFIGURAÇÃO DA PÁGINA
# ============================================================

st.set_page_config(
    page_title="Gestão Pro Financeira",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CONFIGURAÇÕES DO SISTEMA
# ============================================================

DB_FILE = "base_dados_servicos.csv"

COLUNAS = [
    "ID",
    "Data",
    "Cliente",
    "Serviço",
    "Valor_Bruto",
    "Materiais",
    "Mão_de_Obra",
    "Imposto_Perc",
    "Imposto_Valor",
    "Despesas_Totais",
    "Lucro_Líquido",
    "Margem_%",
    "Obs",
]

COLUNAS_NUMERICAS = [
    "ID",
    "Valor_Bruto",
    "Materiais",
    "Mão_de_Obra",
    "Imposto_Perc",
    "Imposto_Valor",
    "Despesas_Totais",
    "Lucro_Líquido",
    "Margem_%",
]

COLUNAS_MONETARIAS = [
    "Valor_Bruto",
    "Materiais",
    "Mão_de_Obra",
    "Imposto_Valor",
    "Despesas_Totais",
    "Lucro_Líquido",
]


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def criar_dataframe_vazio():
    """Cria um DataFrame vazio com as colunas do sistema."""
    return pd.DataFrame(columns=COLUNAS)


def formatar_moeda(valor):
    """Formata um número no padrão monetário brasileiro."""
    try:
        valor = float(valor)

        texto = f"{valor:,.2f}"

        texto = (
            texto
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

        return f"R$ {texto}"

    except (TypeError, ValueError):
        return "R$ 0,00"


def calcular_metricas(
    valor_bruto,
    materiais,
    mao_obra,
    imposto_percentual,
):
    """Calcula imposto, despesas, lucro líquido e margem."""
    valor_bruto = float(valor_bruto)
    materiais = float(materiais)
    mao_obra = float(mao_obra)
    imposto_percentual = float(imposto_percentual)

    imposto_valor = valor_bruto * (imposto_percentual / 100)

    despesas_totais = (
        materiais
        + mao_obra
        + imposto_valor
    )

    lucro_liquido = valor_bruto - despesas_totais

    if valor_bruto > 0:
        margem = (lucro_liquido / valor_bruto) * 100
    else:
        margem = 0.0

    return (
        round(imposto_valor, 2),
        round(despesas_totais, 2),
        round(lucro_liquido, 2),
        round(margem, 2),
    )


def carregar_dados():
    """Carrega e trata os dados salvos no CSV."""
    if not os.path.exists(DB_FILE):
        return criar_dataframe_vazio()

    try:
        df = pd.read_csv(
            DB_FILE,
            encoding="utf-8-sig",
        )

        if df.empty:
            return criar_dataframe_vazio()

        for coluna in COLUNAS:
            if coluna not in df.columns:
                df[coluna] = None

        df = df[COLUNAS].copy()

        df["Data"] = pd.to_datetime(
            df["Data"],
            errors="coerce",
        ).dt.date

        df = df.dropna(
            subset=["Data"]
        ).copy()

        for coluna in COLUNAS_NUMERICAS:
            df[coluna] = pd.to_numeric(
                df[coluna],
                errors="coerce",
            ).fillna(0)

        df["ID"] = df["ID"].astype(int)

        for coluna in ["Cliente", "Serviço", "Obs"]:
            df[coluna] = (
                df[coluna]
                .fillna("")
                .astype(str)
            )

        return df.reset_index(drop=True)

    except pd.errors.EmptyDataError:
        return criar_dataframe_vazio()

    except Exception as erro:
        st.error(
            f"Não foi possível carregar o banco de dados: {erro}"
        )

        return criar_dataframe_vazio()


def salvar_dados(df):
    """Salva os dados no arquivo CSV."""
    try:
        df_salvar = df.copy()

        for coluna in COLUNAS:
            if coluna not in df_salvar.columns:
                df_salvar[coluna] = None

        df_salvar = df_salvar[COLUNAS]

        df_salvar.to_csv(
            DB_FILE,
            index=False,
            encoding="utf-8-sig",
        )

        return True

    except Exception as erro:
        st.error(
            f"Não foi possível salvar os dados: {erro}"
        )

        return False


def gerar_novo_id(df):
    """Gera um ID sem repetir os IDs existentes."""
    if df.empty:
        return 1

    ids = pd.to_numeric(
        df["ID"],
        errors="coerce",
    ).dropna()

    if ids.empty:
        return 1

    return int(ids.max()) + 1


def preparar_dataframe_exibicao(df):
    """Formata uma cópia do DataFrame para exibição."""
    df_exibicao = df.copy()

    if df_exibicao.empty:
        return df_exibicao

    df_exibicao["Data"] = pd.to_datetime(
        df_exibicao["Data"],
        errors="coerce",
    ).dt.strftime("%d/%m/%Y")

    for coluna in COLUNAS_MONETARIAS:
        if coluna in df_exibicao.columns:
            df_exibicao[coluna] = (
                df_exibicao[coluna]
                .apply(formatar_moeda)
            )

    if "Imposto_Perc" in df_exibicao.columns:
        df_exibicao["Imposto_Perc"] = (
            df_exibicao["Imposto_Perc"]
            .apply(
                lambda valor: f"{float(valor):.2f}%"
            )
        )

    if "Margem_%" in df_exibicao.columns:
        df_exibicao["Margem_%"] = (
            df_exibicao["Margem_%"]
            .apply(
                lambda valor: f"{float(valor):.2f}%"
            )
        )

    return df_exibicao


def gerar_arquivo_excel(df):
    """
    Gera um arquivo Excel em memória utilizando openpyxl.
    """
    arquivo_excel = io.BytesIO()

    df_excel = df.copy()

    df_excel["Data"] = pd.to_datetime(
        df_excel["Data"],
        errors="coerce",
    )

    with pd.ExcelWriter(
        arquivo_excel,
        engine="openpyxl",
        datetime_format="DD/MM/YYYY",
    ) as writer:
        df_excel.to_excel(
            writer,
            index=False,
            sheet_name="Serviços",
        )

        worksheet = writer.sheets["Serviços"]

        # Congelar a primeira linha
        worksheet.freeze_panes = "A2"

        # Ativar filtros
        worksheet.auto_filter.ref = worksheet.dimensions

        # Formatação do cabeçalho
        preenchimento_cabecalho = PatternFill(
            fill_type="solid",
            fgColor="1F4E78",
        )

        fonte_cabecalho = Font(
            bold=True,
            color="FFFFFF",
        )

        for celula in worksheetcelula.fill = preenchimento_cabecalho
            celula.font = fonte_cabecalho
            celula.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

        # Ajuste automático da largura das colunas
        for numero_coluna, coluna in enumerate(
            worksheet.columns,
            start=1,
        ):
            maior_tamanho = 0

            for celula in coluna:
                try:
                    tamanho = len(str(celula.value or ""))

                    if tamanho > maior_tamanho:
                        maior_tamanho = tamanho

                except Exception:
                    pass

            nome_coluna = get_column_letter(numero_coluna)

            largura = min(
                max(maior_tamanho + 2, 10),
                45,
            )

            worksheet.column_dimensions[
                nome_coluna
            ].width = largura

        # Formatação da data
        for celula in worksheet["B"][1:]:
            celula.number_format = "DD/MM/YYYY"

        # Formatação monetária
        for coluna_excel in [
            "E",
            "F",
            "G",
            "I",
            "J",
            "K",
        ]:
            for celula in worksheet[coluna_excel][1:]:
                celula.number_format = '"R$" #,##0.00'

        # Percentuais armazenados como valores de 0 a 100
        for coluna_excel in ["H", "L"]:
            for celula in worksheet[coluna_excel][1:]:
                celula.number_format = '0.00"%"'

        # Alinhamento
        for linha in worksheet.iter_rows(
            min_row=2,
            max_row=worksheet.max_row,
        ):
            for celula in linha:
                celula.alignment = Alignment(
                    vertical="top",
                    wrap_text=True,
                )

    arquivo_excel.seek(0)

    return arquivo_excel.getvalue()


# ============================================================
# INICIALIZAÇÃO DA SESSÃO
# ============================================================

if "df_servicos" not in st.session_state:
    st.session_state.df_servicos = carregar_dados()

if "id_edicao" not in st.session_state:
    st.session_state.id_edicao = None

if "id_exclusao" not in st.session_state:
    st.session_state.id_exclusao = None

if "confirmar_limpeza" not in st.session_state:
    st.session_state.confirmar_limpeza = False


# ============================================================
# MENU LATERAL
# ============================================================

st.sidebar.title("📊 Gestão Financeira")

menu = st.sidebar.selectbox(
    "Selecione uma opção:",
    [
        "Dashboard Geral",
        "Lançar Novo Serviço",
        "Gerenciar Serviços",
        "Relatórios e Exportação",
    ],
)

st.sidebar.divider()

st.sidebar.metric(
    "Registros cadastrados",
    len(st.session_state.df_servicos),
)

if st.sidebar.button(
    "🔄 Recarregar dados",
    use_container_width=True,
):
    st.session_state.df_servicos = carregar_dados()
    st.session_state.id_edicao = None
    st.session_state.id_exclusao = None

    st.rerun()


# ============================================================
# DASHBOARD GERAL
# ============================================================

if menu == "Dashboard Geral":
    st.title("🚀 Painel de Indicadores")

    st.caption(
        "Acompanhe o faturamento, os custos, os impostos "
        "e os resultados dos serviços."
    )

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.info(
            "Nenhum serviço foi cadastrado. "
            "Utilize o menu para registrar o primeiro serviço."
        )

    else:
        st.subheader("Filtros")

        data_minima = min(df["Data"])
        data_maxima = max(df["Data"])

        filtro1, filtro2, filtro3 = st.columns(3)

        with filtro1:
            data_inicial = st.date_input(
                "Data inicial",
                value=data_minima,
                min_value=data_minima,
                max_value=data_maxima,
                key="dashboard_data_inicial",
            )

        with filtro2:
            data_final = st.date_input(
                "Data final",
                value=data_maxima,
                min_value=data_minima,
                max_value=data_maxima,
                key="dashboard_data_final",
            )

        with filtro3:
            clientes = sorted(
                cliente
                for cliente in df["Cliente"].unique().tolist()
                if cliente
            )

            cliente_selecionado = st.selectbox(
                "Cliente",
                options=["Todos"] + clientes,
            )

        if data_inicial > data_final:
            st.error(
                "A data inicial não pode ser maior que a data final."
            )

            st.stop()

        df_filtrado = df[
            (df["Data"] >= data_inicial)
            & (df["Data"] <= data_final)
        ].copy()

        if cliente_selecionado != "Todos":
            df_filtrado = df_filtrado[
                df_filtrado["Cliente"] == cliente_selecionado
            ].copy()

        if df_filtrado.empty:
            st.warning(
                "Nenhum registro foi encontrado para os filtros selecionados."
            )

            st.stop()

        faturamento_total = float(
            df_filtrado["Valor_Bruto"].sum()
        )

        despesas_totais = float(
            df_filtrado["Despesas_Totais"].sum()
        )

        lucro_total = float(
            df_filtrado["Lucro_Líquido"].sum()
        )

        impostos_totais = float(
            df_filtrado["Imposto_Valor"].sum()
        )

        if faturamento_total > 0:
            margem_total = (
                lucro_total / faturamento_total
            ) * 100
        else:
            margem_total = 0

        metrica1, metrica2, metrica3, metrica4 = st.columns(4)

        metrica1.metric(
            "Faturamento total",
            formatar_moeda(faturamento_total),
        )

        metrica2.metric(
            "Lucro líquido",
            formatar_moeda(lucro_total),
            delta=f"{margem_total:.2f}% de margem",
        )

        metrica3.metric(
            "Despesas totais",
            formatar_moeda(despesas_totais),
        )

        metrica4.metric(
            "Serviços realizados",
            len(df_filtrado),
        )

        st.divider()

        grafico1, grafico2 = st.columns(2)

        # ----------------------------------------------------
        # GRÁFICO DE FATURAMENTO
        # ----------------------------------------------------

        with grafico1:
            st.subheader("Faturamento por período")

            df_evolucao = df_filtrado.copy()

            df_evolucao["Data"] = pd.to_datetime(
                df_evolucao["Data"],
                errors="coerce",
            )

            df_evolucao = (
                df_evolucao
                .dropna(subset=["Data"])
                .groupby("Data", as_index=False)
                .agg(
                    Faturamento=("Valor_Bruto", "sum"),
                    Lucro=("Lucro_Líquido", "sum"),
                )
                .sort_values("Data")
            )

            if not df_evolucao.empty:
                df_grafico_faturamento = (
                    df_evolucao
                    .set_index("Data")[
                        ["Faturamento", "Lucro"]
                    ]
                )

                st.line_chart(
                    df_grafico_faturamento,
                    use_container_width=True,
                )

            else:
                st.info(
                    "Não existem dados para exibir neste gráfico."
                )

        # ----------------------------------------------------
        # GRÁFICO DE DESPESAS
        # ----------------------------------------------------

        with grafico2:
            st.subheader("Composição das despesas")

            composicao_despesas = pd.DataFrame(
                {
                    "Categoria": [
                        "Materiais",
                        "Mão de obra",
                        "Impostos",
                    ],
                    "Valor": [
                        float(
                            df_filtrado["Materiais"].sum()
                        ),
                        float(
                            df_filtrado["Mão_de_Obra"].sum()
                        ),
                        impostos_totais,
                    ],
                }
            )

            if composicao_despesas["Valor"].sum() > 0:
                df_grafico_despesas = (
                    composicao_despesas
                    .set_index("Categoria")[["Valor"]]
                )

                st.bar_chart(
                    df_grafico_despesas,
                    use_container_width=True,
                )

            else:
                st.info(
                    "Não existem despesas para exibir."
                )

        st.divider()

        grafico3, grafico4 = st.columns(2)

        # ----------------------------------------------------
        # GRÁFICO DE RESULTADO POR SERVIÇO
        # ----------------------------------------------------

        with grafico3:
            st.subheader("Lucro por serviço")

            df_resultado = df_filtrado[
                ["ID", "Lucro_Líquido"]
            ].copy()

            df_resultado["Serviço"] = (
                "Serviço #"
                + df_resultado["ID"].astype(str)
            )

            df_resultado = (
                df_resultado
                .set_index("Serviço")[["Lucro_Líquido"]]
            )

            st.bar_chart(
                df_resultado,
                use_container_width=True,
            )

        # ----------------------------------------------------
        # GRÁFICO DE FATURAMENTO POR CLIENTE
        # ----------------------------------------------------

        with grafico4:
            st.subheader("Faturamento por cliente")

            df_clientes = (
                df_filtrado
                .groupby(
                    "Cliente",
                    as_index=False,
                )["Valor_Bruto"]
                .sum()
                .sort_values(
                    "Valor_Bruto",
                    ascending=False,
                )
            )

            df_grafico_clientes = (
                df_clientes
                .set_index("Cliente")[["Valor_Bruto"]]
            )

            st.bar_chart(
                df_grafico_clientes,
                use_container_width=True,
            )

        st.divider()

        st.subheader("Registros recentes")

        df_recentes = (
            df_filtrado
            .sort_values(
                ["Data", "ID"],
                ascending=[False, False],
            )
            .head(10)
        )

        st.dataframe(
            preparar_dataframe_exibicao(df_recentes),
            use_container_width=True,
            hide_index=True,
        )


# ============================================================
# CADASTRO DE NOVO SERVIÇO
# ============================================================

elif menu == "Lançar Novo Serviço":
    st.title("📝 Registrar Novo Serviço")

    st.caption(
        "Informe os dados financeiros do serviço realizado."
    )

    with st.form(
        "formulario_cadastro",
        clear_on_submit=True,
    ):
        coluna1, coluna2 = st.columns(2)

        with coluna1:
            cliente = st.text_input(
                "Nome do cliente *",
                placeholder="Digite o nome do cliente",
            )

            data_servico = st.date_input(
                "Data do serviço *",
                value=date.today(),
            )

            descricao_servico = st.text_area(
                "Descrição do serviço",
                placeholder="Descreva o serviço realizado",
                height=120,
            )

            observacoes = st.text_area(
                "Observações",
                placeholder="Informações adicionais",
                height=100,
            )

        with coluna2:
            valor_bruto = st.number_input(
                "Valor cobrado (R$) *",
                min_value=0.0,
                value=0.0,
                step=50.0,
                format="%.2f",
            )

            imposto_percentual = st.number_input(
                "Alíquota do imposto (%)",
                min_value=0.0,
                max_value=100.0,
                value=6.0,
                step=0.1,
                format="%.2f",
            )

            custo_materiais = st.number_input(
                "Custo dos materiais (R$)",
                min_value=0.0,
                value=0.0,
                step=10.0,
                format="%.2f",
            )

            custo_mao_obra = st.number_input(
                "Custo da mão de obra (R$)",
                min_value=0.0,
                value=0.0,
                step=10.0,
                format="%.2f",
            )

        botao_salvar = st.form_submit_button(
            "✅ Salvar serviço",
            use_container_width=True,
        )

    if botao_salvar:
        cliente = cliente.strip()
        descricao_servico = descricao_servico.strip()
        observacoes = observacoes.strip()

        erros = []

        if not cliente:
            erros.append(
                "Informe o nome do cliente."
            )

        if valor_bruto <= 0:
            erros.append(
                "O valor cobrado deve ser maior que zero."
            )

        if erros:
            for erro in erros:
                st.error(erro)

        else:
            (
                imposto_valor,
                despesas_totais,
                lucro_liquido,
                margem,
            ) = calcular_metricas(
                valor_bruto,
                custo_materiais,
                custo_mao_obra,
                imposto_percentual,
            )

            novo_id = gerar_novo_id(
                st.session_state.df_servicos
            )

            novo_registro = pd.DataFrame(
                [
                    {
                        "ID": novo_id,
                        "Data": data_servico,
                        "Cliente": cliente,
                        "Serviço": descricao_servico,
                        "Valor_Bruto": round(
                            valor_bruto,
                            2,
                        ),
                        "Materiais": round(
                            custo_materiais,
                            2,
                        ),
                        "Mão_de_Obra": round(
                            custo_mao_obra,
                            2,
                        ),
                        "Imposto_Perc": round(
                            imposto_percentual,
                            2,
                        ),
                        "Imposto_Valor": imposto_valor,
                        "Despesas_Totais": despesas_totais,
                        "Lucro_Líquido": lucro_liquido,
                        "Margem_%": margem,
                        "Obs": observacoes,
                    }
                ]
            )

            df_atualizado = pd.concat(
                [
                    st.session_state.df_servicos,
                    novo_registro,
                ],
                ignore_index=True,
            )

            if salvar_dados(df_atualizado):
                st.session_state.df_servicos = df_atualizado

                st.success(
                    f"Serviço #{novo_id} cadastrado com sucesso."
                )

                resumo1, resumo2, resumo3, resumo4 = st.columns(4)

                resumo1.metric(
                    "Imposto",
                    formatar_moeda(imposto_valor),
                )

                resumo2.metric(
                    "Despesas",
                    formatar_moeda(despesas_totais),
                )

                resumo3.metric(
                    "Lucro líquido",
                    formatar_moeda(lucro_liquido),
                )

                resumo4.metric(
                    "Margem",
                    f"{margem:.2f}%",
                )

                if lucro_liquido < 0:
                    st.warning(
                        "Este lançamento apresentou prejuízo."
                    )


# ============================================================
# GERENCIAMENTO DE SERVIÇOS
# ============================================================

elif menu == "Gerenciar Serviços":
    st.title("📋 Gerenciar Serviços")

    st.caption(
        "Pesquise, edite ou exclua os serviços cadastrados."
    )

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.warning(
            "Nenhum serviço foi cadastrado."
        )

    else:
        busca = st.text_input(
            "Pesquisar",
            placeholder=(
                "Digite o cliente, serviço, observação ou ID"
            ),
        ).strip()

        if busca:
            mascara = (
                df["Cliente"]
                .fillna("")
                .astype(str)
                .str.contains(
                    busca,
                    case=False,
                    na=False,
                    regex=False,
                )
                |
                df["Serviço"]
                .fillna("")
                .astype(str)
                .str.contains(
                    busca,
                    case=False,
                    na=False,
                    regex=False,
                )
                |
                df["Obs"]
                .fillna("")
                .astype(str)
                .str.contains(
                    busca,
                    case=False,
                    na=False,
                    regex=False,
                )
                |
                df["ID"]
                .astype(str)
                .str.contains(
                    busca,
                    case=False,
                    na=False,
                    regex=False,
                )
            )

            df_filtrado = df[mascara].copy()

        else:
            df_filtrado = df.copy()

        df_filtrado = df_filtrado.sort_values(
            ["Data", "ID"],
            ascending=[False, False],
        )

        st.write(
            f"Registros encontrados: **{len(df_filtrado)}**"
        )

        st.dataframe(
            preparar_dataframe_exibicao(df_filtrado),
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        ids_disponiveis = sorted(
            df["ID"].astype(int).tolist()
        )

        id_selecionado = st.selectbox(
            "Selecione o serviço",
            options=ids_disponiveis,
            format_func=lambda valor: f"Serviço #{valor}",
        )

        botao1, botao2 = st.columns(2)

        with botao1:
            if st.button(
                "✏️ Editar serviço",
                use_container_width=True,
            ):
                st.session_state.id_edicao = int(
                    id_selecionado
                )

                st.session_state.id_exclusao = None

                st.rerun()

        with botao2:
            if st.button(
                "🗑️ Excluir serviço",
                use_container_width=True,
            ):
                st.session_state.id_exclusao = int(
                    id_selecionado
                )

                st.session_state.id_edicao = None

                st.rerun()

        # ----------------------------------------------------
        # EXCLUSÃO
        # ----------------------------------------------------

        if st.session_state.id_exclusao is not None:
            id_exclusao = int(
                st.session_state.id_exclusao
            )

            registro_exclusao = df[
                df["ID"] == id_exclusao
            ]

            if registro_exclusao.empty:
                st.error(
                    "O serviço selecionado não foi encontrado."
                )

            else:
                cliente_exclusao = (
                    registro_exclusao
                    .iloc[0]["Cliente"]
                )

                st.warning(
                    f"Você está prestes a excluir o serviço "
                    f"#{id_exclusao}, do cliente "
                    f"{cliente_exclusao}."
                )

                confirmar_exclusao = st.checkbox(
                    "Confirmo que desejo excluir este registro.",
                    key=f"confirmar_exclusao_{id_exclusao}",
                )

                confirmar1, confirmar2 = st.columns(2)

                with confirmar1:
                    if st.button(
                        "Confirmar exclusão",
                        type="primary",
                        disabled=not confirmar_exclusao,
                        use_container_width=True,
                    ):
                        df_atualizado = df[
                            df["ID"] != id_exclusao
                        ].copy()

                        df_atualizado = (
                            df_atualizado
                            .reset_index(drop=True)
                        )

                        if salvar_dados(df_atualizado):
                            st.session_state.df_servicos = (
                                df_atualizado
                            )

                            st.session_state.id_exclusao = None

                            st.success(
                                f"Serviço #{id_exclusao} excluído."
                            )

                            st.rerun()

                with confirmar2:
                    if st.button(
                        "Cancelar exclusão",
                        use_container_width=True,
                    ):
                        st.session_state.id_exclusao = None

                        st.rerun()

        # ----------------------------------------------------
        # EDIÇÃO
        # ----------------------------------------------------

        if st.session_state.id_edicao is not None:
            id_edicao = int(
                st.session_state.id_edicao
            )

            indices = df.index[
                df["ID"] == id_edicao
            ].tolist()

            if not indices:
                st.error(
                    "O serviço selecionado não foi encontrado."
                )

                st.session_state.id_edicao = None

            else:
                indice = indices[0]
                registro = df.loc[indice]

                data_registro = registro["Data"]

                if not isinstance(data_registro, date):
                    data_convertida = pd.to_datetime(
                        data_registro,
                        errors="coerce",
                    )

                    if pd.isna(data_convertida):
                        data_registro = date.today()
                    else:
                        data_registro = data_convertida.date()

                st.divider()

                st.subheader(
                    f"Editar serviço #{id_edicao}"
                )

                with st.form(
                    f"formulario_edicao_{id_edicao}"
                ):
                    edicao1, edicao2 = st.columns(2)

                    with edicao1:
                        editar_cliente = st.text_input(
                            "Cliente *",
                            value=str(
                                registro["Cliente"]
                            ),
                        )

                        editar_data = st.date_input(
                            "Data do serviço *",
                            value=data_registro,
                        )

                        editar_servico = st.text_area(
                            "Descrição do serviço",
                            value=str(
                                registro["Serviço"]
                            ),
                            height=120,
                        )

                        editar_observacoes = st.text_area(
                            "Observações",
                            value=str(
                                registro["Obs"]
                            ),
                            height=100,
                        )

                    with edicao2:
                        editar_valor = st.number_input(
                            "Valor cobrado (R$) *",
                            min_value=0.0,
                            value=float(
                                registro["Valor_Bruto"]
                            ),
                            step=50.0,
                            format="%.2f",
                        )

                        editar_materiais = st.number_input(
                            "Materiais (R$)",
                            min_value=0.0,
                            value=float(
                                registro["Materiais"]
                            ),
                            step=10.0,
                            format="%.2f",
                        )

                        editar_mao_obra = st.number_input(
                            "Mão de obra (R$)",
                            min_value=0.0,
                            value=float(
                                registro["Mão_de_Obra"]
                            ),
                            step=10.0,
                            format="%.2f",
                        )

                        editar_imposto = st.number_input(
                            "Imposto (%)",
                            min_value=0.0,
                            max_value=100.0,
                            value=float(
                                registro["Imposto_Perc"]
                            ),
                            step=0.1,
                            format="%.2f",
                        )

                    salvar1, salvar2 = st.columns(2)

                    with salvar1:
                        salvar_edicao = (
                            st.form_submit_button(
                                "💾 Salvar alterações",
                                use_container_width=True,
                            )
                        )

                    with salvar2:
                        cancelar_edicao = (
                            st.form_submit_button(
                                "Cancelar edição",
                                use_container_width=True,
                            )
                        )

                if cancelar_edicao:
                    st.session_state.id_edicao = None

                    st.rerun()

                if salvar_edicao:
                    editar_cliente = editar_cliente.strip()
                    editar_servico = editar_servico.strip()
                    editar_observacoes = (
                        editar_observacoes.strip()
                    )

                    erros_edicao = []

                    if not editar_cliente:
                        erros_edicao.append(
                            "Informe o nome do cliente."
                        )

                    if editar_valor <= 0:
                        erros_edicao.append(
                            "O valor deve ser maior que zero."
                        )

                    if erros_edicao:
                        for erro in erros_edicao:
                            st.error(erro)

                    else:
                        (
                            imposto_valor,
                            despesas_totais,
                            lucro_liquido,
                            margem,
                        ) = calcular_metricas(
                            editar_valor,
                            editar_materiais,
                            editar_mao_obra,
                            editar_imposto,
                        )

                        df.at[indice, "Data"] = editar_data
                        df.at[indice, "Cliente"] = editar_cliente
                        df.at[indice, "Serviço"] = editar_servico
                        df.at[indice, "Valor_Bruto"] = round(
                            editar_valor,
                            2,
                        )
                        df.at[indice, "Materiais"] = round(
                            editar_materiais,
                            2,
                        )
                        df.at[indice, "Mão_de_Obra"] = round(
                            editar_mao_obra,
                            2,
                        )
                        df.at[indice, "Imposto_Perc"] = round(
                            editar_imposto,
                            2,
                        )
                        df.at[indice, "Imposto_Valor"] = (
                            imposto_valor
                        )
                        df.at[indice, "Despesas_Totais"] = (
                            despesas_totais
                        )
                        df.at[indice, "Lucro_Líquido"] = (
                            lucro_liquido
                        )
                        df.at[indice, "Margem_%"] = margem
                        df.at[indice, "Obs"] = (
                            editar_observacoes
                        )

                        if salvar_dados(df):
                            st.session_state.df_servicos = df
                            st.session_state.id_edicao = None

                            st.success(
                                f"Serviço #{id_edicao} atualizado."
                            )

                            st.rerun()


# ============================================================
# RELATÓRIOS E EXPORTAÇÃO
# ============================================================

elif menu == "Relatórios e Exportação":
    st.title("📂 Relatórios e Exportação")

    st.caption(
        "Filtre os registros e exporte os dados para Excel ou CSV."
    )

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.info(
            "Não existem dados para exportar."
        )

    else:
        data_minima = min(df["Data"])
        data_maxima = max(df["Data"])

        periodo1, periodo2 = st.columns(2)

        with periodo1:
            data_inicial_exportacao = st.date_input(
                "Data inicial",
                value=data_minima,
                min_value=data_minima,
                max_value=data_maxima,
                key="exportacao_data_inicial",
            )

        with periodo2:
            data_final_exportacao = st.date_input(
                "Data final",
                value=data_maxima,
                min_value=data_minima,
                max_value=data_maxima,
                key="exportacao_data_final",
            )

        if data_inicial_exportacao > data_final_exportacao:
            st.error(
                "A data inicial não pode ser maior que a data final."
            )

            st.stop()

        df_exportacao = df[
            (df["Data"] >= data_inicial_exportacao)
            & (df["Data"] <= data_final_exportacao)
        ].copy()

        st.write(
            f"Registros encontrados: **{len(df_exportacao)}**"
        )

        if df_exportacao.empty:
            st.warning(
                "Nenhum registro foi encontrado no período."
            )

        else:
            faturamento_exportacao = float(
                df_exportacao["Valor_Bruto"].sum()
            )

            despesas_exportacao = float(
                df_exportacao["Despesas_Totais"].sum()
            )

            lucro_exportacao = float(
                df_exportacao["Lucro_Líquido"].sum()
            )

            resumo1, resumo2, resumo3 = st.columns(3)

            resumo1.metric(
                "Faturamento",
                formatar_moeda(
                    faturamento_exportacao
                ),
            )

            resumo2.metric(
                "Despesas",
                formatar_moeda(
                    despesas_exportacao
                ),
            )

            resumo3.metric(
                "Lucro líquido",
                formatar_moeda(
                    lucro_exportacao
                ),
            )

            st.dataframe(
                preparar_dataframe_exibicao(
                    df_exportacao
                ),
                use_container_width=True,
                hide_index=True,
            )

            try:
                arquivo_excel = gerar_arquivo_excel(
                    df_exportacao
                )

                arquivo_csv = (
                    df_exportacao
                    .to_csv(
                        index=False,
                        encoding="utf-8-sig",
                    )
                    .encode("utf-8-sig")
                )

                data_nome_arquivo = (
                    datetime.now()
                    .strftime("%Y%m%d_%H%M")
                )

                download1, download2 = st.columns(2)

                with download1:
                    st.download_button(
                        label="📥 Baixar relatório em Excel",
                        data=arquivo_excel,
                        file_name=(
                            "relatorio_financeiro_"
                            f"{data_nome_arquivo}.xlsx"
                        ),
                        mime=(
                            "application/vnd.openxmlformats-"
                            "officedocument.spreadsheetml.sheet"
                        ),
                        use_container_width=True,
                    )

                with download2:
                    st.download_button(
                        label="📥 Baixar relatório em CSV",
                        data=arquivo_csv,
                        file_name=(
                            "relatorio_financeiro_"
                            f"{data_nome_arquivo}.csv"
                        ),
                        mime="text/csv",
                        use_container_width=True,
                    )

            except Exception as erro:
                st.error(
                    f"Não foi possível gerar o relatório: {erro}"
                )

        # ----------------------------------------------------
        # LIMPEZA DO BANCO
        # ----------------------------------------------------

        st.divider()

        st.subheader("Zona de segurança")

        st.warning(
            "A ação abaixo remove permanentemente "
            "todos os serviços cadastrados."
        )

        if st.button(
            "Solicitar limpeza do banco de dados"
        ):
            st.session_state.confirmar_limpeza = True

            st.rerun()

        if st.session_state.confirmar_limpeza:
            texto_confirmacao = st.text_input(
                'Digite "APAGAR" para confirmar:',
                key="texto_confirmacao_limpeza",
            )

            limpar1, limpar2 = st.columns(2)

            with limpar1:
                if st.button(
                    "Excluir todos os dados",
                    type="primary",
                    disabled=(
                        texto_confirmacao
                        .strip()
                        .upper()
                        != "APAGAR"
                    ),
                    use_container_width=True,
                ):
                    try:
                        if os.path.exists(DB_FILE):
                            os.remove(DB_FILE)

                        st.session_state.df_servicos = (
                            criar_dataframe_vazio()
                        )

                        st.session_state.id_edicao = None
                        st.session_state.id_exclusao = None
                        st.session_state.confirmar_limpeza = False

                        st.success(
                            "Todos os registros foram excluídos."
                        )

                        st.rerun()

                    except Exception as erro:
                        st.error(
                            f"Não foi possível excluir os dados: {erro}"
                        )

            with limpar2:
                if st.button(
                    "Cancelar limpeza",
                    use_container_width=True,
                ):
                    st.session_state.confirmar_limpeza = False

                    st.rerun()
