"""Management command to seed realistic demo data for CareerConnect."""

from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from accounts.models import (
    CandidateProfile,
    Company,
    Education,
    Experience,
    Resume,
    Skill,
    User,
)
from jobs.models import Application, Interview, Job, JobCategory
from portal.models import (
    Assessment,
    AssessmentQuestion,
    BlogPost,
    CompanyReview,
    PortalSetting,
    Testimonial,
)


class Command(BaseCommand):
    help = "Populate CareerConnect with sample users, companies, jobs, blogs, and assessments."

    def handle(self, *args, **options):
        PortalSetting.get_solo()

        admin_user, created = User.objects.get_or_create(
            email="admin@careerconnect.local",
            defaults={
                "first_name": "Portal",
                "last_name": "Admin",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "email_verified": True,
                "mobile_verified": True,
                "mobile_number": "+91 90000 00001",
            },
        )
        if created:
            admin_user.set_password("Admin@12345")
            admin_user.save()

        skills_map = {}
        for s_name in [
            "Python",
            "Django",
            "JavaScript",
            "HTML5",
            "CSS3",
            "SQL",
            "React",
            "Data Analysis",
            "Communication",
            "UI/UX Design",
            "Cloud Computing",
            "Git",
        ]:
            skill, _ = Skill.objects.get_or_create(
                slug=slugify(s_name), defaults={"name": s_name}
            )
            skills_map[s_name] = skill

        categories_data = [
            ("Software Engineering", "bi-code-slash", "Backend, frontend, and full-stack roles"),
            ("Data & Analytics", "bi-graph-up", "Data analysts, BI, and machine learning"),
            ("Product & Design", "bi-palette", "UI/UX design and product management"),
            ("Marketing & Sales", "bi-megaphone", "Growth marketing and business development"),
            ("Finance & Operations", "bi-cash-stack", "Accounting, fintech, and operations"),
            ("Human Resources", "bi-people", "Talent acquisition and people operations"),
        ]
        categories = {}
        for name, icon, desc in categories_data:
            cat, _ = JobCategory.objects.get_or_create(
                slug=slugify(name),
                defaults={"name": name, "icon_class": icon, "description": desc},
            )
            categories[name] = cat

        candidate_user, c_created = User.objects.get_or_create(
            email="candidate@careerconnect.local",
            defaults={
                "first_name": "Aarav",
                "last_name": "Mehta",
                "role": User.Role.CANDIDATE,
                "mobile_number": "+91 98765 11223",
                "email_verified": True,
                "mobile_verified": True,
            },
        )
        if c_created:
            candidate_user.set_password("Candidate@123")
            candidate_user.save()

        candidate_profile, _ = CandidateProfile.objects.get_or_create(
            user=candidate_user,
            defaults={
                "headline": "Python & Django Full-Stack Developer",
                "bio": "Passionate software engineer building scalable web applications with Python, Django, and modern JavaScript.",
                "current_location": "Bengaluru",
                "highest_qualification": "B.Tech Computer Science",
                "graduation_details": "2024 Graduate - 8.6 CGPA",
                "college_university": "National Institute of Technology",
                "total_experience_years": 1.5,
                "previous_company": "PixelCraft Labs",
                "current_salary": 650000,
                "expected_salary": 950000,
                "notice_period": "30 Days",
                "preferred_location": "Bengaluru / Remote",
                "preferred_role": "Python Django Developer",
                "linkedin_url": "https://linkedin.com/in/aaravmehta-demo",
                "portfolio_url": "https://github.com/aaravmehta-demo",
            },
        )
        candidate_profile.skills.set(
            [
                skills_map["Python"],
                skills_map["Django"],
                skills_map["JavaScript"],
                skills_map["HTML5"],
                skills_map["CSS3"],
                skills_map["SQL"],
            ]
        )

        if not candidate_profile.educations.exists():
            Education.objects.create(
                candidate=candidate_profile,
                degree="B.Tech",
                institution="National Institute of Technology",
                field_of_study="Computer Science & Engineering",
                start_year=2020,
                end_year=2024,
                grade="8.6 CGPA",
            )
        if not candidate_profile.experiences.exists():
            Experience.objects.create(
                candidate=candidate_profile,
                job_title="Junior Software Engineer",
                company_name="PixelCraft Labs",
                location="Bengaluru",
                start_date=date(2024, 6, 1),
                is_current=True,
                description="Built REST endpoints and responsive dashboards using Django and Bootstrap.",
            )
        if not candidate_profile.resumes.exists():
            Resume.objects.create(
                candidate=candidate_profile,
                title="Aarav Mehta - Python Developer CV",
                is_primary=True,
                is_builder_resume=True,
                template_style="modern",
                builder_summary="Full-stack Python/Django developer experienced in building clean SaaS portals and SQL-backed web services.",
                builder_projects="CareerConnect Job Portal - Built multi-role recruitment platform with resume builder and assessment engine.",
                builder_certifications="Django Web Development Specialization; AWS Cloud Practitioner",
            )

        employers_spec = [
            (
                "hr@technova.local",
                "Ananya",
                "Rao",
                "TechNova Solutions",
                "Information Technology",
                "Bengaluru",
                "Leading enterprise SaaS engineering company building developer productivity tools.",
            ),
            (
                "talent@cloudpulse.local",
                "Rohan",
                "Kapoor",
                "CloudPulse Analytics",
                "Data & AI",
                "Hyderabad",
                "Cloud-native analytics startup empowering retail and fintech decision makers.",
            ),
            (
                "careers@finbridge.local",
                "Sneha",
                "Iyer",
                "FinBridge Capital",
                "Fintech",
                "Mumbai",
                "Modern digital lending and wealth management platform serving millions of users.",
            ),
        ]

        companies = {}
        for email, fn, ln, cname, ind, city, desc in employers_spec:
            emp_user, e_created = User.objects.get_or_create(
                email=email,
                defaults={
                    "first_name": fn,
                    "last_name": ln,
                    "role": User.Role.EMPLOYER,
                    "mobile_number": "+91 98111 22334",
                    "email_verified": True,
                    "mobile_verified": True,
                },
            )
            if e_created:
                emp_user.set_password("Employer@123")
                emp_user.save()
            comp, _ = Company.objects.get_or_create(
                owner=emp_user,
                defaults={
                    "name": cname,
                    "company_email": email,
                    "contact_person_name": f"{fn} {ln}",
                    "mobile_number": "+91 98111 22334",
                    "website": f"https://{slugify(cname)}.example.com",
                    "industry_type": ind,
                    "company_size": "200-500 employees",
                    "founded_year": 2019,
                    "address": f"Tech Park Tower B, {city}",
                    "city": city,
                    "description": desc,
                    "verification_status": Company.VerificationStatus.VERIFIED,
                    "is_featured": True,
                },
            )
            companies[cname] = comp

        today = timezone.localdate()
        jobs_spec = [
            (
                "Python & Django Backend Engineer",
                "Software Engineering",
                "TechNova Solutions",
                "Bengaluru",
                Job.WorkMode.HYBRID,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.EXPERIENCED,
                "1-3 Years",
                1,
                800000,
                1400000,
                ["Python", "Django", "SQL", "Git"],
                True,
                30,
            ),
            (
                "Frontend Developer (HTML5 / CSS3 / JS)",
                "Software Engineering",
                "TechNova Solutions",
                "Remote",
                Job.WorkMode.REMOTE,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.FRESHER,
                "0-1 Years",
                0,
                500000,
                800000,
                ["HTML5", "CSS3", "JavaScript", "React"],
                True,
                25,
            ),
            (
                "Data Analyst Trainee",
                "Data & Analytics",
                "CloudPulse Analytics",
                "Hyderabad",
                Job.WorkMode.OFFICE,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.FRESHER,
                "0-1 Years",
                0,
                450000,
                700000,
                ["Python", "SQL", "Data Analysis"],
                True,
                20,
            ),
            (
                "Software Engineering Intern",
                "Software Engineering",
                "CloudPulse Analytics",
                "Remote",
                Job.WorkMode.REMOTE,
                Job.EmploymentType.INTERNSHIP,
                Job.ExperienceLevel.INTERNSHIP,
                "Fresher / Student",
                0,
                240000,
                360000,
                ["Python", "Django", "HTML5"],
                False,
                28,
            ),
            (
                "Senior UI/UX Product Designer",
                "Product & Design",
                "FinBridge Capital",
                "Mumbai",
                Job.WorkMode.HYBRID,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.EXPERIENCED,
                "3-5 Years",
                3,
                1200000,
                1800000,
                ["UI/UX Design", "Communication"],
                True,
                35,
            ),
            (
                "Growth Marketing Associate",
                "Marketing & Sales",
                "FinBridge Capital",
                "Remote",
                Job.WorkMode.REMOTE,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.FRESHER,
                "0-2 Years",
                0,
                500000,
                850000,
                ["Communication", "Data Analysis"],
                False,
                22,
            ),
            (
                "Cloud DevOps Specialist",
                "Software Engineering",
                "TechNova Solutions",
                "Bengaluru",
                Job.WorkMode.OFFICE,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.EXPERIENCED,
                "2-4 Years",
                2,
                1100000,
                1700000,
                ["Cloud Computing", "Python", "Git"],
                True,
                18,
            ),
            (
                "Talent Acquisition Specialist",
                "Human Resources",
                "FinBridge Capital",
                "Mumbai",
                Job.WorkMode.HYBRID,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.EXPERIENCED,
                "2-4 Years",
                2,
                700000,
                1100000,
                ["Communication", "Data Analysis"],
                True,
                24,
            ),
            (
                "Remote Python Automation Engineer",
                "Software Engineering",
                "CloudPulse Analytics",
                "Remote",
                Job.WorkMode.REMOTE,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.EXPERIENCED,
                "1-3 Years",
                1,
                850000,
                1250000,
                ["Python", "Git", "Cloud Computing"],
                False,
                26,
            ),
            (
                "Junior QA & Automation Trainee",
                "Software Engineering",
                "TechNova Solutions",
                "Bengaluru",
                Job.WorkMode.OFFICE,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.FRESHER,
                "0-1 Years",
                0,
                400000,
                650000,
                ["Python", "SQL", "Git"],
                False,
                28,
            ),
            (
                "Legacy Analyst Role (Closed Sample)",
                "Finance & Operations",
                "FinBridge Capital",
                "Mumbai",
                Job.WorkMode.OFFICE,
                Job.EmploymentType.FULL_TIME,
                Job.ExperienceLevel.EXPERIENCED,
                "2+ Years",
                2,
                700000,
                950000,
                ["SQL"],
                False,
                -5,
            ),
        ]

        created_jobs = []
        for (
            title,
            cat_name,
            comp_name,
            loc,
            w_mode,
            emp_type,
            exp_lvl,
            exp_req,
            min_exp,
            s_min,
            s_max,
            req_skills,
            featured,
            days_offset,
        ) in jobs_spec:
            comp = companies[comp_name]
            job, j_created = Job.objects.get_or_create(
                title=title,
                company=comp,
                defaults={
                    "category": categories[cat_name],
                    "posted_by": comp.owner,
                    "description": f"Join {comp.name} as a {title} working closely with product and engineering teams to ship impactful features.",
                    "min_qualification": "B.Tech / B.Sc / MCA or equivalent",
                    "experience_required": exp_req,
                    "min_experience_years": min_exp,
                    "experience_level": exp_lvl,
                    "salary_min": s_min,
                    "salary_max": s_max,
                    "vacancies": 3,
                    "location": loc,
                    "work_mode": w_mode,
                    "employment_type": emp_type,
                    "deadline": today + timedelta(days=days_offset),
                    "responsibilities": "Design, build, test, and maintain reliable software modules.\nCollaborate across cross-functional teams.",
                    "requirements": "Strong fundamentals, problem-solving mindset, and clear communication.",
                    "benefits": "Health insurance, flexible remote policy, annual learning stipend.",
                    "approval_status": Job.ApprovalStatus.APPROVED,
                    "is_active": True,
                    "is_featured": featured,
                },
            )
            if j_created:
                job.required_skills.set([skills_map[s] for s in req_skills])
            created_jobs.append(job)

        if created_jobs and not Application.objects.filter(candidate=candidate_profile).exists():
            app1 = Application.objects.create(
                job=created_jobs[0],
                candidate=candidate_profile,
                resume=candidate_profile.primary_resume,
                cover_letter="Excited to bring my Django backend experience to TechNova Solutions.",
                status=Application.Status.INTERVIEW,
                recruiter_notes="Strong Django portfolio; moving to technical round.",
            )
            Interview.objects.create(
                application=app1,
                scheduled_by=created_jobs[0].posted_by,
                scheduled_at=timezone.now() + timedelta(days=2),
                mode=Interview.Mode.VIDEO,
                location_or_link="https://meet.careerconnect.local/technova-round1",
                instructions="45-minute Django & SQL system walkthrough.",
                status=Interview.Status.SCHEDULED,
            )

        if not Testimonial.objects.exists():
            Testimonial.objects.bulk_create(
                [
                    Testimonial(
                        candidate_name="Priya Nair",
                        role_placed="Backend Engineer",
                        company_name="TechNova Solutions",
                        quote="The Resume Builder and real-time application tracker kept me organized throughout my job hunt.",
                    ),
                    Testimonial(
                        candidate_name="Vikram Joshi",
                        role_placed="Data Analyst",
                        company_name="CloudPulse Analytics",
                        quote="Taking the online aptitude assessment gave recruiters confidence in my profile right away.",
                    ),
                    Testimonial(
                        candidate_name="Meera Kulkarni",
                        role_placed="Product Designer",
                        company_name="FinBridge Capital",
                        quote="Direct chat with the hiring manager made interview scheduling fast and stress-free.",
                    ),
                ]
            )

        blogs_spec = [
            (
                "How to Craft an ATS-Friendly Python Developer Resume",
                "resume",
                "Practical tips on highlighting measurable engineering impact, clean skills tags, and project links.",
                "Recruiters spend less than 15 seconds scanning a resume. Lead with a focused headline, quantify your impact in previous roles, and keep your skills list aligned with the target job description.",
                4,
            ),
            (
                "Building a Standout Developer Portfolio That Gets Interviews",
                "resume",
                "Learn how to present live demos, clean READMEs, and architecture diagrams to hiring managers.",
                "A strong portfolio proves what you can build. Include 3-4 complete projects with screenshots, clear setup instructions, and a short summary of the problems you solved.",
                5,
            ),
            (
                "Top 10 Django & SQL Interview Questions for 2026",
                "interview",
                "Master ORM query optimization, N+1 prevention, authentication, and database indexing before your technical round.",
                "Be ready to explain select_related vs prefetch_related, custom user models, transaction atomicity, and how to design clean RESTful or server-rendered endpoints securely.",
                6,
            ),
            (
                "How to Ace Behavioral & HR Interview Rounds",
                "interview",
                "Use the STAR method to structure clear, confident answers about teamwork, ownership, and conflict resolution.",
                "Prepare 4-5 real stories from your projects or internships using Situation, Task, Action, and Result so you can answer behavioral questions concisely.",
                4,
            ),
            (
                "Transitioning from Fresher to Full-Stack Engineer",
                "skills",
                "Build portfolio projects that demonstrate real authentication, role permissions, and automated tests.",
                "Employers value candidates who ship complete end-to-end applications with clean database design, input validation, and clear documentation.",
                5,
            ),
            (
                "Essential Git, Testing & Cloud Skills Every Junior Developer Needs",
                "skills",
                "Bridge the gap between college projects and production engineering workflows.",
                "Practice branching and pull requests in Git, write unit tests for your views and models, and learn how environment variables and static/media storage work in deployment.",
                5,
            ),
            (
                "Navigating Your First 90 Days in a New Tech Role",
                "career",
                "Practical habits for onboarding fast, asking great questions, and building trust with your team.",
                "Focus on understanding the codebase, shipping small bug fixes early, documenting what you learn, and scheduling regular check-ins with your mentor or manager.",
                4,
            ),
            (
                "Salary Negotiation & Career Growth Roadmap for Engineers",
                "career",
                "How to benchmark compensation, evaluate offers holistically, and plan your next promotion.",
                "Research market ranges for your role and city, factor in learning opportunities and work mode, and track your key deliverables throughout the year for performance reviews. Research compensation trends and hiring expectations at companies like Larsen & Toubro (L&T) to understand industry opportunities.",
                6,
            ),
            (
                "Remote Work Etiquette & Productivity for Distributed Teams",
                "career",
                "Communicate clearly across time zones, run focused async updates, and avoid burnout.",
                "Set clear working hours, write concise status updates, document decisions in shared channels, and keep your camera and audio ready for daily standups.",
                4,
            ),
        ]

        for b_title, b_cat, b_excerpt, b_content, b_mins in blogs_spec:
            full_article = (
                f"{b_content}\n\n"
                f"Key Takeaways:\n"
                f"1. Focus on measurable outcomes and clear documentation.\n"
                f"2. Tailor your preparation to the exact role and company expectations.\n"
                f"3. Practice consistently with mock exercises and skill assessments on CareerConnect.\n\n"
                f"Next Steps: Update your CareerConnect profile, review your resume in the PDF Resume Builder, "
                f"and take a relevant Skill Assessment to stand out to verified recruiters."
            )
            BlogPost.objects.update_or_create(
                title=b_title,
                defaults={
                    "category": b_cat,
                    "author": admin_user,
                    "excerpt": b_excerpt,
                    "content": full_article,
                    "read_time_minutes": b_mins,
                },
            )

        CompanyReview.objects.get_or_create(
            company=companies["TechNova Solutions"],
            author=candidate_user,
            defaults={
                "rating": 5,
                "title": "Transparent hiring process",
                "comment": "Clear interview rounds and fast feedback from the engineering team.",
            },
        )

        tech_test, _ = Assessment.objects.get_or_create(
            slug="python-django-technical-assessment",
            defaults={
                "title": "Python & Django Technical Assessment",
                "category": "technical",
                "description": "Evaluate your knowledge of Python fundamentals, Django ORM, and web security.",
                "duration_minutes": 10,
                "passing_percentage": 60,
            },
        )
        if not tech_test.questions.exists():
            AssessmentQuestion.objects.bulk_create(
                [
                    AssessmentQuestion(
                        assessment=tech_test,
                        prompt="Which Django QuerySet method reduces database queries for ForeignKey lookups?",
                        option_a="select_related()",
                        option_b="only_fields()",
                        option_c="defer_all()",
                        option_d="raw_join()",
                        correct_option="A",
                    ),
                    AssessmentQuestion(
                        assessment=tech_test,
                        prompt="Which decorator restricts a Django view to authenticated users?",
                        option_a="@csrf_exempt",
                        option_b="@login_required",
                        option_c="@require_GET",
                        option_d="@atomic",
                        correct_option="B",
                    ),
                    AssessmentQuestion(
                        assessment=tech_test,
                        prompt="What HTTP status code represents Forbidden access?",
                        option_a="401",
                        option_b="404",
                        option_c="403",
                        option_d="500",
                        correct_option="C",
                    ),
                ]
            )

        apt_test, _ = Assessment.objects.get_or_create(
            slug="aptitude-logical-reasoning",
            defaults={
                "title": "Aptitude & Logical Reasoning Test",
                "category": "aptitude",
                "description": "Sharpen quantitative problem-solving and logical reasoning for placement drives.",
                "duration_minutes": 10,
                "passing_percentage": 60,
            },
        )
        if not apt_test.questions.exists():
            AssessmentQuestion.objects.bulk_create(
                [
                    AssessmentQuestion(
                        assessment=apt_test,
                        prompt="If a candidate solves 12 problems in 30 minutes, how many can they solve in 75 minutes at the same pace?",
                        option_a="24",
                        option_b="30",
                        option_c="36",
                        option_d="28",
                        correct_option="B",
                    ),
                    AssessmentQuestion(
                        assessment=apt_test,
                        prompt="Find the next number in the sequence: 3, 6, 12, 24, ?",
                        option_a="36",
                        option_b="42",
                        option_c="48",
                        option_d="54",
                        correct_option="C",
                    ),
                ]
            )

        self.stdout.write(self.style.SUCCESS("Seeded CareerConnect demo data successfully!"))
