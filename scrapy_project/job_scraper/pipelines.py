import logging
from datetime import datetime, timezone
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)

class MongoPipeline:
    """
    Scrapy pipeline responsible for saving scraped job listings to MongoDB.
    Uses 'job_url' as a unique key for deduplication via upsert operations.
    """
    def __init__(self, mongo_uri, mongo_db, collection_name="jobs"):
        self.mongo_uri = mongo_uri
        self.mongo_db = mongo_db
        self.collection_name = collection_name
        self.client = None
        self.db = None

    @classmethod
    def from_crawler(cls, crawler):
        return cls(
            mongo_uri=crawler.settings.get('MONGO_URI', 'mongodb://localhost:27017'),
            mongo_db=crawler.settings.get('MONGO_DATABASE', 'job_tracker')
        )

    def open_spider(self, spider=None):
        """
        Connect to MongoDB when spider opens and guarantee unique index on job_url.
        """
        self.client = MongoClient(self.mongo_uri)
        self.db = self.client[self.mongo_db]
        # Ensure unique index on job_url to guarantee deduplication at database level
        self.db[self.collection_name].create_index([("job_url", ASCENDING)], unique=True, name="uniq_job_url")
        logger.info(f"Connected to MongoDB at {self.mongo_uri}, DB: {self.mongo_db}")

    def close_spider(self, spider=None):
        """
        Close MongoDB connection when spider finishes.
        """
        if self.client:
            self.client.close()
            logger.info("Closed MongoDB connection.")

    def process_item(self, item, spider=None):
        """
        Clean item values and upsert item into MongoDB using job_url as the unique key.
        """
        job_data = dict(item)
        
        # Clean up whitespace and apply to item object
        if job_data.get('title'):
            job_data['title'] = job_data['title'].strip()
            item['title'] = job_data['title']
        if job_data.get('company'):
            job_data['company'] = job_data['company'].strip()
            item['company'] = job_data['company']
        if job_data.get('location'):
            job_data['location'] = job_data['location'].strip()
            item['location'] = job_data['location']
        if job_data.get('description'):
            job_data['description'] = job_data['description'].strip()
            item['description'] = job_data['description']
        
        # Timestamp the scrape action
        job_data['scraped_at'] = datetime.now(timezone.utc).isoformat()
        item['scraped_at'] = job_data['scraped_at']

        if not job_data.get('source'):
            job_data['source'] = 'Scrapy'
            item['source'] = 'Scrapy'

        job_url = job_data.get('job_url')
        if not job_url:
            logger.warning("Skipping job item without job_url")
            return item

        try:
            # Upsert logic: Update existing document or insert new one based on job_url
            self.db[self.collection_name].update_one(
                {"job_url": job_url},
                {"$set": job_data},
                upsert=True
            )
            logger.debug(f"Upserted job item: {job_data.get('title')} ({job_url})")
        except PyMongoError as e:
            logger.error(f"Failed to upsert job item {job_url} into MongoDB: {e}")
            
        return item
