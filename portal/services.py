"""Shared services for notifications, email alerts, and smart job matching."""

from django.conf import settings
from django.core.mail import send_mail

from jobs.models import Job
from .models import Notification


def notify_user(user, title, message, link="", category="system", send_email=True):
    """Create an in-app Notification and optionally dispatch an email alert."""
    notification = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        link=link,
        category=category,
    )
    if send_email and user.email:
        try:
            send_mail(
                subject=f"[CareerConnect] {title}",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception:
            pass
    return notification


def recommend_jobs_for_candidate(candidate_profile, limit=6):
    """Score active approved jobs against candidate skills, role, location, and experience."""
    from django.utils import timezone

    today = timezone.localdate()
    active_jobs = (
        Job.objects.filter(
            approval_status=Job.ApprovalStatus.APPROVED,
            is_active=True,
            deadline__gte=today,
        )
        .select_related("company", "category")
        .prefetch_related("required_skills")
    )

    candidate_skill_ids = set(
        candidate_profile.skills.values_list("id", flat=True)
    )
    applied_job_ids = set(
        candidate_profile.applications.values_list("job_id", flat=True)
    )
    pref_loc = (candidate_profile.preferred_location or "").strip().lower()
    pref_role = (candidate_profile.preferred_role or "").strip().lower()
    qual = (candidate_profile.highest_qualification or "").strip().lower()
    exp_years = float(candidate_profile.total_experience_years or 0)

    scored = []
    for job in active_jobs:
        if job.id in applied_job_ids:
            continue
        score = 0
        job_skill_ids = {s.id for s in job.required_skills.all()}
        overlap = len(candidate_skill_ids & job_skill_ids)
        score += overlap * 20

        if pref_loc and (
            pref_loc in job.location.lower() or job.work_mode == Job.WorkMode.REMOTE
        ):
            score += 15
        if pref_role and (
            pref_role in job.title.lower() or pref_role in job.description.lower()
        ):
            score += 20
        if qual and qual in job.min_qualification.lower():
            score += 10
        if exp_years >= job.min_experience_years:
            score += 10
        if job.is_featured:
            score += 5

        scored.append((score, job))

    scored.sort(key=lambda item: (item[0], item[1].created_at), reverse=True)
    return [job for _, job in scored[:limit]]
