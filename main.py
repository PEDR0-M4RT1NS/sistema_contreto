import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import os
from io import BytesIO

# Configuração da Página

col_logo, col_titulo = st.columns([1, 4]) # Cria duas colunas: uma pequena para a logo e uma grande para o texto

with col_logo:
    # Ajusta a largura (width) conforme o que ficar melhor no seu monitor
    st.image('GN-Genesis-Favicon-App.png', width=100) 

with col_titulo:
    st.title("Gestão de Concretagem FLOW")
    st.subheader("Controle Operacional e Financeiro")

st.divider() # Linha para separar o cabeçalho do formulário

def salvar_dados(dados):
    arquivo = 'historico_concretagem.csv'
    df_novo = pd.DataFrame([dados])
    if not os.path.isfile(arquivo):
        df_novo.to_csv(arquivo, index=False, sep=';', encoding='utf-8-sig')
    else:
        df_novo.to_csv(arquivo, mode='a', header=False, index=False, sep=';', encoding='utf-8-sig')

# --- 1. FORMULÁRIO COMPLETO (TODOS OS CAMPOS) ---
with st.form("form_final", clear_on_submit=True):
    st.subheader("📝 Lançamento Detalhado da Carga")
    c1, c2, c3 = st.columns(3)
    
    with c1:
        data_lanc = st.date_input("Data da Concretagem", datetime.now())
        numero_nf = st.text_input("Número da NF / Recibo")
        placa = st.text_input("PLACA / FROTA").upper()
        volume = st.number_input("Volume m³ (Quantidade)", min_value=0.0, step=0.5)
        fck = st.selectbox("FCK (MPa)", [20, 25, 30, 35, 40, 50])

    with c2:
        valor_unit = st.number_input("VALOR m³ (R$)", min_value=0.0, value=530.0)
        horario_saida = st.time_input("Saída da Usina")
        horario_inicio = st.time_input("Início da Descarga")
        horario_fim = st.time_input("Fim da Descarga")
        slump_obtido = st.number_input("Slump Test (cm)", value=10.0)

    with c3:
        litros_agua = st.number_input("LITROS ÁGUA (Adição Canteiro)", min_value=0.0)
        destino = st.text_input("DESTINO (Ex: LAJE, PILAR, VIGA)").upper()
        aditivo = st.text_input("ADITIVO (Tipo/Qtd)")
        obs = st.text_area("Observações / Ocorrências")

    submit = st.form_submit_button("💾 REGISTAR CARGA E GERAR ANÁLISE")

if submit:
    # Lógica de Tempo e Valor
    inicio_dt = datetime.combine(data_lanc, horario_inicio)
    saida_dt = datetime.combine(data_lanc, horario_saida)
    tempo_transporte = inicio_dt - saida_dt
    valor_total = volume * valor_unit
    
    # Validação do Alerta de 2 Horas
    status_tempo = "OK" if tempo_transporte <= timedelta(hours=2) else "ALERTA (+2h)"

    st.divider()
    if status_tempo == "ALERTA (+2h)":
        st.error(f"❌ ALERTA CRÍTICO: Tempo de transporte excedido! ({tempo_transporte})")
    else:
        st.success(f"✅ Carga dentro do prazo legal de 2 horas. ({tempo_transporte})")

    # Dicionário COMPLETO para o Banco de Dados
    dados_carga = {
        "DATA": data_lanc.strftime("%d/%m/%Y"),
        "RECIBO/NF": numero_nf,
        "PLACA": placa,
        "FCK": fck,
        "m3": float(volume),
        "DESTINO": destino,
        "SAIDA_USINA": horario_saida.strftime("%H:%M"),
        "INICIO_DESC": horario_inicio.strftime("%H:%M"),
        "FIM_DESC": horario_fim.strftime("%H:%M"),
        "TEMPO_TOTAL": str(tempo_transporte),
        "SLUMP": slump_obtido,
        "AGUA_ADD": litros_agua,
        "ADITIVO": aditivo,
        "VALOR_M3": valor_unit,
        "VALOR_TOTAL": float(valor_total),
        "STATUS": status_tempo,
        "OBS": obs
    }
    
    salvar_dados(dados_carga)
    st.toast("Registo efetuado com sucesso!")

# --- 2. RELATÓRIOS, TOTAIS E EXPORTAÇÃO ---
st.divider()
if os.path.isfile('historico_concretagem.csv'):
    df = pd.read_csv('historico_concretagem.csv', sep=';')
    df['m3'] = pd.to_numeric(df['m3'])
    df['VALOR_TOTAL'] = pd.to_numeric(df['VALOR_TOTAL'])

    # KPIs DO DIA SELECIONADO (Ou Hoje)
    data_filtro = data_lanc.strftime("%d/%m/%Y")
    df_dia = df[df['DATA'] == data_filtro]
    
    st.subheader(f"📊 Resumo do Dia Selecionado ({data_filtro})")
    k1, k2, k3, k4 = st.columns([1, 1, 1, 1.5])
    k1.metric("Volume Total", f"{df_dia['m3'].sum():.2f} m³")
    k2.metric("Gasto Total", f"R$ {df_dia['VALOR_TOTAL'].sum():,.2f}")
    k3.metric("Nº Cargas", len(df_dia))

    # --- BOTÃO DE EXPORTAR EXCEL ---
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Relatorio_Geral')
    
    k4.download_button(
        label="📥 Exportar Base Completa para Excel",
        data=output.getvalue(),
        file_name=f"Controle_Concretagem_{datetime.now().strftime('%Y%m%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    # RESUMO POR ELEMENTO (PILAR, LAJE...)
    st.divider()
    st.subheader("📈 Consumo Acumulado por Elemento")
    resumo_etapa = df.groupby('DESTINO').agg({'m3': 'sum', 'VALOR_TOTAL': 'sum'}).reset_index()
    
    col_t, col_g = st.columns([1, 1])
    with col_t:
        st.dataframe(resumo_etapa.style.format({'VALOR_TOTAL': 'R$ {:,.2f}'}), use_container_width=True, hide_index=True)
    with col_g:
        st.bar_chart(data=resumo_etapa, x='DESTINO', y='VALOR_TOTAL')

    # TABELA FINAL (RASTREABILIDADE)
    with st.expander("📂 Ver Todos os Registros (Tabela Completa)"):
        st.dataframe(df, use_container_width=True, hide_index=True)