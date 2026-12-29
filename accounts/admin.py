"""Django Admin registrations for accounts."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import CandidateProfile, Company, Education, Experience, Resume, Skill, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "email",
        "first_name",
        "last_name",
        "role",
        "email_verified",
        "mobile_verified",
        "is_blocked",
        "is_active",
    )
    list_filter = ("role", "email_verified", "mobile_verified", "is_blocked", "is_staff")
    search_fields = ("email", "first_name", "last_name", "mobile_number")
    ordering = ("-date_joined",)
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "CareerConnect Role & Verification",
            {
                "fields": (
                    "role",
                    "mobile_number",
                    "email_verified",
                    "mobile_verified",
                    "is_blocked",
                )
            },
        ),
    )


admin.site.register(Skill)
admin.site.register(CandidateProfile)
admin.site.register(Education)
admin.site.register(Experience)
admin.site.register(Resume)
admin.site.register(Company)
