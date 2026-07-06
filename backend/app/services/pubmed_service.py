"""
PubMed search — NCBI E-utilities API (free)
Uses synchronous httpx to work with LangChain tools.
"""
import httpx

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


def search_pubmed(query: str, max_results: int = 5) -> list[str]:
    """Search PubMed, return PMID list"""
    params = {
        "db": "pubmed",
        "term": query,
        "retmax": max_results,
        "retmode": "json",
        "sort": "relevance",
    }
    with httpx.Client(timeout=15) as client:
        resp = client.get(ESEARCH_URL, params=params)
        if resp.status_code != 200:
            return []
        data = resp.json()
        return data.get("esearchresult", {}).get("idlist", [])


def get_summaries(pmids: list[str]) -> list[dict]:
    """Get article summaries"""
    if not pmids:
        return []
    params = {"db": "pubmed", "id": ",".join(pmids), "retmode": "json"}
    with httpx.Client(timeout=15) as client:
        resp = client.get(ESUMMARY_URL, params=params)
        if resp.status_code != 200:
            return []
        data = resp.json()
        results = data.get("result", {})
        articles = []
        for pmid in pmids:
            info = results.get(pmid, {})
            if isinstance(info, dict):
                authors = []
                for a in info.get("authors", [])[:3]:
                    authors.append(a.get("name", ""))
                articles.append({
                    "pmid": pmid,
                    "title": info.get("title", "No title"),
                    "journal": info.get("source", ""),
                    "pubdate": info.get("pubdate", ""),
                    "authors": ", ".join(authors),
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                })
        return articles


def search_pubmed_formatted(query: str, max_results: int = 5) -> str:
    """Search PubMed and return formatted results — synchronous"""
    pmids = search_pubmed(query, max_results)
    if not pmids:
        return f"No PubMed results found for '{query}'. Try different keywords."

    articles = get_summaries(pmids)
    if not articles:
        return "Failed to fetch article details. Try again later."

    lines = [f"📚 PubMed results for '{query}' ({len(articles)} found)"]
    for i, a in enumerate(articles, 1):
        authors = a["authors"]
        if len(authors) > 80:
            authors = authors[:80] + "..."
        lines.append(
            f"\n{i}. {a['title']}\n"
            f"   {a['journal']} · {a['pubdate']}\n"
            f"   {authors}\n"
            f"   {a['url']}"
        )

    return "\n".join(lines)
