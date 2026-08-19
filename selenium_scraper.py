import logging
import time
from datetime import datetime, timezone
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.service import Service as EdgeService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "job_tracker"

def get_headless_driver():
    """
    Initializes a headless Selenium WebDriver.
    Tries Chrome first; falls back to Edge if Chrome is not installed.
    """
    # 1. Try Chrome
    try:
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--log-level=3")
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        logger.info("Selenium initialized using Chrome Driver (Headless).")
        return driver
    except Exception as chrome_err:
        logger.warning(f"Chrome Driver initialization failed: {chrome_err}. Trying Edge Driver...")

    # 2. Try Edge
    try:
        options = webdriver.EdgeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--log-level=3")
        service = EdgeService(EdgeChromiumDriverManager().install())
        driver = webdriver.Edge(service=service, options=options)
        logger.info("Selenium initialized using Edge Driver (Headless).")
        return driver
    except Exception as edge_err:
        logger.error(f"Edge Driver initialization failed: {edge_err}")
        raise RuntimeError("No suitable web driver found for Selenium.")

def scrape_jobs_with_selenium(target_url="https://realpython.github.io/fake-jobs/"):
    """
    Scrapes job listings using Selenium WebDriver to handle client-side JS rendering,
    dynamic DOM interactions, and scrolling.
    """
    driver = get_headless_driver()
    scraped_jobs = []

    try:
        logger.info(f"Navigating to {target_url} with Selenium...")
        driver.get(target_url)

        # Wait for dynamic job cards to be rendered in the DOM
        wait = WebDriverWait(driver, 10)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.card")))

        # Simulate dynamic JS interaction: Scroll to bottom to trigger dynamic content loading / infinite scroll
        logger.info("Simulating JS user interaction: scrolling dynamic content container...")
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)

        cards = driver.find_elements(By.CSS_SELECTOR, "div.card")
        logger.info(f"Selenium located {len(cards)} dynamic job cards.")

        for idx, card in enumerate(cards):
            try:
                title_elem = card.find_element(By.CSS_SELECTOR, "h2.title")
                company_elem = card.find_element(By.CSS_SELECTOR, "h3.company")
                location_elem = card.find_element(By.CSS_SELECTOR, "p.location")
                date_elem = card.find_element(By.CSS_SELECTOR, "time")
                
                # Extract 'Apply' link
                apply_elem = None
                links = card.find_elements(By.CSS_SELECTOR, "footer.card-footer a")
                for link in links:
                    href = link.get_attribute("href")
                    if href and "jobs/" in href:
                        apply_elem = link
                        break
                
                job_url = apply_elem.get_attribute("href") if apply_elem else f"{target_url}#job-{idx}"

                title = title_elem.text.strip() if title_elem else "Untitled Job"
                company = company_elem.text.strip() if company_elem else "Unknown Company"
                location = location_elem.text.strip() if location_elem else "Remote / Unspecified"
                date_posted = date_elem.get_attribute("datetime") or date_elem.text.strip()

                job_item = {
                    "title": title,
                    "company": company,
                    "location": location,
                    "date_posted": date_posted,
                    "job_url": job_url,
                    "description": f"Extracted via Selenium JS Crawler for position '{title}' at {company}.",
                    "source": "Selenium",
                    "scraped_at": datetime.now(timezone.utc).isoformat()
                }

                scraped_jobs.append(job_item)
            except Exception as elem_err:
                logger.warning(f"Error parsing card {idx} with Selenium: {elem_err}")
                continue

    finally:
        driver.quit()
        logger.info("Selenium WebDriver closed.")

    return scraped_jobs

def save_jobs_to_mongodb(jobs, db_name=DB_NAME, mongo_uri=MONGO_URI):
    """
    Upserts Selenium-scraped jobs into MongoDB using job_url as the unique key.
    """
    if not jobs:
        logger.info("No jobs to insert.")
        return 0

    client = MongoClient(mongo_uri)
    db = client[db_name]
    jobs_collection = db["jobs"]

    # Guarantee unique index on job_url
    jobs_collection.create_index([("job_url", ASCENDING)], unique=True, name="uniq_job_url")

    upserted_count = 0
    for job in jobs:
        try:
            result = jobs_collection.update_one(
                {"job_url": job["job_url"]},
                {"$set": job},
                upsert=True
            )
            if result.upserted_id or result.modified_count > 0:
                upserted_count += 1
        except PyMongoError as e:
            logger.error(f"Error upserting job {job.get('job_url')} into MongoDB: {e}")

    client.close()
    logger.info(f"Selenium scraper successfully upserted {len(jobs)} items ({upserted_count} updated/inserted).")
    return len(jobs)

def run_selenium_scraper():
    """
    Main entry point for running the Selenium scraper module.
    """
    logger.info("Starting Selenium JS Scraper component...")
    jobs = scrape_jobs_with_selenium()
    total = save_jobs_to_mongodb(jobs)
    logger.info(f"Selenium JS Scraper finished processing {total} job listings.")
    return total

if __name__ == "__main__":
    run_selenium_scraper()
