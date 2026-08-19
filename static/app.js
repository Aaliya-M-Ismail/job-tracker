document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const jobsGrid = document.getElementById("jobs-grid");
  const jobCountBadge = document.getElementById("job-count-badge");
  const loadingSpinner = document.getElementById("loading-spinner");
  const emptyState = document.getElementById("empty-state");
  const errorBanner = document.getElementById("error-banner");

  const filterForm = document.getElementById("filter-form");
  const keywordInput = document.getElementById("keyword-input");
  const locationInput = document.getElementById("location-input");
  const dateInput = document.getElementById("date-input");
  const resetBtn = document.getElementById("reset-btn");

  const refreshBtn = document.getElementById("refresh-btn");
  const refreshIcon = document.getElementById("refresh-icon");
  const refreshText = document.getElementById("refresh-text");

  // Modal Elements
  const detailModal = document.getElementById("detail-modal");
  const modalCloseBtn = document.getElementById("modal-close-btn");
  const modalTitle = document.getElementById("modal-title");
  const modalCompany = document.getElementById("modal-company");
  const modalLocation = document.getElementById("modal-location");
  const modalDate = document.getElementById("modal-date");
  const modalSource = document.getElementById("modal-source");
  const modalDescription = document.getElementById("modal-description");
  const modalApplyBtn = document.getElementById("modal-apply-btn");

  // Initial Load
  loadJobs();

  // Event Listeners
  filterForm.addEventListener("submit", (e) => {
    e.preventDefault();
    loadJobs();
  });

  resetBtn.addEventListener("click", () => {
    keywordInput.value = "";
    locationInput.value = "";
    dateInput.value = "";
    loadJobs();
  });

  refreshBtn.addEventListener("click", handleRefreshJobs);

  modalCloseBtn.addEventListener("click", closeModal);
  detailModal.addEventListener("click", (e) => {
    if (e.target === detailModal) closeModal();
  });

  /**
   * Fetches job listings from Flask REST API GET /jobs
   */
  async function loadJobs() {
    showLoading(true);
    hideError();

    const queryParams = new URLSearchParams();
    if (keywordInput.value.trim()) queryParams.append("keyword", keywordInput.value.trim());
    if (locationInput.value.trim()) queryParams.append("location", locationInput.value.trim());
    if (dateInput.value.trim()) queryParams.append("date_after", dateInput.value.trim());

    try {
      const response = await fetch(`/jobs?${queryParams.toString()}`);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `HTTP error ${response.status}`);
      }

      const data = await response.json();
      renderJobListings(data.jobs || []);
    } catch (err) {
      console.error("Failed to load jobs:", err);
      showError(err.message || "Failed to load job listings from server.");
    } finally {
      showLoading(false);
    }
  }

  /**
   * Renders array of job objects as HTML card elements
   */
  function renderJobListings(jobs) {
    jobsGrid.innerHTML = "";
    jobCountBadge.textContent = `${jobs.length} ${jobs.length === 1 ? 'Job' : 'Jobs'} Found`;

    if (jobs.length === 0) {
      emptyState.classList.remove("hidden");
      return;
    }

    emptyState.classList.add("hidden");

    jobs.forEach((job) => {
      const card = document.createElement("article");
      card.className = "glass-card job-card";

      const sourceBadgeClass = job.source === "Selenium" ? "tag-source" : "tag-source";

      card.innerHTML = `
        <div class="card-header">
          <h3 class="card-title">${escapeHtml(job.title)}</h3>
          <span class="card-company">${escapeHtml(job.company)}</span>
        </div>

        <div class="card-tags">
          <span class="tag tag-location">📍 ${escapeHtml(job.location || 'Remote')}</span>
          <span class="tag tag-date">📅 ${escapeHtml(job.date_posted || 'N/A')}</span>
          <span class="tag ${sourceBadgeClass}">⚡ ${escapeHtml(job.source || 'Scrapy')}</span>
        </div>

        <p class="card-description">${escapeHtml(job.description || 'No summary available.')}</p>

        <div class="card-footer">
          <button class="btn btn-secondary view-details-btn" data-id="${job.id}">View Details</button>
          <a href="${escapeHtml(job.job_url)}" target="_blank" class="btn btn-outline">Apply ↗</a>
        </div>
      `;

      jobsGrid.appendChild(card);
    });

    // Attach click handlers to View Details buttons
    document.querySelectorAll(".view-details-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const jobId = btn.getAttribute("data-id");
        openJobModal(jobId);
      });
    });
  }

  /**
   * Fetches single job details via GET /jobs/<id> and populates modal
   */
  async function openJobModal(jobId) {
    try {
      const response = await fetch(`/jobs/${jobId}`);
      if (!response.ok) {
        throw new Error("Could not retrieve job details.");
      }
      const job = await response.json();

      modalTitle.textContent = job.title;
      modalCompany.textContent = job.company;
      modalLocation.textContent = `📍 ${job.location}`;
      modalDate.textContent = `📅 Posted: ${job.date_posted}`;
      modalSource.textContent = `Source: ${job.source}`;
      modalDescription.textContent = job.description;
      modalApplyBtn.href = job.job_url;

      detailModal.classList.remove("hidden");
    } catch (err) {
      alert("Error fetching job details: " + err.message);
    }
  }

  function closeModal() {
    detailModal.classList.add("hidden");
  }

  /**
   * Triggers POST /jobs/refresh to re-run scrapers
   */
  async function handleRefreshJobs() {
    refreshBtn.disabled = true;
    refreshIcon.classList.add("spinning");
    refreshText.textContent = "Running Scrapers...";
    hideError();

    try {
      const response = await fetch("/jobs/refresh", {
        method: "POST"
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.error || "Scraper refresh failed.");
      }

      const resData = await response.json();
      console.log("Refresh success:", resData);

      // Reload listings after refresh
      await loadJobs();
    } catch (err) {
      console.error("Refresh error:", err);
      showError("Scraper execution failed: " + err.message);
    } finally {
      refreshBtn.disabled = false;
      refreshIcon.classList.remove("spinning");
      refreshText.textContent = "Refresh Jobs";
    }
  }

  // Helper Functions
  function showLoading(isLoading) {
    if (isLoading) {
      loadingSpinner.classList.remove("hidden");
      jobsGrid.innerHTML = "";
      emptyState.classList.add("hidden");
    } else {
      loadingSpinner.classList.add("hidden");
    }
  }

  function showError(msg) {
    errorBanner.textContent = msg;
    errorBanner.classList.remove("hidden");
  }

  function hideError() {
    errorBanner.textContent = "";
    errorBanner.classList.add("hidden");
  }

  function escapeHtml(str) {
    if (!str) return "";
    return str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }
});
