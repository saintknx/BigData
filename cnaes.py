import pandas as pd

# Importar com separador correto e mantendo zeros à esquerda
cnaes_atualizado = pd.read_csv('cnaes.csv', 
                            encoding='latin-1',
                            sep=';',  # Separador correto
                            dtype={'CNAE_FISCAL_PRINCIPAL': str},  # Manter como string para preservar zeros
                            header=None,
                            names=['CNAE_FISCAL_PRINCIPAL', 'DESCRICAO_CNAE'])  # Nomear colunas diretamente

print("✅ Arquivo CNAE importado corretamente!")
print(f"Total de CNAEs: {len(cnaes_atualizado)}")
print(f"Primeiras entradas:")
print(cnaes_atualizado.head(10))

# Salva
cnaes_atualizado.to_csv('cnaes_atualizado.csv', index=False, encoding='utf-8')
print("Arquivo salvo!")