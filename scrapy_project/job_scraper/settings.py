BOT_NAME = "job_scraper"

SPIDER_MODULES = ["job_scraper.spiders"]
NEWSPIDER_MODULE = "job_scraper.spiders"

# Obey robots.txt rules
ROBOTSTXT_OBEY = False

# Configure item pipelines
ITEM_PIPELINES = {
   "job_scraper.pipelines.MongoPipeline": 300,
}

# MongoDB settings
MONGO_URI = "mongodb://localhost:27017"
MONGO_DATABASE = "job_tracker"

# Concurrency & request settings
CONCURRENT_REQUESTS = 16
DOWNLOAD_DELAY = 0.2
LOG_LEVEL = "INFO"
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"
