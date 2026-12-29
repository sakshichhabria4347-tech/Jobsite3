"""Django Admin registrations for portal models."""

from django.contrib import admin

from .models import (
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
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

admin.site.register(Notification)
admin.site.register(BlogPost)
admin.site.register(CompanyReview)
admin.site.register(ContactEnquiry)
admin.site.register(NewsletterSubscriber)
admin.site.register(Testimonial)
admin.site.register(PortalSetting)
admin.site.register(MessageThread)
admin.site.register(DirectMessage)
admin.site.register(Assessment)
admin.site.register(AssessmentQuestion)
admin.site.register(AssessmentAttempt)
