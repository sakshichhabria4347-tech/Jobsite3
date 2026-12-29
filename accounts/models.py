"""Account, candidate profile, resume, and employer/company models."""

import secrets
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class UserManager(BaseUserManager):
    """Custom manager using email as the unique login identifier."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        username = extra_fields.pop("username", None) or email.split("@")[0]
        base_username = slugify(username) or "user"
        candidate_username = base_username
        counter = 1
        while self.model.objects.filter(username=candidate_username).exists():
            candidate_username = f"{base_username}-{counter}"
            counter += 1
        user = self.model(email=email, username=candidate_username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("email_verified", True)
        extra_fields.setdefault("mobile_verified", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom user supporting Candidate, Employer, and Admin roles."""

    class Role(models.TextChoices):
        CANDIDATE = "candidate", "Candidate"
        EMPLOYER = "employer", "Employer"
        ADMIN = "admin", "Admin"

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.CANDIDATE
    )
    mobile_number = models.CharField(max_length=20, blank=True)
    email_verified = models.BooleanField(default=False)
    mobile_verified = models.BooleanField(default=False)
    email_verification_token = models.CharField(max_length=64, blank=True)
    mobile_otp = models.CharField(max_length=6, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)
    is_blocked = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    def save(self, *args, **kwargs):
        if not self.username and self.email:
            base = slugify(self.email.split("@")[0]) or "user"
            candidate_username = base
            counter = 1
            while User.objects.filter(username=candidate_username).exclude(pk=self.pk).exists():
                candidate_username = f"{base}-{counter}"
                counter += 1
            self.username = candidate_username
        super().save(*args, **kwargs)

    def generate_verification_tokens(self):
        self.email_verification_token = secrets.token_urlsafe(24)
        self.mobile_otp = f"{secrets.randbelow(900000) + 100000}"
        self.otp_created_at = timezone.now()
        self.save(
            update_fields=[
                "email_verification_token",
                "mobile_otp",
                "otp_created_at",
            ]
        )

    @property
    def is_candidate(self):
        return self.role == self.Role.CANDIDATE

    @property
    def is_employer(self):
        return self.role == self.Role.EMPLOYER

    @property
    def is_portal_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        full_name = self.get_full_name().strip()
        return full_name or self.email


class Skill(models.Model):
    """Normalized skill tag shared between candidates and jobs."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)

    class Meta:
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class CandidateProfile(models.Model):
    """Detailed job seeker profile."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="candidate_profile"
    )
    profile_photo = models.ImageField(
        upload_to="candidates/photos/", blank=True, null=True
    )
    headline = models.CharField(max_length=160, blank=True)
    bio = models.TextField(blank=True)
    current_location = models.CharField(max_length=120, blank=True)
    highest_qualification = models.CharField(max_length=120, blank=True)
    graduation_details = models.CharField(max_length=200, blank=True)
    college_university = models.CharField(max_length=200, blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name="candidates")
    total_experience_years = models.DecimalField(
        max_digits=4, decimal_places=1, default=0
    )
    previous_company = models.CharField(max_length=160, blank=True)
    current_salary = models.PositiveIntegerField(
        null=True, blank=True, help_text="Annual salary in INR/USD"
    )
    expected_salary = models.PositiveIntegerField(
        null=True, blank=True, help_text="Expected annual salary"
    )
    notice_period = models.CharField(max_length=60, blank=True)
    preferred_location = models.CharField(max_length=120, blank=True)
    preferred_role = models.CharField(max_length=120, blank=True)
    linkedin_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def completion_percentage(self):
        checks = [
            bool(self.user.first_name and self.user.last_name),
            bool(self.user.mobile_number),
            bool(self.headline),
            bool(self.current_location),
            bool(self.highest_qualification),
            bool(self.college_university),
            bool(self.preferred_role),
            bool(self.preferred_location),
            bool(self.expected_salary),
            bool(self.skills.exists()),
            bool(self.resumes.exists()),
            bool(self.bio),
        ]
        return int(round((sum(checks) / len(checks)) * 100))

    @property
    def primary_resume(self):
        return (
            self.resumes.filter(is_primary=True).first()
            or self.resumes.order_by("-uploaded_at").first()
        )

    def __str__(self):
        return f"Candidate: {self.user}"


class Education(models.Model):
    """Candidate academic history."""

    candidate = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="educations"
    )
    degree = models.CharField(max_length=120)
    institution = models.CharField(max_length=200)
    field_of_study = models.CharField(max_length=120, blank=True)
    start_year = models.PositiveIntegerField()
    end_year = models.PositiveIntegerField(null=True, blank=True)
    grade = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["-end_year", "-start_year"]

    def __str__(self):
        return f"{self.degree} - {self.institution}"


class Experience(models.Model):
    """Candidate work history."""

    candidate = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="experiences"
    )
    job_title = models.CharField(max_length=140)
    company_name = models.CharField(max_length=160)
    location = models.CharField(max_length=120, blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-is_current", "-start_date"]

    def __str__(self):
        return f"{self.job_title} at {self.company_name}"


class Resume(models.Model):
    """Uploaded or builder-generated candidate resume."""

    TEMPLATE_CHOICES = [
        ("modern", "Modern Executive"),
        ("classic", "Classic Clean"),
        ("minimal", "Minimal Tech"),
    ]

    candidate = models.ForeignKey(
        CandidateProfile, on_delete=models.CASCADE, related_name="resumes"
    )
    title = models.CharField(max_length=120)
    file = models.FileField(
        upload_to="resumes/",
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=["pdf", "doc", "docx"])
        ],
    )
    is_primary = models.BooleanField(default=False)
    is_builder_resume = models.BooleanField(default=False)
    template_style = models.CharField(
        max_length=30, choices=TEMPLATE_CHOICES, default="modern"
    )
    builder_summary = models.TextField(blank=True)
    builder_projects = models.TextField(blank=True)
    builder_certifications = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "-uploaded_at"]

    def save(self, *args, **kwargs):
        if self.is_primary and self.candidate_id:
            Resume.objects.filter(candidate_id=self.candidate_id).exclude(
                pk=self.pk
            ).update(is_primary=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.candidate.user})"


class Company(models.Model):
    """Employer / company profile managed by a recruiter account."""

    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending Verification"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    owner = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="company"
    )
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    logo = models.ImageField(
        upload_to="companies/logos/", blank=True, null=True
    )
    company_email = models.EmailField()
    contact_person_name = models.CharField(max_length=120)
    mobile_number = models.CharField(max_length=20)
    website = models.URLField(blank=True)
    industry_type = models.CharField(max_length=120)
    company_size = models.CharField(max_length=60, default="50-200 employees")
    founded_year = models.PositiveIntegerField(null=True, blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100, blank=True)
    description = models.TextField()
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Companies"
        ordering = ["-is_featured", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "company"
            slug = base_slug
            counter = 1
            while Company.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_verified(self):
        return self.verification_status == self.VerificationStatus.VERIFIED

    def __str__(self):
        return self.name
