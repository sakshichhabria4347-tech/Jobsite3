"""URL routes for jobs, applications, and interview management."""

from django.urls import path

from . import views

app_name = "jobs"

urlpatterns = [
    path("", views.browse_jobs, name="browse_jobs"),
    path("interviews/", views.interview_list, name="interviews"),
    path("interviews/<int:pk>/edit/", views.update_interview, name="update_interview"),
    path("employer/jobs/", views.employer_jobs, name="employer_jobs"),
    path("employer/jobs/post/", views.post_job, name="post_job"),
    path("employer/jobs/<int:pk>/edit/", views.edit_job, name="edit_job"),
    path("employer/jobs/<int:pk>/delete/", views.delete_job, name="delete_job"),
    path("employer/jobs/<int:pk>/toggle/", views.toggle_job_active, name="toggle_job_active"),
    path("employer/jobs/<int:pk>/extend/", views.extend_job_deadline, name="extend_job_deadline"),
    path("employer/applicants/", views.employer_applicants, name="employer_applicants"),
    path("employer/applicants/<int:pk>/", views.applicant_detail, name="applicant_detail"),
    path("<slug:slug>/", views.job_detail, name="job_detail"),
    path("<slug:slug>/apply/", views.apply_job, name="apply_job"),
    path("<slug:slug>/save/", views.toggle_save_job, name="toggle_save_job"),
    path("applications/<int:pk>/withdraw/", views.withdraw_application, name="withdraw_application"),
]
