# mock_jobnova.py
from fastapi import FastAPI
from typing import List

app = FastAPI(title="Mock Jobnova API")

# Sample in-memory jobs
MOCK_JOBS = [
    {"title": "Data Analyst", "company": "Acme Inc.", "location": "San Francisco", "salary": "$90k–$110k", "domain": "Analytics", "experience": "Entry-Level"},
    {"title": "Backend Engineer", "company": "BetaTech", "location": "Remote", "salary": "$120k–$140k", "domain": "Web Development", "experience": "Senior"},
    {"title": "Data Scientist", "company": "GammaData", "location": "New York", "salary": "$110k–$130k", "domain": "Data Science", "experience": "Internship"},
    {"title": "Frontend Developer", "company": "DeltaDesigns", "location": "Austin", "salary": "$95k–$115k",  "domain": "Frontend Development","experience": "Entry-Level"},
    {"title": "UX Designer", "company": "EpsilonStudios", "location": "Remote", "salary": "$80k–$100k",  "domain": "Design","experience": "Entry-Level"},
    {"title": "DevOps Engineer", "company": "ZetaOps",  "location": "Seattle", "salary": "$115k–$135k", "domain": "DevOps", "experience": "Entry-Level"},
    {"title": "Product Manager", "company": "EtaProducts", "location": "Boston", "salary": "$100k–$120k", "domain": "Product Management", "experience": "Mid-Level"},
    {"title": "QA Engineer", "company": "ThetaQuality", "location": "Chicago", "salary": "$85k–$105k",  "domain": "Quality Assurance", "experience": "Senior"},
    {"title": "Mobile Developer", "company": "IotaMobile", "location": "Los Angeles", "salary": "$105k–$125k", "domain": "Mobile Development", "experience": "Manager"},
    {"title": "Security Analyst", "company": "KappaSecure", "location": "Remote", "salary": "$95k–$115k",  "domain": "Cybersecurity", "experience": "Internship"},
    {"title": "Machine Learning Engineer","company": "LambdaAI", "location": "San Francisco", "salary": "$130k–$150k", "domain": "Machine Learning", "experience": "Internship"},
    {"title": "Cloud Architect", "company": "MuCloud", "location": "Denver", "salary": "$125k–$145k", "domain": "Cloud Architecture", "experience": "Entry-Level"},
]

@app.get("/jobs")
async def get_jobs(role: str = "", location: str = "", domain: str = "", experience: str = "") -> List[dict]:
    # Return up to 10 jobs that match any of the filters
    results = [
        job for job in MOCK_JOBS
        if (role.lower() in job["title"].lower())
        or (location.lower() in job["location"].lower())
        or (domain.lower() in job["domain"].lower())
        or (domain.lower() in job["experience"].lower())
    ]
    return results[:10]
