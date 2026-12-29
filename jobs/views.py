"""Views for job search, details, applications, employer job management, and interviews."""

from django.contrib import messages
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import CandidateProfile, Company, Resume, Skill
from portal.models import PortalSetting
from portal.services import notify_user

from .forms import ApplicationForm, InterviewForm, JobForm
from .models import Application, Interview, Job, JobCategory, SavedJob


def browse_jobs(request):
    """Search and filter active, approved, non-expired jobs."""
    today = timezone.localdate()
    jobs = (
        Job.objects.filter(
            approval_status=Job.ApprovalStatus.APPROVED,
            is_active=True,
            deadline__gte=today,
        )
        .select_related("company", "category")
        .prefetch_related("required_skills")
    )

    q = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()
    category_slug = request.GET.get("category", "").strip()
    skill_query = request.GET.get("skill", "").strip()
    work_mode = request.GET.get("work_mode", "").strip()
    employment_type = request.GET.get("employment_type", "").strip()
    experience_level = request.GET.get("experience_level", "").strip()
    qualification = request.GET.get("qualification", "").strip()
    min_salary = request.GET.get("min_salary", "").strip()
    sort = request.GET.get("sort", "latest").strip()

    if q:
        jobs = jobs.filter(
            Q(title__icontains=q)
            | Q(company__name__icontains=q)
            | Q(description__icontains=q)
            | Q(required_skills__name__icontains=q)
        ).distinct()
    if location:
        jobs = jobs.filter(location__icontains=location)
    if category_slug:
        jobs = jobs.filter(category__slug=category_slug)
    if skill_query:
        jobs = jobs.filter(required_skills__name__icontains=skill_query).distinct()
    if work_mode:
        jobs = jobs.filter(work_mode=work_mode)
    if employment_type:
        jobs = jobs.filter(employment_type=employment_type)
    if experience_level:
        jobs = jobs.filter(experience_level=experience_level)
    if qualification:
        jobs = jobs.filter(min_qualification__icontains=qualification)
    if min_salary.isdigit():
        jobs = jobs.filter(salary_max__gte=int(min_salary))

    if sort == "salary_high":
        jobs = jobs.order_by("-salary_max", "-created_at")
    elif sort == "salary_low":
        jobs = jobs.order_by("salary_min", "-created_at")
    else:
        jobs = jobs.order_by("-is_featured", "-created_at")

    saved_ids = set()
    if request.user.is_authenticated and request.user.is_candidate:
        profile = CandidateProfile.objects.filter(user=request.user).first()
        if profile:
            saved_ids = set(
                SavedJob.objects.filter(candidate=profile).values_list(
                    "job_id", flat=True
                )
            )

    return render(
        request,
        "jobs/browse_jobs.html",
        {
            "jobs": jobs,
            "categories": JobCategory.objects.all(),
            "saved_ids": saved_ids,
            "filters": request.GET,
            "work_modes": Job.WorkMode.choices,
            "employment_types": Job.EmploymentType.choices,
            "experience_levels": Job.ExperienceLevel.choices,
        },
    )


def job_detail(request, slug):
    """Display full job details, application status, and similar jobs."""
    job = get_object_or_404(
        Job.objects.select_related("company", "category").prefetch_related(
            "required_skills"
        ),
        slug=slug,
    )
    Job.objects.filter(pk=job.pk).update(views_count=F("views_count") + 1)

    existing_application = None
    is_saved = False
    apply_form = None

    if request.user.is_authenticated and request.user.is_candidate:
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        existing_application = Application.objects.filter(
            job=job, candidate=profile
        ).first()
        is_saved = SavedJob.objects.filter(candidate=profile, job=job).exists()
        apply_form = ApplicationForm(candidate=profile)

    similar_jobs = (
        Job.objects.filter(
            category=job.category,
            approval_status=Job.ApprovalStatus.APPROVED,
            is_active=True,
            deadline__gte=timezone.localdate(),
        )
        .exclude(pk=job.pk)
        .select_related("company")[:4]
    )

    return render(
        request,
        "jobs/job_detail.html",
        {
            "job": job,
            "existing_application": existing_application,
            "is_saved": is_saved,
            "apply_form": apply_form,
            "similar_jobs": similar_jobs,
        },
    )


@role_required("candidate")
def apply_job(request, slug):
    """Apply to an open, approved, non-expired job."""
    job = get_object_or_404(Job, slug=slug)
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)

    if not job.can_apply:
        messages.error(
            request,
            "Applications are closed because this job is expired or inactive.",
        )
        return redirect("jobs:job_detail", slug=job.slug)

    if Application.objects.filter(job=job, candidate=profile).exists():
        messages.info(request, "You have already applied for this position.")
        return redirect("jobs:job_detail", slug=job.slug)

    if request.method == "POST":
        form = ApplicationForm(request.POST, request.FILES, candidate=profile)
        if form.is_valid():
            selected_resume = form.cleaned_data.get("resume")
            new_resume_file = request.FILES.get("new_resume")
            if new_resume_file:
                selected_resume = Resume.objects.create(
                    candidate=profile,
                    title=f"Resume for {job.title[:40]}",
                    file=new_resume_file,
                    is_primary=not profile.resumes.exists(),
                )
            elif not selected_resume:
                selected_resume = profile.primary_resume

            if not selected_resume:
                messages.error(
                    request,
                    "Please upload or select a resume before submitting your application.",
                )
                return redirect("jobs:job_detail", slug=job.slug)

            application = form.save(commit=False)
            application.job = job
            application.candidate = profile
            application.resume = selected_resume
            application.save()

            notify_user(
                request.user,
                f"Application Submitted: {job.title}",
                f"Your application for {job.title} at {job.company.name} has been submitted.",
                link="/accounts/candidate/applications/",
                category="application",
            )
            notify_user(
                job.posted_by,
                f"New Applicant for {job.title}",
                f"{request.user.get_full_name() or request.user.email} applied for {job.title}.",
                link=f"/jobs/employer/applicants/?job={job.id}",
                category="application",
            )
            messages.success(
                request,
                f"Successfully applied for {job.title} at {job.company.name}!",
            )
            return redirect("accounts:candidate_applications")
        else:
            messages.error(request, "Please check your application details.")
    return redirect("jobs:job_detail", slug=job.slug)


@role_required("candidate")
def withdraw_application(request, pk):
    """Allow candidate to withdraw an active application."""
    profile = get_object_or_404(CandidateProfile, user=request.user)
    application = get_object_or_404(Application, pk=pk, candidate=profile)
    if request.method == "POST":
        application.status = Application.Status.WITHDRAWN
        application.save(update_fields=["status", "updated_at"])
        notify_user(
            application.job.posted_by,
            f"Application Withdrawn: {application.job.title}",
            f"{request.user.get_full_name() or request.user.email} withdrew their application.",
            category="application",
        )
        messages.info(request, "Application withdrawn.")
    return redirect("accounts:candidate_applications")


@role_required("candidate")
def toggle_save_job(request, slug):
    """Bookmark or unbookmark a job."""
    job = get_object_or_404(Job, slug=slug)
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
    saved, created = SavedJob.objects.get_or_create(candidate=profile, job=job)
    if not created:
        saved.delete()
        messages.info(request, "Removed from saved jobs.")
    else:
        messages.success(request, "Job saved to your bookmarks!")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if next_url:
        return redirect(next_url)
    return redirect("jobs:job_detail", slug=job.slug)


@role_required("employer")
def employer_jobs(request):
    """List all jobs posted by the employer's company."""
    company = get_object_or_404(Company, owner=request.user)
    status_filter = request.GET.get("filter", "all")
    jobs = Job.objects.filter(company=company).select_related("category")
    today = timezone.localdate()

    if status_filter == "active":
        jobs = jobs.filter(
            is_active=True,
            approval_status=Job.ApprovalStatus.APPROVED,
            deadline__gte=today,
        )
    elif status_filter == "expired":
        jobs = jobs.filter(deadline__lt=today)
    elif status_filter == "pending":
        jobs = jobs.filter(approval_status=Job.ApprovalStatus.PENDING)

    return render(
        request,
        "jobs/employer_jobs.html",
        {
            "company": company,
            "jobs": jobs,
            "status_filter": status_filter,
        },
    )


@role_required("employer")
def post_job(request):
    """Publish a new job vacancy."""
    company = get_object_or_404(Company, owner=request.user)
    portal_settings = PortalSetting.get_solo()

    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.company = company
            job.posted_by = request.user
            job.approval_status = (
                Job.ApprovalStatus.PENDING
                if portal_settings.require_job_approval
                else Job.ApprovalStatus.APPROVED
            )
            job.save()
            form.save_m2m()
            extra = form.cleaned_data.get("extra_skills", "")
            for raw in extra.split(","):
                name = raw.strip()
                if name:
                    from django.utils.text import slugify

                    skill, _ = Skill.objects.get_or_create(
                        slug=slugify(name), defaults={"name": name}
                    )
                    job.required_skills.add(skill)

            msg = (
                "Job submitted for admin approval!"
                if portal_settings.require_job_approval
                else "Job published successfully!"
            )
            messages.success(request, msg)
            return redirect("jobs:employer_jobs")
    else:
        form = JobForm()

    return render(
        request,
        "jobs/job_form.html",
        {"form": form, "company": company, "is_edit": False},
    )


@role_required("employer")
def edit_job(request, pk):
    """Edit an existing job posting owned by the employer."""
    company = get_object_or_404(Company, owner=request.user)
    job = get_object_or_404(Job, pk=pk, company=company)

    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, "Job updated successfully!")
            return redirect("jobs:employer_jobs")
    else:
        form = JobForm(instance=job)

    return render(
        request,
        "jobs/job_form.html",
        {"form": form, "company": company, "job": job, "is_edit": True},
    )


@role_required("employer")
def delete_job(request, pk):
    """Delete a job posting owned by the employer."""
    company = get_object_or_404(Company, owner=request.user)
    job = get_object_or_404(Job, pk=pk, company=company)
    if request.method == "POST":
        job.delete()
        messages.info(request, "Job posting deleted.")
    return redirect("jobs:employer_jobs")


@role_required("employer")
def toggle_job_active(request, pk):
    """Activate or deactivate a job posting."""
    company = get_object_or_404(Company, owner=request.user)
    job = get_object_or_404(Job, pk=pk, company=company)
    if request.method == "POST":
        job.is_active = not job.is_active
        job.save(update_fields=["is_active"])
        state = "activated" if job.is_active else "deactivated"
        messages.success(request, f"'{job.title}' {state}.")
    return redirect("jobs:employer_jobs")


@role_required("employer")
def extend_job_deadline(request, pk):
    """Extend application deadline by 15 days or a chosen date."""
    company = get_object_or_404(Company, owner=request.user)
    job = get_object_or_404(Job, pk=pk, company=company)
    if request.method == "POST":
        new_date_str = request.POST.get("deadline", "").strip()
        if new_date_str:
            try:
                parsed = timezone.datetime.strptime(new_date_str, "%Y-%m-%d").date()
                if parsed >= timezone.localdate():
                    job.deadline = parsed
                    job.save(update_fields=["deadline"])
                    messages.success(request, f"Deadline extended to {parsed}.")
                else:
                    messages.error(request, "Deadline cannot be in the past.")
            except ValueError:
                messages.error(request, "Invalid date format.")
        else:
            base = max(job.deadline, timezone.localdate())
            job.deadline = base + timezone.timedelta(days=15)
            job.save(update_fields=["deadline"])
            messages.success(request, f"Deadline extended to {job.deadline}.")
    return redirect("jobs:employer_jobs")


@role_required("employer")
def employer_applicants(request):
    """View and filter all applicants across the employer's jobs."""
    company = get_object_or_404(Company, owner=request.user)
    applications = (
        Application.objects.filter(job__company=company)
        .select_related("candidate__user", "job", "resume")
        .prefetch_related("candidate__skills")
        .order_by("-applied_at")
    )

    job_id = request.GET.get("job", "").strip()
    status = request.GET.get("status", "").strip()
    skill = request.GET.get("skill", "").strip()
    min_exp = request.GET.get("min_exp", "").strip()

    if job_id.isdigit():
        applications = applications.filter(job_id=int(job_id))
    if status:
        applications = applications.filter(status=status)
    if skill:
        applications = applications.filter(
            candidate__skills__name__icontains=skill
        ).distinct()
    if min_exp.isdigit():
        applications = applications.filter(
            candidate__total_experience_years__gte=int(min_exp)
        )

    return render(
        request,
        "jobs/employer_applicants.html",
        {
            "company": company,
            "applications": applications,
            "company_jobs": Job.objects.filter(company=company),
            "status_choices": Application.Status.choices,
            "filters": request.GET,
        },
    )


@role_required("employer")
def applicant_detail(request, pk):
    """Inspect candidate profile, update application status, notes, and schedule interview."""
    company = get_object_or_404(Company, owner=request.user)
    application = get_object_or_404(
        Application.objects.select_related(
            "candidate__user", "job", "resume"
        ).prefetch_related(
            "candidate__skills",
            "candidate__educations",
            "candidate__experiences",
            "interviews",
        ),
        pk=pk,
        job__company=company,
    )

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_status":
            new_status = request.POST.get("status")
            notes = request.POST.get("recruiter_notes", "")
            valid_statuses = {choice[0] for choice in Application.Status.choices}
            if new_status in valid_statuses:
                application.status = new_status
                application.recruiter_notes = notes
                application.save(
                    update_fields=["status", "recruiter_notes", "updated_at"]
                )
                notify_user(
                    application.candidate.user,
                    f"Application Update: {application.job.title}",
                    f"Your application for {application.job.title} at {company.name} "
                    f"is now marked as '{application.get_status_display()}'.",
                    link="/accounts/candidate/applications/",
                    category="application",
                )
                messages.success(request, "Application status & notes updated!")
            return redirect("jobs:applicant_detail", pk=application.pk)
        elif action == "schedule_interview":
            interview_form = InterviewForm(request.POST)
            if interview_form.is_valid():
                interview = interview_form.save(commit=False)
                interview.application = application
                interview.scheduled_by = request.user
                interview.save()
                if application.status in [
                    Application.Status.APPLIED,
                    Application.Status.SHORTLISTED,
                ]:
                    application.status = Application.Status.INTERVIEW
                    application.save(update_fields=["status", "updated_at"])

                notify_user(
                    application.candidate.user,
                    f"Interview Invitation: {application.job.title}",
                    f"{company.name} scheduled a {interview.get_mode_display()} interview on "
                    f"{interview.scheduled_at.strftime('%d %b %Y, %I:%M %p')}.\n"
                    f"Location / Link: {interview.location_or_link}",
                    link="/jobs/interviews/",
                    category="interview",
                )
                messages.success(request, "Interview scheduled and candidate notified!")
                return redirect("jobs:applicant_detail", pk=application.pk)
        else:
            interview_form = InterviewForm()
    else:
        interview_form = InterviewForm()

    return render(
        request,
        "jobs/applicant_detail.html",
        {
            "company": company,
            "application": application,
            "candidate": application.candidate,
            "status_choices": Application.Status.choices,
            "interview_form": interview_form,
        },
    )


@role_required("candidate", "employer")
def interview_list(request):
    """Calendar / schedule list of interviews for candidate or employer."""
    if request.user.is_employer:
        company = get_object_or_404(Company, owner=request.user)
        interviews = (
            Interview.objects.filter(application__job__company=company)
            .select_related("application__candidate__user", "application__job")
            .order_by("scheduled_at")
        )
    else:
        profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
        interviews = (
            Interview.objects.filter(application__candidate=profile)
            .select_related("application__job", "application__job__company")
            .order_by("scheduled_at")
        )

    return render(
        request,
        "jobs/interviews.html",
        {"interviews": interviews},
    )


@role_required("employer")
def update_interview(request, pk):
    """Reschedule or update interview feedback and status."""
    company = get_object_or_404(Company, owner=request.user)
    interview = get_object_or_404(
        Interview, pk=pk, application__job__company=company
    )

    if request.method == "POST":
        form = InterviewForm(request.POST, instance=interview)
        if form.is_valid():
            updated = form.save()
            notify_user(
                updated.application.candidate.user,
                f"Interview Updated: {updated.application.job.title}",
                f"Your interview status is now {updated.get_status_display()} "
                f"({updated.scheduled_at.strftime('%d %b %Y, %I:%M %p')}).",
                link="/jobs/interviews/",
                category="interview",
            )
            messages.success(request, "Interview updated!")
            return redirect("jobs:interviews")
    else:
        form = InterviewForm(instance=interview)

    return render(
        request,
        "jobs/interview_edit.html",
        {"form": form, "interview": interview},
    )
