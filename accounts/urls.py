"""URL routes for accounts, authentication, candidate, and employer profiles."""

from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register_choice, name="register_choice"),
    path("register/candidate/", views.register_candidate, name="register_candidate"),
    path("register/employer/", views.register_employer, name="register_employer"),
    path("verify/", views.verify_account, name="verify_account"),
    path("verify-email/<str:token>/", views.verify_email, name="verify_email"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_redirect, name="dashboard_redirect"),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="accounts/password_reset.html",
            email_template_name="accounts/password_reset_email.txt",
            success_url=reverse_lazy("accounts:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="accounts/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="accounts/password_reset_confirm.html",
            success_url=reverse_lazy("accounts:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="accounts/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    # Candidate routes
    path("candidate/dashboard/", views.candidate_dashboard, name="candidate_dashboard"),
    path("candidate/profile/", views.candidate_profile, name="candidate_profile"),
    path("candidate/education/<int:pk>/delete/", views.delete_education, name="delete_education"),
    path("candidate/experience/<int:pk>/delete/", views.delete_experience, name="delete_experience"),
    path("candidate/resumes/", views.candidate_resumes, name="candidate_resumes"),
    path("candidate/resumes/<int:pk>/primary/", views.set_primary_resume, name="set_primary_resume"),
    path("candidate/resumes/<int:pk>/delete/", views.delete_resume, name="delete_resume"),
    path("resumes/<int:pk>/download/", views.download_resume_pdf, name="download_resume_pdf"),
    path("candidate/applications/", views.candidate_applications, name="candidate_applications"),
    path("candidate/saved-jobs/", views.candidate_saved_jobs, name="candidate_saved_jobs"),
    # Employer routes
    path("employer/dashboard/", views.employer_dashboard, name="employer_dashboard"),
    path("employer/company/", views.employer_company_profile, name="employer_company_profile"),
]
