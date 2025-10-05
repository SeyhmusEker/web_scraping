import json
import requests
from bs4 import BeautifulSoup
import pandas as pd

URL = "https://www.imdb.com/chart/moviemeter"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

def fetch_soup(url: str) -> BeautifulSoup:
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def extract_titles_from_next_data(soup: BeautifulSoup):
    """
    IMDb bu sayfayı Next.js ile render ediyor ve veriyi __NEXT_DATA__ içinde JSON olarak gömüyor.
    Buradan film öğelerini çıkarıyoruz.
    """
    script = soup.select_one("script#__NEXT_DATA__")
    if not script or not script.string:
        return []

    data = json.loads(script.string)

    # JSON içinde derine gömülü olabilir; güvenli olması için recursive tarama yapalım.
    results = {}
    def walk(node):
        if isinstance(node, dict):
            # Bir Title nesnesi tipik olarak id + titleText + ratingsSummary içerir
            if "id" in node and "titleText" in node:
                tid = node.get("id")
                # duplicates engelle
                if tid and tid not in results:
                    results[tid] = node
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for x in node:
                walk(x)

    walk(data)

    movies = []
    for tid, item in results.items():
        # Başlık
        title = (item.get("titleText") or {}).get("text", "")

        # Yıl (farklı alanlarda olabilir)
        year = (
            (item.get("releaseYear") or {}).get("year")
            or (item.get("releaseDate") or {}).get("year")
            or ""
        )

        # Puan
        rating = (item.get("ratingsSummary") or {}).get("aggregateRating")
        # Sayısal değilse None yap
        if isinstance(rating, (int, float)):
            rating_val = float(rating)
        else:
            rating_val = None

        # Link
        link = f"https://www.imdb.com/title/{tid}/" if tid else ""

        # Sadece başlığı olanları al
        if title:
            movies.append({
                "title": title,
                "year": year,
                "rating": rating_val,
                "link": link
            })

    return movies

def main():
    soup = fetch_soup(URL)
    movies = extract_titles_from_next_data(soup)

    print(f"Toplanan film sayısı: {len(movies)}")
    for m in movies[:5]:
        print(m)

    df = pd.DataFrame(movies, columns=["title", "year", "rating", "link"])
    df.to_excel("imdb_popular.xlsx", index=False)
    print("✅ Excel oluşturuldu: imdb_popular.xlsx")

if __name__ == "__main__":
    main()
