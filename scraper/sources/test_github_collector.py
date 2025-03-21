import unittest
import pandas as pd
from scrape_awesome_github import split_sections, keep_first_appearance, parse_markdown, scrape_awesome_github

class TestGithubCollector(unittest.TestCase):

    def test_split_sections(self):
        text = "## Section 1\nContent 1\n## Section 2\nContent 2"
        titles, contents = split_sections(text)
        self.assertEqual(titles, ['Section 1', 'Section 2'])
        self.assertEqual(contents, ['\nContent 1\n', '\nContent 2'])

    def test_keep_first_appearance(self):
        input_list = [('A', 'Content A'), ('B', 'Content B'), ('A', 'Content A2')]
        result = keep_first_appearance(input_list)
        self.assertEqual(result, [('A', 'Content A'), ('B', 'Content B')])

    def test_parse_markdown(self):
        content = "[Website](https://example.com) - Description"
        df = parse_markdown(content)
        self.assertEqual(len(df), 1)
        self.assertEqual(df.iloc[0]['website_name'], 'Website')
        self.assertEqual(df.iloc[0]['website_link'], 'https://example.com')
        self.assertEqual(df.iloc[0]['website_description'], 'Description')

    def test_scrape_awesome_github(self):
        df = scrape_awesome_github()
        self.assertIsInstance(df, pd.DataFrame)
        self.assertGreater(len(df), 0)
        self.assertEqual(set(df.columns), {'website_name', 'website_link', 'website_description'})

if __name__ == '__main__':
    unittest.main()