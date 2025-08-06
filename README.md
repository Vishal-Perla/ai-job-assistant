# Vishal Perla — Liba Space Take-Home Demo

## Part 1: Conversational AI Job Assistant

**What it is:**  
A natural-language interface that gathers a job seeker’s intent—role, location, salary, domain, experience—and returns the top 10 matching openings with “Reason:” explanations.

**Key features:**
- **Slot extraction & clarification:** GPT-4o reads free-form input, pulls out five fields, and asks follow-ups if any are missing.
- **Session memory:** Tracks multi-turn dialogs so you can refine criteria step by step.
- **Mock JobNova API integration:** Ranks an in-memory job list (or real API) by relevance: +2 for role & location matches, +1 for domain/experience/salary.
- **Polished output:** Numbered list, two-line entries (“Job Title at Company (Location, Salary)” plus “Reason:” line), plus emojis and a friendly sign-off.

## Part 3: Job Description–Based Interview Generator

**What it is:**  
A tool that transforms any pasted job description into a set of five tailored interview questions—complete with metadata and scoring rubrics.

**How it works:**
1. **Parse JD to JSON:** GPT-4o extracts `skills`, `responsibilities`, `tools`, and `experience_level` from your job description.  
2. **Vector match:** FAISS indexes a bank of mock questions and finds the ten closest by embedding similarity.  
3. **Generate final package:** GPT-4o returns exactly 5 questions as JSON objects, each with:
   - `question` (text)
   - `type` (e.g. “technical”, “behavioral”, “design”)
   - `difficulty` (e.g. “easy”, “medium”, “hard”)
   - `rubric` (a JSON object with scoring criteria and example answer)

**UI & integration:**
- React + Axios front end with a “Paste Job Description” text area.
- “Generate Interview Questions” button displays the full JSON package in a code block for easy copying or further automation.

---

## Tech Stack & Highlights

- **Backend:** FastAPI, Python, OpenAI GPT-4o, FAISS, httpx  
- **Frontend:** React, Axios, plain CSS  
- **Prompt Engineering:** System prompts guide slot filling, disambiguation, ranking logic, and structured JSON output  
- **Error handling:** Validation handlers for 422s, try/catch for API calls, fallback logic  
