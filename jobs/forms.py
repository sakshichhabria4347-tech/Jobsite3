"""Forms for job postings, job applications, and interview scheduling."""

from django import forms
from django.utils import timezone
from django.utils.text import slugify

from accounts.forms import BootstrapFormMixin
from accounts.models import Resume, Skill

from .models import Application, Interview, Job


class JobForm(BootstrapFormMixin, forms.ModelForm):
    """Create or edit a job posting."""

    extra_skills = forms.CharField(
        required=False,
        label="Additional Skills (comma-separated)",
        help_text="Add skills not listed above, e.g., FastAPI, Redis",
    )

    class Meta:
        model = Job
        fields = (
            "title",
            "category",
            "description",
            "required_skills",
            "min_qualification",
            "experience_required",
            "min_experience_years",
            "experience_level",
            "salary_min",
            "salary_max",
            "vacancies",
            "location",
            "work_mode",
            "employment_type",
            "deadline",
            "responsibilities",
            "requirements",
            "benefits",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "responsibilities": forms.Textarea(attrs={"rows": 3}),
            "requirements": forms.Textarea(attrs={"rows": 3}),
            "benefits": forms.Textarea(attrs={"rows": 2}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
            "required_skills": forms.SelectMultiple(attrs={"size": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        if not self.instance.pk:
            self.fields["deadline"].initial = (
                timezone.localdate() + timezone.timedelta(days=30)
            )

    def clean(self):
        cleaned = super().clean()
        s_min = cleaned.get("salary_min")
        s_max = cleaned.get("salary_max")
        if s_min and s_max and s_min > s_max:
            raise forms.ValidationError(
                "Minimum salary cannot exceed maximum salary."
            )
        deadline = cleaned.get("deadline")
        if deadline and deadline < timezone.localdate():
            raise forms.ValidationError(
                "Application deadline must be today or a future date."
            )
        return cleaned

    def save(self, commit=True):
        job = super().save(commit=commit)
        if commit:
            extra = self.cleaned_data.get("extra_skills", "")
            for raw in extra.split(","):
                name = raw.strip()
                if name:
                    skill, _ = Skill.objects.get_or_create(
                        slug=slugify(name), defaults={"name": name}
                    )
                    job.required_skills.add(skill)
        return job


class ApplicationForm(BootstrapFormMixin, forms.ModelForm):
    """Candidate job application form supporting existing or new resume upload."""

    new_resume = forms.FileField(
        required=False,
        label="Or Upload New Resume (PDF/DOC/DOCX)",
    )

    class Meta:
        model = Application
        fields = ("resume", "cover_letter")
        widgets = {
            "cover_letter": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Briefly highlight why you are a great fit for this role...",
                }
            )
        }

    def __init__(self, *args, candidate=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        if candidate is not None:
            self.fields["resume"].queryset = Resume.objects.filter(
                candidate=candidate
            )
            primary = candidate.primary_resume
            if primary:
                self.fields["resume"].initial = primary
        self.fields["resume"].required = False


class InterviewForm(BootstrapFormMixin, forms.ModelForm):
    """Schedule or update a candidate interview."""

    class Meta:
        model = Interview
        fields = (
            "scheduled_at",
            "mode",
            "location_or_link",
            "instructions",
            "status",
            "feedback",
        )
        widgets = {
            "scheduled_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "instructions": forms.Textarea(attrs={"rows": 3}),
            "feedback": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields["scheduled_at"].input_formats = ["%Y-%m-%dT%H:%M"]
