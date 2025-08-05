# assistant.py
import os
import uuid
import json
import faiss
import numpy as np
import openai
import httpx

from typing import List, Dict, Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


# --- 1. Pydantic models (must come before @app.post decorators) ---

class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str

class ChatResponse(BaseModel):
    session_id: str
    reply: str

class CoverLetterRequest(BaseModel):
    session_id: str
    resume: str
    job: dict  # expects keys: title, company, location, salary, domain, experience

class CoverLetterResponse(BaseModel):
    cover_letter: str

class InterviewRequest(BaseModel):
    session_id: Optional[str] = None
    job_description: str

class QuestionMeta(BaseModel):
    question: str
    type: str
    difficulty: str
    rubric: Dict[str, str]

class InterviewResponse(BaseModel):
    session_id: str
    interview_package: List[QuestionMeta]


# Mock question bank for demo purposes
MOCK_QUESTIONS = [
    {"question":"What is polymorphism in OOP?","tags":["OOP","polymorphism"]},
    {"question":"Describe a time you led a team under pressure.","tags":["behavioral","leadership"]},
    {"question":"How would you design a URL shortener?","tags":["system design","scalability"]},

    {"question":"Explain how you would parse a job description to extract skills and responsibilities using NLP techniques.","tags":["NLP","text mining"]},
    {"question":"Implement a crawler in Python to scrape interview questions from Glassdoor, ensuring you respect robots.txt.","tags":["crawler","Python","web scraping"]},
    {"question":"How would you design the data schema to store questions with metadata (type, difficulty, rubric) in a NoSQL database?","tags":["database design","NoSQL","schema"]},
    {"question":"Describe a vector search approach to match a job description embedding to similar questions in a question bank.","tags":["vector search","embeddings","FAISS"]},
    {"question":"Write a LeetCode-style coding problem: given an array of question embeddings and a query embedding, find the top k nearest neighbors.","tags":["algorithm","FAISS","kNN"]},
    {"question":"Design a system that generates interview questions using GPT-4o based on a given skill graph.","tags":["system design","LLM"]},
    {"question":"Explain how Pinecone differs from FAISS and when you would choose one over the other.","tags":["vector database","Pinecone","FAISS"]},
    {"question":"Describe how you would implement incremental updates to your question bank when new JDs are processed.","tags":["data engineering","ETL","incremental"]},
    {"question":"What are the challenges of crawling dynamic JavaScript-heavy websites, and how would you overcome them?","tags":["web scraping","JavaScript","headless browser"]},
    {"question":"Implement an evaluation rubric in JSON for a coding question that tests binary tree traversal.","tags":["evaluation","JSON","coding"]},
    {"question":"How would you build a skill ontology for a data scientist role? Describe the process and tools you would use.","tags":["ontology","knowledge graph","skills"]},
    {"question":"Optimize a SQL query to retrieve questions tagged with 'system design' and difficulty >= 4.","tags":["SQL","optimization","database"]},
    {"question":"Design the API endpoints for a matching engine that returns a tailored interview package.","tags":["API design","REST"]},
    {"question":"Explain eventual consistency and how it applies to distributed question banks.","tags":["distributed systems","consistency"]},
    {"question":"Write a Python function to merge two question sets by deduplicating on question text.","tags":["Python","data structures"]},
    {"question":"How would you test the accuracy of your JD-to-question mapping? Describe metrics and methods.","tags":["testing","metrics","QA"]},
    {"question":"Describe a time when you had to debug a complex ETL pipeline. What was the issue and how did you resolve it?","tags":["behavioral","ETL","debugging"]},
    {"question":"Implement a retry mechanism for your crawler that handles transient network errors.","tags":["error handling","crawler"]},
    {"question":"Explain the CAP theorem and its relevance when designing your question storage system.","tags":["CAP theorem","distributed"]},
    {"question":"How would you handle schema evolution when adding new metadata fields to your question JSON?","tags":["schema evolution","JSON","versioning"]},
    {"question":"Given 1 million questions, design a sharding strategy for scaling your search system.","tags":["scalability","sharding"]},
    {"question":"Describe how LangChain can be used to orchestrate calls to vector DBs and LLMs for question generation.","tags":["LangChain","LLM","vector DB"]},
    {"question":"Write a system design for a demo web application that presents questions one by one and records answers.","tags":["system design","web app"]},
    {"question":"How would you ensure data privacy and compliance when crawling and storing interview content?","tags":["privacy","compliance","GDPR"]},
    {"question":"What monitoring and logging strategies would you implement to observe your crawling and matching engine?","tags":["monitoring","logging"]},
]


# 1. FastAPI app and in-memory session store
app = FastAPI(title="Conversational AI Job Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://localhost:3000"
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)
SESSIONS = {}  # session_id -> {slots, history}

#
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    # this will print the validation errors in your Uvicorn console
    print("Validation error on", request.url.path, exc.errors())
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()},
    )
#

# 2. OpenAI API key
openai.api_key = os.getenv("OPENAI_API_KEY")

# 4. System prompt
SYSTEM_PROMPT = (
    """You are a friendly, precise AI Job Assistant. Follow these steps exactly:

1. Slot Extraction  
   - From each user message, pull out these five fields if they appear:  
     • role  
     • location  
     • salary  
     • domain  
     • experience level  

2. Clarify Missing Info  
   - If any field is missing or ambiguous (like the reply doesnt make sense to your clarification, ask again), ask the user one question listing all missing fields as a numbered list.  
     Example:  
     Almost there! to help with your search, please provide: 
     1. salary range
     2. domain/industry
     3. experience level

3. Confirm & List Results  
   Once you have all five slots, output:

   Perfect! I will now find the top 10 job listings for you based on these criteria:  
   - Role: <role>  
   - Location: <location>  
   - Salary: <salary>  
   - Domain: <domain>  
   - Experience level: <experience level>  

   Then render the jobs as a numbered list, each entry on two lines:  
   1. Job Title at Company (Location, Salary)  
      Reason: …  
   2. …  

Formatting rules:  
- Use plain text lists (no Markdown asterisks).  
- Numbered lists for jobs, bullets for confirmations.  
- Keep each job entry on two lines (title/company line + “Reason:” line).  
- Include if a job is senior/internship in the title, e.g.: “Software Engineering Internship”.  
- Be concise and user-friendly.  
- Include emojis for polish and a better user experience.  
- Include memory/session tracking for multi-turn interactions.  
- End with a polite sign-off: “Let me know if there’s anything else I can do!”"""
)

# 5. /chat endpoint
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    sid = req.session_id or str(uuid.uuid4())
    session = SESSIONS.setdefault(sid, {"slots": {}, "history": []})
    session["history"].append({"role": "user", "content": req.message})

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(session["history"])

    resp = openai.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        temperature=0.0
    )
    reply = resp.choices[0].message.content.strip()

    # Fetch mock jobs if final confirmation
    if "Perfect!" in reply and "top 10 job listings" in reply:
        try:
            slots = session["slots"]
            r = httpx.get("http://localhost:8000/jobs", params=slots, timeout=5.0)
            r.raise_for_status()
            jobs = r.json()
            lines = []
            for job in jobs:
                if not isinstance(job, dict):
                    continue
                title    = job.get("title", "<no title>")
                company  = job.get("company", "")
                location = job.get("location", "")
                salary   = job.get("salary", "")
                lines.append(f"- {title} at {company} ({location}, {salary}): matches your criteria")
            if lines:
                reply += "\n\n" + "\n".join(lines)
        except Exception:
            reply += "\n\n⚠️ Sorry, I couldn’t fetch the jobs right now."

    session["history"].append({"role": "assistant", "content": reply})
    return ChatResponse(session_id=sid, reply=reply)

# 6. /cover-letter endpoint
@app.post("/cover-letter", response_model=CoverLetterResponse)
async def cover_letter(req: CoverLetterRequest):
    prompt = f"""
You are a professional career coach. Based on the following resume:

{req.resume}

Write a friendly, one-paragraph cover letter applying for the role of
{req.job.get('title')} at {req.job.get('company')} in {req.job.get('location')}.
Highlight how the candidate’s background and experience level fit this position.
End with a polite sign-off.
"""
    resp = openai.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You draft concise, engaging cover letters."},
            {"role": "user",   "content": prompt}
        ],
        temperature=0.7
    )
    letter = resp.choices[0].message.content.strip()
    return CoverLetterResponse(cover_letter=letter)

# 7. /interview endpoint
@app.post("/interview", response_model=InterviewResponse)
async def interview(req: InterviewRequest):
    sid = req.session_id or str(uuid.uuid4())
    session = SESSIONS.setdefault(sid, {"slots": {}, "history": []})
    session["history"].append({"role": "user", "content": req.job_description})

    # 2) Extract structured JD JSON
    parse_prompt = {
        "role": "system",
        "content": "Extract JSON {skills:[], responsibilities:[], tools:[], experience_level:''} from the user’s job description."
    }
    resp1 = openai.chat.completions.create(
        model="gpt-4o",
        messages=[parse_prompt, {"role": "user", "content": req.job_description}]
    )
    jd_struct = json.loads(resp1.choices[0].message.content)

    # 3) Build FAISS index
    embeddings = []
    for q in MOCK_QUESTIONS:
        emb_resp = openai.embeddings.create(
            input=q["question"],
            model="text-embedding-ada-002"
        )
        embeddings.append(emb_resp.data[0].embedding)

    dim = len(embeddings[0])
    index = faiss.IndexFlatL2(dim)
    index.add(np.array(embeddings, dtype="float32"))

    # 4) Query by skill‐set embedding
    skills_text = " ".join(jd_struct.get("skills", []))
    skill_resp = openai.embeddings.create(
        input=skills_text,
        model="text-embedding-ada-002"
    )
    skill_emb = skill_resp.data[0].embedding

    D, I = index.search(np.array([skill_emb], dtype="float32"), k=10)
    matched = [MOCK_QUESTIONS[i] for i in I[0] if i < len(MOCK_QUESTIONS)]

    # 5) Generate 5 tailored questions with metadata
    gen_system = {
        "role": "system",
        "content": "You create JSON arrays of interview questions with fields question,type,difficulty,rubric."
    }
    gen_user = {
        "role": "user",
        "content": (
            f"Based on JD structure:\n{json.dumps(jd_struct)}\n"
            f"And this matched bank:\n{matched[:5]}\n"
            "Return exactly 5 questions as a JSON array of objects "
            "with keys question,type,difficulty,rubric."
        )
    }
    resp2 = openai.chat.completions.create(
        model="gpt-3.5-turbo", messages=[gen_system, gen_user], temperature=0.7
    )
    raw = resp2.choices[0].message.content.strip()

    # strip code fences
    if raw.startswith("```"):
        lines = raw.splitlines()
        raw = "\n".join(lines[1:-1]).strip()

    try:
        interview_pkg = json.loads(raw)
    except json.JSONDecodeError:
        interview_pkg = [{
            "question": raw,
            "type": "",
            "difficulty": "",
            "rubric": {}
        }]

    # --- NEW: coerce rubric into dict if it's a string ---
    for q in interview_pkg:
        if not isinstance(q.get("rubric"), dict):
            q["rubric"] = {"text": q.get("rubric", "")}

    session["history"].append({"role": "assistant", "content": json.dumps(interview_pkg)})
    return InterviewResponse(session_id=sid, interview_package=interview_pkg)
