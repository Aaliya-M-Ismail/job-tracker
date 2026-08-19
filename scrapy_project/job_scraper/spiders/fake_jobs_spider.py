import scrapy

from job_scraper.items import JobItem

class FakeJobsSpider(scrapy.Spider):
    name = "fake_jobs"
    allowed_domains = ["realpython.github.io"]
    start_urls = ["https://realpython.github.io/fake-jobs/"]

    def parse(self, response):
        """
        Parses the main fake-jobs listing page, extracting high-level metadata for each card,
        and follows the detail link to extract the complete job description.
        """
        cards = response.css("div.card")
        self.logger.info(f"Found {len(cards)} job cards on main page.")

        for card in cards:
            title = card.css("h2.title::text").get()
            company = card.css("h3.company::text").get()
            location = card.css("p.location::text").get()
            date_posted = card.css("time::text").get() or card.css("time::attr(datetime)").get()

            # Find the 'Apply' link pointing to the individual job page
            apply_link = card.css("footer.card-footer a[href*='jobs/']::attr(href)").get()
            if not apply_link:
                # Fallback to any job detail link inside card footer
                footer_links = card.css("footer.card-footer a::attr(href)").getall()
                for link in footer_links:
                    if "jobs/" in link:
                        apply_link = link
                        break

            job_url = response.urljoin(apply_link) if apply_link else response.url

            meta = {
                "title": title.strip() if title else "",
                "company": company.strip() if company else "",
                "location": location.strip() if location else "",
                "date_posted": date_posted.strip() if date_posted else "",
                "job_url": job_url,
                "source": "Scrapy"
            }

            if apply_link:
                yield response.follow(apply_link, callback=self.parse_job_detail, meta=meta)
            else:
                item = JobItem(
                    title=meta["title"],
                    company=meta["company"],
                    location=meta["location"],
                    date_posted=meta["date_posted"],
                    job_url=meta["job_url"],
                    description="No detailed description available.",
                    source=meta["source"]
                )
                yield item

    def parse_job_detail(self, response):
        """
        Parses individual job detail page to extract full description text.
        """
        meta = response.meta
        # Extract paragraph text inside .content or .box
        paragraphs = response.css("div.content p::text, div.box p::text").getall()
        description = " ".join([p.strip() for p in paragraphs if p.strip()])
        if not description:
            description = "No detailed description available."

        item = JobItem(
            title=meta["title"],
            company=meta["company"],
            location=meta["location"],
            date_posted=meta["date_posted"],
            job_url=meta["job_url"],
            description=description,
            source=meta["source"]
        )
        yield item
