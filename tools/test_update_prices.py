import unittest
from update_prices import merge, read
PART = {'ref': 169, 'must': 'Ryzen 5 5600 '}
def page(name='AMD Ryzen 5 5600 6 Core', price='189.00', body='Delivery In stock', cur='AUD'):
    return f'<script data-x type="application/ld+json">{{"@type":"Product","name":"{name}","offers":{{"@type":"Offer","priceCurrency":"{cur}","price":"{price}"}}}}</script><p>{body}</p><script>var a="Delivery In stock In stock at Mwave"</script>'
class T(unittest.TestCase):
    def test_reads_price(self): self.assertEqual(read('p', page(), PART), (189.0, None))
    def test_length(self): self.assertEqual(read('p', page(body='Length 202mm Delivery <b>In stock</b>'), PART), (189.0, 202))
    def test_refuses(self):
        for kw in (dict(body='Delivery Out of stock'), dict(name='AMD Ryzen 5 5600X'), dict(price='1.00'), dict(cur='USD')):
            self.assertIsInstance(read('p', page(**kw), PART), str, kw)
        self.assertIsInstance(read('p', '<p>Just a moment</p>', PART), str)
    def test_mwave_supplier_wait(self):
        self.assertIsInstance(read('m', page(body='Awaiting stock Available at Supplier'), PART), str)
        self.assertEqual(read('m', page(body='In stock at Mwave'), PART)[0], 189.0)
    def test_unread_part_keeps_price_and_date(self):
        old = {'a': {'p': 5, 'd': '2026-12-01'}, 'b': {'p': 7, 'd': '2026-12-01'}}
        new = merge(old, [{'b': {'p': 9, 'st': 'PLE'}}, {'b': {'p': 8, 'st': 'Mwave'}}], '2026-12-30')
        self.assertEqual(new['a'], old['a']); self.assertEqual((new['b']['p'], new['b']['d'], new['b']['alt']['p']), (8, '2026-12-30', 9))
if __name__ == '__main__': unittest.main()
