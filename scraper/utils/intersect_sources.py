import pandas as pd
import numpy as np
from itertools import combinations
from scraper.sources.gpte import scrape_gpte
from scraper.sources.ai_collection_github import scrape_ai_collection_github
from scraper.sources.taaft import collect_taaft_urls
from scraper.sources.awesome_github import scrape_awesome_github

def create_intersection_matrix(dataframes):
    # Get unique names of all sources
    sources = list(dataframes.keys())
    
    # Create an empty DataFrame for the matrix
    matrix = pd.DataFrame(index=sources, columns=sources)
    
    # Fill the matrix
    for i, source1 in enumerate(sources):
        for j, source2 in enumerate(sources):
            if i <= j:  # We only need to fill the upper triangle (including diagonal)
                # Get URLs from both sources
                urls1 = set(dataframes[source1]['website_url'])
                urls2 = set(dataframes[source2]['website_url'])
                
                # Calculate intersection
                intersection = urls1.intersection(urls2)
                
                # Store the count of intersecting URLs
                matrix.loc[source1, source2] = len(intersection)
    
    # Fill the lower triangle with NaN
    matrix = matrix.where(np.triu(np.ones(matrix.shape)).astype(bool))
    
    return matrix

def test_all_intersections(dataframes):
    sources = list(dataframes.keys())
    n = len(sources)

    for r in range(2, n + 1):
        print(f"\nTesting intersections with {r} dataframes:")
        for combo in combinations(sources, r):
            # Get URLs from all sources in the combination
            all_urls = set(dataframes[combo[0]]['website_url'])
            for source in combo[1:]:
                all_urls.intersection_update(set(dataframes[source]['website_url']))
            
            # Print the result
            print(f"Intersection of {' + '.join(combo)}: {len(all_urls)} unique URLs")

if __name__=="__main__":
    # Collect data from various sources
    awesome_github_urls = scrape_awesome_github()
    ai_collection_github_urls = scrape_ai_collection_github()
    gpte_urls = scrape_gpte()
    taaft_urls = collect_taaft_urls()
    aixploria_urls = pd.read_csv("aixploria_generative_ai_websites_deduplicated.csv")

    # Create a dictionary of dataframes
    dataframes = {
        'gpte': gpte_urls,
        'awesome_github': awesome_github_urls,
        'ai_collection': ai_collection_github_urls,
        'aixploria':  aixploria_urls,
        'taaft': taaft_urls
    }

    # Create the intersection matrix for pairs
    result_matrix = create_intersection_matrix(dataframes)

    # Display the matrix
    print("Intersection matrix for pairs of dataframes:")
    print(result_matrix)

    # Optionally, save to CSV
    result_matrix.to_csv('intersection_matrix.csv')

    # Test all combinations of intersections
    test_all_intersections(dataframes)