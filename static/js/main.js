/* CareerConnect Frontend Interactivity */
document.addEventListener("DOMContentLoaded", () => {
  // Auto-scroll chat box to bottom
  const chatBox = document.getElementById("chatBox");
  if (chatBox) {
    chatBox.scrollTop = chatBox.scrollHeight;
  }

  // Assessment countdown timer
  const timerEl = document.getElementById("assessmentTimer");
  const assessmentForm = document.getElementById("assessmentForm");
  if (timerEl && assessmentForm) {
    let remainingSeconds = parseInt(timerEl.dataset.minutes || "15", 10) * 60;
    const tick = () => {
      const mins = Math.floor(remainingSeconds / 60);
      const secs = remainingSeconds % 60;
      timerEl.textContent = `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
      if (remainingSeconds <= 60) {
        timerEl.classList.add("text-danger");
      }
      if (remainingSeconds <= 0) {
        assessmentForm.submit();
        return;
      }
      remainingSeconds -= 1;
    };
    tick();
    setInterval(tick, 1000);
  }

  // Live Resume Builder preview
  const previewCard = document.getElementById("resumeLivePreview");
  if (previewCard) {
    const titleInput = document.querySelector("#builderForm input[name='title']");
    const summaryInput = document.querySelector("#builderForm textarea[name='builder_summary']");
    const projectsInput = document.querySelector("#builderForm textarea[name='builder_projects']");
    const certsInput = document.querySelector("#builderForm textarea[name='builder_certifications']");
    const styleSelect = document.querySelector("#builderForm select[name='template_style']");

    const syncPreview = () => {
      const pTitle = document.getElementById("previewTitle");
      const pSummary = document.getElementById("previewSummary");
      const pProjects = document.getElementById("previewProjects");
      const pCerts = document.getElementById("previewCerts");
      if (pTitle && titleInput) pTitle.textContent = titleInput.value || "Professional Resume";
      if (pSummary && summaryInput) pSummary.textContent = summaryInput.value || "Your professional summary will appear here...";
      if (pProjects && projectsInput) pProjects.textContent = projectsInput.value || "Add your key projects...";
      if (pCerts && certsInput) pCerts.textContent = certsInput.value || "Add certifications or achievements...";
      if (styleSelect) {
        previewCard.dataset.template = styleSelect.value;
      }
    };

    [titleInput, summaryInput, projectsInput, certsInput, styleSelect].forEach((el) => {
      if (el) el.addEventListener("input", syncPreview);
      // Static-site demo form handler (only active when opened as static .html files)
  if (window.location.pathname.endsWith(".html") || window.location.pathname.endsWith(".html/")) {
    // Client-side category filtering on career-advice.html
    if (window.location.pathname.includes("career-advice.html")) {
      const categoryMap = {
        resume: "Resume & Portfolio",
        interview: "Interview Preparation",
        skills: "Skill Development",
        career: "Career Growth",
      };
      const filterBtns = document.querySelectorAll("a[href*='?category='], a[href='career-advice.html']");
      const cards = document.querySelectorAll(".row.g-4 > .col-md-6");

      const applyBlogFilter = (catKey) => {
        const targetLabel = categoryMap[catKey] || "";
        filterBtns.forEach((btn) => {
          const href = btn.getAttribute("href") || "";
          const isMatch = (!catKey && href === "career-advice.html") || (catKey && href.includes(`?category=${catKey}`));
          btn.classList.toggle("btn-primary", isMatch);
          btn.classList.toggle("btn-outline-secondary", !isMatch);
        });
        let visibleCount = 0;
        cards.forEach((col) => {
          const pill = col.querySelector(".cc-pill")?.textContent?.trim() || "";
          const show = !targetLabel || pill === targetLabel;
          col.style.display = show ? "" : "none";
          if (show) visibleCount += 1;
        });
        let emptyMsg = document.getElementById("blogEmptyMsg");
        if (visibleCount === 0) {
          if (!emptyMsg) {
            emptyMsg = document.createElement("div");
            emptyMsg.id = "blogEmptyMsg";
            emptyMsg.className = "col-12 text-muted";
            emptyMsg.textContent = "No career articles published in this category yet.";
            document.querySelector(".row.g-4")?.appendChild(emptyMsg);
          }
          emptyMsg.style.display = "";
        } else if (emptyMsg) {
          emptyMsg.style.display = "none";
        }
      };

      const initialCat = new URLSearchParams(window.location.search).get("category") || "";
      if (initialCat) applyBlogFilter(initialCat);

      filterBtns.forEach((btn) => {
        btn.addEventListener("click", (e) => {
          e.preventDefault();
          const href = btn.getAttribute("href") || "";
          const match = href.match(/\?category=([^&]+)/);
          const catKey = match ? match[1] : "";
          applyBlogFilter(catKey);
        });
      });
    }

    // Render any locally registered companies on companies.html
    if (window.location.pathname.includes("companies.html")) {
      const grid = document.querySelector(".row.g-3");
      const savedCompanies = JSON.parse(localStorage.getItem("cc_static_companies") || "[]");
      if (grid && savedCompanies.length) {
        savedCompanies.forEach((c) => {
          const initials = (c.name || "CO").slice(0, 2).toUpperCase();
          const col = document.createElement("div");
          col.className = "col-md-6 col-lg-4";
          col.innerHTML = `
            <div class="cc-card cc-card-hover p-4 h-100 d-flex flex-column justify-content-between">
              <div>
                <div class="d-flex align-items-center gap-3 mb-3">
                  <span class="cc-company-avatar">${initials}</span>
                  <div>
                    <h5 class="fw-bold mb-0">${c.name}</h5>
                    <small class="text-muted">${c.industry} &bull; ${c.city}</small>
                  </div>
                </div>
                <p class="small text-secondary">${c.description}</p>
              </div>
              <div class="pt-3 border-top d-flex justify-content-between align-items-center">
                <div class="small"><span class="fw-bold text-primary">0 Open Jobs</span></div>
                <a href="company-profile.html" class="btn btn-outline-primary btn-sm">View Profile</a>
              </div>
            </div>`;
          grid.prepend(col);
        });
      }
    }

    document.querySelectorAll("form").forEach((form) => {
      const method = (form.getAttribute("method") || "get").toLowerCase();
      if (method !== "post") return;

      form.addEventListener("submit", (e) => {
        e.preventDefault();
        const path = window.location.pathname;
        if (path.includes("register-employer")) {
          const name = form.querySelector("input[name='company_name']")?.value?.trim();
          const industry = form.querySelector("input[name='industry_type']")?.value?.trim() || "Technology";
          const city = form.querySelector("input[name='city']")?.value?.trim() || "India";
          const description = form.querySelector("textarea[name='description']")?.value?.trim() || "Registered employer on CareerConnect.";
          if (name) {
            const list = JSON.parse(localStorage.getItem("cc_static_companies") || "[]");
            list.push({ name, industry, city, description });
            localStorage.setItem("cc_static_companies", JSON.stringify(list));
          }
          window.location.href = "employer-dashboard.html";
        } else if (path.includes("register-candidate")) {
          window.location.href = "candidate-dashboard.html";
        } else if (path.includes("login")) {
          const email = (form.querySelector("input[type='email']")?.value || "").toLowerCase();
          window.location.href = email.includes("hr") || email.includes("employer")
            ? "employer-dashboard.html"
            : "candidate-dashboard.html";
        } else if (path.includes("assessment-")) {
          const total = form.querySelectorAll(".border.rounded-3").length;
          const answered = form.querySelectorAll("input[type='radio']:checked").length;
          const pct = total ? Math.round((answered / total) * 100) : 100;
          form.innerHTML = `
            <div class="text-center py-4">
              <i class="bi bi-trophy-fill fs-1 text-success mb-2"></i>
              <h3 class="fw-bold text-success">Assessment Completed!</h3>
              <p class="text-muted">You answered ${answered} of ${total} questions (${pct}% completion).</p>
              <a href="assessments.html" class="btn btn-primary btn-sm">Back to Assessments</a>
            </div>`;
        } else {
          alert("Submitted successfully! (Static preview mode — connect the Django backend for live database storage.)");
          form.reset();
        }
      });
    });
  }
});
    syncPreview();
  }
  // Static-site demo form handler (only active when opened as static .html files)
  if (window.location.pathname.endsWith(".html") || window.location.pathname.endsWith(".html/")) {
    // Client-side category filtering on career-advice.html
    if (window.location.pathname.includes("career-advice.html")) {
      const categoryMap = {
        resume: "Resume & Portfolio",
        interview: "Interview Preparation",
        skills: "Skill Development",
        career: "Career Growth",
      };
      const filterBtns = document.querySelectorAll("a[href*='?category='], a[href='career-advice.html']");
      const cards = document.querySelectorAll(".row.g-4 > .col-md-6");

      const applyBlogFilter = (catKey) => {
        const targetLabel = categoryMap[catKey] || "";
        filterBtns.forEach((btn) => {
          const href = btn.getAttribute("href") || "";
          const isMatch = (!catKey && href === "career-advice.html") || (catKey && href.includes(`?category=${catKey}`));
          btn.classList.toggle("btn-primary", isMatch);
          btn.classList.toggle("btn-outline-secondary", !isMatch);
        });
        let visibleCount = 0;
        cards.forEach((col) => {
          const pill = col.querySelector(".cc-pill")?.textContent?.trim() || "";
          const show = !targetLabel || pill === targetLabel;
          col.style.display = show ? "" : "none";
          if (show) visibleCount += 1;
        });
        let emptyMsg = document.getElementById("blogEmptyMsg");
        if (visibleCount === 0) {
          if (!emptyMsg) {
            emptyMsg = document.createElement("div");
            emptyMsg.id = "blogEmptyMsg";
            emptyMsg.className = "col-12 text-muted";
            emptyMsg.textContent = "No career articles published in this category yet.";
            document.querySelector(".row.g-4")?.appendChild(emptyMsg);
          }
          emptyMsg.style.display = "";
        } else if (emptyMsg) {
          emptyMsg.style.display = "none";
        }
      };

      const initialCat = new URLSearchParams(window.location.search).get("category") || "";
      if (initialCat) applyBlogFilter(initialCat);

      filterBtns.forEach((btn) => {
        btn.addEventListener("click", (e) => {
          e.preventDefault();
          const href = btn.getAttribute("href") || "";
          const match = href.match(/\?category=([^&]+)/);
          const catKey = match ? match[1] : "";
          applyBlogFilter(catKey);
        });
      });
    }

    // Render any locally registered companies on companies.html
    if (window.location.pathname.includes("companies.html")) {
      const grid = document.querySelector(".row.g-3");
      const savedCompanies = JSON.parse(localStorage.getItem("cc_static_companies") || "[]");
      if (grid && savedCompanies.length) {
        savedCompanies.forEach((c) => {
          const initials = (c.name || "CO").slice(0, 2).toUpperCase();
          const col = document.createElement("div");
          col.className = "col-md-6 col-lg-4";
          col.innerHTML = `
            <div class="cc-card cc-card-hover p-4 h-100 d-flex flex-column justify-content-between">
              <div>
                <div class="d-flex align-items-center gap-3 mb-3">
                  <span class="cc-company-avatar">${initials}</span>
                  <div>
                    <h5 class="fw-bold mb-0">${c.name}</h5>
                    <small class="text-muted">${c.industry} &bull; ${c.city}</small>
                  </div>
                </div>
                <p class="small text-secondary">${c.description}</p>
              </div>
              <div class="pt-3 border-top d-flex justify-content-between align-items-center">
                <div class="small"><span class="fw-bold text-primary">0 Open Jobs</span></div>
                <a href="company-profile.html" class="btn btn-outline-primary btn-sm">View Profile</a>
              </div>
            </div>`;
          grid.prepend(col);
        });
      }
    }

    document.querySelectorAll("form").forEach((form) => {
      const method = (form.getAttribute("method") || "get").toLowerCase();
      if (method !== "post") return;

      form.addEventListener("submit", (e) => {
        e.preventDefault();
        const path = window.location.pathname;
        if (path.includes("register-employer")) {
          const name = form.querySelector("input[name='company_name']")?.value?.trim();
          const industry = form.querySelector("input[name='industry_type']")?.value?.trim() || "Technology";
          const city = form.querySelector("input[name='city']")?.value?.trim() || "India";
          const description = form.querySelector("textarea[name='description']")?.value?.trim() || "Registered employer on CareerConnect.";
          if (name) {
            const list = JSON.parse(localStorage.getItem("cc_static_companies") || "[]");
            list.push({ name, industry, city, description });
            localStorage.setItem("cc_static_companies", JSON.stringify(list));
          }
          window.location.href = "employer-dashboard.html";
        } else if (path.includes("register-candidate")) {
          window.location.href = "candidate-dashboard.html";
        } else if (path.includes("login")) {
          const email = (form.querySelector("input[type='email']")?.value || "").toLowerCase();
          window.location.href = email.includes("hr") || email.includes("employer")
            ? "employer-dashboard.html"
            : "candidate-dashboard.html";
        } else if (path.includes("assessment-")) {
          const total = form.querySelectorAll(".border.rounded-3").length;
          const answered = form.querySelectorAll("input[type='radio']:checked").length;
          const pct = total ? Math.round((answered / total) * 100) : 100;
          form.innerHTML = `
            <div class="text-center py-4">
              <i class="bi bi-trophy-fill fs-1 text-success mb-2"></i>
              <h3 class="fw-bold text-success">Assessment Completed!</h3>
              <p class="text-muted">You answered ${answered} of ${total} questions (${pct}% completion).</p>
              <a href="assessments.html" class="btn btn-primary btn-sm">Back to Assessments</a>
            </div>`;
        } else {
          alert("Submitted successfully! (Static preview mode — connect the Django backend for live database storage.)");
          form.reset();
        }
      });
    });
  }
});
