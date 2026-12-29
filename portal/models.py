"""Portal content, notifications, reviews, chat messaging, assessments, and settings."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify

from accounts.models import Company, User
from jobs.models import Application


class Notification(models.Model):
    """In-app notification and email alert record."""

    class Category(models.TextChoices):
        APPLICATION = "application", "Application Update"
        INTERVIEW = "interview", "Interview"
        JOB = "job", "Job Alert"
        SYSTEM = "system", "Announcement"

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=160)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.SYSTEM
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.user.email})"


class BlogPost(models.Model):
    """Career advice article and interview preparation guide."""

    CATEGORY_CHOICES = [
        ("resume", "Resume & Portfolio"),
        ("interview", "Interview Preparation"),
        ("skills", "Skill Development"),
        ("career", "Career Growth"),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    author = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="blog_posts"
    )
    category = models.CharField(
        max_length=30, choices=CATEGORY_CHOICES, default="career"
    )
    excerpt = models.CharField(max_length=300)
    content = models.TextField()
    read_time_minutes = models.PositiveIntegerField(default=5)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:200] or "article"
            slug = base
            counter = 1
            while BlogPost.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class CompanyReview(models.Model):
    """Candidate rating and review for a company."""

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="reviews"
    )
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="company_reviews"
    )
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=140)
    comment = models.TextField()
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("company", "author")

    def __str__(self):
        return f"{self.company.name} ({self.rating}/5)"


class ContactEnquiry(models.Model):
    """Contact form enquiry submitted by visitors or users."""

    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_PROGRESS = "in_progress", "In Progress"
        RESOLVED = "resolved", "Resolved"

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=180)
    message = models.TextField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW
    )
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Contact Enquiries"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} - {self.email}"


class NewsletterSubscriber(models.Model):
    """Newsletter email subscriptions from homepage/footer."""

    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-subscribed_at"]

    def __str__(self):
        return self.email


class Testimonial(models.Model):
    """Success stories from placed candidates shown on homepage."""

    candidate_name = models.CharField(max_length=120)
    role_placed = models.CharField(max_length=120)
    company_name = models.CharField(max_length=120)
    quote = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.candidate_name} - {self.company_name}"


class PortalSetting(models.Model):
    """Global portal configuration managed by Admin."""

    site_name = models.CharField(max_length=80, default="CareerConnect")
    tagline = models.CharField(max_length=160, default="YOUR CAREER. YOUR FUTURE.")
    contact_email = models.EmailField(default="support@careerconnect.local")
    contact_phone = models.CharField(max_length=30, default="+91 80 4123 9000")
    office_address = models.CharField(
        max_length=255, default="HSR Layout, Sector 2, Bengaluru, Karnataka"
    )
    require_job_approval = models.BooleanField(default=True)
    allow_candidate_registration = models.BooleanField(default=True)
    allow_employer_registration = models.BooleanField(default=True)

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return self.site_name


class MessageThread(models.Model):
    """Conversation thread between a recruiter and a candidate around an application."""

    application = models.OneToOneField(
        Application, on_delete=models.CASCADE, related_name="chat_thread"
    )
    employer = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="employer_threads"
    )
    candidate = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="candidate_threads"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Chat: {self.employer} <-> {self.candidate} ({self.application.job.title})"


class DirectMessage(models.Model):
    """Individual chat message inside a MessageThread."""

    thread = models.ForeignKey(
        MessageThread, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="sent_messages"
    )
    body = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender}: {self.body[:40]}"


class Assessment(models.Model):
    """Online aptitude, communication, technical, or logical reasoning assessment."""

    CATEGORY_CHOICES = [
        ("aptitude", "Aptitude"),
        ("technical", "Technical"),
        ("logical", "Logical Reasoning"),
        ("communication", "Communication"),
    ]

    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    category = models.CharField(
        max_length=30, choices=CATEGORY_CHOICES, default="technical"
    )
    description = models.TextField()
    duration_minutes = models.PositiveIntegerField(default=15)
    passing_percentage = models.PositiveIntegerField(default=60)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class AssessmentQuestion(models.Model):
    """Multiple-choice question for an online assessment."""

    OPTION_CHOICES = [
        ("A", "Option A"),
        ("B", "Option B"),
        ("C", "Option C"),
        ("D", "Option D"),
    ]

    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE, related_name="questions"
    )
    prompt = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_option = models.CharField(max_length=1, choices=OPTION_CHOICES)

    def __str__(self):
        return f"{self.assessment.title}: {self.prompt[:50]}"


class AssessmentAttempt(models.Model):
    """Recorded candidate assessment attempt and score."""

    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE, related_name="attempts"
    )
    candidate = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="assessment_attempts"
    )
    score = models.PositiveIntegerField()
    total_questions = models.PositiveIntegerField()
    percentage = models.PositiveIntegerField()
    passed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-completed_at"]

    def __str__(self):
        return f"{self.candidate} - {self.assessment.title} ({self.percentage}%)"
