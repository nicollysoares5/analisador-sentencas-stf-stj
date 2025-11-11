# FILE: app.py
"""
Streamlit app: Analisador de Sentenças do STF/STJ

This single-file Streamlit app includes:
- Upload CSV or use example data
- Filter by tribunal (STF / STJ / Ambos)
- Input keywords (comma-separated)
- Count frequency of keywords in 'Ementa'
- Show table of matching decisions and counts
- Generate and display: bar chart (Resultado distribution), pie chart (Tribunal distribution)
- Download analysis report (CSV) and charts as PNG

Requirements (see requirements.txt in this repo):
streamlit
pandas
plotly
matplotlib
openpyxl

To run locally:
1. pip install -r requirements.txt
2. streamlit run app.py


Author: generated for user
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt
from io import BytesIO
import base64
import os


# ------------------ Helpers ------------------
def generate_sample_csv(path='decisoes_stf_stj_sample.csv'):
    """Generates a sample CSV file with 30 fake decisions following project schema."""
    data = []
    import random
    sample_ementas = [
        'Dano moral em contrato de consumo; procedente; responsabilidade do fornecedor',
        'Habeas corpus improcedente; cerceamento de defesa não configurado',
        'Repercussão geral reconhecida; inconstitucionalidade parcial',
        'Contrato bancário e cobrança indevida; procedente',
        'Questão tributária; improcedente',
        'Direito de família; partilha e alimentos; parcialmente procedente',
        'Licitação e responsabilidade; improcedente',
        'Indenização por acidente; procedente'
    ]
    resultados = ['Procedente','Improcedente','Parcialmente Procedente']
    tribunais = ['STF','STJ']
    for i in range(1,31):
        data.append({
            'ID_Decisao': i,
            'Tribunal': random.choice(tribunais),
            'Ementa': random.choice(sample_ementas),
            'Resultado': random.choice(resultados)
        })
    df = pd.DataFrame(data)
    df.to_csv(path, index=False, encoding='utf-8')
    return df


def load_csv(uploaded_file, fallback_path='decisoes_stf_stj.csv'):
    """Load CSV from uploaded file or from default path. Try common encodings."""
    if uploaded_file is not None:
        try:
            return pd.read_csv(uploaded_file)
        except Exception:
            # try with utf-8-sig and latin1
            uploaded_file.seek(0)
            try:
                return pd.read_csv(uploaded_file, encoding='utf-8-sig')
            except Exception:
                uploaded_file.seek(0)
                return pd.read_csv(uploaded_file, encoding='latin1')
    else:
        # if fallback exists, load it
        if os.path.exists(fallback_path):
            try:
                return pd.read_csv(fallback_path)
            except Exception:
                return pd.read_csv(fallback_path, encoding='latin1')
        else:
            # generate sample and return
            return generate_sample_csv()


def count_keywords_in_texts(df, column, keywords):
    """Return dict of counts and mask of which rows contain any keyword."""
    counts = {kw:0 for kw in keywords}
    mask_any = [False]*len(df)
    ementas = df[column].fillna('').astype(str)
    for i, text in enumerate(ementas):
        low = text.lower()
        for kw in keywords:
            if kw in low:
                counts[kw] += 1
                mask_any[i] = True
    return counts, mask_any


def fig_to_png_bytes(fig):
    buffer = BytesIO()
    fig.savefig(buffer, format='png', bbox_inches='tight')
    buffer.seek(0)
    return buffer


# ------------------ Streamlit App ------------------
st.set_page_config(page_title='Analisador de Sentenças STF/STJ', layout='wide')
st.title('🧾 Analisador de Sentenças do STF / STJ')
st.write('Ferramenta para análise rápida de termos em ementas de acórdãos e distribuição de resultados.')

with st.sidebar:
    st.header('Upload / Dados')
    uploaded_file = st.file_uploader('Carregar CSV (colunas obrigatórias: ID_Decisao, Tribunal, Ementa, Resultado)', type=['csv'])
    st.write('Se nenhum arquivo for carregado, o sistema usará um arquivo de exemplo.')

    st.markdown('---')
    st.header('Filtros padrão')
    tribunal_choice = st.selectbox('Filtrar por tribunal', options=['Ambos','STF','STJ'])

    st.write('---')
    if st.button('Gerar CSV de exemplo'):
        df_sample = generate_sample_csv()
        st.success('CSV de exemplo gerado: decisoes_stf_stj_sample.csv')
        st.dataframe(df_sample.head())

# Load data
try:
    df = load_csv(uploaded_file)
except Exception as e:
    st.error(f'Erro ao carregar CSV: {e}')
    st.stop()

# Validate required columns
required_cols = {'ID_Decisao','Tribunal','Ementa','Resultado'}
if not required_cols.issubset(set(df.columns)):
    st.error(f'Arquivo CSV precisa conter as colunas obrigatórias: {required_cols}. Colunas encontradas: {list(df.columns)}')
    st.stop()

# Normalize text data
df['Ementa'] = df['Ementa'].astype(str)

# Sidebar inputs
st.sidebar.header('Análise')
keywords_input = st.sidebar.text_input('Termos-chave (separados por vírgula)', value='dano moral, repercussão geral, inconstitucionalidade')
run_button = st.sidebar.button('Rodar Análise')

# If user presses Run or on first load, run
if run_button or 'last_run' not in st.session_state:
    st.session_state['last_run'] = True

    keywords = [k.strip().lower() for k in keywords_input.split(',') if k.strip()]
    if not keywords:
        st.warning('Insira ao menos um termo-chave.')
    else:
        # apply tribunal filter
        if tribunal_choice == 'Ambos':
            df_filtered = df.copy()
        else:
            df_filtered = df[df['Tribunal'].str.upper() == tribunal_choice.upper()].copy()

        st.subheader('Dados analisados')
        st.write(f'Total de decisões analisadas: {len(df_filtered)}')
        st.dataframe(df_filtered[['ID_Decisao','Tribunal','Resultado','Ementa']].head(50))

        # count keywords
        counts, mask_any = count_keywords_in_texts(df_filtered, 'Ementa', keywords)
        st.subheader('Frequência de termos')
        freq_df = pd.DataFrame.from_dict(counts, orient='index', columns=['Contagem']).reset_index().rename(columns={'index':'Termo'})
        st.table(freq_df)

        # show rows that matched any
        matched_df = df_filtered[[ 'ID_Decisao','Tribunal','Resultado','Ementa']].loc[mask_any]
        st.subheader('Decisões que contêm pelo menos um dos termos')
        st.write(f'{len(matched_df)} decisões encontradas.')
        st.dataframe(matched_df)

        # Charts
        st.subheader('Distribuição de Resultados')
        res_counts = df_filtered['Resultado'].value_counts().reset_index()
        res_counts.columns = ['Resultado','Quantidade']
        fig_res = px.bar(res_counts, x='Resultado', y='Quantidade', title='Distribuição de Resultados')
        st.plotly_chart(fig_res, use_container_width=True)

        st.subheader('Distribuição por Tribunal')
        trib_counts = df_filtered['Tribunal'].value_counts().reset_index()
        trib_counts.columns = ['Tribunal','Quantidade']
        fig_trib = px.pie(trib_counts, names='Tribunal', values='Quantidade', title='Proporção por Tribunal')
        st.plotly_chart(fig_trib, use_container_width=True)

        # Download report (CSV of frequency + matched rows)
        st.subheader('Exportar relatórios')
        report_df = matched_df.copy()
        # add column with which keywords matched
        def which_keywords(text):
            text_l = text.lower()
            return ','.join([k for k in keywords if k in text_l])
        if not report_df.empty:
            report_df['Termos Encontrados'] = report_df['Ementa'].apply(which_keywords)

        # Prepare csv bytes
        csv_bytes = report_df.to_csv(index=False).encode('utf-8')
        st.download_button('Download CSV das decisões encontradas', data=csv_bytes, file_name='relatorio_decisoes_encontradas.csv', mime='text/csv')

        # Download frequency table
        freq_csv = freq_df.to_csv(index=False).encode('utf-8')
        st.download_button('Download tabela de frequência', data=freq_csv, file_name='tabela_frequencia_termos.csv', mime='text/csv')

        # Download charts as PNG
        # save plotly figs as png via kaleido if available; fallback: matplotlib conversion
        try:
            img_bytes_res = fig_res.to_image(format='png')
            st.download_button('Download gráfico - Distribuição de Resultados (PNG)', data=img_bytes_res, file_name='distribuicao_resultados.png', mime='image/png')
        except Exception:
            # fallback: render with matplotlib and save
            fig, ax = plt.subplots()
            ax.bar(res_counts['Resultado'], res_counts['Quantidade'])
            ax.set_title('Distribuição de Resultados')
            buf = BytesIO()
            fig.savefig(buf, format='png', bbox_inches='tight')
            buf.seek(0)
            st.download_button('Download gráfico - Distribuição de Resultados (PNG)', data=buf, file_name='distribuicao_resultados.png', mime='image/png')

        try:
            img_bytes_trib = fig_trib.to_image(format='png')
            st.download_button('Download gráfico - Distribuição por Tribunal (PNG)', data=img_bytes_trib, file_name='distribuicao_tribunal.png', mime='image/png')
        except Exception:
            fig2, ax2 = plt.subplots()
            ax2.pie(trib_counts['Quantidade'], labels=trib_counts['Tribunal'], autopct='%1.1f%%')
            ax2.set_title('Proporção por Tribunal')
            buf2 = BytesIO()
            fig2.savefig(buf2, format='png', bbox_inches='tight')
            buf2.seek(0)
            st.download_button('Download gráfico - Distribuição por Tribunal (PNG)', data=buf2, file_name='distribuicao_tribunal.png', mime='image/png')

st.info('Se quiser que eu configure o repositório GitHub com esses arquivos e um pipeline de deploy para o Streamlit Cloud, diga "faça o repositório" e eu gero instruções e os arquivos necessários.')


# EOF


# FILE: requirements.txt
# streamlit
# pandas
# plotly
# matplotlib
# openpyxl
# kaleido  # optional - for plotly to_image export


# FILE: README.md
# Analisador de Sentenças do STF/STJ - Streamlit App

# Como usar

# 1. Instalar dependências: pip install -r requirements.txt
# 2. Rodar: streamlit run app.py

# Recursos
# - Upload de CSV com colunas: ID_Decisao, Tribunal, Ementa, Resultado
# - Filtro por tribunal
# - Entrada de termos-chave (vírgula separado)
# - Tabela de frequências e exportação de relatórios
# - Gráficos interativos e opção de download como PNG


# END OF FILES
