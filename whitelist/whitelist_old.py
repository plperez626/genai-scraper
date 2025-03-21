import pandas as pd

def collect_whitelist_urls():
    whitelist_urls_df = pd.read_csv("sources/whitelist.csv")
    return whitelist_urls_df

if __name__ == "__main__":
    urls_df = collect_whitelist_urls()
    print(urls_df)