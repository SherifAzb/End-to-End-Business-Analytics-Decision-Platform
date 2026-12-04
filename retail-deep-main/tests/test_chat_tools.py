import unittest

import _path  # noqa: F401
import chat_tools as t


class Tools(unittest.TestCase):
    def setUp(self):
        self.state = {}
        (self.search, self.get, self.compare, self.deals, self.price, self.suggest, self.show) = t.make_tools(self.state)

    def test_search_arabic_and_english(self):
        self.assertEqual({r['name'] for r in self.search('لبن')}, {'Milk 1L', 'Milk 500ml'})
        self.assertIn('Baladi Bread Pack', [r['name'] for r in self.search('عايز عيش وبيض')])
        self.assertTrue(all('Chicken' in r['name'] or 'chicken' in r['name'].lower() for r in self.search('chicken')[:3]))
        self.assertEqual(self.search('zzzz')['note'], 'no match')

    def test_unknown_ids_never_raise(self):
        self.assertIn('error', self.get('P999'))
        self.assertIn('error', self.price(['nope']))
        self.assertIn('error', self.show(['nope']))

    def test_bundle_price_matches_csv(self):
        p = self.price(['P001', 'P013', 'P022'])
        self.assertAlmostEqual(p['regular_total'], 124.88, places=2)
        self.assertAlmostEqual(p['total'], 106.15, places=2)
        self.assertEqual(len(p['bundles_applied']), 1)
        self.assertEqual(self.state['basket']['total'], p['total'])

    def test_quantity_and_partial_bundle(self):
        p = self.price(['P001', 'P001', 'P013', 'P022', 'P040'])
        self.assertEqual(sorted(i['qty'] for i in p['items']), [1, 1, 1, 2])
        self.assertGreater(p['saved'], 0)
        self.assertAlmostEqual(p['total'], p['regular_total'] - p['saved'], places=2)

    def test_no_bundle_without_all_items(self):
        p = self.price(['P001', 'P013'])
        self.assertEqual(p['saved'], 0)

    def test_budget_is_respected(self):
        for budget in (80, 150, 300, 600):
            b = self.suggest(budget)
            self.assertLessEqual(b['total'], budget)
            self.assertAlmostEqual(b['left'], budget - b['total'], places=2)
        self.assertIn('error', self.suggest(5))

    def test_seed_is_kept(self):
        b = self.suggest(200, ['P007'])
        self.assertIn('P007', [i['id'] for i in b['items']])

    def test_deals_sorted_by_saving(self):
        d = self.deals(limit=5)
        self.assertEqual([x['saved'] for x in d], sorted((x['saved'] for x in d), reverse=True))

    def test_show_products_merges_and_caps(self):
        self.show(['P001', 'P002'])
        self.show(['P002', 'P003', 'P004', 'P005', 'P006', 'P007', 'P008'])
        ids = [c['id'] for c in self.state['cards']]
        self.assertEqual(len(ids), 6)
        self.assertEqual(len(set(ids)), 6)
        self.assertGreater(self.show(['P001']) and [c for c in self.state['cards'] if c['id'] == 'P001'][0]['bundle_saved'], 0)

    def test_catalogue_prompt_lists_every_visible_product(self):
        self.assertEqual(len(t.catalog_lines().splitlines()), len(t._VISIBLE))


if __name__ == '__main__':
    unittest.main()
