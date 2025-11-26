

# Commented out IPython magic to ensure Python compatibility.
# %pwd

# Commented out IPython magic to ensure Python compatibility.
# %cd "C:/Users/ricar/OneDrive/Área de Trabalho/Pandas/Arquivos"

import os
os.listdir()

# Importar bibliotecas
import pandas as pd
import numpy as np
import io
import re
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

print("Bibliotecas importadas!")

# Ler o arquivo df_completo.csv com a estrutura da RFB
df = pd.read_csv("df_completo.csv",
    sep=',',
    encoding='utf-8',
    dtype=str,
    low_memory=False
)

print(f"Arquivo carregado com {len(df):,} registros e {len(df.columns)} colunas.")
df.head(3)

# 1) Ler o txt com o mapeamento "CODIGO":"NOME",
ARQ_MUN = "todos_municipios_sp.txt"

with open(ARQ_MUN, "r", encoding="utf-8") as f:
    raw = f.read()

# 2) Extrair pares com regex
pairs = re.findall(r'"(\d+)"\s*:\s*"([^"]+)"', raw)

# 3) Virar dicionário {codigo: nome}
cod2nome = {cod: nome for cod, nome in pairs}

print(f"Total de códigos no dicionário: {len(cod2nome)}")
list(cod2nome.items())[:5]

# 4) Padronizar código do município na base filtrada (pegar últimos 4 dígitos e zero-preencher)
#    Isso cobre casos onde a coluna 'MUNICIPIO' venha com 3, 4 ou mais dígitos.
cod_pad = (df['MUNICIPIO']
           .astype(str)
           .str.replace(r'\D', '', regex=True)  # remove não-dígitos por segurança
           .str.zfill(4)
           .str[-4:])  # últimos 4 dígitos

# 5) Mapear para nomes
df_ativas_sp = df.copy()
df_ativas_sp['MUNICIPIO_NOME'] = cod_pad.map(cod2nome)

# 6) Checar cobertura do mapeamento
na_count = df_ativas_sp['MUNICIPIO_NOME'].isna().sum()
print(f"Registros sem mapeamento de município: {na_count}")
df_ativas_sp[['MUNICIPIO','MUNICIPIO_NOME']]

def formatar_numero(x, pos):
    return f"{int(x):,}".replace(",", ".")

top10_municipios = (
    df_ativas_sp['MUNICIPIO_NOME']
    .dropna()
    .value_counts()
    .head(10)
)

plt.figure(figsize=(12,6))
ax = top10_municipios.plot(kind="bar", color="#0B4F6C")

ax.yaxis.set_major_formatter(FuncFormatter(formatar_numero))

plt.xlabel("Município")
plt.ylabel("Quantidade de estabelecimentos")
plt.title("Top 10 municípios de SP com mais empresas ativas (números brutos)")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()
plt.show()

ARQ_ZONAS = "municipios_sp_zona_sem_numeracao.csv"  # coluna: nome_municipio,zona

# lê o mapeamento de zonas
df_zonas = pd.read_csv(ARQ_ZONAS, dtype=str)
df_zonas.columns = [c.strip().lower() for c in df_zonas.columns]

# normaliza textos (garante UPPER e tira espaços extras)
for c in ["nome_municipio", "zona"]:
    df_zonas[c] = df_zonas[c].astype(str).str.strip().str.upper()

df_zonas

# carregar zonas
df_zonas = pd.read_csv("municipios_sp_zona_sem_numeracao.csv", dtype=str)
df_zonas.columns = [c.strip().lower() for c in df_zonas.columns]

# normalizar
df_zonas["nome_municipio"] = df_zonas["nome_municipio"].str.strip().str.upper()
df_zonas["zona"] = df_zonas["zona"].str.strip().str.upper()

df_ativas_sp = df_ativas_sp.copy()
df_ativas_sp["MUNICIPIO_NOME"] = df_ativas_sp["MUNICIPIO_NOME"].str.strip().str.upper()

# merge trazendo só a coluna "zona"
df_ativas_sp_zona = (
    df_ativas_sp.merge(
        df_zonas[["nome_municipio", "zona"]],
        left_on="MUNICIPIO_NOME",
        right_on="nome_municipio",
        how="left",
        validate="m:1"
    )
    .drop(columns=["nome_municipio"])
)

# diagnóstico
faltando = df_ativas_sp_zona["zona"].isna().sum()
print(f"Registros sem zona mapeada: {faltando} de {len(df_ativas_sp_zona)}")
df_ativas_sp_zona

# tabela (zona, quantidade)
rank_zonas = (df_ativas_sp_zona
              .groupby("zona", dropna=False)
              .size()
              .reset_index(name="qtde_estabelecimentos_ativos")
              .sort_values("qtde_estabelecimentos_ativos", ascending=False))

rank_zonas.head(20)

# gráfico (todas as zonas, ordenadas por quantidade)
import matplotlib.pyplot as plt

plot_df = rank_zonas.set_index("zona")["qtde_estabelecimentos_ativos"].sort_values(ascending=True)

plt.figure(figsize=(10,6))
plot_df.plot(kind="barh")  # um gráfico por figura, sem definir cores
plt.title("CNPJs ativos por ZONA (SP)")
plt.xlabel("Quantidade de estabelecimentos ativos")
plt.ylabel("Zona")
plt.tight_layout()
plt.show()

df = df_ativas_sp_zona.copy()

# garantir que a data está em datetime
df["DATA_INICIO_ATIVIDADE"] = pd.to_datetime(
    df["DATA_INICIO_ATIVIDADE"], errors="coerce"
)

# criar coluna com o ano
df["ano_inicio"] = df["DATA_INICIO_ATIVIDADE"].dt.year

# tabela ano × zona
serie_zona = (
    df.groupby(["ano_inicio", "zona"])
      .size()
      .unstack("zona")
      .fillna(0)
      .sort_index()
)

# filtrar só de 1980 pra frente
serie_zona = serie_zona[serie_zona.index >= 1980]

# variação percentual ano a ano (por zona)
serie_zona_pct = serie_zona.pct_change() * 100

def resumo_zonas_por_ano(ano, zonas=None):
    """
    Mostra, para o ano escolhido:
      - total bruto acumulado até aquele ano
      - número de empresas abertas no ano
      - número de empresas no ano anterior
      - variação % vs ano anterior
    Se 'zonas' for uma lista, filtra apenas essas zonas.
    """
    if ano not in serie_zona.index:
        print(f"Ano {ano} não encontrado na série.")
        return

    dados_ano = serie_zona.loc[ano]

    # filtrar zonas, caso seja escolhido
    if zonas is not None:
        dados_ano = dados_ano[dados_ano.index.isin(zonas)]

    # valores do ano anterior
    ano_anterior = ano - 1
    if ano_anterior in serie_zona.index:
        dados_anterior = serie_zona.loc[ano_anterior].reindex(dados_ano.index)
    else:
        dados_anterior = pd.Series(0, index=dados_ano.index)

    # variação percentual
    pct_var = ((dados_ano - dados_anterior) / dados_anterior.replace(0, pd.NA)) * 100

    # total acumulado até aquele ano
    acumulado = (
        serie_zona.loc[:ano]                # todos os anos até o ano escolhido
                  .sum()                    # soma horizontal por zona
                  .reindex(dados_ano.index) # filtra zonas específicas se houver
                  .astype(int)
    )

    resumo = pd.DataFrame({
        "zona": dados_ano.index,
        "empresas_no_ano": dados_ano.values.astype(int),
        "empresas_ano_anterior": dados_anterior.values.astype(int),
        "variacao_percentual_vs_ano_anterior": pct_var.round(2),
        "total_aberto_ate_o_ano": acumulado.values.astype(int)
    })

    print(f"\n📅 Ano analisado: {ano}")
    print(resumo.to_string(index=False))

    # gráfico do ano escolhido
    plt.figure(figsize=(10,5))
    plt.bar(resumo["zona"], resumo["empresas_no_ano"])
    plt.title(f"Empresas abertas por zona em {ano}")
    plt.xlabel("Zona")
    plt.ylabel("Quantidade de empresas")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.show()

resumo_zonas_por_ano(ano=2023)

from IPython.display import display

def ranking_cnae_por_zona(ano, zonas=None, top_n=3):
    """
    Para o ano escolhido:
      - Top N CNAEs por zona no ano
      - CNAE mais aberto até o ano (acumulado)
    Tudo em UMA tabela por zona:
      ranking_ano | DESCRICAO_CNAE | qtd (ano) | total_ate_ano | eh_top_acumulado
    """
    # filtrar ano
    df_ano = df[df["ano_inicio"] == ano]

    if zonas is not None:
        df_ano = df_ano[df_ano["zona"].isin(zonas)]

    if df_ano.empty:
        print(f"Nenhuma empresa encontrada no ano {ano} com esse filtro.")
        return

    print(f"\n📅 Ano selecionado: {ano}")

    zonas_validas = [z for z in df_ano["zona"].unique() if isinstance(z, str)]
    zonas_validas = sorted(zonas_validas)
    print(f"📍 Zonas consideradas: {zonas_validas}")

    # ---------- 1️⃣ TOP N CNAEs POR ZONA NO ANO ----------
    topN = (
        df_ano.groupby(["zona", "DESCRICAO_CNAE"])
              .size()
              .reset_index(name="qtd")
              .sort_values(["zona", "qtd"], ascending=[True, False])
              .groupby("zona")
              .head(top_n)
    )

    # ---------- 2️⃣ CNAE MAIS ABERTO ATÉ O ANO (ACUMULADO) ----------
    df_acumulado = df[df["ano_inicio"] <= ano]
    if zonas is not None:
        df_acumulado = df_acumulado[df_acumulado["zona"].isin(zonas)]

    # todos os CNAEs com total acumulado
    acumulado = (
        df_acumulado.groupby(["zona", "DESCRICAO_CNAE"])
                    .size()
                    .reset_index(name="total_ate_ano")
    )

    # top 1 acumulado por zona (só pra marcar eh_top_acumulado)
    top_acumulado = (
        acumulado.sort_values(["zona", "total_ate_ano"], ascending=[True, False])
                 .groupby("zona")
                 .head(1)
    )

    # ---------- 3️⃣ JUNTAR TUDO EM UMA TABELA POR ZONA ----------
    # 3.0 — merge só com o ranking do ano (LEFT, não OUTER)
    merged = topN.merge(
        acumulado,
        on=["zona", "DESCRICAO_CNAE"],
        how="left"
    )

    # 3.1 — garantir total acumulado como int
    merged["total_ate_ano"] = merged["total_ate_ano"].fillna(0).astype(int)

    # 3.2 — recalcular SEMPRE o qtd (ano) para todos os CNAEs presentes em merged
    qtd_ano = (
        df_ano.groupby(["zona", "DESCRICAO_CNAE"])
              .size()
              .rename("qtd")
    )

    merged = merged.set_index(["zona", "DESCRICAO_CNAE"])
    merged["qtd"] = qtd_ano.reindex(merged.index).fillna(0).astype(int)
    merged = merged.reset_index()

    # 3.3 — acrescentar o CNAE top acumulado se ele NÃO estiver no topN
    merged_idx = merged.set_index(["zona", "DESCRICAO_CNAE"]).index
    top_idx = top_acumulado.set_index(["zona", "DESCRICAO_CNAE"]).index

    faltando_idx = top_idx.difference(merged_idx)
    if len(faltando_idx) > 0:
        extra = top_acumulado.set_index(["zona", "DESCRICAO_CNAE"]).loc[faltando_idx].reset_index()
        # pegar qtd desse CNAE no ano (pode ser 0)
        extra = extra.set_index(["zona", "DESCRICAO_CNAE"])
        extra["qtd"] = qtd_ano.reindex(extra.index).fillna(0).astype(int)
        extra = extra.reset_index()
        merged = pd.concat([merged, extra], ignore_index=True)

    # 3.4 — marcar qual linha é o CNAE top acumulado na zona
    merged_idx = merged.set_index(["zona", "DESCRICAO_CNAE"]).index
    merged["eh_top_acumulado"] = merged_idx.isin(top_idx)

       # 3.5 ✅ calcular ranking dentro da zona, baseado em TODOS os CNAEs do ano (df_ano)

    # tabela completa do ano: zona x CNAE x qtd
    full_counts = (
        df_ano.groupby(["zona", "DESCRICAO_CNAE"])
              .size()
              .reset_index(name="qtd")
    )

    # ordenar por qtd e calcular ranking numérico por zona (1º, 2º, 3º…)
    full_counts = full_counts.sort_values(["zona", "qtd"], ascending=[True, False])
    full_counts["ranking_ano_num"] = (
        full_counts.groupby("zona")["qtd"]
                   .rank(method="min", ascending=False)
                   .astype(int)
    )

    # criar mapa (zona, CNAE) -> ranking
    rank_map = (
        full_counts.set_index(["zona", "DESCRICAO_CNAE"])["ranking_ano_num"]
    )

    # aplicar esse ranking ao merged (que tem só top_n + top_acumulado)
    merged_idx = merged.set_index(["zona", "DESCRICAO_CNAE"]).index
    merged["ranking_ano_num"] = rank_map.reindex(merged_idx).values

    # converter para "1º", "2º", ...
    merged["ranking_ano"] = merged["ranking_ano_num"].astype(int).astype(str) + "º"


    print("\n🏆 RANKING DE CNAE POR ZONA (ANO + ACUMULADO):")

    for zona, bloco in (
        merged.sort_values(["zona", "ranking_ano_num"])
              .groupby("zona")
    ):
        print(f"\n=== ZONA: {zona} ===")
        display(
            bloco[["ranking_ano", "DESCRICAO_CNAE", "qtd", "total_ate_ano", "eh_top_acumulado"]]
            .reset_index(drop=True)
        )

    return None

ranking_cnae_por_zona(ano=2025, top_n=7, zonas=["GRANDE SP"])

zona_alvo = "GRANDE SP"

top_cnaes = (
    df[df["zona"] == zona_alvo]["DESCRICAO_CNAE"]
      .value_counts()
      .head(5)
)

top_cnaes.plot(kind="pie", autopct="%1.1f%%", figsize=(7,7))
plt.ylabel("")
plt.title(f"Top 5 CNAEs em {zona_alvo} (% de empresas)")
plt.tight_layout()
plt.show()

cnaes_alvo = [
    "Cabeleireiros, manicure e pedicure",
    "Comércio varejista de artigos do vestuário e acessórios"
]

df_c = df[df["DESCRICAO_CNAE"].isin(cnaes_alvo)]

serie_c = (
    df_c.groupby(["ano_inicio", "DESCRICAO_CNAE"])
        .size()
        .unstack("DESCRICAO_CNAE")
        .fillna(0)
        .sort_index()
)

serie_c.plot(kind="line", figsize=(10,5))
plt.title("Evolução de aberturas por CNAE selecionado")
plt.xlabel("Ano")
plt.ylabel("Qtd de empresas")
plt.tight_layout()
plt.show()