import unittest
from unittest.mock import patch, MagicMock
from bson import ObjectId
import mongomock

from app import app

class FlaskAPITestCase(unittest.TestCase):
    def setUp(self):
        self.app = app
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    @patch("app.get_db")
    def test_get_jobs_success(self, mock_get_db):
        """
        Test GET /jobs returns 200 OK and list of jobs from database.
        """
        mock_db = mongomock.MongoClient().job_tracker
        mock_db.jobs.insert_one({
            "_id": ObjectId("60d5ec49f1d2c80015f8e9a1"),
            "title": "Python Developer",
            "company": "Tech Corp",
            "location": "Remote",
            "date_posted": "2026-08-01",
            "job_url": "https://example.com/jobs/1",
            "description": "Great python role",
            "source": "Scrapy"
        })
        mock_get_db.return_value = mock_db

        response = self.client.get("/jobs")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(len(data["jobs"]), 1)
        self.assertEqual(data["jobs"][0]["title"], "Python Developer")
        self.assertEqual(data["jobs"][0]["id"], "60d5ec49f1d2c80015f8e9a1")

    @patch("app.get_db")
    def test_get_jobs_filter_by_keyword(self, mock_get_db):
        """
        Test GET /jobs?keyword=Python filters jobs correctly.
        """
        mock_db = mongomock.MongoClient().job_tracker
        mock_db.jobs.insert_many([
            {
                "title": "Python Developer",
                "company": "Tech Corp",
                "location": "Remote",
                "date_posted": "2026-08-01",
                "job_url": "https://example.com/jobs/1",
                "description": "Django role",
                "source": "Scrapy"
            },
            {
                "title": "Java Architect",
                "company": "Finance Inc",
                "location": "New York",
                "date_posted": "2026-08-01",
                "job_url": "https://example.com/jobs/2",
                "description": "Spring boot role",
                "source": "Scrapy"
            }
        ])
        mock_get_db.return_value = mock_db

        response = self.client.get("/jobs?keyword=Python")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["jobs"][0]["title"], "Python Developer")

    def test_get_jobs_invalid_date_validation(self):
        """
        Test GET /jobs?date_after=invalid-date returns 400 Bad Request with error message.
        """
        response = self.client.get("/jobs?date_after=invalid-date")
        self.assertEqual(response.status_code, 400)
        data = response.get_json()
        self.assertIn("error", data)
        self.assertIn("Invalid date_after parameter", data["error"])

    @patch("app.get_db")
    def test_get_job_by_id_success(self, mock_get_db):
        """
        Test GET /jobs/<id> returns 200 OK for valid existing job ID.
        """
        valid_id = "60d5ec49f1d2c80015f8e9a1"
        mock_db = mongomock.MongoClient().job_tracker
        mock_db.jobs.insert_one({
            "_id": ObjectId(valid_id),
            "title": "Senior Data Engineer",
            "company": "Data Co",
            "location": "London",
            "date_posted": "2026-08-10",
            "job_url": "https://example.com/jobs/3",
            "description": "Spark and PySpark role",
            "source": "Scrapy"
        })
        mock_get_db.return_value = mock_db

        response = self.client.get(f"/jobs/{valid_id}")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["id"], valid_id)
        self.assertEqual(data["title"], "Senior Data Engineer")

    def test_get_job_by_id_invalid_format(self):
        """
        Test GET /jobs/<invalid_id> returns 400 Bad Request for non-hex string format.
        """
        response = self.client.get("/jobs/not-a-valid-objectid")
        self.assertEqual(response.status_code, 400)
        data = response.get_json()
        self.assertIn("error", data)
        self.assertIn("Invalid job ID format", data["error"])

    @patch("app.get_db")
    def test_get_job_by_id_not_found(self, mock_get_db):
        """
        Test GET /jobs/<non_existent_id> returns 404 Not Found.
        """
        mock_db = mongomock.MongoClient().job_tracker
        mock_get_db.return_value = mock_db

        non_existent_id = "60d5ec49f1d2c80015f8e999"
        response = self.client.get(f"/jobs/{non_existent_id}")
        self.assertEqual(response.status_code, 404)
        data = response.get_json()
        self.assertEqual(data["error"], "Job listing not found")

if __name__ == "__main__":
    unittest.main()
