import requests

import requests
import urllib.parse

def get_publication_name_from_doi(doi):
    url = f"https://api.crossref.org/works/{doi}"
    response = requests.get(url)

    if response.status_code == 200:
        data = response.json()
        item = data.get("message", {})
        title = item.get("title", ["Título não encontrado"])[0]
        container_title = item.get("container-title", ["Periódico/Conferência desconhecido"])[0]
        publisher = item.get("publisher", "Editora desconhecida")

        return container_title
    else:
        return ""


def get_publication_name_from_title(title):
    query = urllib.parse.quote(title)
    url = f"https://api.crossref.org/works?query.title={query}&rows=1"
    response = requests.get(url)

    if response.status_code == 200:
        data = response.json()
        items = data.get("message", {}).get("items", [])
        if items:
            item = items[0]
            found_title = item.get("title", ["Título não encontrado"])[0]
            container = item.get("container-title", ["Periódico/Conferência desconhecido"])[0]
            doi = item.get("DOI", "DOI não encontrado")

            return container
        else:
            return ""
    else:
        return ""

# Exemplo:
get_publication_name_from_title("Immersive Modeling Framework for Training Applications")


# Exemplo de uso:
get_publication_name_from_doi("10.1109/ICALT58122.2023.00087")
