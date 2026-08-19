import unittest
import mongomock
from scrapy.http import HtmlResponse, Request
from scrapy.utils.test import get_crawler

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scrapy_project"))

from job_scraper.spiders.fake_jobs_spider import FakeJobsSpider
from job_scraper.pipelines import MongoPipeline
from job_scraper.items import JobItem

class ScraperUnitTestCase(unittest.TestCase):
    def test_spider_card_parsing_logic(self):
        """
        Tests FakeJobsSpider parsing card HTML snippets into item requests.
        """
        spider = FakeJobsSpider()
        html_content = """
        <html>
            <body>
                <div class="card">
                    <h2 class="title">Software Engineer</h2>
                    <h3 class="company">TechCorp Solutions</h3>
                    <p class="location">San Francisco, CA</p>
                    <time datetime="2026-08-01">2026-08-01</time>
                    <footer class="card-footer">
                        <a href="https://realpython.github.io/fake-jobs/jobs/software-engineer-0.html" class="card-footer-item">Apply</a>
                    </footer>
                </div>
            </body>
        </html>
        """
        response = HtmlResponse(
            url="https://realpython.github.io/fake-jobs/",
            body=html_content,
            encoding="utf-8"
        )
        
        requests_gen = list(spider.parse(response))
        self.assertEqual(len(requests_gen), 1)
        
        req = requests_gen[0]
        self.assertIsInstance(req, Request)
        self.assertEqual(req.url, "https://realpython.github.io/fake-jobs/jobs/software-engineer-0.html")
        self.assertEqual(req.meta["title"], "Software Engineer")
        self.assertEqual(req.meta["company"], "TechCorp Solutions")
        self.assertEqual(req.meta["location"], "San Francisco, CA")
        self.assertEqual(req.meta["date_posted"], "2026-08-01")

    def test_mongodb_pipeline_item_cleaning_and_deduplication(self):
        """
        Tests MongoPipeline whitespace trimming, metadata enrichment, and
        upsert deduplication behavior when inserting duplicate job_urls.
        """
        pipeline = MongoPipeline(mongo_uri="mongodb://localhost:27017", mongo_db="test_db")
        pipeline.client = mongomock.MongoClient()
        pipeline.db = pipeline.client["test_db"]
        pipeline.collection_name = "test_jobs"

        raw_item = JobItem(
            title="  Backend Engineer  ",
            company="  Acme Corp\n ",
            location="  New York, NY  ",
            date_posted="2026-08-05",
            job_url="https://example.com/jobs/backend-dev-1",
            description=" Python Flask role ",
            source="Scrapy"
        )

        # Process first insertion
        processed_item = pipeline.process_item(raw_item, spider=None)
        
        self.assertEqual(processed_item["title"], "Backend Engineer")
        self.assertEqual(processed_item["company"], "Acme Corp")
        self.assertEqual(processed_item["location"], "New York, NY")
        self.assertEqual(processed_item["description"], "Python Flask role")

        # Verify DB document count is 1
        db_count = pipeline.db["test_jobs"].count_documents({})
        self.assertEqual(db_count, 1)

        # Process DUPLICATE item insertion with same job_url but modified title
        duplicate_item = JobItem(
            title="  Senior Backend Engineer  ",
            company=" Acme Corp ",
            location=" New York, NY ",
            date_posted="2026-08-05",
            job_url="https://example.com/jobs/backend-dev-1",
            description=" Updated description ",
            source="Scrapy"
        )

        pipeline.process_item(duplicate_item, spider=None)

        # DB document count MUST remain 1 due to upsert deduplication on job_url!
        final_count = pipeline.db["test_jobs"].count_documents({})
        self.assertEqual(final_count, 1)

        # Verify document was updated in place
        doc = pipeline.db["test_jobs"].find_one({"job_url": "https://example.com/jobs/backend-dev-1"})
        self.assertEqual(doc["title"], "Senior Backend Engineer")
        self.assertEqual(doc["description"], "Updated description")

if __name__ == "__main__":
    unittest.main()
