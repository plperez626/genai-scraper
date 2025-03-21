import requests
from bs4 import BeautifulSoup
import json

def scrape_ai_websites():
    url = "https://pandia.pro/liste-des-sites-web-et-applications-ia-intelligence-artificielle/"
    ai_websites = []

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    try:
        print(f"Scraping AI websites from: {url}")
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find all directory items
        directory_items = soup.find_all('div', class_='directory_type')
        
        for item in directory_items:
            try:
                name_elem = item.find('h3')
                url_elem = item.find('a')
                
                if name_elem and url_elem:
                    name = name_elem.text.strip()
                    website_url = url_elem['href']
                    
                    ai_websites.append({
                        'name': name,
                        'url': website_url
                    })
                    print(f"Collected: {name} - {website_url}")
            except Exception as e:
                print(f"Error processing item: {e}")

        return ai_websites

    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return ai_websites

# Main execution
if __name__ == "__main__":
    results = scrape_ai_websites()
    print(f"Total AI websites collected: {len(results)}")

    # Save the results to a JSON file
    with open('ai_websites_pandia.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=4)

    print("Results saved to ai_websites_pandia.json")