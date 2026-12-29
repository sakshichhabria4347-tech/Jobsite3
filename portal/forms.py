"""Forms for contact enquiries, company reviews, blogs, portal settings, and chat."""

from django import forms

from accounts.forms import BootstrapFormMixin

from .models import (
    BlogPost,
    CompanyReview,
    ContactEnquiry,
    DirectMessage,
    NewsletterSubscriber,
    PortalSetting,
)


class ContactEnquiryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ContactEnquiry
        fields = ("name", "email", "subject", "message")
        widgets = {
            "message": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class CompanyReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CompanyReview
        fields = ("rating", "title", "comment")
        widgets = {
            "rating": forms.Select(
                choices=[(i, f"{i} Star{'s' if i > 1 else ''}") for i in range(5, 0, -1)]
            ),
            "comment": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class NewsletterForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = NewsletterSubscriber
        fields = ("email",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
        self.fields["email"].widget.attrs["placeholder"] = "Enter your email address"


class BlogPostForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = BlogPost
        fields = (
            "title",
            "category",
            "excerpt",
            "content",
            "read_time_minutes",
            "is_published",
        )
        widgets = {
            "content": forms.Textarea(attrs={"rows": 6}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class PortalSettingForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PortalSetting
        fields = (
            "site_name",
            "tagline",
            "contact_email",
            "contact_phone",
            "office_address",
            "require_job_approval",
            "allow_candidate_registration",
            "allow_employer_registration",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class DirectMessageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = DirectMessage
        fields = ("body",)
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": "Write a message...",
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()
