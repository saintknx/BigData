import pandas as pd
import glob
import os

# Caminho da pasta
caminho = r"C:\Users\Kaua Sousa\Desktop\Big Data\Projeto"

# Arquivo final
saida = os.path.join(caminho, "estabelecimentos_completo.csv")

# Lista oficial de colunas
colunas_estabelecimentos = [
    "CNPJ_BASICO",
    "CNPJ_ORDEM",
    "CNPJ_DV",
    "IDENTIFICADOR_MATRIZ_FILIAL",
    "NOME_FANTASIA",
    "SITUACAO_CADASTRAL",
    "DATA_SITUACAO_CADASTRAL",
    "MOTIVO_SITUACAO_CADASTRAL",
    "NOME_CIDADE_EXTERIOR",
    "PAIS",
    "DATA_INICIO_ATIVIDADE",
    "CNAE_FISCAL_PRINCIPAL",
    "CNAE_FISCAL_SECUNDARIA",
    "TIPO_LOGRADOURO",
    "LOGRADOURO",
    "NUMERO",
    "COMPLEMENTO",
    "BAIRRO",
    "CEP",
    "UF",
    "MUNICIPIO",
    "DDD_1",
    "TELEFONE_1",
    "DDD_2",
    "TELEFONE_2",
    "DDD_FAX",
    "FAX",
    "CORREIO_ELETRONICO",
    "SITUACAO_ESPECIAL",
    "DATA_SITUACAO_ESPECIAL"
]

# Localiza os arquivos (estabelecimentos0.csv ... estabelecimentos9.csv)
arquivos = sorted(glob.glob(os.path.join(caminho, "estabelecimentos*.csv")))

print(f"{len(arquivos)} arquivos encontrados:")
for a in arquivos:
    print(" -", os.path.basename(a))

# Remove o arquivo final se já existir
if os.path.exists(saida):
    os.remove(saida)

# Tamanho do chunk (linhas por vez)
chunk_size = 500_000  # meio milhão de linhas por leitura

# Loop pelos arquivos
for i, arquivo in enumerate(arquivos):
    print(f"\n🔹 Processando {arquivo}...")
    
    # Lê o arquivo em pedaços
    reader = pd.read_csv(
        arquivo,
        sep=';',              # ajuste se o separador for outro
        header=None,
        names=colunas_estabelecimentos,
        dtype=str,
        chunksize=chunk_size,
        low_memory=True,
        encoding='latin1'
    )
    
    # Escreve cada pedaço no arquivo final
    for j, chunk in enumerate(reader):
        modo = 'w' if (i == 0 and j == 0) else 'a'  # 'w' apenas na primeira escrita
        header = (i == 0 and j == 0)                # cabeçalho só uma vez
        chunk.to_csv(saida, mode=modo, index=False, sep=';', header=header, encoding='utf-8-sig')
        
        print(f"   → Chunk {j+1} gravado ({len(chunk):,} linhas)")
    
    print(f"✅ Arquivo {os.path.basename(arquivo)} concluído.")

print("\n🎉 Todos os arquivos foram unidos com sucesso!")
print(f"📁 Arquivo final salvo em:\n{saida}")
