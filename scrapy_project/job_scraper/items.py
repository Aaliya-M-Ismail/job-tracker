import scrapy

class JobItem(scrapy.Item):
    """
    Data model representing a scraped job listing.
    """
    title = scrapy.Field()
    company = scrapy.Field()
    location = scrapy.Field()
    date_posted = scrapy.Field()
    job_url = scrapy.Field()
    description = scrapy.Field()
    source = scrapy.Field()
    scraped_at = scrapy.Field()
