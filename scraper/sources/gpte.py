import pandas as pd

def scrape_gpte():
    gpte_urls_df = pd.read_csv("scraper/sources/gpte.csv")
    return gpte_urls_df

if __name__ == "__main__":
    urls_df = scrape_gpte()
    print(urls_df)