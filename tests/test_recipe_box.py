""" Tests for recipe_box, offline: the network is replaced by fixed HTML. """
import json
import os
import tempfile
import unittest
from unittest import mock

import recipe_box

RECIPE = {
    '@context': 'https://schema.org',
    '@type': 'Recipe',
    'name': 'Plain Toast',
    'recipeYield': '2 slices',
    'totalTime': 'PT5M',
    'recipeIngredient': ['2 slices bread', '1 tbsp butter'],
    'recipeInstructions': [
        {'@type': 'HowToStep', 'text': 'Toast the bread.'},
        {'@type': 'HowToStep', 'text': 'Spread with butter.'},
    ],
}
HTML = ('<html><head><title>Plain Toast</title><script type="application/ld+json">'
        + json.dumps(RECIPE) + '</script></head><body></body></html>')
URL = 'https://toast.example/plain-toast'


class Response:
    text = HTML


class ScrapeTest(unittest.TestCase):
    def test_scrape_calls_scrape_me_with_the_url_only(self):
        with mock.patch.object(recipe_box, 'scrape_me') as scrape_me:
            recipe_box.scrape(URL)
        scrape_me.assert_called_once_with(URL)

    def test_wild_mode_reads_schema_org_data_from_any_site(self):
        with mock.patch.object(recipe_box.url_getter, 'get', return_value=Response()) as get:
            scraper = recipe_box.scrape(URL, wild_mode=True)
        get.assert_called_once_with(URL)
        self.assertEqual(scraper.title(), 'Plain Toast')
        self.assertEqual(scraper.ingredients(), ['2 slices bread', '1 tbsp butter'])

    def test_an_unknown_site_without_wild_mode_is_not_implemented(self):
        with mock.patch.object(recipe_box, 'scrape_me',
                               side_effect=recipe_box.WebsiteNotImplementedError('toast.example')):
            with self.assertRaises(recipe_box.WebsiteNotImplementedError):
                recipe_box.scrape(URL)


class ProcessRecipeTest(unittest.TestCase):
    def test_the_recipe_file_has_the_recipe_box_layout(self):
        with mock.patch.object(recipe_box.url_getter, 'get', return_value=Response()):
            scraper = recipe_box.scrape(URL, wild_mode=True)
        with tempfile.TemporaryDirectory() as folder:
            # No image: the image download fails, as it would offline.
            with mock.patch.object(recipe_box.url_getter, 'get', side_effect=OSError), \
                    mock.patch('builtins.print'):
                recipe_box.process_recipe({'recipe_box': folder}, scraper, URL)
            with open(os.path.join(folder, 'plain toast.md')) as f:
                text = f.read()
        self.assertEqual(text, '\n'.join([
            '# Plain Toast',
            '',
            '## Notes',
            '',
            '## Metadata',
            'Yields: 2 slices',
            'Total Time: 5',
            '',
            '## Ingredients',
            '* 2 slices bread',
            '* 1 tbsp butter',
            '',
            '## Instructions',
            '1. Toast the bread.',
            '1. Spread with butter.',
            '',
            '[{0}]({0})'.format(URL),
            '',
        ]))


if __name__ == '__main__':
    unittest.main()
