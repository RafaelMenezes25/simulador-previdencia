import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(layout="wide", page_title="Simulador Private | PGBL vs VGBL")

# Estilo CSS para deixar com cara de app bancário
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
    }
</style>
""", unsafe_allow_html=True)

# --- SIDEBAR (CONTROLES) ---
st.sidebar.header("⚙️ Parâmetros da Simulação")

renda_bruta = st.sidebar.number_input(
    "Renda Bruta Anual (R$)", 
    min_value=0.0, 
    value=5500000.00, 
    step=50000.00,
    format="%.2f"
)

# Calcula o teto de 12% automaticamente para sugerir
teto_sugerido = renda_bruta * 0.12

aporte_anual = st.sidebar.number_input(
    "Aporte Anual Disponível (R$)", 
    min_value=0.0, 
    value=660000.00, 
    step=10000.00,
    help=f"O teto ideal de 12% seria R$ {teto_sugerido:,.2f}"
)

anos = st.sidebar.slider("Horizonte de Tempo (Anos)", 5, 40, 30)
taxa_retorno = st.sidebar.slider("Taxa de Retorno Anual (%)", 4.0, 15.0, 10.0) / 100
ir_fonte = 0.275

# --- CÁLCULOS (MOTOR MATEMÁTICO) ---
def calcular_evolucao(anos, aporte, taxa, ir_restituicao):
    dados = []
    saldo_vgbl = 0
    saldo_pgbl = 0
    saldo_reinvest = 0
    
    for ano in range(1, anos + 1):
        # Alíquota Regressiva
        if ano <= 2: ir = 0.35
        elif ano <= 4: ir = 0.30
        elif ano <= 6: ir = 0.25
        elif ano <= 8: ir = 0.20
        elif ano <= 10: ir = 0.15
        else: ir = 0.10
        
        # VGBL Puro
        saldo_vgbl = (saldo_vgbl + aporte) * (1 + taxa)
        lucro_vgbl = saldo_vgbl - (aporte * ano)
        liq_vgbl = saldo_vgbl - (lucro_vgbl * ir)
        
        # PGBL Strategy
        saldo_pgbl = (saldo_pgbl + aporte) * (1 + taxa)
        liq_pgbl_princ = saldo_pgbl * (1 - ir) # IR sobre tudo
        
        # Reinvestimento da Restituição
        restituicao = aporte * ir_restituicao
        saldo_reinvest = (saldo_reinvest + restituicao) * (1 + taxa)
        lucro_reinv = saldo_reinvest - (restituicao * ano)
        liq_reinv = saldo_reinvest - (lucro_reinv * 0.15) # 15% LP padrão
        
        total_strategy = liq_pgbl_princ + liq_reinv
        
        dados.append({
            "Ano": ano,
            "VGBL": liq_vgbl,
            "PGBL Otimizado": total_strategy,
            "Diferença": total_strategy - liq_vgbl
        })
        
    return pd.DataFrame(dados)

# Executa cálculo
df = calcular_evolucao(anos, aporte_anual, taxa_retorno, ir_fonte)
val_final_vgbl = df.iloc[-1]["VGBL"]
val_final_pgbl = df.iloc[-1]["PGBL Otimizado"]
ganho_extra = val_final_pgbl - val_final_vgbl
pct_ganho = (ganho_extra / val_final_vgbl) * 100

# --- DASHBOARD LAYOUT PRINCIPAL ---

st.title("📊 Simulador de Inteligência Tributária")
st.markdown("Compare a evolução patrimonial entre um **VGBL Padrão** e a **Estratégia PGBL Otimizada** (com reinvestimento da restituição).")

st.divider()

# Coluna de KPIs (Indicadores)
col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="Patrimônio Final (VGBL Padrão)", value=f"R$ {val_final_vgbl:,.2f}")
with col2:
    st.metric(label="Patrimônio Final (PGBL Otimizado)", value=f"R$ {val_final_pgbl:,.2f}", delta=f"R$ {ganho_extra:,.2f}")
with col3:
    st.metric(label="Ganho Percentual Extra", value=f"+ {pct_ganho:.1f}%", delta="Eficiência Fiscal")

st.divider()

# --- GRÁFICO INTERATIVO (PLOTLY) ---
fig = go.Figure()

# Linha VGBL
fig.add_trace(go.Scatter(
    x=df["Ano"], y=df["VGBL"],
    mode='lines',
    name='VGBL Padrão',
    line=dict(color='#bdc3c7', width=2, dash='dash')
))

# Linha PGBL Otimizado
fig.add_trace(go.Scatter(
    x=df["Ano"], y=df["PGBL Otimizado"],
    mode='lines',
    name='Estratégia PGBL',
    line=dict(color='#27ae60', width=4),
    fill='tonexty', # Preenche a área entre as linhas
    fillcolor='rgba(39, 174, 96, 0.1)'
))

fig.update_layout(
    title="Curva de Descolamento Patrimonial ('Boca de Jacaré')",
    xaxis_title="Anos de Acumulação",
    yaxis_title="Patrimônio Líquido (R$)",
    height=500,
    hovermode="x unified", # Mostra os dois valores ao passar o mouse
    template="plotly_white"
)

st.plotly_chart(fig, use_container_width=True)

# --- TABELA DETALHADA ---
with st.expander("Ver Tabela de Dados Ano a Ano"):
    st.dataframe(
        df.style.format("R$ {:,.2f}"),
        use_container_width=True
    )

# --- RODAPÉ ---
st.info("Nota: A estratégia assume que a restituição de 27.5% gerada pelo aporte no PGBL é integralmente reinvestida em um ativo com a mesma rentabilidade líquida de impostos (15% LP).")
