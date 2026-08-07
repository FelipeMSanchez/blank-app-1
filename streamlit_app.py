import io
import os
from datetime import date, datetime

import pandas as pd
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
    "Servico",
    "Valor_Bruto",
    "Materiais",
    "Mao_de_Obra",
    "Imposto_Perc",
    "Imposto_Valor",
    "Despesas_Totais",
    "Lucro_Liquido",
    "Margem_Perc",
    "Observacoes",
]

COLUNAS_NUMERICAS = [
    "ID",
    "Valor_Bruto",
    "Materiais",
    "Mao_de_Obra",
    "Imposto_Perc",
    "Imposto_Valor",
    "Despesas_Totais",
    "Lucro_Liquido",
    "Margem_Perc",
]


# ============================================================
# FUNÇÕES
# ============================================================

def criar_dataframe_vazio():
    """Cria uma tabela vazia com todas as colunas necessárias."""
    return pd.DataFrame(columns=COLUNAS)


def formatar_moeda(valor):
    """Formata um valor no padrão monetário brasileiro."""
    try:
        texto = f"{float(valor):,.2f}"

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

    imposto_valor = (
        valor_bruto * imposto_percentual / 100
    )

    despesas_totais = (
        materiais
        + mao_obra
        + imposto_valor
    )

    lucro_liquido = (
        valor_bruto - despesas_totais
    )

    if valor_bruto > 0:
        margem = (
            lucro_liquido / valor_bruto
        ) * 100
    else:
        margem = 0

    return (
        round(imposto_valor, 2),
        round(despesas_totais, 2),
        round(lucro_liquido, 2),
        round(margem, 2),
    )


def carregar_dados():
    """Carrega e prepara os dados armazenados no CSV."""
    if not os.path.exists(DB_FILE):
        return criar_dataframe_vazio()

    try:
        df = pd.read_csv(
            DB_FILE,
            encoding="utf-8-sig",
        )

        if df.empty:
            return criar_dataframe_vazio()

        # Compatibilidade com arquivos criados
        # por versões anteriores do aplicativo.
        nomes_antigos = {
            "Serviço": "Servico",
            "Mão_de_Obra": "Mao_de_Obra",
            "Lucro_Líquido": "Lucro_Liquido",
            "Margem_%": "Margem_Perc",
            "Obs": "Observacoes",
        }

        df = df.rename(
            columns=nomes_antigos
        )

        # Cria colunas que estejam faltando.
        for coluna in COLUNAS:
            if coluna not in df.columns:
                if coluna in [
                    "Cliente",
                    "Servico",
                    "Observacoes",
                ]:
                    df[coluna] = ""
                else:
                    df[coluna] = 0

        df = df[COLUNAS].copy()

        # Converte datas.
        df["Data"] = pd.to_datetime(
            df["Data"],
            errors="coerce",
        ).dt.date

        # Remove registros com data inválida.
        df = df.dropna(
            subset=["Data"]
        ).copy()

        # Converte colunas numéricas.
        for coluna in COLUNAS_NUMERICAS:
            df[coluna] = pd.to_numeric(
                df[coluna],
                errors="coerce",
            ).fillna(0)

        df["ID"] = df["ID"].astype(int)

        # Converte campos de texto.
        for coluna in [
            "Cliente",
            "Servico",
            "Observacoes",
        ]:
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
            f"Erro ao carregar os dados: {erro}"
        )

        return criar_dataframe_vazio()


def salvar_dados(df):
    """Salva os dados no arquivo CSV."""
    try:
        df_salvar = df.copy()

        for coluna in COLUNAS:
            if coluna not in df_salvar.columns:
                df_salvar[coluna] = ""

        df_salvar = df_salvar[COLUNAS]

        df_salvar.to_csv(
            DB_FILE,
            index=False,
            encoding="utf-8-sig",
        )

        return True

    except Exception as erro:
        st.error(
            f"Erro ao salvar os dados: {erro}"
        )

        return False


def gerar_novo_id(df):
    """Gera um novo ID sequencial."""
    if df.empty:
        return 1

    ids = pd.to_numeric(
        df["ID"],
        errors="coerce",
    ).dropna()

    if ids.empty:
        return 1

    return int(ids.max()) + 1


def preparar_exibicao(df):
    """Prepara os registros para exibição no Streamlit."""
    exibicao = df.copy()

    if exibicao.empty:
        return exibicao

    exibicao["Data"] = pd.to_datetime(
        exibicao["Data"],
        errors="coerce",
    ).dt.strftime("%d/%m/%Y")

    colunas_monetarias = [
        "Valor_Bruto",
        "Materiais",
        "Mao_de_Obra",
        "Imposto_Valor",
        "Despesas_Totais",
        "Lucro_Liquido",
    ]

    for coluna in colunas_monetarias:
        exibicao[coluna] = (
            exibicao[coluna]
            .apply(formatar_moeda)
        )

    exibicao["Imposto_Perc"] = (
        exibicao["Imposto_Perc"]
        .apply(
            lambda valor: f"{float(valor):.2f}%"
        )
    )

    exibicao["Margem_Perc"] = (
        exibicao["Margem_Perc"]
        .apply(
            lambda valor: f"{float(valor):.2f}%"
        )
    )

    exibicao = exibicao.rename(
        columns={
            "Servico": "Serviço",
            "Valor_Bruto": "Valor Bruto",
            "Mao_de_Obra": "Mão de Obra",
            "Imposto_Perc": "Imposto %",
            "Imposto_Valor": "Valor do Imposto",
            "Despesas_Totais": "Despesas Totais",
            "Lucro_Liquido": "Lucro Líquido",
            "Margem_Perc": "Margem %",
            "Observacoes": "Observações",
        }
    )

    return exibicao


def gerar_excel(df):
    """Gera o relatório Excel utilizando openpyxl."""
    arquivo = io.BytesIO()

    df_excel = df.copy()

    df_excel["Data"] = pd.to_datetime(
        df_excel["Data"],
        errors="coerce",
    )

    df_excel = df_excel.rename(
        columns={
            "Servico": "Serviço",
            "Valor_Bruto": "Valor Bruto",
            "Mao_de_Obra": "Mão de Obra",
            "Imposto_Perc": "Imposto %",
            "Imposto_Valor": "Valor do Imposto",
            "Despesas_Totais": "Despesas Totais",
            "Lucro_Liquido": "Lucro Líquido",
            "Margem_Perc": "Margem %",
            "Observacoes": "Observações",
        }
    )

    with pd.ExcelWriter(
        arquivo,
        engine="openpyxl",
        datetime_format="DD/MM/YYYY",
    ) as writer:
        df_excel.to_excel(
            writer,
            index=False,
            sheet_name="Serviços",
        )

        planilha = writer.sheets["Serviços"]

        # Congela o cabeçalho.
        planilha.freeze_panes = "A2"

        # Ativa os filtros.
        planilha.auto_filter.ref = (
            planilha.dimensions
        )

        # Ajusta automaticamente a largura.
        for coluna in planilha.columns:
            letra_coluna = (
                coluna[0].column_letter
            )

            maior_tamanho = 0

            for celula in coluna:
                valor = celula.value

                if valor is None:
                    tamanho = 0
                else:
                    tamanho = len(str(valor))

                maior_tamanho = max(
                    maior_tamanho,
                    tamanho,
                )

            largura = min(
                max(maior_tamanho + 2, 12),
                45,
            )

            planilha.column_dimensions[
                letra_coluna
            ].width = largura

        # Formatação da coluna de data.
        for celula in planilha["B"][1:]:
            celula.number_format = "DD/MM/YYYY"

        # Formatação monetária.
        for letra_coluna in [
            "E",
            "F",
            "G",
            "I",
            "J",
            "K",
        ]:
            for celula in planilha[letra_coluna][1:]:
                celula.number_format = (
                    '"R$" #,##0.00'
                )

        # Imposto e margem são armazenados de 0 a 100.
        for letra_coluna in ["H", "L"]:
            for celula in planilha[letra_coluna][1:]:
                celula.number_format = '0.00"%"'

    arquivo.seek(0)

    return arquivo.getvalue()


# ============================================================
# ESTADO DA APLICAÇÃO
# ============================================================

if "df_servicos" not in st.session_state:
    st.session_state.df_servicos = (
        carregar_dados()
    )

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
    st.session_state.df_servicos = (
        carregar_dados()
    )

    st.session_state.id_edicao = None
    st.session_state.id_exclusao = None

    st.rerun()


# ============================================================
# DASHBOARD
# ============================================================

if menu == "Dashboard Geral":
    st.title("🚀 Painel de Indicadores")

    st.caption(
        "Acompanhe o faturamento, as despesas "
        "e o lucro dos serviços realizados."
    )

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.info(
            "Nenhum serviço foi cadastrado."
        )

    else:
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
                for cliente in (
                    df["Cliente"]
                    .dropna()
                    .unique()
                    .tolist()
                )
                if cliente
            )

            cliente_selecionado = st.selectbox(
                "Cliente",
                ["Todos"] + clientes,
            )

        if data_inicial > data_final:
            st.error(
                "A data inicial não pode ser "
                "maior que a data final."
            )

            st.stop()

        df_filtrado = df[
            (df["Data"] >= data_inicial)
            & (df["Data"] <= data_final)
        ].copy()

        if cliente_selecionado != "Todos":
            df_filtrado = df_filtrado[
                df_filtrado["Cliente"]
                == cliente_selecionado
            ].copy()

        if df_filtrado.empty:
            st.warning(
                "Nenhum registro encontrado "
                "para os filtros selecionados."
            )

            st.stop()

        faturamento = float(
            df_filtrado["Valor_Bruto"].sum()
        )

        despesas = float(
            df_filtrado["Despesas_Totais"].sum()
        )

        lucro = float(
            df_filtrado["Lucro_Liquido"].sum()
        )

        impostos = float(
            df_filtrado["Imposto_Valor"].sum()
        )

        if faturamento > 0:
            margem = (
                lucro / faturamento
            ) * 100
        else:
            margem = 0

        metrica1, metrica2, metrica3, metrica4 = (
            st.columns(4)
        )

        metrica1.metric(
            "Faturamento",
            formatar_moeda(faturamento),
        )

        metrica2.metric(
            "Lucro líquido",
            formatar_moeda(lucro),
            delta=f"{margem:.2f}% de margem",
        )

        metrica3.metric(
            "Despesas",
            formatar_moeda(despesas),
        )

        metrica4.metric(
            "Serviços",
            len(df_filtrado),
        )

        st.divider()

        grafico1, grafico2 = st.columns(2)

        with grafico1:
            st.subheader(
                "Faturamento por período"
            )

            evolucao = df_filtrado.copy()

            evolucao["Data"] = pd.to_datetime(
                evolucao["Data"],
                errors="coerce",
            )

            evolucao = (
                evolucao
                .dropna(subset=["Data"])
                .groupby("Data")
                .agg(
                    Faturamento=(
                        "Valor_Bruto",
                        "sum",
                    ),
                    Lucro=(
                        "Lucro_Liquido",
                        "sum",
                    ),
                )
                .sort_index()
            )

            if evolucao.empty:
                st.info(
                    "Não existem dados para o gráfico."
                )
            else:
                st.line_chart(
                    evolucao,
                    use_container_width=True,
                )

        with grafico2:
            st.subheader(
                "Composição das despesas"
            )

            custos = pd.DataFrame(
                {
                    "Categoria": [
                        "Materiais",
                        "Mão de obra",
                        "Impostos",
                    ],
                    "Valor": [
                        float(
                            df_filtrado[
                                "Materiais"
                            ].sum()
                        ),
                        float(
                            df_filtrado[
                                "Mao_de_Obra"
                            ].sum()
                        ),
                        impostos,
                    ],
                }
            )

            custos = custos.set_index(
                "Categoria"
            )

            if custos["Valor"].sum() > 0:
                st.bar_chart(
                    custos,
                    use_container_width=True,
                )
            else:
                st.info(
                    "Não existem despesas "
                    "para o gráfico."
                )

        st.divider()

        grafico3, grafico4 = st.columns(2)

        with grafico3:
            st.subheader(
                "Lucro por serviço"
            )

            lucro_servico = df_filtrado[
                [
                    "ID",
                    "Lucro_Liquido",
                ]
            ].copy()

            lucro_servico["Serviço"] = (
                "#"
                + lucro_servico["ID"]
                .astype(str)
            )

            lucro_servico = (
                lucro_servico
                .set_index("Serviço")[
                    ["Lucro_Liquido"]
                ]
            )

            st.bar_chart(
                lucro_servico,
                use_container_width=True,
            )

        with grafico4:
            st.subheader(
                "Faturamento por cliente"
            )

            por_cliente = (
                df_filtrado
                .groupby("Cliente")[
                    ["Valor_Bruto"]
                ]
                .sum()
                .sort_values(
                    "Valor_Bruto",
                    ascending=False,
                )
            )

            st.bar_chart(
                por_cliente,
                use_container_width=True,
            )

        st.divider()

        st.subheader(
            "Registros recentes"
        )

        registros_recentes = (
            df_filtrado
            .sort_values(
                ["Data", "ID"],
                ascending=[False, False],
            )
            .head(10)
        )

        st.dataframe(
            preparar_exibicao(
                registros_recentes
            ),
            use_container_width=True,
            hide_index=True,
        )


# ============================================================
# LANÇAR NOVO SERVIÇO
# ============================================================

elif menu == "Lançar Novo Serviço":
    st.title("📝 Registrar Novo Serviço")

    with st.form(
        "formulario_novo_servico",
        clear_on_submit=True,
    ):
        coluna1, coluna2 = st.columns(2)

        with coluna1:
            cliente = st.text_input(
                "Nome do cliente *"
            )

            data_servico = st.date_input(
                "Data do serviço *",
                value=date.today(),
            )

            servico = st.text_area(
                "Descrição do serviço"
            )

            observacoes = st.text_area(
                "Observações"
            )

        with coluna2:
            valor_bruto = st.number_input(
                "Valor cobrado (R$) *",
                min_value=0.0,
                value=0.0,
                step=50.0,
                format="%.2f",
            )

            imposto = st.number_input(
                "Imposto (%)",
                min_value=0.0,
                max_value=100.0,
                value=6.0,
                step=0.1,
                format="%.2f",
            )

            materiais = st.number_input(
                "Materiais (R$)",
                min_value=0.0,
                value=0.0,
                step=10.0,
                format="%.2f",
            )

            mao_obra = st.number_input(
                "Mão de obra (R$)",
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
        servico = servico.strip()
        observacoes = observacoes.strip()

        if not cliente:
            st.error(
                "Informe o nome do cliente."
            )

        elif valor_bruto <= 0:
            st.error(
                "O valor cobrado deve ser "
                "maior que zero."
            )

        else:
            (
                imposto_valor,
                despesas_totais,
                lucro_liquido,
                margem,
            ) = calcular_metricas(
                valor_bruto,
                materiais,
                mao_obra,
                imposto,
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
                        "Servico": servico,
                        "Valor_Bruto": round(
                            valor_bruto,
                            2,
                        ),
                        "Materiais": round(
                            materiais,
                            2,
                        ),
                        "Mao_de_Obra": round(
                            mao_obra,
                            2,
                        ),
                        "Imposto_Perc": round(
                            imposto,
                            2,
                        ),
                        "Imposto_Valor": imposto_valor,
                        "Despesas_Totais": despesas_totais,
                        "Lucro_Liquido": lucro_liquido,
                        "Margem_Perc": margem,
                        "Observacoes": observacoes,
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
                st.session_state.df_servicos = (
                    df_atualizado
                )

                st.success(
                    f"Serviço #{novo_id} "
                    "cadastrado com sucesso."
                )

                resultado1, resultado2, resultado3, resultado4 = (
                    st.columns(4)
                )

                resultado1.metric(
                    "Imposto",
                    formatar_moeda(
                        imposto_valor
                    ),
                )

                resultado2.metric(
                    "Despesas",
                    formatar_moeda(
                        despesas_totais
                    ),
                )

                resultado3.metric(
                    "Lucro",
                    formatar_moeda(
                        lucro_liquido
                    ),
                )

                resultado4.metric(
                    "Margem",
                    f"{margem:.2f}%",
                )

                if lucro_liquido < 0:
                    st.warning(
                        "Este serviço apresentou prejuízo."
                    )


# ============================================================
# GERENCIAR SERVIÇOS
# ============================================================

elif menu == "Gerenciar Serviços":
    st.title("📋 Gerenciar Serviços")

    df = st.session_state.df_servicos.copy()

    if df.empty:
        st.warning(
            "Nenhum serviço cadastrado."
        )

    else:
        busca = st.text_input(
            "Pesquisar",
            placeholder=(
                "Digite o cliente, serviço, "
                "observação ou ID"
            ),
        ).strip()

        if busca:
            mascara = (
                df["Cliente"].str.contains(
                    busca,
                    case=False,
                    na=False,
                    regex=False,
                )
                |
                df["Servico"].str.contains(
                    busca,
                    case=False,
                    na=False,
                    regex=False,
                )
                |
                df["Observacoes"].str.contains(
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
                    regex=False,
                )
            )

            df_exibido = df[
                mascara
            ].copy()

        else:
            df_exibido = df.copy()

        st.write(
            f"Registros encontrados: "
            f"**{len(df_exibido)}**"
        )

        st.dataframe(
            preparar_exibicao(df_exibido),
            use_container_width=True,
            hide_index=True,
        )

        st.divider()

        ids_disponiveis = sorted(
            df["ID"]
            .astype(int)
            .tolist()
        )

        id_selecionado = st.selectbox(
            "Selecione o serviço",
            options=ids_disponiveis,
            format_func=(
                lambda valor:
                f"Serviço #{valor}"
            ),
        )

        botao1, botao2 = st.columns(2)

        with botao1:
            if st.button(
                "✏️ Editar serviço",
                use_container_width=True,
            ):
                st.session_state.id_edicao = (
                    int(id_selecionado)
                )

                st.session_state.id_exclusao = None

                st.rerun()

        with botao2:
            if st.button(
                "🗑️ Excluir serviço",
                use_container_width=True,
            ):
                st.session_state.id_exclusao = (
                    int(id_selecionado)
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

            st.warning(
                f"Você está prestes a excluir "
                f"o serviço #{id_exclusao}."
            )

            confirmar_exclusao = st.checkbox(
                "Confirmo a exclusão permanente.",
                key=(
                    f"confirmar_exclusao_"
                    f"{id_exclusao}"
                ),
            )

            excluir1, excluir2 = st.columns(2)

            with excluir1:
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
                            f"Serviço #{id_exclusao} "
                            "excluído."
                        )

                        st.rerun()

            with excluir2:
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
                    "Registro não encontrado."
                )

                st.session_state.id_edicao = None

            else:
                indice = indices[0]
                registro = df.loc[indice]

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
                            "Data *",
                            value=registro["Data"],
                        )

                        editar_servico = st.text_area(
                            "Descrição do serviço",
                            value=str(
                                registro["Servico"]
                            ),
                        )

                        editar_observacoes = st.text_area(
                            "Observações",
                            value=str(
                                registro["Observacoes"]
                            ),
                        )

                    with edicao2:
                        editar_valor = st.number_input(
                            "Valor cobrado (R$) *",
                            min_value=0.0,
                            value=float(
                                registro["Valor_Bruto"]
                            ),
                            format="%.2f",
                        )

                        editar_imposto = st.number_input(
                            "Imposto (%)",
                            min_value=0.0,
                            max_value=100.0,
                            value=float(
                                registro["Imposto_Perc"]
                            ),
                            format="%.2f",
                        )

                        editar_materiais = st.number_input(
                            "Materiais (R$)",
                            min_value=0.0,
                            value=float(
                                registro["Materiais"]
                            ),
                            format="%.2f",
                        )

                        editar_mao_obra = st.number_input(
                            "Mão de obra (R$)",
                            min_value=0.0,
                            value=float(
                                registro["Mao_de_Obra"]
                            ),
                            format="%.2f",
                        )

                    botao_salvar_edicao = (
                        st.form_submit_button(
                            "💾 Salvar alterações"
                        )
                    )

                    botao_cancelar_edicao = (
                        st.form_submit_button(
                            "Cancelar"
                        )
                    )

                if botao_cancelar_edicao:
                    st.session_state.id_edicao = None
                    st.rerun()

                if botao_salvar_edicao:
                    editar_cliente = (
                        editar_cliente.strip()
                    )

                    if not editar_cliente:
                        st.error(
                            "Informe o nome do cliente."
                        )

                    elif editar_valor <= 0:
                        st.error(
                            "O valor cobrado deve ser "
                            "maior que zero."
                        )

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

                        df.at[indice, "Data"] = (
                            editar_data
                        )

                        df.at[indice, "Cliente"] = (
                            editar_cliente
                        )

                        df.at[indice, "Servico"] = (
                            editar_servico.strip()
                        )

                        df.at[indice, "Valor_Bruto"] = (
                            round(editar_valor, 2)
                        )

                        df.at[indice, "Materiais"] = (
                            round(editar_materiais, 2)
                        )

                        df.at[indice, "Mao_de_Obra"] = (
                            round(editar_mao_obra, 2)
                        )

                        df.at[indice, "Imposto_Perc"] = (
                            round(editar_imposto, 2)
                        )

                        df.at[indice, "Imposto_Valor"] = (
                            imposto_valor
                        )

                        df.at[indice, "Despesas_Totais"] = (
                            despesas_totais
                        )

                        df.at[indice, "Lucro_Liquido"] = (
                            lucro_liquido
                        )

                        df.at[indice, "Margem_Perc"] = (
                            margem
                        )

                        df.at[indice, "Observacoes"] = (
                            editar_observacoes.strip()
                        )

                        if salvar_dados(df):
                            st.session_state.df_servicos = df
                            st.session_state.id_edicao = None

                            st.success(
                                f"Serviço #{id_edicao} "
                                "atualizado."
                            )

                            st.rerun()


# ============================================================
# RELATÓRIOS E EXPORTAÇÃO
# ============================================================

elif menu == "Relatórios e Exportação":
    st.title("📂 Relatórios e Exportação")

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
            data_inicial_relatorio = (
                st.date_input(
                    "Data inicial",
                    value=data_minima,
                    min_value=data_minima,
                    max_value=data_maxima,
                    key="relatorio_data_inicial",
                )
            )

        with periodo2:
            data_final_relatorio = (
                st.date_input(
                    "Data final",
                    value=data_maxima,
                    min_value=data_minima,
                    max_value=data_maxima,
                    key="relatorio_data_final",
                )
            )

        if (
            data_inicial_relatorio
            > data_final_relatorio
        ):
            st.error(
                "A data inicial não pode ser "
                "maior que a data final."
            )

            st.stop()

        df_exportacao = df[
            (
                df["Data"]
                >= data_inicial_relatorio
            )
            &
            (
                df["Data"]
                <= data_final_relatorio
            )
        ].copy()

        st.write(
            f"Registros encontrados: "
            f"**{len(df_exportacao)}**"
        )

        if df_exportacao.empty:
            st.warning(
                "Nenhum registro encontrado "
                "no período selecionado."
            )

        else:
            faturamento_relatorio = float(
                df_exportacao[
                    "Valor_Bruto"
                ].sum()
            )

            despesas_relatorio = float(
                df_exportacao[
                    "Despesas_Totais"
                ].sum()
            )

            lucro_relatorio = float(
                df_exportacao[
                    "Lucro_Liquido"
                ].sum()
            )

            resumo1, resumo2, resumo3 = st.columns(3)

            resumo1.metric(
                "Faturamento",
                formatar_moeda(
                    faturamento_relatorio
                ),
            )

            resumo2.metric(
                "Despesas",
                formatar_moeda(
                    despesas_relatorio
                ),
            )

            resumo3.metric(
                "Lucro líquido",
                formatar_moeda(
                    lucro_relatorio
                ),
            )

            st.dataframe(
                preparar_exibicao(
                    df_exportacao
                ),
                use_container_width=True,
                hide_index=True,
            )

            try:
                arquivo_excel = gerar_excel(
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
                        label="📥 Baixar Excel",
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
                        label="📥 Baixar CSV",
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
                    "Não foi possível gerar "
                    f"o relatório: {erro}"
                )

        st.divider()

        st.subheader("Zona de segurança")

        st.warning(
            "A operação abaixo exclui "
            "permanentemente todos os dados."
        )

        if st.button(
            "Solicitar limpeza do banco"
        ):
            st.session_state.confirmar_limpeza = True
            st.rerun()

        if st.session_state.confirmar_limpeza:
            texto_confirmacao = st.text_input(
                'Digite "APAGAR" para confirmar'
            )

            limpeza1, limpeza2 = st.columns(2)

            with limpeza1:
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
                            "Todos os registros "
                            "foram excluídos."
                        )

                        st.rerun()

                    except Exception as erro:
                        st.error(
                            "Erro ao excluir "
                            f"os dados: {erro}"
                        )

            with limpeza2:
                if st.button(
                    "Cancelar limpeza",
                    use_container_width=True,
                ):
                    st.session_state.confirmar_limpeza = False
                    st.rerun()
