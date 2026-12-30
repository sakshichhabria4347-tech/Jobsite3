"""Public website pages, notifications, assessments, chat, and Admin dashboard views."""

import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import role_required
from accounts.models import Company, User
from jobs.models import Application, Job, JobCategory

from .forms import (
    BlogPostForm,
    CompanyReviewForm,
    ContactEnquiryForm,
    DirectMessageForm,
    NewsletterForm,
    PortalSettingForm,
)
from .models import (
    Assessment,
    AssessmentAttempt,
    BlogPost,
    CompanyReview,
    ContactEnquiry,
    DirectMessage,
    MessageThread,
    NewsletterSubscriber,
    Notification,
    PortalSetting,
    Testimonial,
)
from .services import notify_user


def home(request):
    """Main CareerConnect homepage with all featured sections and live stats."""
    today = timezone.localdate()
    open_jobs = (
        Job.objects.filter(
            approval_status=Job.ApprovalStatus.APPROVED,
            is_active=True,
            deadline__gte=today,
        )
        .select_related("company", "category")
        .prefetch_related("required_skills")
    )

    featured_jobs = open_jobs.filter(is_featured=True)[:6]
    latest_jobs = open_jobs.order_by("-created_at")[:6]
    wfh_jobs = open_jobs.filter(work_mode=Job.WorkMode.REMOTE)[:4]
    fresher_jobs = open_jobs.filter(experience_level=Job.ExperienceLevel.FRESHER)[:4]
    experienced_jobs = open_jobs.filter(
        experience_level=Job.ExperienceLevel.EXPERIENCED
    )[:4]
    internship_jobs = open_jobs.filter(
        Q(employment_type=Job.EmploymentType.INTERNSHIP)
        | Q(experience_level=Job.ExperienceLevel.INTERNSHIP)
    )[:4]

    categories = JobCategory.objects.annotate(
        open_count=Count(
            "jobs",
            filter=Q(
                jobs__approval_status=Job.ApprovalStatus.APPROVED,
                jobs__is_active=True,
                jobs__deadline__gte=today,
            ),
        )
    )[:8]

    top_companies = Company.objects.filter(
        verification_status=Company.VerificationStatus.VERIFIED
    ).annotate(
        open_jobs_count=Count(
            "jobs",
            filter=Q(
                jobs__approval_status=Job.ApprovalStatus.APPROVED,
                jobs__is_active=True,
                jobs__deadline__gte=today,
            ),
        )
    )[:6]

    stats = {
        "total_jobs": open_jobs.count(),
        "total_companies": Company.objects.count(),
        "total_candidates": User.objects.filter(role=User.Role.CANDIDATE).count(),
        "total_placements": Application.objects.filter(
            status__in=[
                Application.Status.SELECTED,
                Application.Status.OFFER_RECEIVED,
            ]
        ).count(),
    }

    testimonials = Testimonial.objects.filter(is_active=True)[:3]
    latest_blogs = BlogPost.objects.filter(is_published=True)[:3]

    return render(
        request,
        "portal/home.html",
        {
            "featured_jobs": featured_jobs,
            "latest_jobs": latest_jobs,
            "wfh_jobs": wfh_jobs,
            "fresher_jobs": fresher_jobs,
            "experienced_jobs": experienced_jobs,
            "internship_jobs": internship_jobs,
            "categories": categories,
            "top_companies": top_companies,
            "stats": stats,
            "testimonials": testimonials,
            "latest_blogs": latest_blogs,
            "newsletter_form": NewsletterForm(),
        },
    )


def about(request):
    return render(request, "portal/about.html")


def companies_list(request):
    """Directory of registered companies with search and industry filter."""
    q = request.GET.get("q", "").strip()
    industry = request.GET.get("industry", "").strip()
    today = timezone.localdate()

    companies = Company.objects.annotate(
        open_jobs_count=Count(
            "jobs",
            filter=Q(
                jobs__approval_status=Job.ApprovalStatus.APPROVED,
                jobs__is_active=True,
                jobs__deadline__gte=today,
            ),
        ),
        avg_rating=Avg("reviews__rating", filter=Q(reviews__is_approved=True)),
    )
    if q:
        companies = companies.filter(
            Q(name__icontains=q) | Q(city__icontains=q) | Q(industry_type__icontains=q)
        )
    if industry:
        companies = companies.filter(industry_type__icontains=industry)

    industries = (
        Company.objects.values_list("industry_type", flat=True)
        .distinct()
        .order_by("industry_type")
    )
    return render(
        request,
        "portal/companies.html",
        {
            "companies": companies,
            "industries": industries,
            "q": q,
            "selected_industry": industry,
        },
    )


def company_profile(request, slug):
    """Public company profile with open jobs and verified candidate reviews."""
    company = get_object_or_404(Company, slug=slug)
    today = timezone.localdate()
    open_jobs = Job.objects.filter(
        company=company,
        approval_status=Job.ApprovalStatus.APPROVED,
        is_active=True,
        deadline__gte=today,
    ).select_related("category")
    reviews = company.reviews.filter(is_approved=True).select_related("author")
    avg_rating = reviews.aggregate(avg=Avg("rating"))["avg"]

    review_form = CompanyReviewForm()
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        review_form = CompanyReviewForm(request.POST)
        if review_form.is_valid():
            CompanyReview.objects.update_or_create(
                company=company,
                author=request.user,
                defaults={
                    "rating": review_form.cleaned_data["rating"],
                    "title": review_form.cleaned_data["title"],
                    "comment": review_form.cleaned_data["comment"],
                },
            )
            messages.success(request, "Thank you! Your review has been submitted.")
            return redirect("portal:company_profile", slug=company.slug)

    return render(
        request,
        "portal/company_profile.html",
        {
            "company": company,
            "open_jobs": open_jobs,
            "reviews": reviews,
            "avg_rating": avg_rating,
            "review_form": review_form,
        },
    )


def contact(request):
    if request.method == "POST":
        form = ContactEnquiryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Your enquiry has been received! Our support team will respond shortly.",
            )
            return redirect("portal:contact")
    else:
        form = ContactEnquiryForm()
    return render(request, "portal/contact.html", {"form": form})


def career_advice(request):
    category = request.GET.get("category", "").strip()
    posts = BlogPost.objects.filter(is_published=True)
    if category:
        posts = posts.filter(category=category)
    return render(
        request,
        "portal/career_advice.html",
        {
            "posts": posts,
            "categories": BlogPost.CATEGORY_CHOICES,
            "selected_category": category,
        },
    )


def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    related_posts = (
        BlogPost.objects.filter(is_published=True)
        .exclude(pk=post.pk)[:3]
    )
    return render(
        request,
        "portal/blog_detail.html",
        {"post": post, "related_posts": related_posts},
    )


def faq(request):
    return render(request, "portal/faq.html")


def privacy_policy(request):
    return render(request, "portal/privacy_policy.html")


def terms(request):
    return render(request, "portal/terms.html")


def newsletter_subscribe(request):
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower().strip()
            NewsletterSubscriber.objects.get_or_create(email=email)
            messages.success(
                request, "Subscribed to CareerConnect weekly job & career alerts!"
            )
        else:
            messages.info(request, "You are already subscribed or entered an invalid email.")
    return redirect(request.META.get("HTTP_REFERER") or "portal:home")


@login_required
def notifications_view(request):
    if request.method == "POST":
        Notification.objects.filter(user=request.user, is_read=False).update(
            is_read=True
        )
        messages.success(request, "All notifications marked as read.")
        return redirect("portal:notifications")

    notifications = Notification.objects.filter(user=request.user)
    return render(
        request,
        "portal/notifications.html",
        {"notifications": notifications},
    )


@login_required
def chat_inbox(request):
    """List conversation threads for candidate or employer."""
    if request.user.is_employer:
        threads = (
            MessageThread.objects.filter(employer=request.user)
            .select_related("candidate", "application__job", "application__job__company")
            .prefetch_related("messages")
        )
    elif request.user.is_candidate:
        threads = (
            MessageThread.objects.filter(candidate=request.user)
            .select_related("employer", "application__job", "application__job__company")
            .prefetch_related("messages")
        )
    else:
        threads = MessageThread.objects.all().select_related(
            "candidate", "employer", "application__job"
        )

    return render(request, "portal/chat_inbox.html", {"threads": threads})


@login_required
def chat_thread(request, application_id):
    """View and send messages inside an application chat thread."""
    application = get_object_or_404(
        Application.objects.select_related(
            "job", "job__company", "job__posted_by", "candidate__user"
        ),
        pk=application_id,
    )
    if request.user not in (application.candidate.user, application.job.posted_by):
        return HttpResponseForbidden("You cannot access this conversation.")

    thread, _ = MessageThread.objects.get_or_create(
        application=application,
        defaults={
            "employer": application.job.posted_by,
            "candidate": application.candidate.user,
        },
    )
    thread.messages.filter(is_read=False).exclude(sender=request.user).update(
        is_read=True
    )

    if request.method == "POST":
        form = DirectMessageForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.thread = thread
            msg.sender = request.user
            msg.save()
            thread.save(update_fields=["updated_at"])
            recipient = (
                thread.candidate
                if request.user == thread.employer
                else thread.employer
            )
            notify_user(
                recipient,
                f"New Message: {application.job.title}",
                f"{request.user.get_full_name() or request.user.email} sent you a message.",
                link=f"/messages/{application.id}/",
                category="application",
                send_email=False,
            )
            return redirect("portal:chat_thread", application_id=application.id)
    else:
        form = DirectMessageForm()

    return render(
        request,
        "portal/chat_thread.html",
        {
            "thread": thread,
            "application": application,
            "chat_messages": thread.messages.select_related("sender"),
            "form": form,
        },
    )


@login_required
def assessments_list(request):
    """List available online skill/aptitude assessments and candidate attempts."""
    assessments = Assessment.objects.filter(is_active=True).annotate(
        question_count=Count("questions")
    )
    attempts = AssessmentAttempt.objects.filter(
        candidate=request.user
    ).select_related("assessment")
    return render(
        request,
        "portal/assessments.html",
        {"assessments": assessments, "attempts": attempts},
    )


@login_required
def take_assessment(request, slug):
    """Interactive timed MCQ assessment runner and grader."""
    assessment = get_object_or_404(Assessment, slug=slug, is_active=True)
    questions = list(assessment.questions.all())

    if request.method == "POST":
        correct = 0
        total = len(questions)
        for q in questions:
            chosen = request.POST.get(f"question_{q.id}")
            if chosen == q.correct_option:
                correct += 1
        percentage = int(round((correct / total) * 100)) if total else 0
        passed = percentage >= assessment.passing_percentage
        attempt = AssessmentAttempt.objects.create(
            assessment=assessment,
            candidate=request.user,
            score=correct,
            total_questions=total,
            percentage=percentage,
            passed=passed,
        )
        messages.success(
            request,
            f"Assessment completed! Score: {correct}/{total} ({percentage}%).",
        )
        return render(
            request,
            "portal/assessment_result.html",
            {"assessment": assessment, "attempt": attempt},
        )

    return render(
        request,
        "portal/take_assessment.html",
        {"assessment": assessment, "questions": questions},
    )


# ==================== ADMIN DASHBOARD ====================


@role_required("admin")
def admin_dashboard(request):
    total_users = User.objects.count()
    total_candidates = User.objects.filter(role=User.Role.CANDIDATE).count()
    total_employers = User.objects.filter(role=User.Role.EMPLOYER).count()
    total_jobs = Job.objects.count()
    pending_jobs = Job.objects.filter(
        approval_status=Job.ApprovalStatus.PENDING
    ).count()
    total_applications = Application.objects.count()
    placements = Application.objects.filter(
        status__in=[
            Application.Status.SELECTED,
            Application.Status.OFFER_RECEIVED,
        ]
    ).count()

    category_stats = list(
        JobCategory.objects.annotate(job_count=Count("jobs")).values(
            "name", "job_count"
        )
    )
    app_status_counts = [
        Application.objects.filter(status=Application.Status.APPLIED).count(),
        Application.objects.filter(status=Application.Status.SHORTLISTED).count(),
        Application.objects.filter(status=Application.Status.INTERVIEW).count(),
        Application.objects.filter(status=Application.Status.SELECTED).count(),
        Application.objects.filter(status=Application.Status.OFFER_RECEIVED).count(),
        Application.objects.filter(status=Application.Status.REJECTED).count(),
    ]

    return render(
        request,
        "portal/admin_dashboard.html",
        {
            "stats": {
                "total_users": total_users,
                "total_candidates": total_candidates,
                "total_employers": total_employers,
                "total_jobs": total_jobs,
                "pending_jobs": pending_jobs,
                "total_applications": total_applications,
                "placements": placements,
                "pending_companies": Company.objects.filter(
                    verification_status=Company.VerificationStatus.PENDING
                ).count(),
            },
            "recent_jobs": Job.objects.select_related("company").order_by(
                "-created_at"
            )[:6],
            "recent_enquiries": ContactEnquiry.objects.order_by("-created_at")[:5],
            "category_labels": [c["name"] for c in category_stats],
            "category_values": [c["job_count"] for c in category_stats],
            "app_status_counts": app_status_counts,
        },
    )


@role_required("admin")
def admin_candidates(request):
    if request.method == "POST":
        user_id = request.POST.get("user_id")
        action = request.POST.get("action")
        target = get_object_or_404(User, pk=user_id, role=User.Role.CANDIDATE)
        if action == "toggle_block":
            target.is_blocked = not target.is_blocked
            target.save(update_fields=["is_blocked"])
            state = "blocked" if target.is_blocked else "unblocked"
            messages.info(request, f"Candidate {target.email} {state}.")
        elif action == "verify":
            target.email_verified = True
            target.mobile_verified = True
            target.save(update_fields=["email_verified", "mobile_verified"])
            messages.success(request, f"Candidate {target.email} verified.")
        return redirect("portal:admin_candidates")

    q = request.GET.get("q", "").strip()
    candidates = User.objects.filter(role=User.Role.CANDIDATE).select_related(
        "candidate_profile"
    )
    if q:
        candidates = candidates.filter(
            Q(email__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )
    return render(
        request,
        "portal/admin_candidates.html",
        {"candidates": candidates, "q": q},
    )


@role_required("admin")
def admin_employers(request):
    if request.method == "POST":
        company_id = request.POST.get("company_id")
        action = request.POST.get("action")
        company = get_object_or_404(Company, pk=company_id)
        if action == "verify":
            company.verification_status = Company.VerificationStatus.VERIFIED
            company.save(update_fields=["verification_status"])
            notify_user(
                company.owner,
                f"Company Verified: {company.name}",
                f"Congratulations! {company.name} has been verified on CareerConnect.",
                link="/accounts/employer/dashboard/",
            )
            messages.success(request, f"{company.name} verified.")
        elif action == "reject":
            company.verification_status = Company.VerificationStatus.REJECTED
            company.save(update_fields=["verification_status"])
            messages.warning(request, f"{company.name} verification rejected.")
        elif action == "toggle_block":
            company.owner.is_blocked = not company.owner.is_blocked
            company.owner.save(update_fields=["is_blocked"])
            messages.info(request, f"Employer account status updated for {company.name}.")
        return redirect("portal:admin_employers")

    companies = Company.objects.select_related("owner").order_by("-created_at")
    return render(request, "portal/admin_employers.html", {"companies": companies})


@role_required("admin")
def admin_jobs(request):
    if request.method == "POST":
        job_id = request.POST.get("job_id")
        action = request.POST.get("action")
        job = get_object_or_404(Job, pk=job_id)
        if action == "approve":
            job.approval_status = Job.ApprovalStatus.APPROVED
            job.save(update_fields=["approval_status"])
            notify_user(
                job.posted_by,
                f"Job Approved: {job.title}",
                f"Your job posting '{job.title}' is now live on CareerConnect!",
                link=f"/jobs/{job.slug}/",
                category="job",
            )
            messages.success(request, f"Approved '{job.title}'.")
        elif action == "reject":
            job.approval_status = Job.ApprovalStatus.REJECTED
            job.save(update_fields=["approval_status"])
            notify_user(
                job.posted_by,
                f"Job Rejected: {job.title}",
                f"Your job posting '{job.title}' was not approved. Please review and update it.",
                link="/jobs/employer/jobs/",
                category="job",
            )
            messages.warning(request, f"Rejected '{job.title}'.")
        elif action == "toggle_featured":
            job.is_featured = not job.is_featured
            job.save(update_fields=["is_featured"])
            messages.info(request, f"Updated featured status for '{job.title}'.")
        elif action == "delete":
            job.delete()
            messages.info(request, "Job deleted.")
        return redirect("portal:admin_jobs")

    status_filter = request.GET.get("status", "")
    jobs = Job.objects.select_related("company", "category").order_by("-created_at")
    if status_filter:
        jobs = jobs.filter(approval_status=status_filter)
    return render(
        request,
        "portal/admin_jobs.html",
        {"jobs": jobs, "status_filter": status_filter},
    )


@role_required("admin")
def admin_applications(request):
    applications = (
        Application.objects.select_related(
            "job", "job__company", "candidate__user"
        )
        .order_by("-applied_at")
    )
    return render(
        request,
        "portal/admin_applications.html",
        {"applications": applications},
    )


@role_required("admin")
def admin_reports(request):
    placements = Application.objects.filter(
        status__in=[
            Application.Status.SELECTED,
            Application.Status.OFFER_RECEIVED,
        ]
    ).select_related("job", "job__company", "candidate__user")
    company_metrics = Company.objects.annotate(
        jobs_posted=Count("jobs"),
        total_apps=Count("jobs__applications"),
    ).order_by("-total_apps")
    return render(
        request,
        "portal/admin_reports.html",
        {
            "placements": placements,
            "company_metrics": company_metrics,
        },
    )


@role_required("admin")
def admin_export_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="careerconnect_applications_report.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["Candidate", "Email", "Job Title", "Company", "Status", "Applied Date"]
    )
    for app in Application.objects.select_related(
        "candidate__user", "job", "job__company"
    ):
        writer.writerow(
            [
                app.candidate.user.get_full_name(),
                app.candidate.user.email,
                app.job.title,
                app.job.company.name,
                app.get_status_display(),
                app.applied_at.strftime("%Y-%m-%d %H:%M"),
            ]
        )
    return response


@role_required("admin")
def admin_feedback(request):
    if request.method == "POST":
        kind = request.POST.get("kind")
        if kind == "enquiry":
            enq = get_object_or_404(ContactEnquiry, pk=request.POST.get("enquiry_id"))
            enq.status = request.POST.get("status", enq.status)
            enq.admin_notes = request.POST.get("admin_notes", enq.admin_notes)
            enq.save()
            messages.success(request, "Enquiry updated.")
        elif kind == "review":
            rev = get_object_or_404(CompanyReview, pk=request.POST.get("review_id"))
            rev.is_approved = not rev.is_approved
            rev.save(update_fields=["is_approved"])
            messages.info(request, "Review visibility toggled.")
        return redirect("portal:admin_feedback")

    enquiries = ContactEnquiry.objects.all()
    reviews = CompanyReview.objects.select_related("company", "author")
    return render(
        request,
        "portal/admin_feedback.html",
        {
            "enquiries": enquiries,
            "reviews": reviews,
            "enquiry_statuses": ContactEnquiry.Status.choices,
        },
    )


@role_required("admin")
def admin_blogs(request):
    if request.method == "POST":
        form = BlogPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, "Career advice article published!")
            return redirect("portal:admin_blogs")
    else:
        form = BlogPostForm()
    posts = BlogPost.objects.all()
    return render(
        request,
        "portal/admin_blogs.html",
        {"form": form, "posts": posts},
    )


@role_required("admin")
def admin_blog_delete(request, pk):
    post = get_object_or_404(BlogPost, pk=pk)
    if request.method == "POST":
        post.delete()
        messages.info(request, "Article deleted.")
    return redirect("portal:admin_blogs")


@role_required("admin")
def admin_announcements(request):
    if request.method == "POST":
        audience = request.POST.get("audience", "all")
        title = request.POST.get("title", "").strip()
        body = request.POST.get("message", "").strip()
        if title and body:
            users = User.objects.filter(is_active=True, is_blocked=False)
            if audience == "candidates":
                users = users.filter(role=User.Role.CANDIDATE)
            elif audience == "employers":
                users = users.filter(role=User.Role.EMPLOYER)
            count = 0
            for user in users:
                notify_user(user, title, body, category="system", send_email=False)
                count += 1
            messages.success(request, f"Announcement sent to {count} users!")
            return redirect("portal:admin_announcements")
        messages.error(request, "Both title and message are required.")
    return render(request, "portal/admin_announcements.html")


@role_required("admin")
def admin_settings(request):
    setting = PortalSetting.get_solo()
    if request.method == "POST":
        form = PortalSettingForm(request.POST, instance=setting)
        if form.is_valid():
            form.save()
            messages.success(request, "Portal settings updated!")
            return redirect("portal:admin_settings")
    else:
        form = PortalSettingForm(instance=setting)
    return render(request, "portal/admin_settings.html", {"form": form})


@role_required("admin")
def admin_seed_demo(request):
    """Trigger seed_data and demo jobs/blogs generation from the Admin Dashboard."""
    if request.method == "POST":
        from django.core.management import call_command
        from generate_demo_content import generate_blogs, generate_jobs

        call_command("seed_data")
        jobs_created = generate_jobs(9)
        blogs_created = generate_blogs(4)
        messages.success(
            request,
            f"Demo content generated! Added {jobs_created} new jobs and {blogs_created} new blog posts.",
        )
    return redirect("portal:admin_dashboard")
