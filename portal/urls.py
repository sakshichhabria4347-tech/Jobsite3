"""URL routes for public pages, notifications, assessments, chat, and admin panel."""

from django.urls import path

from . import views

app_name = "portal"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("companies/", views.companies_list, name="companies"),
    path("companies/<slug:slug>/", views.company_profile, name="company_profile"),
    path("contact/", views.contact, name="contact"),
    path("career-advice/", views.career_advice, name="career_advice"),
    path("career-advice/<slug:slug>/", views.blog_detail, name="blog_detail"),
    path("faq/", views.faq, name="faq"),
    path("privacy-policy/", views.privacy_policy, name="privacy_policy"),
    path("terms/", views.terms, name="terms"),
    path("newsletter/subscribe/", views.newsletter_subscribe, name="newsletter_subscribe"),
    # Notifications, Chat & Assessments
    path("notifications/", views.notifications_view, name="notifications"),
    path("messages/", views.chat_inbox, name="chat_inbox"),
    path("messages/<int:application_id>/", views.chat_thread, name="chat_thread"),
    path("assessments/", views.assessments_list, name="assessments"),
    path("assessments/<slug:slug>/", views.take_assessment, name="take_assessment"),
    # Admin Dashboard
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-panel/candidates/", views.admin_candidates, name="admin_candidates"),
    path("admin-panel/employers/", views.admin_employers, name="admin_employers"),
    path("admin-panel/jobs/", views.admin_jobs, name="admin_jobs"),
    path("admin-panel/applications/", views.admin_applications, name="admin_applications"),
    path("admin-panel/reports/", views.admin_reports, name="admin_reports"),
    path("admin-panel/reports/export/", views.admin_export_csv, name="admin_export_csv"),
    path("admin-panel/feedback/", views.admin_feedback, name="admin_feedback"),
    path("admin-panel/blogs/", views.admin_blogs, name="admin_blogs"),
    path("admin-panel/blogs/<int:pk>/delete/", views.admin_blog_delete, name="admin_blog_delete"),
    path("admin-panel/notifications/", views.admin_announcements, name="admin_announcements"),
    path("admin-panel/settings/", views.admin_settings, name="admin_settings"),
    path("admin-panel/seed-demo/", views.admin_seed_demo, name="admin_seed_demo"),
]
