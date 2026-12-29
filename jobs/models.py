"""Job categories, job listings, saved jobs, applications, and interviews."""

from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import CandidateProfile, Company, Resume, Skill, User


class JobCategory(models.Model):
    """Job industry / functional category."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    icon_class = models.CharField(max_length=60, default="bi-briefcase")
    description = models.CharField(max_length=220, blank=True)

    class Meta:
        verbose_name_plural = "Job Categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Job(models.Model):
    """Job vacancy posted by an employer and moderated by admin."""

    class WorkMode(models.TextChoices):
        REMOTE = "remote", "Work from Home / Remote"
        HYBRID = "hybrid", "Hybrid"
        OFFICE = "office", "On-site / Office"

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-Time"
        PART_TIME = "part_time", "Part-Time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"

    class ExperienceLevel(models.TextChoices):
        FRESHER = "fresher", "Fresher (0-1 yrs)"
        EXPERIENCED = "experienced", "Experienced (2+ yrs)"
        INTERNSHIP = "internship", "Internship"

    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending Approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=210, unique=True, blank=True)
    category = models.ForeignKey(
        JobCategory, on_delete=models.SET_NULL, null=True, related_name="jobs"
    )
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="jobs"
    )
    posted_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="posted_jobs"
    )
    description = models.TextField()
    required_skills = models.ManyToManyField(
        Skill, blank=True, related_name="jobs"
    )
    min_qualification = models.CharField(max_length=140)
    experience_required = models.CharField(
        max_length=80, help_text="e.g., 0-1 Years, 2-4 Years"
    )
    min_experience_years = models.PositiveIntegerField(default=0)
    experience_level = models.CharField(
        max_length=20,
        choices=ExperienceLevel.choices,
        default=ExperienceLevel.EXPERIENCED,
    )
    salary_min = models.PositiveIntegerField(
        help_text="Minimum annual package (e.g., 500000)"
    )
    salary_max = models.PositiveIntegerField(
        help_text="Maximum annual package (e.g., 900000)"
    )
    vacancies = models.PositiveIntegerField(default=1)
    location = models.CharField(max_length=120)
    work_mode = models.CharField(
        max_length=20, choices=WorkMode.choices, default=WorkMode.OFFICE
    )
    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    deadline = models.DateField()
    responsibilities = models.TextField()
    requirements = models.TextField()
    benefits = models.TextField(blank=True)
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
    )
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.title}-{self.company.name}")[:180] or "job"
            slug = base
            counter = 1
            while Job.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return self.deadline < timezone.localdate()

    @property
    def can_apply(self):
        return (
            self.approval_status == self.ApprovalStatus.APPROVED
            and self.is_active
            and not self.is_expired
        )

    @property
    def salary_display(self):
        def fmt(val):
            if val >= 100000:
                return f"₹{val / 100000:.1f}L"
            return f"₹{val:,}"

        return f"{fmt(self.salary_min)} - {fmt(self.salary_max)} / yr"

    def __str__(self):
        return f"{self.title} at {self.company.name}"


class SavedJob(models.Model):
    """Bookmarked job for a candidate."""

    candidate = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="saved_jobs"
    )
    job = models.ForeignKey(
        Job, on_delete=models.CASCADE, related_name="saved_by"
    )
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("candidate", "job")
        ordering = ["-saved_at"]

    def __str__(self):
        return f"{self.candidate.user} saved {self.job.title}"


class Application(models.Model):
    """Candidate application to a job posting with pipeline tracking."""

    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        SHORTLISTED = "shortlisted", "Shortlisted"
        INTERVIEW = "interview", "Interview Scheduled"
        SELECTED = "selected", "Selected"
        OFFER_RECEIVED = "offer_received", "Offer Received"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    job = models.ForeignKey(
        Job, on_delete=models.CASCADE, related_name="applications"
    )
    candidate = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="applications"
    )
    resume = models.ForeignKey(
        Resume,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
    )
    cover_letter = models.TextField(blank=True)
    status = models.CharField(
        max_length=25, choices=Status.choices, default=Status.APPLIED
    )
    recruiter_notes = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("job", "candidate")
        ordering = ["-applied_at"]

    @property
    def status_step_index(self):
        order = {
            self.Status.APPLIED: 1,
            self.Status.SHORTLISTED: 2,
            self.Status.INTERVIEW: 3,
            self.Status.SELECTED: 4,
            self.Status.OFFER_RECEIVED: 5,
        }
        return order.get(self.status, 0)

    def __str__(self):
        return f"{self.candidate.user} -> {self.job.title} ({self.get_status_display()})"


class Interview(models.Model):
    """Scheduled interview tied to a candidate job application."""

    class Mode(models.TextChoices):
        VIDEO = "video", "Video Call / Online"
        IN_PERSON = "in_person", "In-Person Office"
        PHONE = "phone", "Phone Screen"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        RESCHEDULED = "rescheduled", "Rescheduled"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="interviews"
    )
    scheduled_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="scheduled_interviews"
    )
    scheduled_at = models.DateTimeField()
    mode = models.CharField(
        max_length=20, choices=Mode.choices, default=Mode.VIDEO
    )
    location_or_link = models.CharField(
        max_length=255, help_text="Meeting URL or office address"
    )
    instructions = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SCHEDULED
    )
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"Interview for {self.application.candidate.user} - {self.application.job.title}"
