import pandas as pd
import streamlit as st
import re
import io

# --- ETAPA 1: Simulação do Arquivo CSV ---
# Para esta demonstração, vamos criar um CSV em memória.
# Na implementação real, o robô leria um arquivo do disco, por exemplo:
# df_bruto = pd.read_csv('dados_vendas.csv')

df_bruto = pd.read_csv('clientes_irregular.csv', sep=';')

# --- ETAPA 2: Robô de Limpeza e Padronização dos Dados ---

def padronizar_origem(origem):
    """
    Recebe um texto de origem e aplica regras de padronização
    para corrigir padrões comuns de forma automática.
    """
    if not isinstance(origem, str):
        return "Não Informado"

    # 1. Converte para minúsculas e remove espaços nas pontas
    texto = origem.lower().strip()
    
    # 2. Substitui underlines e hífens por espaços
    texto = re.sub(r'[_ -]+', ' ', texto)
    
    # 3. Separa palavras unidas por CamelCase (ex: "GoogleSite" -> "Google Site")
    texto = re.sub(r'([a-z])([A-Z])', r'\1 \2', texto)
    
    # 4. Padronizações específicas para origens conhecidas
    # WhatsApp - normaliza várias variações
    if texto in ['wpp', 'whatsapp', 'whats app', 'whats', 'wp']:
        return 'WhatsApp'
    
    # Facebook - normaliza variações
    if 'facebook' in texto or 'fb' in texto:
        if 'ads' in texto:
            return 'Facebook Ads'
        else:
            return 'Facebook'
    
    # Google - normaliza variações
    if 'google' in texto:
        if 'ads' in texto:
            return 'Google Ads'
        else:
            return 'Google'
    
    # Landing Page - normaliza variações
    if texto in ['landpage', 'landing page', 'lp', 'pagina']:
        return 'Landing Page'
    
    # Site/Website - normaliza variações
    if texto in ['site', 'website', 'web']:
        return 'Site'
    
    # Anúncio Meta - normaliza variações
    if 'anuncio' in texto and 'meta' in texto:
        return 'Anúncio Meta'
    
    # 5. Se não encontrou padrão específico, aplica formatação geral
    # Coloca a primeira letra de cada palavra em maiúsculo
    texto = texto.title()
    
    # 6. Correções finais para casos específicos
    # Ex: Garante que "Ads" seja sempre "Ads"
    if 'Ads' in texto:
        texto = texto.replace('Ads', 'Ads')
        
    return texto

# --- ATUALIZAÇÃO NO ROBÔ DE LIMPEZA ---
def rodar_robo_limpeza(df_bruto):
    """
    Versão atualizada do robô que agora usa a função de padronização inteligente
    para a coluna 'Origem'.
    """
    df = df_bruto.copy()

    # 0. Primeiro, vamos mapear os nomes das colunas para nomes padronizados
    mapeamento_colunas = {
        'nome': 'Nome',
        'telefone': 'Telefone',
        'email': 'Email',
        'criado_em': 'Data/Hora',
        'origem': 'Origem',
        'vendedor': 'Vendedor',
        'etapa': 'Etapa',
        'localizacao': 'Localização',
        'produto': 'Produto',
        'valor_recorrente': 'Valor_Recorrente',
        'valor_total': 'Valores',
        'observacoes': 'observacoes',
        'codigo_interno': 'codigo_interno',
        'status_importacao': 'status_importacao'
    }
    
    # Renomear as colunas
    df = df.rename(columns=mapeamento_colunas)

    # 1. Remover colunas extras (sem alteração)
    colunas_para_remover = ['observacoes', 'codigo_interno', 'status_importacao']
    df = df.drop(columns=colunas_para_remover, errors='ignore')

    # (As outras limpezas de Telefone, Email, Data/Hora, etc., continuam as mesmas...)
    df['Telefone'] = df['Telefone'].astype(str).apply(lambda x: re.sub(r'\D', '', x)).apply(lambda x: x[-11:] if len(x) > 10 else x)
    df['Email'] = df['Email'].str.lower().str.strip()
    
    # 4. Padronização da coluna 'Data/Hora' com tratamento de dados faltantes
    df['Data/Hora'] = pd.to_datetime(df['Data/Hora'], errors='coerce', utc=True)
    
    # Tratamento de dados faltantes na Data/Hora
    dados_faltantes = df['Data/Hora'].isna().sum()
    if dados_faltantes > 0:
        print(f"⚠️  Encontrados {dados_faltantes} registros com data/hora faltante")
        
        # Estratégia: Preencher com a data mais antiga do dataset
        # (assumindo que são leads antigos sem data registrada corretamente)
        primeira_data_valida = df['Data/Hora'].min()
        if pd.notna(primeira_data_valida):
            df['Data/Hora'] = df['Data/Hora'].fillna(primeira_data_valida)
            print(f"✅ Datas faltantes preenchidas com: {primeira_data_valida.strftime('%Y-%m-%d')}")
        else:
            # Se todas as datas estão vazias, usa data de hoje
            from datetime import datetime
            data_hoje = pd.Timestamp(datetime.now(), tz='UTC')
            df['Data/Hora'] = df['Data/Hora'].fillna(data_hoje)
            print(f"✅ Datas faltantes preenchidas com data atual: {data_hoje.strftime('%Y-%m-%d')}")
    
    # Converte timezone e remove informações de fuso
    df['Data/Hora'] = df['Data/Hora'].dt.tz_convert('America/Sao_Paulo').dt.tz_localize(None)
    
    # Adiciona colunas auxiliares para análise temporal
    df['Ano'] = df['Data/Hora'].dt.year
    df['Mês'] = df['Data/Hora'].dt.month
    df['Dia_Semana'] = df['Data/Hora'].dt.day_name()
    df['Etapa'] = df['Etapa'].str.lower().str.replace('audítoria', 'auditoria').str.capitalize()
    df['UF'] = df['Localização'].str.extract(r'([A-Z]{2})').fillna('Não informado')
    df['Produto'] = df['Produto'].str.replace('  ', ' ').str.strip()
    df['Valores'] = (df['Valores'].astype(str)
                     .str.replace('R$', '', regex=False)
                     .str.replace('$', '', regex=False)
                     .str.replace('.', '', regex=False)
                     .str.replace(',', '.', regex=False)
                     .str.strip()
                     .astype(float))
    
    # === AQUI ESTÁ A MUDANÇA ===
    # Em vez de um .replace() com valores fixos, usamos .apply() para
    # executar nossa função inteligente em cada linha da coluna 'Origem'.
    df['Origem'] = df['Origem'].apply(padronizar_origem)
    
    return df

# --- ETAPA 3: Dashboard de Análise com Streamlit ---

def criar_dashboard(df):
    """
    Cria e exibe um dashboard interativo com as análises dos dados limpos.
    """
    st.set_page_config(layout="wide")
    
    st.title("🤖 Dashboard de Análise de Vendas")
    st.markdown("Dashboard gerado automaticamente após a limpeza e padronização dos dados.")

    # --- Métricas Principais ---
    st.header("Métricas Gerais")
    col1, col2, col3 = st.columns(3)
    
    total_receita = df['Valores'].sum()
    total_leads = df.shape[0]
    ticket_medio = total_receita / total_leads if total_leads > 0 else 0
    
    col1.metric("Receita Total", f"R$ {total_receita:,.2f}")
    col2.metric("Total de Leads", f"{total_leads}")
    col3.metric("Ticket Médio", f"R$ {ticket_medio:,.2f}")
    
    st.markdown("---")

    # --- Análises Visuais ---
    st.header("Análises Detalhadas")
    col1, col2 = st.columns(2)

    with col1:
        # Análise 1: Funil de Vendas por Etapa
        st.subheader("Funil de Vendas")
        etapa_counts = df['Etapa'].value_counts().sort_index()
        st.bar_chart(etapa_counts)

        # Análise 2: Performance por Origem
        st.subheader("Origem dos Leads")
        origem_counts = df['Origem'].value_counts()
        st.bar_chart(origem_counts)
        
    with col2:
        # Análise 3: Receita por Produto
        st.subheader("Receita por Produto")
        receita_produto = df.groupby('Produto')['Valores'].sum().sort_values(ascending=False)
        st.bar_chart(receita_produto)

        # Análise 4: Leads por Estado (UF)
        st.subheader("Leads por Estado (UF)")
        uf_counts = df['UF'].value_counts()
        st.bar_chart(uf_counts)
    
    # --- Análises Temporais ---
    st.header("Análises Temporais")
    col1, col2 = st.columns(2)
    
    with col1:
        # Análise 5: Leads por Mês
        st.subheader("Leads por Mês")
        mes_counts = df['Mês'].value_counts().sort_index()
        st.bar_chart(mes_counts)
        
    with col2:
        # Análise 6: Leads por Dia da Semana
        st.subheader("Leads por Dia da Semana")
        dia_counts = df['Dia_Semana'].value_counts()
        st.bar_chart(dia_counts)

    # --- Visualização dos Dados ---
    st.markdown("---")
    st.header("Dados Tratados")
    st.dataframe(df)


# --- Bloco Principal de Execução da Automação ---
if __name__ == "__main__":
    # 1. O robô "lê" o arquivo CSV.
    df_bruto = pd.read_csv('clientes_irregular.csv', sep=';')
    
    # 2. O robô executa a limpeza dos dados.
    df_limpo = rodar_robo_limpeza(df_bruto)
    
    # 3. Salva os dados limpos em um novo arquivo
    df_limpo.to_csv('clientes_limpos.csv', index=False, encoding='utf-8')
    print("✅ Dados limpos salvos em 'clientes_limpos.csv'")
    
    # 4. O robô gera e exibe o dashboard.
    criar_dashboard(df_limpo)