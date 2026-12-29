"""Views for authentication, verification, candidate dashboard, and employer profile."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from jobs.models import Application, Interview, Job, SavedJob
from portal.models import AssessmentAttempt, PortalSetting
from portal.services import notify_user, recommend_jobs_for_candidate

from .decorators import role_required
from .forms import (
    CandidateProfileForm,
    CandidateRegisterForm,
    CompanyProfileForm,
    EducationForm,
    EmailLoginForm,
    EmployerRegisterForm,
    ExperienceForm,
    ResumeBuilderForm,
    ResumeUploadForm,
)
from .models import CandidateProfile, Company, Education, Experience, Resume, User
from .pdf_utils import build_resume_pdf


def register_choice(request):
    return render(request, "accounts/register_choice.html")


def register_candidate(request):
    portal_settings = PortalSetting.get_solo()
    if not portal_settings.allow_candidate_registration:
        messages.error(request, "Candidate registration is currently disabled.")
        return redirect("portal:home")

    if request.method == "POST":
        form = CandidateRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = User.Role.CANDIDATE
            user.save()
            user.generate_verification_tokens()
            CandidateProfile.objects.create(user=user)
            verify_url = request.build_absolute_uri(
                reverse("accounts:verify_email", args=[user.email_verification_token])
            )
            notify_user(
                user,
                "Verify Your CareerConnect Account",
                f"Welcome {user.first_name}! Click here to verify your email: {verify_url}\n"
                f"Your Mobile Verification OTP is: {user.mobile_otp}",
                link="/accounts/verify/",
                category="system",
            )
            login(request, user)
            messages.success(
                request,
                f"Account created! Verify your email & mobile OTP (Demo OTP: {user.mobile_otp}).",
            )
            return redirect("accounts:verify_account")
    else:
        form = CandidateRegisterForm()
    return render(request, "accounts/register_candidate.html", {"form": form})


def register_employer(request):
    portal_settings = PortalSetting.get_solo()
    if not portal_settings.allow_employer_registration:
        messages.error(request, "Employer registration is currently disabled.")
        return redirect("portal:home")

    if request.method == "POST":
        form = EmployerRegisterForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = User.Role.EMPLOYER
            user.save()
            user.generate_verification_tokens()

            Company.objects.create(
                owner=user,
                name=form.cleaned_data["company_name"],
                company_email=form.cleaned_data["company_email"],
                contact_person_name=f"{user.first_name} {user.last_name}".strip(),
                mobile_number=user.mobile_number,
                website=form.cleaned_data.get("website", ""),
                industry_type=form.cleaned_data["industry_type"],
                company_size=form.cleaned_data["company_size"],
                city=form.cleaned_data["city"],
                address=form.cleaned_data["address"],
                description=form.cleaned_data["description"],
                logo=form.cleaned_data.get("logo"),
            )
            verify_url = request.build_absolute_uri(
                reverse("accounts:verify_email", args=[user.email_verification_token])
            )
            notify_user(
                user,
                "Verify Your Recruiter Account",
                f"Welcome {user.first_name}! Verify your email: {verify_url}\n"
                f"Your Mobile OTP is: {user.mobile_otp}",
                link="/accounts/verify/",
                category="system",
            )
            login(request, user)
            messages.success(
                request,
                f"Employer account registered! Complete verification (Demo OTP: {user.mobile_otp}).",
            )
            return redirect("accounts:verify_account")
    else:
        form = EmployerRegisterForm()
    return render(request, "accounts/register_employer.html", {"form": form})


@login_required
def verify_account(request):
    user = request.user
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "resend":
            user.generate_verification_tokens()
            verify_url = request.build_absolute_uri(
                reverse("accounts:verify_email", args=[user.email_verification_token])
            )
            notify_user(
                user,
                "Verification OTP & Email Link",
                f"Verify Email: {verify_url}\nMobile OTP: {user.mobile_otp}",
                link="/accounts/verify/",
            )
            messages.info(
                request, f"New OTP sent! (Demo OTP: {user.mobile_otp})"
            )
        elif action == "verify_otp":
            entered_otp = request.POST.get("otp", "").strip()
            if entered_otp and entered_otp == user.mobile_otp:
                user.mobile_verified = True
                user.save(update_fields=["mobile_verified"])
                messages.success(request, "Mobile number verified successfully!")
            else:
                messages.error(request, "Invalid OTP. Please check and try again.")
        return redirect("accounts:verify_account")

    return render(
        request,
        "accounts/verify_account.html",
        {
            "demo_otp": user.mobile_otp,
            "demo_email_token": user.email_verification_token,
        },
    )


def verify_email(request, token):
    user = get_object_or_404(User, email_verification_token=token)
    user.email_verified = True
    user.save(update_fields=["email_verified"])
    messages.success(request, "Email address verified successfully!")
    if request.user.is_authenticated:
        return redirect("accounts:verify_account")
    return redirect("accounts:login")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard_redirect")
    if request.method == "POST":
        form = EmailLoginForm(request.POST)
        if form.is_valid():
            login(request, form.user_cache)
            next_url = request.GET.get("next") or request.POST.get("next")
            if next_url:
                return redirect(next_url)
            return redirect("accounts:dashboard_redirect")
    else:
        form = EmailLoginForm()
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("portal:home")


@login_required
def dashboard_redirect(request):
    if request.user.is_portal_admin:
        return redirect("portal:admin_dashboard")
    if request.user.is_employer:
        return redirect("accounts:employer_dashboard")
    return redirect("accounts:candidate_dashboard")


@role_required("candidate")
def candidate_dashboard(request):
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
    applications = (
        Application.objects.filter(candidate=profile)
        .select_related("job", "job__company")
        .order_by("-applied_at")
    )
    saved_jobs = SavedJob.objects.filter(candidate=profile).select_related(
        "job", "job__company"
    )
    upcoming_interviews = (
        Interview.objects.filter(
            application__candidate=profile,
            scheduled_at__gte=timezone.now(),
            status__in=[Interview.Status.SCHEDULED, Interview.Status.RESCHEDULED],
        )
        .select_related("application__job", "application__job__company")
        .order_by("scheduled_at")
    )
    recommended_jobs = recommend_jobs_for_candidate(profile, limit=4)
    recent_attempts = AssessmentAttempt.objects.filter(
        candidate=request.user
    ).select_related("assessment")[:4]

    stats = {
        "total_applied": applications.count(),
        "shortlisted": applications.filter(
            status__in=[
                Application.Status.SHORTLISTED,
                Application.Status.INTERVIEW,
                Application.Status.SELECTED,
                Application.Status.OFFER_RECEIVED,
            ]
        ).count(),
        "interviews": upcoming_interviews.count(),
        "saved": saved_jobs.count(),
    }

    return render(
        request,
        "accounts/candidate_dashboard.html",
        {
            "profile": profile,
            "stats": stats,
            "recent_applications": applications[:5],
            "upcoming_interviews": upcoming_interviews[:4],
            "recommended_jobs": recommended_jobs,
            "recent_attempts": recent_attempts,
        },
    )


@role_required("candidate")
def candidate_profile(request):
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
    profile_form = CandidateProfileForm(instance=profile, user=request.user)
    edu_form = EducationForm()
    exp_form = ExperienceForm()

    if request.method == "POST":
        form_type = request.POST.get("form_type", "profile")
        if form_type == "profile":
            profile_form = CandidateProfileForm(
                request.POST, request.FILES, instance=profile, user=request.user
            )
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profile updated successfully!")
                return redirect("accounts:candidate_profile")
        elif form_type == "education":
            edu_form = EducationForm(request.POST)
            if edu_form.is_valid():
                edu = edu_form.save(commit=False)
                edu.candidate = profile
                edu.save()
                messages.success(request, "Education added.")
                return redirect("accounts:candidate_profile")
        elif form_type == "experience":
            exp_form = ExperienceForm(request.POST)
            if exp_form.is_valid():
                exp = exp_form.save(commit=False)
                exp.candidate = profile
                exp.save()
                messages.success(request, "Experience added.")
                return redirect("accounts:candidate_profile")

    return render(
        request,
        "accounts/candidate_profile.html",
        {
            "profile": profile,
            "profile_form": profile_form,
            "edu_form": edu_form,
            "exp_form": exp_form,
            "educations": profile.educations.all(),
            "experiences": profile.experiences.all(),
        },
    )


@role_required("candidate")
def delete_education(request, pk):
    profile = get_object_or_404(CandidateProfile, user=request.user)
    edu = get_object_or_404(Education, pk=pk, candidate=profile)
    if request.method == "POST":
        edu.delete()
        messages.info(request, "Education entry removed.")
    return redirect("accounts:candidate_profile")


@role_required("candidate")
def delete_experience(request, pk):
    profile = get_object_or_404(CandidateProfile, user=request.user)
    exp = get_object_or_404(Experience, pk=pk, candidate=profile)
    if request.method == "POST":
        exp.delete()
        messages.info(request, "Experience entry removed.")
    return redirect("accounts:candidate_profile")


@role_required("candidate")
def candidate_resumes(request):
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
    upload_form = ResumeUploadForm()
    builder_form = ResumeBuilderForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "upload":
            upload_form = ResumeUploadForm(request.POST, request.FILES)
            if upload_form.is_valid():
                resume = upload_form.save(commit=False)
                resume.candidate = profile
                resume.is_builder_resume = False
                resume.save()
                messages.success(request, "Resume uploaded successfully!")
                return redirect("accounts:candidate_resumes")
        elif action == "builder":
            builder_form = ResumeBuilderForm(request.POST)
            if builder_form.is_valid():
                resume = builder_form.save(commit=False)
                resume.candidate = profile
                resume.is_builder_resume = True
                resume.save()
                messages.success(
                    request,
                    "Resume created in Resume Builder! You can now download it as a PDF.",
                )
                return redirect("accounts:candidate_resumes")

    return render(
        request,
        "accounts/candidate_resumes.html",
        {
            "profile": profile,
            "resumes": profile.resumes.all(),
            "upload_form": upload_form,
            "builder_form": builder_form,
        },
    )


@role_required("candidate")
def set_primary_resume(request, pk):
    profile = get_object_or_404(CandidateProfile, user=request.user)
    resume = get_object_or_404(Resume, pk=pk, candidate=profile)
    if request.method == "POST":
        resume.is_primary = True
        resume.save()
        messages.success(request, f"'{resume.title}' set as primary resume.")
    return redirect("accounts:candidate_resumes")


@role_required("candidate")
def delete_resume(request, pk):
    profile = get_object_or_404(CandidateProfile, user=request.user)
    resume = get_object_or_404(Resume, pk=pk, candidate=profile)
    if request.method == "POST":
        resume.delete()
        messages.info(request, "Resume deleted.")
    return redirect("accounts:candidate_resumes")


@login_required
def download_resume_pdf(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    if request.user.is_candidate and resume.candidate.user != request.user:
        return HttpResponse("Forbidden", status=403)
    if resume.file and not resume.is_builder_resume:
        response = HttpResponse(resume.file.read(), content_type="application/octet-stream")
        filename = resume.file.name.split("/")[-1]
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    pdf_bytes = build_resume_pdf(resume)
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    safe_name = f"{resume.candidate.user.get_full_name() or 'resume'}.pdf".replace(" ", "_")
    response["Content-Disposition"] = f'attachment; filename="{safe_name}"'
    return response


@role_required("candidate")
def candidate_applications(request):
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
    applications = (
        Application.objects.filter(candidate=profile)
        .select_related("job", "job__company", "resume")
        .prefetch_related("interviews")
        .order_by("-applied_at")
    )
    return render(
        request,
        "accounts/candidate_applications.html",
        {"applications": applications, "profile": profile},
    )


@role_required("candidate")
def candidate_saved_jobs(request):
    profile, _ = CandidateProfile.objects.get_or_create(user=request.user)
    saved_jobs = SavedJob.objects.filter(candidate=profile).select_related(
        "job", "job__company", "job__category"
    )
    return render(
        request,
        "accounts/candidate_saved_jobs.html",
        {"saved_jobs": saved_jobs, "profile": profile},
    )


@role_required("employer")
def employer_dashboard(request):
    company = get_object_or_404(Company, owner=request.user)
    jobs = Job.objects.filter(company=company).order_by("-created_at")
    applications = (
        Application.objects.filter(job__company=company)
        .select_related("candidate__user", "job")
        .order_by("-applied_at")
    )
    interviews = (
        Interview.objects.filter(
            application__job__company=company,
            scheduled_at__gte=timezone.now(),
        )
        .select_related("application__candidate__user", "application__job")
        .order_by("scheduled_at")
    )

    stats = {
        "total_jobs": jobs.count(),
        "active_jobs": jobs.filter(
            is_active=True,
            approval_status=Job.ApprovalStatus.APPROVED,
            deadline__gte=timezone.localdate(),
        ).count(),
        "total_applicants": applications.count(),
        "shortlisted": applications.filter(
            status__in=[
                Application.Status.SHORTLISTED,
                Application.Status.INTERVIEW,
                Application.Status.SELECTED,
                Application.Status.OFFER_RECEIVED,
            ]
        ).count(),
        "upcoming_interviews": interviews.count(),
    }

    pipeline_counts = [
        applications.filter(status=Application.Status.APPLIED).count(),
        applications.filter(status=Application.Status.SHORTLISTED).count(),
        applications.filter(status=Application.Status.INTERVIEW).count(),
        applications.filter(status=Application.Status.SELECTED).count(),
        applications.filter(status=Application.Status.OFFER_RECEIVED).count(),
    ]

    return render(
        request,
        "accounts/employer_dashboard.html",
        {
            "company": company,
            "stats": stats,
            "recent_jobs": jobs[:5],
            "recent_applications": applications[:6],
            "upcoming_interviews": interviews[:5],
            "pipeline_counts": pipeline_counts,
        },
    )


@role_required("employer")
def employer_company_profile(request):
    company = get_object_or_404(Company, owner=request.user)
    if request.method == "POST":
        form = CompanyProfileForm(request.POST, request.FILES, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, "Company profile updated successfully!")
            return redirect("accounts:employer_company_profile")
    else:
        form = CompanyProfileForm(instance=company)
    return render(
        request,
        "accounts/employer_company_profile.html",
        {"form": form, "company": company},
    )
