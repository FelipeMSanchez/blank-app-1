import streamlit as st
import pandas as pd
import plotly.express as px
import os
from datetime import datetime
import io

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Gestão Pro Financeira", layout="wide", page_icon="💰")

DB_FILE = "base_dados_servicos.csv"

# --- FUNÇÕES DE BANCO DE DADOS ---
def carregar_dados():
    if os.path.exists(DB_FILE):
        df = pd.read_csv(DB_FILE)
        df['Data'] = pd.to_datetime(df['Data']).dt.date
        return df
    return pd.DataFrame(columns=[
        "ID", "Data", "Cliente", "Serviço", "Valor_Bruto", 
        "Materiais", "Mão_de_Obra", "Imposto_Perc", "Imposto_Valor", 
        "Despesas_Totais", "Lucro_Líquido", "Margem_%", "Obs"
    ])

def salvar_dados(df):
    df.to_csv(DB_FILE, index=False)

# Inicializar Estado
if 'df_servicos' not in st.session_state:
    st.session_state.df_servicos = carregar_dados()

# --- SIDEBAR NAVEGAÇÃO ---
st.sidebar.title("📊 Menu de Gestão")
menu = st.sidebar.selectbox("Ir para:", 
    ["Dashboard Geral", "Lançar Novo Serviço", "Gerenciar/Editar Serviços", "Relatórios e Exportação"])

# --- LÓGICA DE CÁLCULO ---
def calcular_metricas(bruto, mat, mao, imp_p):
    imp_v = bruto * (imp_p / 100)
    despesas = mat + mao + imp_v
    lucro = bruto - despesas
    margem = (lucro / bruto * 100) if bruto > 0 else 0
    return imp_v, despesas, lucro, margem

# --- TELA 1: DASHBOARD ---
if menu == "Dashboard Geral":
    st.title("🚀 Painel de Indicadores")
    df = st.session_state.df_servicos
    
    if not df.empty:
        # Métricas Principais
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Faturamento Total", f"R$ {df['Valor_Bruto'].sum():,.2f}")
        c2.metric("Lucro Líquido Total", f"R$ {df['Lucro_Líquido'].sum():,.2f}", 
                  delta=f"{df['Margem_%'].mean():.1f}% Margem Média")
        c3.metric("Total Impostos", f"R$ {df['Imposto_Valor'].sum():,.2f}")
        c4.metric("Qtd Serviços", len(df))

        st.divider()

        # Gráficos
        col_esq, col_dir = st.columns(2)
        
        with col_esq:
            st.subheader("Faturamento por Período")
            df_fig = df.sort_values("Data")
            fig_fat = px.line(df_fig, x="Data", y="Valor_Bruto", title="Evolução das Vendas", markers=True)
            st.plotly_chart(fig_fat, use_container_width=True)

        with col_dir:
            st.subheader("Composição de Custos vs Lucro")
            totais = {
                "Materiais": df['Materiais'].sum(),
                "Mão de Obra": df['Mão_de_Obra'].sum(),
                "Impostos": df['Imposto_Valor'].sum(),
                "Lucro Líquido": df['Lucro_Líquido'].sum()
            }
            fig_pizza = px.pie(names=list(totais.keys()), values=list(totais.values()), hole=0.4)
            st.plotly_chart(fig_pizza, use_container_width=True)

    else:
        st.info("Nenhum dado cadastrado para exibir no Dashboard.")

# --- TELA 2: CADASTRO ---
elif menu == "Lançar Novo Serviço":
    st.header("📝 Registrar Novo Serviço")
    
    with st.form("form_cadastro"):
        c1, c2 = st.columns(2)
        with c1:
            cliente = st.text_input("Nome do Cliente")
            data = st.date_input("Data do Serviço", datetime.now())
            servico = st.text_area("Descrição Detalhada")
            obs = st.text_input("Observações Adicionais")
        
        with c2:
            valor_bruto = st.number_input("Valor Cobrado (R$)", min_value=0.0, step=50.0)
            imp_perc = st.number_input("Alíquota Imposto (%)", value=6.0)
            mat_custo = st.number_input("Custo Materiais (R$)", min_value=0.0)
            mao_obra = st.number_input("Custo Mão de Obra (R$)", min_value=0.0)
        
        btn_salvar = st.form_submit_button("Finalizar Lançamento")

    if btn_salvar:
        if cliente and valor_bruto > 0:
            imp_v, desp, lucro, margem = calcular_metricas(valor_bruto, mat_custo, mao_obra, imp_perc)
            
            novo_id = int(st.session_state.df_servicos['ID'].max() + 1) if not st.session_state.df_servicos.empty else 1
            
            novo_registro = pd.DataFrame([{
                "ID": novo_id, "Data": data, "Cliente": cliente, "Serviço": servico,
                "Valor_Bruto": valor_bruto, "Materiais": mat_custo, "Mão_de_Obra": mao_obra,
                "Imposto_Perc": imp_perc, "Imposto_Valor": imp_v, "Despesas_Totais": desp,
                "Lucro_Líquido": lucro, "Margem_%": round(margem, 2), "Obs": obs
            }])
            
            st.session_state.df_servicos = pd.concat([st.session_state.df_servicos, novo_registro], ignore_index=True)
            salvar_dados(st.session_state.df_servicos)
            st.success(f"Serviço #{novo_id} cadastrado com sucesso!")
        else:
            st.error("Preencha o nome do cliente e o valor bruto.")

# --- TELA 3: GESTÃO (EDITAR/EXCLUIR) ---
elif menu == "Gerenciar/Editar Serviços":
    st.header("📋 Histórico e Edição")
    df = st.session_state.df_servicos
    
    if df.empty:
        st.warning("Nenhum registro encontrado.")
    else:
        # Filtros de Pesquisa
        busca = st.text_input("Pesquisar por Cliente ou Descrição")
        df_filtrado = df[df['Cliente'].str.contains(busca, case=False) | df['Serviço'].str.contains(busca, case=False)]
        
        st.dataframe(df_filtrado, use_container_width=True)
        
        st.divider()
        st.subheader("Ações de Registro")
        
        col_edit, col_del = st.columns(2)
        
        with col_edit:
            id_selecionado = st.number_input("ID para EDITAR", min_value=int(df['ID'].min()) if not df.empty else 0)
            if st.button("Carregar para Edição"):
                st.session_state.id_edit = id_selecionado
        
        if 'id_edit' in st.session_state:
            idx = df[df['ID'] == st.session_state.id_edit].index
            if not idx.empty:
                st.info(f"Editando Registro #{st.session_state.id_edit}")
                row = df.loc[idx[0]]
                
                with st.form("form_edicao"):
                    e_cliente = st.text_input("Cliente", value=row['Cliente'])
                    e_valor = st.number_input("Valor Bruto", value=float(row['Valor_Bruto']))
                    e_mat = st.number_input("Materiais", value=float(row['Materiais']))
                    e_mao = st.number_input("Mão de Obra", value=float(row['Mão_de_Obra']))
                    e_imp = st.number_input("Imposto %", value=float(row['Imposto_Perc']))
                    
                    if st.form_submit_button("Salvar Alterações"):
                        imp_v, desp, lucro, margem = calcular_metricas(e_valor, e_mat, e_mao, e_imp)
                        df.loc[idx[0], ['Cliente', 'Valor_Bruto', 'Materiais', 'Mão_de_Obra', 'Imposto_Perc', 'Imposto_Valor', 'Despesas_Totais', 'Lucro_Líquido', 'Margem_%']] = \
                                       [e_cliente, e_valor, e_mat, e_mao, e_imp, imp_v, desp, lucro, round(margem, 2)]
                        salvar_dados(df)
                        st.success("Registro atualizado!")
                        del st.session_state.id_edit
                        st.rerun()
            else:
                st.error("ID não encontrado.")

        with col_del:
            id_deletar = st.number_input("ID para EXCLUIR", min_value=0)
            if st.button("Excluir Permanentemente", type="primary"):
                st.session_state.df_servicos = df[df['ID'] != id_deletar]
                salvar_dados(st.session_state.df_servicos)
                st.warning(f"Registro #{id_deletar} removido.")
                st.rerun()

# --- TELA 4: RELATÓRIOS ---
elif menu == "Relatórios e Exportação":
    st.header("📂 Exportar Dados")
    df = st.session_state.df_servicos
    
    if not df.empty:
        # Filtro de data para exportação
        data_ini = st.date_input("De:", df['Data'].min())
        data_fim = st.date_input("Até:", df['Data'].max())
        
        df_export = df[(df['Data'] >= data_ini) & (df['Data'] <= data_fim)]
        
        st.write(f"Registros encontrados: {len(df_export)}")
        
        # Botão Excel
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df_export.to_excel(writer, index=False, sheet_name='Serviços')
        
        st.download_button(
            label="📥 Baixar Relatório em Excel",
            data=output.getvalue(),
            file_name=f"relatorio_financeiro_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        
        if st.button("Limpar Banco de Dados (CUIDADO)"):
            if os.path.exists(DB_FILE):
                os.remove(DB_FILE)
                st.session_state.df_servicos = carregar_dados()
                st.rerun()
    else:
        st.info("Nada para exportar.")
