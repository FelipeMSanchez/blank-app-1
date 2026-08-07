import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# Configuração da página
st.set_page_config(page_title="Gestão de Serviços Pro", layout="wide")

# Estilo CSS para parecer com as fotos (Modo Escuro)
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    .stMetric { background-color: #1e2130; padding: 15px; border-radius: 10px; border: 1px solid #333; }
    </style>
    """, unsafe_allow_html=True)

# Inicializar banco de dados temporário
if 'servicos' not in st.session_state:
    st.session_state.servicos = []

# --- LÓGICA DE NAVEGAÇÃO ---
menu = st.sidebar.selectbox("Navegação", ["Dashboard", "Novo Serviço", "Histórico de Serviços"])

# --- TELA: NOVO SERVIÇO ---
if menu == "Novo Serviço":
    st.header("📋 Registrar Novo Serviço")
    
    with st.form("form_servico"):
        col1, col2 = st.columns(2)
        with col1:
            cliente = st.text_input("Nome do Cliente")
            data = st.date_input("Data do Serviço", datetime.now())
            descricao = st.text_area("Descrição do Serviço")
        
        with col2:
            valor_total = st.number_input("Valor Total do Serviço (R$)", min_value=0.0, format="%.2f")
            imposto_perc = st.number_input("Imposto (%)", min_value=0.0, max_value=100.0, value=6.0)
            despesa_material = st.number_input("Despesas com Materiais (R$)", min_value=0.0, format="%.2f")
            despesa_func = st.number_input("Custo com Funcionários/Mão de Obra (R$)", min_value=0.0, format="%.2f")
            outras_despesas = st.number_input("Outras Despesas (R$)", min_value=0.0, format="%.2f")

        submitted = st.form_submit_button("Salvar Serviço")
        
        if submitted:
            valor_imposto = valor_total * (imposto_perc / 100)
            custo_total = despesa_material + despesa_func + outras_despesas
            resultado_liquido = valor_total - valor_imposto - custo_total
            margem = (resultado_liquido / valor_total * 100) if valor_total > 0 else 0
            
            novo_item = {
                "Data": data,
                "Cliente": cliente,
                "Descrição": descricao,
                "Faturamento": valor_total,
                "Materiais": despesa_material,
                "Funcionários": despesa_func,
                "Outras Despesas": outras_despesas,
                "Impostos": valor_imposto,
                "Líquido": resultado_liquido,
                "Margem %": margem
            }
            st.session_state.servicos.append(novo_item)
            st.success("Serviço registrado com sucesso!")

# --- TELA: DASHBOARD (Versão simplificada sem Plotly) ---
elif menu == "Dashboard":
    st.header("📊 Dashboard de Faturamento")
    
    if len(st.session_state.servicos) > 0:
        df = pd.DataFrame(st.session_state.servicos)
        
        # Métricas Principais
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Faturamento Total", f"R$ {df['Faturamento'].sum():,.2f}")
        c2.metric("Total Despesas", f"R$ {(df['Materiais'].sum() + df['Funcionários'].sum()):,.2f}")
        c3.metric("Impostos Totais", f"R$ {df['Impostos'].sum():,.2f}")
        c4.metric("Resultado Líquido", f"R$ {df['Líquido'].sum():,.2f}")

        # Gráfico de Faturamento nativo (Não dá erro de módulo)
        st.subheader("Evolução do Faturamento")
        df_chart = df.set_index('Data')['Faturamento']
        st.bar_chart(df_chart)
        
    else:
        st.info("Nenhum serviço registrado ainda. Vá em 'Novo Serviço'.")
