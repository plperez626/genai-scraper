import pandas as pd

def collect_taaft_urls():
    taaft_urls_df = pd.read_csv("scraper/taaft_urls_list.csv")
    return taaft_urls_df

if __name__ == "__main__":
    urls_df = collect_taaft_urls()
    print(len(urls_df))
    print(urls_df)