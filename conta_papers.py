import json
import os
from scholarly import scholarly
from rapidfuzz import fuzz, process
import time
from publication_info import *
import re

def fetch_scholar_papers(profile_id):
    """Busca todos os papers completos do pesquisador via scholarly."""
    author = scholarly.search_author_id(profile_id)
    author = scholarly.fill(author, sections=["publications"])
    papers = []

    for i, pub in enumerate(author["publications"], start=1):
        try:
            pub_complete = scholarly.fill(pub)
            bib = pub_complete.get("bib", {})
            title = bib.get("title", "").strip()
            venue = (
                bib.get("venue")
                or bib.get("journal")
                or bib.get("booktitle")
                or "X"
            )
            doi = bib.get("doi") or pub_complete.get("doi") or "X"
            
            if venue == "X" :
                venue = get_publication_name_from_title(title)

                if venue != "X" and doi != "X":
                    venue = get_publication_name_from_doi(doi)
            
            papers.append({"title": title, "venue": venue, "doi": doi})
            print(f"✅ [{i}/{len(author['publications'])}] {title[:50]}... → {venue} | DOI: {doi}")
            time.sleep(1.5)
        except Exception as e:
            print(f"⚠️ Erro ao coletar publicação {i}: {e}")
            time.sleep(2)

    return papers

def load_qualis_table(csv_path):
    """Carrega tabela Qualis (CSV com colunas: nome, estrato)."""
    qualis = {}
    siglas = {}
    with open(csv_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split(";")
            if len(parts) >= 3:
                sigla = parts[0].strip()
                nome = parts[1].strip()
                estrato = parts[2].strip()
                qualis[nome] = estrato
                siglas[sigla] = estrato

    return qualis, siglas

def normalize_text(text):
    if not text:
        return ""
    import re
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def find_best_qualis_match(venue, qualis_dict, siglas_dict, threshold=85):
    if not venue:
        return "X"

    # Normaliza texto
    def normalize_text(text):
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    venue_norm = normalize_text(venue)
    qualis_norm_map = {normalize_text(k): v for k, v in qualis_dict.items()}

    # --- 1️⃣ Tenta correspondência aproximada pelo nome ---
    best_match = process.extractOne(
        venue_norm, qualis_norm_map.keys(), scorer=fuzz.token_sort_ratio
    )
    if best_match and best_match[1] >= threshold:
        return qualis_norm_map[best_match[0]]

    # --- 2️⃣ Tenta extrair sigla entre parênteses ---
    sigla_match = re.search(r"\(([^)]+)\)", venue)
    if sigla_match:
        sigla = sigla_match.group(1).strip().upper()
        if siglas_dict and sigla in siglas_dict:
            return siglas_dict[sigla]

    # --- 3️⃣ Não encontrou ---
    return "X"

def recalculate_from_existing(json_path):
    """Recalcula venues e contagens Qualis a partir do JSON existente."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    old_venues = {}

    for venue_item in data['venues']:
        old_venues[venue_item['venue']] = venue_item['qualis']

    papers = data.get("papers", [])
    venues_map = {}
    qualis_count = {}

    for paper in papers:
        title = paper.get("title")
        venue = paper.get("venue")
        estrato = old_venues[venue]
        venues_map[venue] = estrato
        qualis_count[estrato] = qualis_count.get(estrato, 0) + 1

    venues_list = [{"venue": v, "qualis": q} for v, q in venues_map.items()]
    qualis_count_list = [{"qualis": q, "count": c} for q, c in qualis_count.items()]

    data["venues"] = venues_list
    data["qualis_counts"] = qualis_count_list

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"♻️ JSON atualizado com novas contagens em: {json_path}")

def main(profile_id, qualis_csv, output_json):
    qualis, siglas = load_qualis_table(qualis_csv)

    # Se já existir JSON, apenas recalcula
    if os.path.exists(output_json):
        print("📄 JSON existente encontrado, recalculando Qualis...")
        recalculate_from_existing(output_json)
        return

    # Caso contrário, faz scraping normal
    print("🔍 Coletando publicações completas do Google Scholar...")
    papers = fetch_scholar_papers(profile_id)

    papers_list = []
    venues_map = {}
    qualis_count = {}

    for paper in papers:
        title = paper["title"]
        venue = paper["venue"]
        doi = paper["doi"]

        estrato = find_best_qualis_match(venue, qualis, siglas)
        papers_list.append({"title": title, "venue": venue, "doi": doi})
        venues_map[venue] = estrato
        qualis_count[estrato] = qualis_count.get(estrato, 0) + 1

    venues_list = [{"venue": v, "qualis": q} for v, q in venues_map.items()]
    qualis_count_list = [{"qualis": q, "count": c} for q, c in qualis_count.items()]

    result = {
        "papers": papers_list,
        "venues": venues_list,
        "qualis_counts": qualis_count_list,
    }

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Resultado salvo em {output_json}")
    print(f"📚 Total de papers analisados: {len(papers_list)}")

if __name__ == "__main__":
    scholar_url = "https://scholar.google.com.br/citations?user=jnwOY5wAAAAJ".strip()
    #scholar_url = "https://scholar.google.com.br/citations?user=4G-g1BQAAAAJ".strip()
    # Exemplo: https://scholar.google.com.br/citations?user=jnwOY5wAAAAJ
    profile_id = scholar_url.split("user=")[-1].split("&")[0]
    qualis_csv = "tabela_qualis.csv"
    output_json = "ingrid_winkler.jon"
    main(profile_id, qualis_csv, output_json)
