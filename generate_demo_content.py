"""Standalone demo content generator for all job types and blog categories."""

import argparse
import os
import random
from datetime import timedelta

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "careerconnect.settings")
django.setup()

from django.utils import timezone
from django.utils.text import slugify

from accounts.models import Company, Skill, User
from jobs.models import Job, JobCategory
from portal.models import BlogPost


JOB_TEMPLATES = [
    ("Full-Stack Python Developer", "Software Engineering", Job.WorkMode.HYBRID, Job.EmploymentType.FULL_TIME, Job.ExperienceLevel.EXPERIENCED, "2-4 Years", 2, 900000, 1500000, ["Python", "Django", "JavaScript", "SQL"]),
    ("Remote React & TypeScript Engineer", "Software Engineering", Job.WorkMode.REMOTE, Job.EmploymentType.FULL_TIME, Job.ExperienceLevel.EXPERIENCED, "2-5 Years", 2, 1000000, 1700000, ["JavaScript", "React", "HTML5", "CSS3"]),
    ("Junior Backend Trainee", "Software Engineering", Job.WorkMode.OFFICE, Job.EmploymentType.FULL_TIME, Job.ExperienceLevel.FRESHER, "0-1 Years", 0, 450000, 700000, ["Python", "SQL", "Git"]),
    ("Data Science & BI Intern", "Data & Analytics", Job.WorkMode.REMOTE, Job.EmploymentType.INTERNSHIP, Job.ExperienceLevel.INTERNSHIP, "Fresher / Student", 0, 200000, 350000, ["Python", "Data Analysis", "SQL"]),
    ("Part-Time Technical Content Reviewer", "Marketing & Sales", Job.WorkMode.REMOTE, Job.EmploymentType.PART_TIME, Job.ExperienceLevel.FRESHER, "0-2 Years", 0, 300000, 500000, ["Communication", "HTML5"]),
    ("Contract Cloud & DevOps Consultant", "Software Engineering", Job.WorkMode.HYBRID, Job.EmploymentType.CONTRACT, Job.ExperienceLevel.EXPERIENCED, "3-6 Years", 3, 1400000, 2200000, ["Cloud Computing", "Python", "Git"]),
    ("UI/UX Design Intern", "Product & Design", Job.WorkMode.OFFICE, Job.EmploymentType.INTERNSHIP, Job.ExperienceLevel.INTERNSHIP, "Fresher / Student", 0, 180000, 300000, ["UI/UX Design", "HTML5", "CSS3"]),
    ("People Operations & HR Coordinator", "Human Resources", Job.WorkMode.HYBRID, Job.EmploymentType.FULL_TIME, Job.ExperienceLevel.FRESHER, "0-2 Years", 0, 450000, 750000, ["Communication", "Data Analysis"]),
    ("Financial Operations Analyst", "Finance & Operations", Job.WorkMode.OFFICE, Job.EmploymentType.FULL_TIME, Job.ExperienceLevel.EXPERIENCED, "2-4 Years", 2, 800000, 1300000, ["SQL", "Data Analysis"]),
]

BLOG_TEMPLATES = [
    ("resume", "Writing Quantified Bullet Points for Engineering Resumes", "Turn everyday coding tasks into measurable achievements that pass ATS filters."),
    ("interview", "System Design Basics for Freshers and Junior Developers", "Learn how to structure caching, database indexing, and API pagination in interviews."),
    ("skills", "Mastering Django QuerySet Optimization in Production", "Avoid N+1 queries with select_related, prefetch_related, and database indexes."),
    ("career", "How to Evaluate Startup vs Enterprise Engineering Offers", "Compare learning velocity, mentorship, compensation structure, and long-term growth."),
]

LOCATIONS = ["Bengaluru", "Hyderabad", "Mumbai", "Pune", "Remote"]


def generate_jobs(count):
    companies = list(Company.objects.all())
    if not companies:
        raise RuntimeError("No companies found. Run `python manage.py seed_data` first.")

    today = timezone.localdate()
    created = 0
    for i in range(count):
        tpl = JOB_TEMPLATES[i % len(JOB_TEMPLATES)]
        title, cat_name, work_mode, emp_type, exp_lvl, exp_req, min_exp, s_min, s_max, skill_names = tpl
        suffix = f" #{i // len(JOB_TEMPLATES) + 1}" if i >= len(JOB_TEMPLATES) else ""
        full_title = f"{title}{suffix}"
        company = companies[i % len(companies)]
        category, _ = JobCategory.objects.get_or_create(
            slug=slugify(cat_name), defaults={"name": cat_name}
        )
        loc = "Remote" if work_mode == Job.WorkMode.REMOTE else LOCATIONS[i % len(LOCATIONS)]

        job, was_created = Job.objects.get_or_create(
            title=full_title,
            company=company,
            defaults={
                "category": category,
                "posted_by": company.owner,
                "description": f"{company.name} is hiring a {full_title} to collaborate with cross-functional teams and deliver high-quality solutions.",
                "min_qualification": "B.Tech / B.Sc / MCA or equivalent",
                "experience_required": exp_req,
                "min_experience_years": min_exp,
                "experience_level": exp_lvl,
                "salary_min": s_min,
                "salary_max": s_max,
                "vacancies": random.randint(1, 5),
                "location": loc,
                "work_mode": work_mode,
                "employment_type": emp_type,
                "deadline": today + timedelta(days=random.randint(15, 45)),
                "responsibilities": "Build, test, and maintain reliable modules.\nParticipate in code reviews and sprint planning.",
                "requirements": "Strong problem-solving skills and clear communication.",
                "benefits": "Health insurance, flexible hours, learning stipend.",
                "approval_status": Job.ApprovalStatus.APPROVED,
                "is_active": True,
                "is_featured": i < 3,
            },
        )
        if was_created:
            for s_name in skill_names:
                skill, _ = Skill.objects.get_or_create(
                    slug=slugify(s_name), defaults={"name": s_name}
                )
                job.required_skills.add(skill)
            created += 1
    return created


def generate_blogs(count):
    author = User.objects.filter(role=User.Role.ADMIN).first() or User.objects.first()
    created = 0
    for i in range(count):
        cat, title, excerpt = BLOG_TEMPLATES[i % len(BLOG_TEMPLATES)]
        suffix = f" (Part {i // len(BLOG_TEMPLATES) + 1})" if i >= len(BLOG_TEMPLATES) else ""
        full_title = f"{title}{suffix}"
        content = (
            f"{excerpt}\n\n"
            f"1. Start with clear, actionable goals aligned to your target role.\n"
            f"2. Practice consistently and document your projects with measurable results.\n"
            f"3. Use CareerConnect's Resume Builder and Skill Assessments to validate your readiness."
        )
        _, was_created = BlogPost.objects.get_or_create(
            title=full_title,
            defaults={
                "category": cat,
                "author": author,
                "excerpt": excerpt,
                "content": content,
                "read_time_minutes": random.randint(4, 7),
                "is_published": True,
            },
        )
        if was_created:
            created += 1
    return created


def main():
    parser = argparse.ArgumentParser(description="Generate demo jobs and blog posts.")
    parser.add_argument("--jobs", type=int, default=9, help="Number of demo jobs to generate")
    parser.add_argument("--blogs", type=int, default=4, help="Number of demo blogs to generate")
    args = parser.parse_args()

    jobs_created = generate_jobs(args.jobs)
    blogs_created = generate_blogs(args.blogs)
    print(f"Created {jobs_created} new jobs and {blogs_created} new blog posts.")
    print(f"Totals -> Jobs: {Job.objects.count()} | BlogPosts: {BlogPost.objects.count()}")


if __name__ == "__main__":
    main()
