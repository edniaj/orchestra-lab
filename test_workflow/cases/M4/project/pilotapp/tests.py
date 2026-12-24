from django.test import SimpleTestCase, override_settings

from .feed import Feed


class DownloadTests(SimpleTestCase):
    def test_export(self):
        feed = Feed(batches=1, size=1, width=0)
        with override_settings(ORDER_FEED=feed):
            response = self.client.get("/exports/orders.csv")
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.streaming)
            self.assertEqual(
                b"".join(response),
                'order,label\r\n0,"Café, ""north""\n0"\r\n'.encode(),
            )
        self.assertEqual(feed.active, set())

    def test_regular_response(self):
        self.assertEqual(self.client.get("/health/").content, b"ready")

    def test_busy(self):
        with override_settings(ORDER_FEED=Feed(capacity=0)):
            self.assertEqual(self.client.get("/exports/orders.csv").status_code, 503)
