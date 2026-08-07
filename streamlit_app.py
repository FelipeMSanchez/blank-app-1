import streamlit as st
import pandas as pd
import os
from datetime import datetime

# --- CONFIGURAÇÃO E BANCO DE DADOS ---
st.set_page_config(page_title="Gestão de Serviços", layout="wide")

# Nome do arquivo onde os dados serão salvos para você não perder nada
DB_FILE = "meus_servicos.csv"

def carregar_dados():
    if os.path.exists(DB_FILE):
        return pd.read_csv(DB_FILE)
    return pd.DataFrame(columns=[
        "Data", "Cliente", "Serviço", "Faturamento", 
        "Materiais", "Funcionário", "Imposto", "Líquido"
    ])

def salvar_dados(df):
    df.to_csv(DB_FILE, index=False)

# Carregar dados na memória
if 'df_servicos' not in st.session_state:
    st.session_state.df_servicos = carregar_dados()

# --- INTERFACE ---
st.title("🚀 Gestão de Serviços e Lucratividade")

menu = st.sidebar.radio("Navegação", ["Resumo (Dashboard)", "Cadastrar Serviço", "Lista de Serviços"])

# --- TELA 1: CADASTRAR ---
if menu == "Cadastrar Serviço":
    st.header("📝 Novo Registro")
    with st.form("add_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            cliente = st.text_input("Nome do Cliente")
            data = st.date_input("Data", datetime.now())
            servico = st.text_area("Descrição do Serviço")
        with col2:
            valor_bruto = st.number_input("Valor Total Cobrado (R$)", min_value=0.0)
            imp_perc = st.number_input("Imposto (%)", value=6.0)
            mat_custo = st.number_input("Gasto com Materiais (R$)", min_value=0.0)
            func_custo = st.number_input("Gasto com Funcionário (R$)", min_value=0.0)
        
        if st.form_submit_button("Salvar Serviço"):
            imposto_valor = valor_bruto * (imp_perc / 100)
            liquido = valor_bruto - imposto_valor - mat_custo - func_custo
            
            novo_dado = pd.DataFrame([{
                "Data": data.strftime('%Y-%m-%d'),
                "Cliente": cliente,
                "Serviço": servico,
                "Faturamento": valor_bruto,
                "Materiais": mat_custo,
                "Funcionário": func_custo,
                "Imposto": imposto_valor,
                "Líquido": liquido
            }])
            
            st.session_state.df_servicos = pd.concat([st.session_state.df_servicos, novo_dado], ignore_index=True)
            salvar_dados(st.session_state.df_servicos)
            st.success("Salvo com sucesso!")

# --- TELA 2: DASHBOARD ---
elif menu == "Resumo (Dashboard)":
    df = st.session_state.df_servicos
    if not df.empty:
        # Métricas em destaque
        c1, c2, c3 = st.columns(3)
        c1.metric("Faturamento Total", f"R$ {df['Faturamento'].sum():,.2f}")
        total_despesas = df['Materiais'].sum() + df['Funcionário'].sum() + df['Imposto'].sum()
        c2.metric("Despesas Totais", f"R$ {total_despesas:,.2f}")
        lucro_real = df['Líquido'].sum()
        c3.metric("Lucro Real Final", f"R$ {lucro_real:,.2f}")

        # Gráfico Simples (Não precisa de biblioteca extra)
        st.subheader("Evolução do Faturamento")
        # Agrupar por data para o gráfico
        chart_data = df.groupby("Data")["Faturamento"].sum()
        st.bar_chart(chart_data)
    else:
        st.warning("Ainda não há dados cadastrados.")

# --- TELA 3: LISTA ---
elif menu == "Lista de Serviços":
    st.header("📋 Histórico Completo")
    st.dataframe(st.session_state.df_servicos, use_container_width=True)
    
    if st.button("Limpar Todos os Dados"):
        if os.path.exists(DB_FILE):
            os.remove(DB_FILE)
        st.session_state.df_servicos = carregar_dados()
        st.rerun()
