"""Forms for authentication, candidate profiles, resumes, and employers."""

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.utils.text import slugify

from .models import (
    CandidateProfile,
    Company,
    Education,
    Experience,
    Resume,
    Skill,
    User,
)


class BootstrapFormMixin:
    """Apply Bootstrap 5 classes consistently across form widgets."""

    def _style_fields(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, forms.SelectMultiple):
                widget.attrs.setdefault("class", "form-select")
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault("class", "form-select")
            else:
                widget.attrs.setdefault("class", "form-control")


class CandidateRegisterForm(BootstrapFormMixin, UserCreationForm):
    """Registration form for Job Seekers / Candidates."""

    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=True)
    email = forms.EmailField(required=True)
    mobile_number = forms.CharField(max_length=20, required=True)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "mobile_number")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields["first_name"].widget.attrs["placeholder"] = "First name"
        self.fields["last_name"].widget.attrs["placeholder"] = "Last name"
        self.fields["email"].widget.attrs["placeholder"] = "you@example.com"
        self.fields["mobile_number"].widget.attrs["placeholder"] = "+91 98765 43210"

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].lower().strip()
        user.role = User.Role.CANDIDATE
        base = slugify(user.email.split("@")[0]) or "candidate"
        username = base
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base}-{counter}"
            counter += 1
        user.username = username
        if commit:
            user.save()
        return user


class EmployerRegisterForm(BootstrapFormMixin, UserCreationForm):
    """Registration form for Employers / Recruiters."""

    first_name = forms.CharField(max_length=80, required=True, label="Contact First Name")
    last_name = forms.CharField(max_length=80, required=True, label="Contact Last Name")
    email = forms.EmailField(required=True, label="Login Email")
    mobile_number = forms.CharField(max_length=20, required=True)
    company_name = forms.CharField(max_length=160, required=True)
    company_email = forms.EmailField(required=True, label="Official Company Email")
    website = forms.URLField(required=False)
    industry_type = forms.CharField(max_length=120, required=True)
    company_size = forms.CharField(
        max_length=60,
        required=True,
        initial="50-200 employees",
    )
    city = forms.CharField(max_length=100, required=True)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=True)
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}), required=True
    )
    logo = forms.ImageField(required=False)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "mobile_number")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields["company_name"].widget.attrs["placeholder"] = "Acme Tech Pvt Ltd"
        self.fields["company_email"].widget.attrs["placeholder"] = "careers@company.com"
        self.fields["email"].widget.attrs["placeholder"] = "recruiter@company.com"
        self.fields["industry_type"].widget.attrs["placeholder"] = "Information Technology"

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].lower().strip()
        user.role = User.Role.EMPLOYER
        base = slugify(self.cleaned_data["company_name"]) or "employer"
        username = base
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base}-{counter}"
            counter += 1
        user.username = username
        if commit:
            user.save()
        return user


class EmailLoginForm(BootstrapFormMixin, forms.Form):
    """Email + password login form."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"placeholder": "Enter your email"})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "Enter your password"})
    )

    def __init__(self, *args, **kwargs):
        self.user_cache = None
        super().__init__(*args, **kwargs)
        self._style_fields()

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email", "").lower().strip()
        password = cleaned.get("password")
        if email and password:
            user = authenticate(username=email, password=password)
            if user is None:
                raise forms.ValidationError("Invalid email or password.")
            if user.is_blocked:
                raise forms.ValidationError(
                    "Your account has been suspended by an administrator."
                )
            if not user.is_active:
                raise forms.ValidationError("This account is inactive.")
            self.user_cache = user
        return cleaned

    def get_user(self):
        return self.user_cache


class CandidateProfileForm(BootstrapFormMixin, forms.ModelForm):
    """Candidate profile & preferences edit form."""

    first_name = forms.CharField(max_length=80)
    last_name = forms.CharField(max_length=80)
    mobile_number = forms.CharField(max_length=20)
    extra_skills = forms.CharField(
        required=False,
        label="Add Additional Skills (comma-separated)",
        help_text="e.g., Django, PostgreSQL, Docker",
    )

    class Meta:
        model = CandidateProfile
        fields = (
            "profile_photo",
            "headline",
            "bio",
            "current_location",
            "highest_qualification",
            "graduation_details",
            "college_university",
            "skills",
            "total_experience_years",
            "previous_company",
            "current_salary",
            "expected_salary",
            "notice_period",
            "preferred_location",
            "preferred_role",
            "linkedin_url",
            "portfolio_url",
        )
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3}),
            "skills": forms.SelectMultiple(attrs={"size": 6}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self._style_fields()
        if self.user:
            self.fields["first_name"].initial = self.user.first_name
            self.fields["last_name"].initial = self.user.last_name
            self.fields["mobile_number"].initial = self.user.mobile_number

    def save(self, commit=True):
        profile = super().save(commit=False)
        if self.user:
            self.user.first_name = self.cleaned_data["first_name"]
            self.user.last_name = self.cleaned_data["last_name"]
            self.user.mobile_number = self.cleaned_data["mobile_number"]
            if commit:
                self.user.save()
        if commit:
            profile.save()
            self.save_m2m()
            extra = self.cleaned_data.get("extra_skills", "")
            for raw in extra.split(","):
                name = raw.strip()
                if name:
                    skill, _ = Skill.objects.get_or_create(
                        slug=slugify(name), defaults={"name": name}
                    )
                    profile.skills.add(skill)
        return profile


class EducationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Education
        fields = (
            "degree",
            "institution",
            "field_of_study",
            "start_year",
            "end_year",
            "grade",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class ExperienceForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Experience
        fields = (
            "job_title",
            "company_name",
            "location",
            "start_date",
            "end_date",
            "is_current",
            "description",
        )
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class ResumeUploadForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Resume
        fields = ("title", "file", "is_primary")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields["file"].required = True


class ResumeBuilderForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Resume
        fields = (
            "title",
            "template_style",
            "builder_summary",
            "builder_projects",
            "builder_certifications",
            "is_primary",
        )
        widgets = {
            "builder_summary": forms.Textarea(attrs={"rows": 3}),
            "builder_projects": forms.Textarea(attrs={"rows": 4}),
            "builder_certifications": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class CompanyProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Company
        fields = (
            "name",
            "logo",
            "company_email",
            "contact_person_name",
            "mobile_number",
            "website",
            "industry_type",
            "company_size",
            "founded_year",
            "city",
            "address",
            "description",
        )
        widgets = {
            "address": forms.Textarea(attrs={"rows": 2}),
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
