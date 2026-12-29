"""Automated end-to-end tests for CareerConnect Job Placement Portal."""

from datetime import timedelta
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CandidateProfile, Company, Resume, Skill, User
from jobs.models import Application, Job, JobCategory
from portal.models import Assessment, AssessmentQuestion, PortalSetting


class CareerConnectWorkflowTests(TestCase):
    def setUp(self):
        PortalSetting.get_solo()
        self.admin = User.objects.create_superuser(
            email="admin@test.local",
            password="Password123!",
            first_name="Admin",
            last_name="User",
        )
        self.candidate = User.objects.create_user(
            email="candidate@test.local",
            password="Password123!",
            first_name="Jane",
            last_name="Doe",
            role=User.Role.CANDIDATE,
            mobile_number="9999999999",
        )
        self.candidate_profile = CandidateProfile.objects.create(
            user=self.candidate,
            headline="Python Developer",
            preferred_location="Bengaluru",
            preferred_role="Backend",
        )
        self.employer = User.objects.create_user(
            email="employer@test.local",
            password="Password123!",
            first_name="Bob",
            last_name="HR",
            role=User.Role.EMPLOYER,
            mobile_number="8888888888",
        )
        self.company = Company.objects.create(
            owner=self.employer,
            name="Acme Corp",
            company_email="hr@acme.local",
            contact_person_name="Bob HR",
            mobile_number="8888888888",
            industry_type="Tech",
            city="Bengaluru",
            address="MG Road",
            description="Great company",
            verification_status=Company.VerificationStatus.VERIFIED,
        )
        self.category = JobCategory.objects.create(name="Engineering")
        self.skill = Skill.objects.create(name="Django")
        self.open_job = Job.objects.create(
            title="Django Engineer",
            category=self.category,
            company=self.company,
            posted_by=self.employer,
            description="Build web apps",
            min_qualification="B.Tech",
            experience_required="1-2 Years",
            min_experience_years=1,
            salary_min=600000,
            salary_max=1000000,
            vacancies=2,
            location="Bengaluru",
            work_mode=Job.WorkMode.HYBRID,
            employment_type=Job.EmploymentType.FULL_TIME,
            deadline=timezone.localdate() + timedelta(days=10),
            responsibilities="Write clean code",
            requirements="Python & Django",
            approval_status=Job.ApprovalStatus.APPROVED,
            is_active=True,
        )
        self.expired_job = Job.objects.create(
            title="Expired Engineer",
            category=self.category,
            company=self.company,
            posted_by=self.employer,
            description="Old role",
            min_qualification="B.Tech",
            experience_required="1-2 Years",
            salary_min=500000,
            salary_max=800000,
            location="Remote",
            deadline=timezone.localdate() - timedelta(days=2),
            responsibilities="Maintain code",
            requirements="Python",
            approval_status=Job.ApprovalStatus.APPROVED,
            is_active=True,
        )

    def test_public_pages_render(self):
        for url_name in [
            "portal:home",
            "portal:about",
            "portal:companies",
            "portal:contact",
            "portal:career_advice",
            "portal:faq",
            "portal:privacy_policy",
            "portal:terms",
            "jobs:browse_jobs",
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"{url_name} failed")

    def test_role_isolation_prevents_cross_dashboard_access(self):
        self.client.login(email="candidate@test.local", password="Password123!")
        self.assertEqual(
            self.client.get(reverse("accounts:employer_dashboard")).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse("portal:admin_dashboard")).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse("accounts:candidate_dashboard")).status_code, 200
        )

        self.client.login(email="employer@test.local", password="Password123!")
        self.assertEqual(
            self.client.get(reverse("accounts:candidate_dashboard")).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse("portal:admin_dashboard")).status_code, 403
        )
        self.assertEqual(
            self.client.get(reverse("accounts:employer_dashboard")).status_code, 200
        )

    def test_candidate_can_apply_to_open_job_but_not_expired_job(self):
        resume = Resume.objects.create(
            candidate=self.candidate_profile,
            title="Primary CV",
            file=SimpleUploadedFile("cv.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
            is_primary=True,
        )
        self.client.login(email="candidate@test.local", password="Password123!")

        resp_open = self.client.post(
            reverse("jobs:apply_job", args=[self.open_job.slug]),
            {"resume": resume.id, "cover_letter": "Interested!"},
        )
        self.assertEqual(resp_open.status_code, 302)
        self.assertTrue(
            Application.objects.filter(
                job=self.open_job, candidate=self.candidate_profile
            ).exists()
        )

        resp_expired = self.client.post(
            reverse("jobs:apply_job", args=[self.expired_job.slug]),
            {"resume": resume.id, "cover_letter": "Late apply"},
        )
        self.assertEqual(resp_expired.status_code, 302)
        self.assertFalse(
            Application.objects.filter(
                job=self.expired_job, candidate=self.candidate_profile
            ).exists()
        )

    def test_resume_builder_generates_pdf(self):
        self.client.login(email="candidate@test.local", password="Password123!")
        resp = self.client.post(
            reverse("accounts:candidate_resumes"),
            {
                "action": "builder",
                "title": "Builder CV",
                "template_style": "modern",
                "builder_summary": "Backend engineer",
                "builder_projects": "Job Portal",
                "builder_certifications": "Django Cert",
                "is_primary": True,
            },
        )
        self.assertEqual(resp.status_code, 302)
        res = Resume.objects.get(candidate=self.candidate_profile, title="Builder CV")
        pdf_resp = self.client.get(
            reverse("accounts:download_resume_pdf", args=[res.id])
        )
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp["Content-Type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))

    def test_employer_status_update_and_admin_job_moderation(self):
        app = Application.objects.create(
            job=self.open_job,
            candidate=self.candidate_profile,
            cover_letter="Ready to join",
        )
        self.client.login(email="employer@test.local", password="Password123!")
        self.client.post(
            reverse("jobs:applicant_detail", args=[app.id]),
            {
                "action": "update_status",
                "status": Application.Status.SHORTLISTED,
                "recruiter_notes": "Good fit",
            },
        )
        app.refresh_from_db()
        self.assertEqual(app.status, Application.Status.SHORTLISTED)

        pending_job = Job.objects.create(
            title="Pending QA Role",
            category=self.category,
            company=self.company,
            posted_by=self.employer,
            description="QA",
            min_qualification="B.Sc",
            experience_required="1 Year",
            salary_min=400000,
            salary_max=600000,
            location="Remote",
            deadline=timezone.localdate() + timedelta(days=10),
            responsibilities="Testing",
            requirements="Selenium",
            approval_status=Job.ApprovalStatus.PENDING,
        )
        self.client.login(email="admin@test.local", password="Password123!")
        self.client.post(
            reverse("portal:admin_jobs"),
            {"job_id": pending_job.id, "action": "approve"},
        )
        pending_job.refresh_from_db()
        self.assertEqual(pending_job.approval_status, Job.ApprovalStatus.APPROVED)

    def test_online_assessment_scoring(self):
        test_obj = Assessment.objects.create(
            title="Quick Python Quiz",
            slug="quick-python-quiz",
            passing_percentage=50,
        )
        q1 = AssessmentQuestion.objects.create(
            assessment=test_obj,
            prompt="2+2?",
            option_a="3",
            option_b="4",
            option_c="5",
            option_d="6",
            correct_option="B",
        )
        self.client.login(email="candidate@test.local", password="Password123!")
        resp = self.client.post(
            reverse("portal:take_assessment", args=[test_obj.slug]),
            {f"question_{q1.id}": "B"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "100%")

    def test_registration_verification_chat_and_seed_data(self):
        from django.core.management import call_command

        # Candidate registration + email/OTP verification
        reg_resp = self.client.post(
            reverse("accounts:register_candidate"),
            {
                "first_name": "Sam",
                "last_name": "Patel",
                "email": "sam@test.local",
                "mobile_number": "+91 9876543210",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertEqual(reg_resp.status_code, 302)
        sam = User.objects.get(email="sam@test.local")
        self.assertEqual(sam.role, User.Role.CANDIDATE)
        self.client.get(reverse("accounts:verify_email", args=[sam.email_verification_token]))
        self.client.post(
            reverse("accounts:verify_account"),
            {"action": "verify_otp", "otp": sam.mobile_otp},
        )
        sam.refresh_from_db()
        self.assertTrue(sam.email_verified)
        self.assertTrue(sam.mobile_verified)

        # In-portal chat on application
        app = Application.objects.create(
            job=self.open_job,
            candidate=self.candidate_profile,
            cover_letter="Hello!",
        )
        self.client.login(email="employer@test.local", password="Password123!")
        chat_resp = self.client.post(
            reverse("portal:chat_thread", args=[app.id]),
            {"body": "Can we schedule an interview tomorrow?"},
        )
        self.assertEqual(chat_resp.status_code, 302)
        self.assertContains(
            self.client.get(reverse("portal:chat_thread", args=[app.id])),
            "Can we schedule an interview tomorrow?",
        )

        # Seed data command runs cleanly
        call_command("seed_data")
        self.assertTrue(Job.objects.filter(title="Python & Django Backend Engineer").exists())
