import csv
import pdfplumber
import re

# Caminho do PDF de entrada
arquivo_pdf = "tabela_qualis.pdf"

# Caminho do CSV de saída
arquivo_csv = "saida.csv"

# Texto de rodapé a ignorar
rodape = "Coordenação de Aperfeiçoamento de Pessoal de Nível Superior        Diretoria de Avaliação DAV/CAPES"

# Cabeçalho que indica o início da tabela
cabecalho_alvo = ["Sigla", "Nome do evento", "Estrato"]

dados = []
comecar_coleta = False

def limpar_texto(texto):
    """Remove quebras de linha e múltiplos espaços."""
    if not texto:
        return ""
    # Substitui quebras de linha por espaço e remove excesso de espaços
    return re.sub(r'\s+', ' ', texto.strip())

with pdfplumber.open(arquivo_pdf) as pdf:
    for pagina in pdf.pages:
        tabelas = pagina.extract_tables()
        
        for tabela in tabelas:
            for linha in tabela:
                if not linha:
                    continue
                
                # Limpa o conteúdo das células (remove \n, múltiplos espaços etc.)
                linha_limpa = [limpar_texto(c) for c in linha]

                # Ignora linhas com o texto de rodapé
                if any(rodape in c for c in linha_limpa if c):
                    continue

                # Detecta o cabeçalho
                if all(chave.lower() in [c.lower() for c in linha_limpa] for chave in cabecalho_alvo):
                    comecar_coleta = True
                    continue  # pula a linha do cabeçalho

                # Coleta os dados após o cabeçalho
                if comecar_coleta and len(linha_limpa) >= 3:
                    valores = linha_limpa[:3]
                    dados.append(tuple(valores))

# Escreve o CSV
with open(arquivo_csv, "w", newline="", encoding="utf-8") as csvfile:
    writer = csv.writer(csvfile, delimiter=';')
    writer.writerow(["sigla", "nome_conferencia", "qualis"])
    writer.writerows(dados)

print(f"✅ CSV '{arquivo_csv}' gerado com {len(dados)} linhas extraídas após o cabeçalho.")
