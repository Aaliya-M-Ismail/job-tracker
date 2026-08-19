import logging
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "job_tracker"

def get_mongo_client(mongo_uri=MONGO_URI):
    """
    Returns a PyMongo MongoClient instance.
    """
    return MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)

def get_db(db_name=DB_NAME, mongo_uri=MONGO_URI):
    """
    Returns the MongoDB database object for the given database name.
    """
    client = get_mongo_client(mongo_uri)
    return client[db_name]

def init_db(db_name=DB_NAME, mongo_uri=MONGO_URI):
    """
    Initializes database indexes for performance and data integrity:
    1. Unique index on `job_url` to guarantee deduplication across scrapers.
    2. Index on `location` for fast filtering in API queries.
    3. Index on `date_posted` for fast chronological filtering.
    """
    try:
        db = get_db(db_name, mongo_uri)
        jobs_collection = db["jobs"]
        
        # 1. Unique index on job_url prevents duplicate job listings
        jobs_collection.create_index([("job_url", ASCENDING)], unique=True, name="uniq_job_url")
        logger.info("Unique index created/verified on 'job_url'")

        # 2. Index on location for optimized search query performance
        jobs_collection.create_index([("location", ASCENDING)], name="idx_location")
        logger.info("Index created/verified on 'location'")

        # 3. Index on date_posted for fast date range filtering
        jobs_collection.create_index([("date_posted", ASCENDING)], name="idx_date_posted")
        logger.info("Index created/verified on 'date_posted'")

        return db
    except PyMongoError as e:
        logger.error(f"Error initializing MongoDB indexes: {e}")
        raise e

if __name__ == "__main__":
    logger.info("Initializing MongoDB database indexes...")
    init_db()
    logger.info("Database initialization complete.")
