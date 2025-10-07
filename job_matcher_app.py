import json
import os
import re
import docx
import PyPDF2
import datetime
import streamlit as st
from openpyxl import Workbook, load_workbook
from job_matcher import generate_cover_letter, find_missing_skills
from skill_bank import SKILLS_KEYWORDS

# ─────── Utils ───────

def clean_and_tokenize(text):
    text = text.lower()
    tokens = re.findall(r'\b[a-zA-Z0-9\-/+#.]+\b', text)
    return set(tokens)

def extract_text_from_file(uploaded_file):
    if uploaded_file is None:
        return ""
    file_type = uploaded_file.name.split('.')[-1].lower()
    if file_type == "txt":
        return uploaded_file.read().decode("utf-8")
    elif file_type == "docx":
        doc = docx.Document(uploaded_file)
        return "\n".join([para.text for para in doc.paragraphs])
    elif file_type == "pdf":
        reader = PyPDF2.PdfReader(uploaded_file)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        return ""

def evaluate_job(jd_text):
    matched = [skill for skill in SKILLS_KEYWORDS if skill.lower() in jd_text.lower()]
    score = round((len(matched) / len(SKILLS_KEYWORDS)) * 100)
    match = "Yes" if score >= 60 else "No"
    return match, matched, score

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

    matched_str = ", ".join(matched_skills) if isinstance(matched_skills, list) else str(matched_skills)
    ws.append([
        datetime.date.today().isoformat(),
        job_title,
        company,
        match,
        link,
        score,
        matched_str,
        status
    ])
    wb.save(file)
    st.success(f"🗅️ Logged job: {job_title} @ {company} → Status: {status}")

def evaluate_ats_friendly(resume_text):
    score = 100
    suggestions = []

    if len(resume_text.split()) < 300:
        score -= 20
        suggestions.append("Your resume seems too short. Aim for at least 300 words to provide sufficient detail.")

    if not re.search(r"(?i)(experience|skills|education|projects|certifications)", resume_text):
        score -= 25
        suggestions.append("Use standard section headings like Experience, Skills, Education to improve ATS compatibility.")

    if re.search(r"[\u2022\u25AA\u25CF]", resume_text):
        suggestions.append("Consider replacing special bullets with plain dashes (-) for better ATS parsing.")

    if not re.search(r"(?i)\b(python|java|sql|selenium|jira|jenkins|api|automation|testing)\b", resume_text):
        score -= 15
        suggestions.append("Include more technical keywords relevant to your field.")

    score = max(score, 0)
    return score, suggestions

# ─────── Streamlit UI ───────
st.title("🔍 Job Match Evaluator & Cover Letter Generator")

st.subheader("📄 Upload Resume or Paste Content")
resume_file = st.file_uploader("Upload Resume (.txt, .docx, .pdf)", type=["txt", "docx", "pdf"])
resume_text_input = st.text_area("Or paste your resume content here")

st.subheader("📝 Upload Job Description or Paste Content")
jd_file = st.file_uploader("Upload Job Description (.txt, .docx, .pdf)", type=["txt", "docx", "pdf"], key="jd")
jd_text_input = st.text_area("Or paste job description here")

job_title = st.text_input("Job Title")
company = st.text_input("Company")
link = st.text_input("Job Link (optional)")

if st.button("Evaluate & Generate Cover Letter"):
    resume_text = ""
    if resume_file:
        resume_text = extract_text_from_file(resume_file)
    elif resume_text_input.strip():
        resume_text = resume_text_input.strip()

    jd_text = ""
    if jd_file:
        jd_text = extract_text_from_file(jd_file)
    elif jd_text_input.strip():
        jd_text = jd_text_input.strip()

    if resume_text and jd_text:
        match, matched_skills, match_score = evaluate_job(jd_text)

        st.subheader("📊 Evaluation Results")
        st.markdown(f"**Match:** {match}")
        st.markdown(f"**Match Score:** {match_score}%")
        st.markdown(f"**Matched Skills:** {', '.join(matched_skills)}")

        write_to_excel(job_title, company, match, link, match_score, matched_skills)

        with open("resume.txt", "w", encoding="utf-8") as f:
            f.write(resume_text)
        with open("job_description.txt", "w", encoding="utf-8") as f:
            f.write(jd_text)

        # Generate cover letter with generic always learning statement
        generate_cover_letter(
            resume_text, job_title, company, jd_text,
            learning_statement=(
                "Always Learning",
                "I have a strong learning mindset and continuously stay updated with emerging tools, frameworks, and technologies within my QA and automation domain."
            )
        )

        filename = f"cover_letter_{company.lower().replace(' ', '_')}.pdf"
        if os.path.exists(filename):
            with open(filename, "rb") as f:
                st.download_button(
                    label="📄 Download Cover Letter PDF",
                    data=f,
                    file_name=filename,
                    mime="application/pdf"
                )
        else:
            st.warning("Cover letter PDF could not be generated.")

        # ATS Resume Evaluation
        st.subheader("📌 ATS-Friendliness Evaluation")
        ats_score, ats_suggestions = evaluate_ats_friendly(resume_text)
        st.markdown(f"**ATS Compatibility Score:** {ats_score}/100")
        if ats_suggestions:
            st.markdown("**Suggestions to Improve:**")
            for s in ats_suggestions:
                st.markdown(f"- {s}")
        else:
            st.markdown("✅ Your resume looks ATS-friendly!")
    else:
        st.error("Please provide both resume and job description content.")
