import pandas as pd

def collect_gpte_urls():
    gpte_urls = pd.read_csv("collectors/gpte.csv")
    return gpte_urls

if __name__ == "__main__":
    urls_df = collect_gpte_urls()
    print(urls_df)