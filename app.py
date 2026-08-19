import os
import sys
import logging
import subprocess
from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, request, jsonify
from flask_cors import CORS

from database import get_db, init_db
from selenium_scraper import run_selenium_scraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

# Ensure database indexes exist on app startup
try:
    init_db()
except Exception as e:
    logger.warning(f"Could not auto-initialize DB indexes on startup: {e}")

def serialize_job(job):
    """
    Converts MongoDB BSON document into a clean, JSON-serializable dictionary.
    Replaces ObjectId _id with string id.
    """
    if not job:
        return None
    job["id"] = str(job["_id"])
    del job["_id"]
    return job

@app.route("/", methods=["GET"])
def serve_frontend():
    """
    Serves the main single-page frontend.
    """
    return app.send_static_file("index.html")

@app.route("/jobs", methods=["GET"])
def get_jobs():
    """
    GET /jobs
    Query Parameters:
      - keyword: Filter by title, company, or description (case-insensitive)
      - location: Filter by location (case-insensitive)
      - date_after: Filter jobs posted on or after date (YYYY-MM-DD format)
    """
    keyword = request.args.get("keyword", "").strip()
    location = request.args.get("location", "").strip()
    date_after = request.args.get("date_after", "").strip()

    query = {}

    # Input Validation: Check date_after format
    if date_after:
        try:
            parsed_date = datetime.strptime(date_after, "%Y-%m-%d")
            # RealPython fake jobs date format is YYYY-MM-DD
            query["date_posted"] = {"$gte": parsed_date.strftime("%Y-%m-%d")}
        except ValueError:
            return jsonify({
                "error": "Invalid date_after parameter. Expected format: YYYY-MM-DD"
            }), 400

    # Keyword Search (title, company, or description)
    if keyword:
        query["$or"] = [
            {"title": {"$regex": keyword, "$options": "i"}},
            {"company": {"$regex": keyword, "$options": "i"}},
            {"description": {"$regex": keyword, "$options": "i"}}
        ]

    # Location Filter
    if location:
        query["location"] = {"$regex": location, "$options": "i"}

    try:
        db = get_db()
        jobs_cursor = db.jobs.find(query).sort("date_posted", -1)
        jobs_list = [serialize_job(job) for job in jobs_cursor]
        
        return jsonify({
            "count": len(jobs_list),
            "jobs": jobs_list
        }), 200
    except Exception as e:
        logger.error(f"Database query error in /jobs: {e}")
        return jsonify({"error": "Failed to fetch job listings"}), 500

@app.route("/jobs/<job_id>", methods=["GET"])
def get_job_by_id(job_id):
    """
    GET /jobs/<job_id>
    Fetches full details for a single job by its MongoDB ObjectId string.
    """
    if not ObjectId.is_valid(job_id):
        return jsonify({"error": "Invalid job ID format. Must be a 24-character hex string."}), 400

    try:
        db = get_db()
        job = db.jobs.find_one({"_id": ObjectId(job_id)})
        
        if not job:
            return jsonify({"error": "Job listing not found"}), 404
            
        return jsonify(serialize_job(job)), 200
    except Exception as e:
        logger.error(f"Error fetching job by ID {job_id}: {e}")
        return jsonify({"error": "Failed to retrieve job details"}), 500

@app.route("/jobs/refresh", methods=["POST"])
def refresh_jobs():
    """
    POST /jobs/refresh
    Triggers the Scrapy spider and Selenium scraper to refresh MongoDB.
    """
    try:
        # 1. Run Scrapy Spider via subprocess
        python_executable = sys.executable
        scrapy_cfg_dir = os.path.join(os.path.dirname(__file__), "scrapy_project")
        
        logger.info("Triggering Scrapy spider refresh...")
        scrapy_cmd = [python_executable, "-m", "scrapy", "crawl", "fake_jobs"]
        scrapy_proc = subprocess.run(scrapy_cmd, cwd=scrapy_cfg_dir, capture_output=True, text=True, timeout=60)

        # 2. Run Selenium Scraper module
        logger.info("Triggering Selenium scraper refresh...")
        selenium_count = run_selenium_scraper()

        db = get_db()
        total_jobs_in_db = db.jobs.count_documents({})

        return jsonify({
            "status": "success",
            "message": "Job scrapers executed successfully.",
            "scrapy_exit_code": scrapy_proc.returncode,
            "selenium_processed": selenium_count,
            "total_jobs_in_db": total_jobs_in_db,
            "timestamp": datetime.utcnow().isoformat()
        }), 200

    except Exception as e:
        logger.error(f"Error executing scraper refresh: {e}")
        return jsonify({"error": f"Scraper refresh failed: {str(e)}"}), 500

@app.errorhandler(404)
def not_found_error(error):
    return jsonify({"error": "Resource not found"}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

if __name__ == "__main__":
    logger.info("Starting Flask REST API server on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
