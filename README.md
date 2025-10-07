✅ `README.md` — _Job Search Agentic AI (Free Local Prototype)_

```markdown
🔍 Job Search Agentic AI – Free Local Prototype

A fully local, zero-cost AI-powered assistant that helps you:

- Match job descriptions against your resume
- Suggest whether to apply or skip
- Tailor and generate cover letters
- Log all job applications to Excel for tracking

---

📦 Features

✅ Local job evaluation logic (no API required)  
✅ Resume parser using plain text  
✅ Job info logger into Excel (`job_log.xlsx`)  
✅ Cover letter generation via `python-docx`  
✅ Extensible for GPT/OpenAI API integration later

---

📁 Project Structure
```

job-search-agent/
├── resume.txt # Your plain-text resume
├── job_matcher.py # Main Python script
├── job_log.xlsx # Auto-generated Excel log
├── cover_letter\_\*.docx # Auto-generated cover letters
└── .gitignore

````

---

🚀 How to Use

1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/job-search-agent.git
cd job-search-agent
````

2. Install Dependencies

Ensure Python 3.8+ is installed.

```bash
pip3 install openpyxl python-docx

```

3. Prepare Your Resume

Paste your resume as plain text in `resume.txt`.
Use sections like:

```
Name: ...
Location: ...
Experience:
- Role, Company, Dates, Key achievements
Skills:
- Tools, languages, testing methods, etc.
```

4. Run the Script

```bash
python3 job_matcher.py
```

The script will:

1. Ask you to paste a job description
2. Ask for job title, company, and link
3. Evaluate match based on your resume
4. Generate a cover letter if matched
5. Log everything in `job_log.xlsx`

---

✨ Sample Output

📄 `cover_letter_CompanyName.docx`
📊 `job_log.xlsx`:

| Date       | Job Title   | Company | Match | Link                                  |
| ---------- | ----------- | ------- | ----- | ------------------------------------- |
| 2025-08-05 | QA Engineer | Enpal   | Yes   | [https://example](https://example)... |

---

🔧 Roadmap (Coming Soon)

- ✅ GPT-4 or GPT-4o integration via OpenAI API
- ⏳ Job scraper bot (LinkedIn, Indeed, etc.)
- 🧠 Resume + cover letter tailor via GPT agents
- 📤 Auto-email/send job applications
- ☁️ Hosted agent version (Replit or Railway)

---

🧑‍💻 Author

**Jaideep Naik**
🇩🇪 Berlin-based QA Engineer
🔗 [LinkedIn](https://linkedin.com/in/jaideep-naik-120291)
📧 [jaideepnk022@gmail.com](mailto:jaideepnk022@gmail.com)

---

📝 License

This project is open source under the [MIT License](LICENSE).
