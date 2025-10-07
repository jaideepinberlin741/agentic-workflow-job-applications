import datetime
import re
import os
import qrcode


from datetime import date
from openpyxl import Workbook, load_workbook
from reportlab.lib.pagesizes import LETTER
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, Image, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch

from skill_bank import SKILLS_KEYWORDS


def load_resume():
    with open("resume.txt", "r", encoding="utf-8") as f:
        return f.read()


def get_job_description_from_file(filepath="job_description.txt"):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            jd = f.read()
            print("\n📄 Loaded job description from file.")
            return jd
    except FileNotFoundError:
        print(f"❌ File not found: {filepath}")
        return ""


def evaluate_job(job_description):
    print("\n--- Job Fit Evaluation ---")

    matched_skills = [
        skill for skill in SKILLS_KEYWORDS
        if skill.lower() in job_description.lower()
    ]

    match_score = round((len(matched_skills) / len(SKILLS_KEYWORDS)) * 100)

    if match_score >= 60:
        print(f"✅ Good match: {len(matched_skills)} skill(s) found.")
        match = "Yes"
    else:
        print(f"❌ Weak match: Only {len(matched_skills)} skill(s) matched.")
        match = "No"

    print(f"🔎 Matched skills: {', '.join(matched_skills)}")
    print(f"📊 Match score: {match_score}%")

    return match, matched_skills, match_score


def find_missing_skills(jd_text):
    jd_text = jd_text.lower()
    tokens = set(re.findall(r'\b[a-zA-Z0-9\-/+#.]+\b', jd_text))
    known = set(skill.lower() for skill in SKILLS_KEYWORDS)
    return list(tokens - known)


def write_to_excel(job_title, company, match, link, score, matched_skills, status="Pending"):
    file = "job_log.xlsx"
    headers = [
        "Date", "Job Title", "Company", "Match", "Link",
        "Match Score (%)", "Matched Skills", "Application Status"
    ]

    try:
        wb = load_workbook(file)
        ws = wb.active
        if [cell.value for cell in ws[1]] != headers:
            ws.delete_rows(1, 1)
            ws.append(headers)
    except FileNotFoundError:
        wb = Workbook()
        ws = wb.active
        ws.append(headers)

    ws.append([
        datetime.date.today().isoformat(),
        job_title,
        company,
        match,
        link,
        score,
        ", ".join(matched_skills),
        status
    ])

    wb.save(file)
    print(f"📥 Logged job: {job_title} @ {company} → Status: {status}")


def generate_cover_letter(resume, job_title, company, job_description, learning_statement=None):
    from datetime import date
    from reportlab.lib.pagesizes import LETTER
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, Image, Table, TableStyle
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.units import inch
    import qrcode
    import os

    today = date.today().strftime("%B %d, %Y")
    linkedin_url = "https://linkedin.com/in/jaideep-naik-120291"

    # Decide the Always Learning section
    if learning_statement:
        always_learning_section = learning_statement
    else:
        from job_matcher import find_missing_skills
        missing_skills = find_missing_skills(job_description)
        if missing_skills:
            dynamic_learning = ", ".join(missing_skills[:4])
            always_learning_section = (
                "Always Learning",
                f"I am actively exploring tools like {dynamic_learning}, and I'm excited to adapt quickly to new technologies that align with this role."
            )
        else:
            always_learning_section = (
                "Always Learning",
                "I continuously seek to expand my skill set and stay updated with emerging tools and technologies in the QA and automation space."
            )

    filename = f"cover_letter_{company.lower().replace(' ', '_')}.pdf"

    # Styles
    styles = getSampleStyleSheet()
    normal = styles["Normal"]
    center = ParagraphStyle(name="Center", parent=normal, alignment=TA_CENTER)
    heading = ParagraphStyle(name="Heading", parent=normal, fontSize=12, leading=14, spaceAfter=8, fontName="Helvetica-Bold")

    # QR Code and LinkedIn
    qr_filename = "linkedin_qr.png"
    qrcode.make(linkedin_url).save(qr_filename)
    icon_image = Image("linkedin_icon.png", width=0.3 * inch, height=0.3 * inch)
    qr_image = Image(qr_filename, width=0.5 * inch, height=0.5 * inch)

    # Header
    left_header = [
        Paragraph("Jaideep Naik", ParagraphStyle(name="Name", parent=center, fontSize=16, fontName="Helvetica-Bold")),
        Spacer(1, 6),
        Paragraph("Senior QA Automation Engineer", center),
        Spacer(1, 6),
        Paragraph("Berlin, Germany · jaideepnk022@gmail.com · +49-17677322153", center),
        Paragraph(today, center)
    ]
    right_header = Table([[icon_image], [qr_image]], colWidths=[1.5 * inch])
    right_header.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
    ]))
    header_table = Table([[left_header, right_header]], colWidths=[5.5 * inch, 1.5 * inch])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))

    story = [header_table, Spacer(1, 24)]

    # Address & Intro
    story.append(Paragraph(f"Hiring Manager<br/>{company}<br/>Berlin, Germany", normal))
    story.append(Spacer(1, 12))
    intro = f"""
Dear {company} Hiring Team,<br/><br/>
I am writing to express my strong interest in the {job_title} position at {company}. With over 12 years of experience in software testing and automation across web, API, and enterprise-level platforms, I bring a well-rounded engineering mindset focused on scalable test architecture, cross-team collaboration, and delivering high-quality user experiences.
<br/><br/>
Your mission to build quality software at scale aligns with my passion for engineering excellence.
"""
    story.append(Paragraph(intro.strip(), normal))
    story.append(Spacer(1, 12))

    # Highlights
    story.append(Paragraph("Why I'm a strong fit for this role:", heading))
    highlights = [
        ("Robust Automation Expertise", "Designed and maintained test frameworks using Selenium, Cypress, WebdriverIO, and Playwright, integrated with Jenkins and GitHub Actions."),
        ("API & UI Testing Leadership", "Developed contract-based and end-to-end test suites for REST APIs and enterprise UIs."),
        ("Infrastructure & Performance Testing", "Introduced performance testing with K6 and real-time monitoring with DataDog."),
        ("Collaborative Engineering Mindset", "Worked closely with developers to ensure testable code, mentored cross-functional teams."),
        always_learning_section
    ]
    for title, text in highlights:
        story.append(ListFlowable([ListItem(Paragraph(f"<b>{title}:</b> {text}", normal))], bulletType='bullet'))
        story.append(Spacer(1, 6))

    # Closing
    story.append(Spacer(1, 12))
    closing = f"""
I am particularly inspired by {company}’s commitment to innovation, engineering excellence, and building a quality-driven culture. I see this role not just as a test engineer, but as a builder of confidence—ensuring users, developers, and stakeholders all trust the product’s reliability.
<br/><br/>
Thank you for considering my application. I would welcome the opportunity to discuss how my experience can contribute to {company}’s journey.
<br/><br/>
Warm regards,<br/>
Jaideep Naik
"""
    story.append(Paragraph(closing.strip(), normal))

    doc = SimpleDocTemplate(filename, pagesize=LETTER)
    doc.build(story)
    os.remove(qr_filename)
    print(f"✅ PDF generated: {filename}")


def main():
    resume = load_resume()
    job_description = get_job_description_from_file("job_description.txt")

    job_title = input("Job Title: ")
    company = input("Company: ")
    link = input("Job Link (optional): ")

    match, matched_skills, match_score = evaluate_job(job_description)

    write_to_excel(
        job_title,
        company,
        match,
        link,
        match_score,
        matched_skills,
        status="Pending"
    )

    if match == "Yes":
        generate_cover_letter(resume, job_title, company, job_description)

    print("✅ Job processed and logged.\n")


if __name__ == "__main__":
    main()
