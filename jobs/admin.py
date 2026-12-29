"""Django Admin registrations for jobs."""

from django.contrib import admin

from .models import Application, Interview, Job, JobCategory, SavedJob

admin.site.register(JobCategory)
admin.site.register(Job)
admin.site.register(SavedJob)
admin.site.register(Application)
admin.site.register(Interview)
