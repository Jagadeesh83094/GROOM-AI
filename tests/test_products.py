import unittest

from products import _normalize


class ProductNormalizationTests(unittest.TestCase):
    def test_marketplace_listing_fields_are_normalized(self):
        product = _normalize({
            "id": "sku-1",
            "name": "Daily Sunscreen",
            "brand": "Example",
            "offer_price": 399,
            "mrp": 499,
            "available": True,
            "images": ["https://example.com/product.jpg"],
            "deeplink": "https://example.com/product",
            "rating": 4.4,
            "rating_count": 120,
        }, "Nykaa")
        self.assertEqual(product["price"], 399)
        self.assertEqual(product["platform"], "Nykaa")
        self.assertTrue(product["available"])
        self.assertEqual(product["url"], "https://example.com/product")


if __name__ == "__main__":
    unittest.main()
