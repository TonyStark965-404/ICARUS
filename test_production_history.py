import unittest
from server import app

class ProductionRankingTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def predict(self, state, district, **extra):
        return self.client.post("/api/predict", json={"location": {
            "state": state, "district": district, "country": "IN",
            "precision": "Manual", **extra}})

    def test_district_ranking(self):
        response = self.predict("West Bengal", "South 24 Parganas")
        self.assertEqual(response.status_code, 200)
        rows = response.json["ranking"]
        self.assertEqual([r["crop"] for r in rows], ["Rice", "Potato", "Wheat"])
        self.assertEqual([r["tonnes"] for r in rows],
                         sorted((r["tonnes"] for r in rows), reverse=True))

    def test_alias(self):
        self.assertEqual(self.predict("Maharashtra", "Raigarh").json["ranking"][0]["crop"], "Rice")

    def test_missing_and_unconfirmed_district(self):
        self.assertEqual(self.predict("West Bengal", "Kolkata").status_code, 404)
        self.assertEqual(self.predict("West Bengal", "Unknown").status_code, 400)
        self.assertEqual(self.predict("West Bengal", "South 24 Parganas", sample=True).status_code, 400)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json["version"], "production-history-v1")

if __name__ == "__main__":
    unittest.main()
