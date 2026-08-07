import io
import os
from datetime import date, datetime

import pandas as pd
import plotly.express as px
import streamlit as st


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
# CONFIGURAÇÕES GERAIS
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


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def criar_dataframe_vazio():
    """
    Cria um DataFrame vazio com todas as colunas esperadas.
    """
    return pd.DataFrame(columns=COLUNAS)


def formatar_moeda(valor):
    """
    Formata números no padrão monetário brasileiro.
    Exemplo: 1234.56 -> R$ 1.234,56
    """
    try:
        valor_formatado = f"{float(valor):,.2f}"
        valor_formatado = (
            valor_formatado
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )
        return f"R$ {valor_formatado}"
    except (TypeError, ValueError):
        return "R$ 0,00"


def calcular_metricas(valor_bruto, materiais, mao_obra, imposto_percentual):
    """
    Calcula imposto, despesas, lucro e margem.
    """
    valor_bruto = float(valor_bruto)
    materiais = float(materiais)
    mao_obra = float(mao_obra)
    imposto_percentual = float(imposto_percentual)

    imposto_valor = valor_bruto * (imposto_percentual / 100)
    despesas_totais = materiais + mao_obra + imposto_valor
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
    """
    Carrega os dados do arquivo CSV e trata tipos, colunas e valores vazios.
    """
    if not os.path.exists(DB_FILE):
        return criar_dataframe_vazio()

    try:
        df = pd.read_csv(DB_FILE, encoding="utf-8-sig")

        if df.empty:
            return criar_dataframe_vazio()

        # Adiciona colunas ausentes, caso o CSV seja de uma versão anterior.
        for coluna in COLUNAS:
            if coluna not in df.columns:
                df[coluna] = None

        # Mantém apenas as colunas utilizadas pelo sistema.
        df = df[COLUNAS].copy()

        # Converte a coluna de data.
        df["Data"] = pd.to_datetime(
            df["Data"],
            errors="coerce",
            dayfirst=True,
        ).dt.date

        # Remove registros sem data válida.
        df = df.dropna(subset=["Data"])

        # Converte colunas numéricas.
        for coluna in COLUNAS_NUMERICAS:
            df[coluna] = pd.to_numeric(
                df[coluna],
                errors="coerce",
            ).fillna(0)

        # IDs devem ser inteiros.
        df["ID"] = df["ID"].astype(int)

        # Trata colunas de texto.
        for coluna in ["Cliente", "Serviço", "Obs"]:
            df[coluna] = df[coluna].fillna("").astype(str)

        return df.reset_index(drop=True)

    except pd.errors.EmptyDataError:
        return criar_dataframe_vazio()

    except Exception as erro:
        st.error(f"Não foi possível carregar o banco de dados: {erro}")
        return criar_dataframe_vazio()


def salvar_dados(df):
    """
    Salva o DataFrame no arquivo CSV.
    """
    try:
        df_salvar = df.copy()
        df_salvar = df_salvar[COLUNAS]

        df_salvar.to_csv(
            DB_FILE,
            index=False,
            encoding="utf-8-sig",
        )

        return True

    except Exception as erro:
        st.error(f"Não foi possível salvar os dados: {erro}")
        return False


def gerar_novo_id(df):
    """
    Gera um novo ID numérico sem repetir IDs existentes.
    """
    if df.empty:
        return 1

    ids = pd.to_numeric(df["ID"], errors="coerce").dropna()

    if ids.empty:
        return 1

    return int(ids.max()) + 1


def preparar_dataframe_exibicao(df):
    """
    Prepara uma cópia formatada do DataFrame para exibição.
    """
    df_exibicao = df.copy()

    if df_exibicao.empty:
        return df_exibicao

    df_exibicao["Data"] = pd.to_datetime(
        df_exibicao["Data"],
        errors="coerce",
    ).dt.strftime("%d/%m/%Y")

    colunas_monetarias = [
        "Valor_Bruto",
        "Materiais",
        "Mão_de_Obra",
        "Imposto_Valor",
        "Despesas_Totais",
        "Lucro_Líquido",
    ]

    for coluna in colunas_monetarias:
        df_exibicao[coluna] = df_exibicao[coluna].apply(formatar_moeda)

    df_exibicao["Imposto_Perc"] = df_exibicao["Imposto_Perc"].apply(
        lambda valor: f"{float(valor):.2f}%"
    )

    df_exibicao["Margem_%"] = df_exibicao["Margem_%"].apply(
        lambda valor: f"{float(valor):.2f}%"
    )

    return df_exibicao


def mostrar_resumo_calculo(valor_bruto, materiais, mao_obra, imposto):
    """
    Exibe uma simulação dos valores calculados.
    """
    imposto_valor, despesas, lucro, margem = calcular_metricas(
        valor_bruto,
        materiais,
        mao_obra,
        imposto,
    )

    st.markdown("#### Prévia do lançamento")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Imposto", formatar_moeda(imposto_valor))
    c2.metric("Despesas", formatar_moeda(despesas))
    c3.metric("Lucro líquido", formatar_moeda(lucro))
    c4.metric("Margem", f"{margem:.2f}%")

    if lucro < 0:
        st.warning("Este lançamento apresenta prejuízo.")
    elif margem < 10:
        st.info("A margem de lucro está abaixo de 10%.")


# ============================================================
# INICIALIZAÇÃO DO SESSION STATE
# ============================================================

if "df_servicos" not in st.session_state:
    st.session_state.df_servicos = carregar_dados()

if "id_edicao" not in st.session_state:
    st.session_state.id_edicao = None

if "confirmar_exclusao" not in st.session_state:
    st.session_state.confirmar_exclusao = False

if "confirmar_limpeza" not in st.session_state:
    st.session_state.confirmar_limpeza = False


# ============================================================
# BARRA LATERAL
# ============================================================

st.sidebar.title("📊 Menu de Gestão")

menu = st.sidebar.selectbox(
    "Ir para:",
    [
        "Dashboard Geral",
        "Lançar Novo Serviço",
        "Gerenciar/Editar Serviços",
        "Relatórios e Exportação",
    ],
)

st.sidebar.divider()

quantidade_registros = len(st.session_state.df_servicos)

st.sidebar.metric(
    label="Registros cadastrados",
    value=quantidade_registros,
)

if st.sidebar.button("🔄 Recarregar dados"):
    st.session_state.df_servicos = carregar_dados()
    st.session_state.id_edicao = None
    st.rerun()


# ============================================================
# TELA 1: DASHBOARD
# ============================================================

if menu == "Dashboard Geral":
    st.title("🚀 Painel de Indicadores")
    st.caption("Acompanhe o faturamento, despesas, impostos e resultados.")

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.info(
            "Nenhum dado cadastrado. Acesse a opção "
            "'Lançar Novo Serviço' para criar o primeiro registro."
        )

    else:
        # ----------------------------------------------------
        # Filtros do dashboard
        # ----------------------------------------------------

        st.subheader("Filtros")

        col_filtro1, col_filtro2, col_filtro3 = st.columns(3)

        data_minima = min(df["Data"])
        data_maxima = max(df["Data"])

        with col_filtro1:
            data_inicial = st.date_input(
                "Data inicial",
                value=data_minima,
                min_value=data_minima,
                max_value=data_maxima,
                key="dashboard_data_inicial",
            )

        with col_filtro2:
            data_final = st.date_input(
                "Data final",
                value=data_maxima,
                min_value=data_minima,
                max_value=data_maxima,
                key="dashboard_data_final",
            )

        with col_filtro3:
            clientes_disponiveis = sorted(
                cliente
                for cliente in df["Cliente"].dropna().unique().tolist()
                if cliente
            )

            cliente_selecionado = st.selectbox(
                "Cliente",
                options=["Todos"] + clientes_disponiveis,
            )

        if data_inicial > data_final:
            st.error("A data inicial não pode ser maior que a data final.")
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
            st.warning("Nenhum registro foi encontrado para os filtros selecionados.")
            st.stop()

        # ----------------------------------------------------
        # Métricas principais
        # ----------------------------------------------------

        faturamento_total = float(df_filtrado["Valor_Bruto"].sum())
        lucro_total = float(df_filtrado["Lucro_Líquido"].sum())
        despesas_totais = float(df_filtrado["Despesas_Totais"].sum())
        impostos_totais = float(df_filtrado["Imposto_Valor"].sum())

        margem_geral = (
            lucro_total / faturamento_total * 100
            if faturamento_total > 0
            else 0
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Faturamento total",
            formatar_moeda(faturamento_total),
        )

        c2.metric(
            "Lucro líquido",
            formatar_moeda(lucro_total),
            delta=f"{margem_geral:.2f}% de margem",
        )

        c3.metric(
            "Despesas totais",
            formatar_moeda(despesas_totais),
        )

        c4.metric(
            "Quantidade de serviços",
            len(df_filtrado),
        )

        st.divider()

        # ----------------------------------------------------
        # Gráficos
        # ----------------------------------------------------

        col_esquerda, col_direita = st.columns(2)

        with col_esquerda:
            st.subheader("Faturamento por período")

            df_evolucao = df_filtrado.copy()

            df_evolucao["Data"] = pd.to_datetime(
                df_evolucao["Data"]
            )

            df_evolucao = (
                df_evolucao
                .groupby("Data", as_index=False)
                .agg(
                    Faturamento=("Valor_Bruto", "sum"),
                    Lucro=("Lucro_Líquido", "sum"),
                )
                .sort_values("Data")
            )

            fig_faturamento = px.line(
                df_evolucao,
                x="Data",
                y=["Faturamento", "Lucro"],
                markers=True,
                labels={
                    "Data": "Data",
                    "value": "Valor em R$",
                    "variable": "Indicador",
                },
            )

            fig_faturamento.update_layout(
                legend_title_text="Indicador",
                hovermode="x unified",
            )

            st.plotly_chart(
                fig_faturamento,
                use_container_width=True,
            )

        with col_direita:
            st.subheader("Composição das despesas")

            composicao_despesas = pd.DataFrame(
                {
                    "Categoria": [
                        "Materiais",
                        "Mão de obra",
                        "Impostos",
                    ],
                    "Valor": [
                        float(df_filtrado["Materiais"].sum()),
                        float(df_filtrado["Mão_de_Obra"].sum()),
                        impostos_totais,
                    ],
                }
            )

            if composicao_despesas["Valor"].sum() > 0:
                fig_despesas = px.pie(
                    composicao_despesas,
                    names="Categoria",
                    values="Valor",
                    hole=0.4,
                )

                fig_despesas.update_traces(
                    textposition="inside",
                    textinfo="percent+label",
                )

                st.plotly_chart(
                    fig_despesas,
                    use_container_width=True,
                )
            else:
                st.info("Não existem despesas para exibir.")

        st.divider()

        col_resultado, col_clientes = st.columns(2)

        with col_resultado:
            st.subheader("Resultado por serviço")

            df_resultado = df_filtrado.copy()
            df_resultado["ID"] = df_resultado["ID"].astype(str)

            fig_resultado = px.bar(
                df_resultado,
                x="ID",
                y="Lucro_Líquido",
                color="Lucro_Líquido",
                color_continuous_scale="RdYlGn",
                labels={
                    "ID": "ID do serviço",
                    "Lucro_Líquido": "Lucro líquido",
                },
            )

            st.plotly_chart(
                fig_resultado,
                use_container_width=True,
            )

        with col_clientes:
            st.subheader("Faturamento por cliente")

            df_clientes = (
                df_filtrado
                .groupby("Cliente", as_index=False)["Valor_Bruto"]
                .sum()
                .sort_values("Valor_Bruto", ascending=False)
            )

            fig_clientes = px.bar(
                df_clientes,
                x="Cliente",
                y="Valor_Bruto",
                labels={
                    "Cliente": "Cliente",
                    "Valor_Bruto": "Faturamento",
                },
            )

            st.plotly_chart(
                fig_clientes,
                use_container_width=True,
            )

        st.divider()

        st.subheader("Registros recentes")

        df_recentes = (
            df_filtrado
            .sort_values(["Data", "ID"], ascending=[False, False])
            .head(10)
        )

        st.dataframe(
            preparar_dataframe_exibicao(df_recentes),
            use_container_width=True,
            hide_index=True,
        )


# ============================================================
# TELA 2: CADASTRO
# ============================================================

elif menu == "Lançar Novo Serviço":
    st.title("📝 Registrar Novo Serviço")
    st.caption("Cadastre os valores cobrados, custos e impostos do serviço.")

    with st.form("form_cadastro", clear_on_submit=True):
        col1, col2 = st.columns(2)

        with col1:
            cliente = st.text_input(
                "Nome do cliente *",
                placeholder="Digite o nome do cliente",
            )

            data_servico = st.date_input(
                "Data do serviço *",
                value=date.today(),
            )

            descricao_servico = st.text_area(
                "Descrição detalhada do serviço",
                placeholder="Descreva o serviço realizado",
                height=120,
            )

            observacoes = st.text_area(
                "Observações adicionais",
                placeholder="Informações complementares",
                height=100,
            )

        with col2:
            valor_bruto = st.number_input(
                "Valor cobrado (R$) *",
                min_value=0.0,
                value=0.0,
                step=50.0,
                format="%.2f",
            )

            imposto_percentual = st.number_input(
                "Alíquota de imposto (%)",
                min_value=0.0,
                max_value=100.0,
                value=6.0,
                step=0.1,
                format="%.2f",
            )

            custo_materiais = st.number_input(
                "Custo de materiais (R$)",
                min_value=0.0,
                value=0.0,
                step=10.0,
                format="%.2f",
            )

            custo_mao_obra = st.number_input(
                "Custo de mão de obra (R$)",
                min_value=0.0,
                value=0.0,
                step=10.0,
                format="%.2f",
            )

        salvar_cadastro = st.form_submit_button(
            "✅ Finalizar lançamento",
            use_container_width=True,
        )

    if salvar_cadastro:
        cliente = cliente.strip()
        descricao_servico = descricao_servico.strip()
        observacoes = observacoes.strip()

        erros = []

        if not cliente:
            erros.append("Informe o nome do cliente.")

        if valor_bruto <= 0:
            erros.append("O valor cobrado deve ser maior que zero.")

        if erros:
            for erro in erros:
                st.error(erro)

        else:
            imposto_valor, despesas, lucro, margem = calcular_metricas(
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
                        "Valor_Bruto": round(valor_bruto, 2),
                        "Materiais": round(custo_materiais, 2),
                        "Mão_de_Obra": round(custo_mao_obra, 2),
                        "Imposto_Perc": round(imposto_percentual, 2),
                        "Imposto_Valor": imposto_valor,
                        "Despesas_Totais": despesas,
                        "Lucro_Líquido": lucro,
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

                mostrar_resumo_calculo(
                    valor_bruto,
                    custo_materiais,
                    custo_mao_obra,
                    imposto_percentual,
                )


# ============================================================
# TELA 3: GERENCIAMENTO E EDIÇÃO
# ============================================================

elif menu == "Gerenciar/Editar Serviços":
    st.title("📋 Histórico e Edição")
    st.caption("Pesquise, edite ou exclua serviços cadastrados.")

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.warning("Nenhum registro encontrado.")

    else:
        # ----------------------------------------------------
        # Pesquisa
        # ----------------------------------------------------

        busca = st.text_input(
            "Pesquisar",
            placeholder="Digite o cliente, serviço, observação ou ID",
        ).strip()

        if busca:
            mascara = (
                df["Cliente"]
                .fillna("")
                .astype(str)
                .str.contains(busca, case=False, na=False, regex=False)
                |
                df["Serviço"]
                .fillna("")
                .astype(str)
                .str.contains(busca, case=False, na=False, regex=False)
                |
                df["Obs"]
                .fillna("")
                .astype(str)
                .str.contains(busca, case=False, na=False, regex=False)
                |
                df["ID"]
                .astype(str)
                .str.contains(busca, case=False, na=False, regex=False)
            )

            df_filtrado = df[mascara].copy()

        else:
            df_filtrado = df.copy()

        df_filtrado = df_filtrado.sort_values(
            ["Data", "ID"],
            ascending=[False, False],
        )

        st.write(f"Registros encontrados: **{len(df_filtrado)}**")

        st.dataframe(
            preparar_dataframe_exibicao(df_filtrado),
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        # ----------------------------------------------------
        # Seleção do registro
        # ----------------------------------------------------

        st.subheader("Selecionar registro")

        ids_disponiveis = sorted(
            df["ID"].astype(int).tolist()
        )

        id_selecionado = st.selectbox(
            "Selecione o ID",
            options=ids_disponiveis,
            format_func=lambda valor: f"Serviço #{valor}",
        )

        col_editar, col_excluir = st.columns(2)

        with col_editar:
            if st.button(
                "✏️ Carregar para edição",
                use_container_width=True,
            ):
                st.session_state.id_edicao = int(id_selecionado)
                st.session_state.confirmar_exclusao = False
                st.rerun()

        with col_excluir:
            if st.button(
                "🗑️ Excluir registro",
                use_container_width=True,
            ):
                st.session_state.confirmar_exclusao = True
                st.session_state.id_edicao = None

        # ----------------------------------------------------
        # Confirmação de exclusão
        # ----------------------------------------------------

        if st.session_state.confirmar_exclusao:
            registro_excluir = df[
                df["ID"] == int(id_selecionado)
            ]

            if registro_excluir.empty:
                st.error("O registro selecionado não foi encontrado.")

            else:
                cliente_excluir = registro_excluir.iloc[0]["Cliente"]

                st.warning(
                    f"Você está prestes a excluir o serviço "
                    f"#{id_selecionado}, do cliente "
                    f"{cliente_excluir}. Essa ação não pode ser desfeita."
                )

                confirmar = st.checkbox(
                    "Confirmo que desejo excluir permanentemente este registro.",
                    key="checkbox_confirmar_exclusao",
                )

                col_confirmar, col_cancelar = st.columns(2)

                with col_confirmar:
                    if st.button(
                        "Confirmar exclusão",
                        type="primary",
                        disabled=not confirmar,
                        use_container_width=True,
                    ):
                        df_atualizado = df[
                            df["ID"] != int(id_selecionado)
                        ].copy()

                        if salvar_dados(df_atualizado):
                            st.session_state.df_servicos = (
                                df_atualizado.reset_index(drop=True)
                            )
                            st.session_state.confirmar_exclusao = False
                            st.session_state.id_edicao = None

                            st.success(
                                f"Registro #{id_selecionado} excluído."
                            )

                            st.rerun()

                with col_cancelar:
                    if st.button(
                        "Cancelar exclusão",
                        use_container_width=True,
                    ):
                        st.session_state.confirmar_exclusao = False
                        st.rerun()

        # ----------------------------------------------------
        # Formulário de edição
        # ----------------------------------------------------

        if st.session_state.id_edicao is not None:
            id_edicao = int(st.session_state.id_edicao)

            indices = df.index[
                df["ID"] == id_edicao
            ].tolist()

            if not indices:
                st.error("O registro selecionado não foi encontrado.")
                st.session_state.id_edicao = None

            else:
                indice = indices[0]
                registro = df.loc[indice]

                st.divider()
                st.subheader(f"Editando serviço #{id_edicao}")

                data_registro = registro["Data"]

                if not isinstance(data_registro, date):
                    data_registro = pd.to_datetime(
                        data_registro,
                        errors="coerce",
                    )

                    if pd.isna(data_registro):
                        data_registro = date.today()
                    else:
                        data_registro = data_registro.date()

                with st.form("form_edicao"):
                    col1, col2 = st.columns(2)

                    with col1:
                        editar_cliente = st.text_input(
                            "Cliente *",
                            value=str(registro["Cliente"]),
                        )

                        editar_data = st.date_input(
                            "Data do serviço *",
                            value=data_registro,
                        )

                        editar_servico = st.text_area(
                            "Descrição detalhada",
                            value=str(registro["Serviço"]),
                            height=120,
                        )

                        editar_observacao = st.text_area(
                            "Observações",
                            value=str(registro["Obs"]),
                            height=100,
                        )

                    with col2:
                        editar_valor = st.number_input(
                            "Valor bruto (R$) *",
                            min_value=0.0,
                            value=float(registro["Valor_Bruto"]),
                            step=50.0,
                            format="%.2f",
                        )

                        editar_materiais = st.number_input(
                            "Materiais (R$)",
                            min_value=0.0,
                            value=float(registro["Materiais"]),
                            step=10.0,
                            format="%.2f",
                        )

                        editar_mao_obra = st.number_input(
                            "Mão de obra (R$)",
                            min_value=0.0,
                            value=float(registro["Mão_de_Obra"]),
                            step=10.0,
                            format="%.2f",
                        )

                        editar_imposto = st.number_input(
                            "Imposto (%)",
                            min_value=0.0,
                            max_value=100.0,
                            value=float(registro["Imposto_Perc"]),
                            step=0.1,
                            format="%.2f",
                        )

                    col_salvar, col_cancelar = st.columns(2)

                    with col_salvar:
                        salvar_edicao = st.form_submit_button(
                            "💾 Salvar alterações",
                            use_container_width=True,
                        )

                    with col_cancelar:
                        cancelar_edicao = st.form_submit_button(
                            "Cancelar edição",
                            use_container_width=True,
                        )

                if cancelar_edicao:
                    st.session_state.id_edicao = None
                    st.rerun()

                if salvar_edicao:
                    editar_cliente = editar_cliente.strip()
                    editar_servico = editar_servico.strip()
                    editar_observacao = editar_observacao.strip()

                    erros_edicao = []

                    if not editar_cliente:
                        erros_edicao.append(
                            "Informe o nome do cliente."
                        )

                    if editar_valor <= 0:
                        erros_edicao.append(
                            "O valor bruto deve ser maior que zero."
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
                            editar_valor, 2
                        )
                        df.at[indice, "Materiais"] = round(
                            editar_materiais, 2
                        )
                        df.at[indice, "Mão_de_Obra"] = round(
                            editar_mao_obra, 2
                        )
                        df.at[indice, "Imposto_Perc"] = round(
                            editar_imposto, 2
                        )
                        df.at[indice, "Imposto_Valor"] = imposto_valor
                        df.at[indice, "Despesas_Totais"] = despesas_totais
                        df.at[indice, "Lucro_Líquido"] = lucro_liquido
                        df.at[indice, "Margem_%"] = margem
                        df.at[indice, "Obs"] = editar_observacao

                        if salvar_dados(df):
                            st.session_state.df_servicos = df
                            st.session_state.id_edicao = None

                            st.success(
                                f"Registro #{id_edicao} atualizado."
                            )

                            st.rerun()


# ============================================================
# TELA 4: RELATÓRIOS E EXPORTAÇÃO
# ============================================================

elif menu == "Relatórios e Exportação":
    st.title("📂 Relatórios e Exportação")
    st.caption("Filtre os registros e exporte o relatório para Excel ou CSV.")

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.info("Não existem dados para exportar.")

    else:
        data_minima = min(df["Data"])
        data_maxima = max(df["Data"])

        col1, col2 = st.columns(2)

        with col1:
            data_inicial_exportacao = st.date_input(
                "De:",
                value=data_minima,
                min_value=data_minima,
                max_value=data_maxima,
                key="exportacao_data_inicial",
            )

        with col2:
            data_final_exportacao = st.date_input(
                "Até:",
                value=data_maxima,
                min_value=data_minima,
                max_value=data_maxima,
                key="exportacao_data_final",
            )

        if data_inicial_exportacao > data_final_exportacao:
            st.error("A data inicial não pode ser maior que a data final.")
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
                "Nenhum registro foi encontrado no período selecionado."
            )

        else:
            faturamento_exportacao = float(
                df_exportacao["Valor_Bruto"].sum()
            )

            lucro_exportacao = float(
                df_exportacao["Lucro_Líquido"].sum()
            )

            despesas_exportacao = float(
                df_exportacao["Despesas_Totais"].sum()
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Faturamento",
                formatar_moeda(faturamento_exportacao),
            )

            c2.metric(
                "Despesas",
                formatar_moeda(despesas_exportacao),
            )

            c3.metric(
                "Lucro líquido",
                formatar_moeda(lucro_exportacao),
            )

            st.dataframe(
                preparar_dataframe_exibicao(df_exportacao),
                use_container_width=True,
                hide_index=True,
            )

            # ------------------------------------------------
            # Preparação do Excel
            # ------------------------------------------------

            df_excel = df_exportacao.copy()

            df_excel["Data"] = pd.to_datetime(
                df_excel["Data"],
                errors="coerce",
            )

            arquivo_excel = io.BytesIO()

            with pd.ExcelWriter(
                arquivo_excel,
                engine="xlsxwriter",
                datetime_format="dd/mm/yyyy",
            ) as writer:
                df_excel.to_excel(
                    writer,
                    index=False,
                    sheet_name="Serviços",
                )

                workbook = writer.book
                worksheet = writer.sheets["Serviços"]

                formato_cabecalho = workbook.add_format(
                    {
                        "bold": True,
                        "font_color": "white",
                        "bg_color": "#1F4E78",
                        "border": 1,
                        "align": "center",
                    }
                )

                formato_moeda = workbook.add_format(
                    {
                        "num_format": 'R$ #,##0.00',
                    }
                )

                formato_percentual = workbook.add_format(
                    {
                        "num_format": '0.00"%"',
                    }
                )

                formato_data = workbook.add_format(
                    {
                        "num_format": "dd/mm/yyyy",
                    }
                )

                for numero_coluna, nome_coluna in enumerate(df_excel.columns):
                    worksheet.write(
                        0,
                        numero_coluna,
                        nome_coluna,
                        formato_cabecalho,
                    )

                worksheet.freeze_panes(1, 0)
                worksheet.autofilter(
                    0,
                    0,
                    len(df_excel),
                    len(df_excel.columns) - 1,
                )

                worksheet.set_column("A:A", 8)
                worksheet.set_column("B:B", 13, formato_data)
                worksheet.set_column("C:C", 25)
                worksheet.set_column("D:D", 40)
                worksheet.set_column("E:G", 18, formato_moeda)
                worksheet.set_column("H:H", 15, formato_percentual)
                worksheet.set_column("I:K", 18, formato_moeda)
                worksheet.set_column("L:L", 15, formato_percentual)
                worksheet.set_column("M:M", 35)

            arquivo_excel.seek(0)

            # ------------------------------------------------
            # Preparação do CSV
            # ------------------------------------------------

            arquivo_csv = df_exportacao.to_csv(
                index=False,
                encoding="utf-8-sig",
            ).encode("utf-8-sig")

            nome_data = datetime.now().strftime("%Y%m%d_%H%M")

            col_excel, col_csv = st.columns(2)

            with col_excel:
                st.download_button(
                    label="📥 Baixar relatório em Excel",
                    data=arquivo_excel.getvalue(),
                    file_name=(
                        f"relatorio_financeiro_{nome_data}.xlsx"
                    ),
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                    use_container_width=True,
                )

            with col_csv:
                st.download_button(
                    label="📥 Baixar relatório em CSV",
                    data=arquivo_csv,
                    file_name=(
                        f"relatorio_financeiro_{nome_data}.csv"
                    ),
                    mime="text/csv",
                    use_container_width=True,
                )

        # ----------------------------------------------------
        # Limpeza do banco de dados
        # ----------------------------------------------------

        st.divider()
        st.subheader("Zona de segurança")

        st.warning(
            "A limpeza do banco de dados remove permanentemente "
            "todos os serviços cadastrados."
        )

        if st.button("Solicitar limpeza do banco de dados"):
            st.session_state.confirmar_limpeza = True

        if st.session_state.confirmar_limpeza:
            confirmacao_texto = st.text_input(
                'Digite "APAGAR" para confirmar:',
                key="confirmacao_limpeza_texto",
            )

            col_confirmar, col_cancelar = st.columns(2)

            with col_confirmar:
                if st.button(
                    "Excluir todos os dados",
                    type="primary",
                    disabled=confirmacao_texto.strip().upper() != "APAGAR",
                    use_container_width=True,
                ):
                    try:
                        if os.path.exists(DB_FILE):
                            os.remove(DB_FILE)

                        st.session_state.df_servicos = (
                            criar_dataframe_vazio()
                        )
                        st.session_state.confirmar_limpeza = False
                        st.session_state.id_edicao = None

                        st.success(
                            "Todos os registros foram removidos."
                        )

                        st.rerun()

                    except Exception as erro:
                        st.error(
                            f"Não foi possível limpar os dados: {erro}"
                        )

            with col_cancelar:
                if st.button(
                    "Cancelar limpeza",
                    use_container_width=True,
                ):
                    st.session_state.confirmar_limpeza = False
                    st.rerun()
