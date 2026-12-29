"""PDF generation helper for the CareerConnect Resume Builder."""

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer


def build_resume_pdf(resume):
    """Render a candidate's profile and resume builder data into clean PDF bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()

    accent = {
        "modern": colors.HexColor("#4640DE"),
        "classic": colors.HexColor("#1E293B"),
        "minimal": colors.HexColor("#0F766E"),
    }.get(resume.template_style, colors.HexColor("#4640DE"))

    name_style = ParagraphStyle(
        "CandidateName",
        parent=styles["Heading1"],
        fontSize=20,
        textColor=accent,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "SubHeader",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=accent,
        spaceBefore=12,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "BodyCopy",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=4,
    )

    candidate = resume.candidate
    user = candidate.user
    story = []

    story.append(Paragraph(user.get_full_name() or user.email, name_style))
    contact_parts = [user.email]
    if user.mobile_number:
        contact_parts.append(user.mobile_number)
    if candidate.current_location:
        contact_parts.append(candidate.current_location)
    if candidate.linkedin_url:
        contact_parts.append(candidate.linkedin_url)
    story.append(Paragraph(" | ".join(contact_parts), sub_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=accent))
    story.append(Spacer(1, 8))

    summary = resume.builder_summary or candidate.bio or candidate.headline
    if summary:
        story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
        story.append(Paragraph(summary.replace("\n", "<br/>"), body_style))

    skills = list(candidate.skills.values_list("name", flat=True))
    if skills:
        story.append(Paragraph("CORE SKILLS", section_style))
        story.append(Paragraph(", ".join(skills), body_style))

    experiences = candidate.experiences.all()
    if experiences.exists():
        story.append(Paragraph("WORK EXPERIENCE", section_style))
        for exp in experiences:
            end_str = "Present" if exp.is_current or not exp.end_date else exp.end_date.strftime("%b %Y")
            start_str = exp.start_date.strftime("%b %Y")
            story.append(
                Paragraph(
                    f"<b>{exp.job_title}</b> — {exp.company_name} ({start_str} - {end_str})",
                    body_style,
                )
            )
            if exp.description:
                story.append(Paragraph(exp.description.replace("\n", "<br/>"), body_style))

    educations = candidate.educations.all()
    if educations.exists() or candidate.highest_qualification:
        story.append(Paragraph("EDUCATION", section_style))
        for edu in educations:
            yr = f"{edu.start_year} - {edu.end_year or 'Present'}"
            story.append(
                Paragraph(
                    f"<b>{edu.degree}</b> — {edu.institution} ({yr}) {edu.grade}",
                    body_style,
                )
            )
        if not educations.exists() and candidate.highest_qualification:
            story.append(
                Paragraph(
                    f"<b>{candidate.highest_qualification}</b> — {candidate.college_university} ({candidate.graduation_details})",
                    body_style,
                )
            )

    if resume.builder_projects:
        story.append(Paragraph("KEY PROJECTS", section_style))
        story.append(Paragraph(resume.builder_projects.replace("\n", "<br/>"), body_style))

    if resume.builder_certifications:
        story.append(Paragraph("CERTIFICATIONS", section_style))
        story.append(
            Paragraph(resume.builder_certifications.replace("\n", "<br/>"), body_style)
        )

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
