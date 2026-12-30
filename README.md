# GoGuide

## 1. Project Overview
GoGuide is a prototype AI-assisted career and education decision-support tool for students and their families. It considers student skills, academic stream, target career and market data.

**The problem:** Students often choose careers on incomplete information or peer pressure, overlooking skill gaps, finances and educational pathways.

**The approach:** Rule-based engines score and analyse a questionnaire, and a language model explains the results in plain language. Treat the output as a starting point, not as advice to act on by itself.

## 2. Key Features
- **Student questionnaire:** Collects the student profile.
- **Career recommendations:** Rule-based ranking of occupations.
- **PRISM-style fit analysis:** Compares student skills with occupational requirements where data exists.
- **Skill-gap analysis:** Lists missing skills for the target career, or for the top recommendation if no target matches.
- **Education pathways:** Shows steps towards an occupation where a pathway is on record.
- **Financial feasibility solver (API only):** Computes total cost, funding need, monthly EMI and affordability ratio when tuition and living costs are supplied.
- **Quick Doubts chatbot:** Answers student questions using Google Gemini.
- **Retrieval (RAG):** Uses FAISS vector search to give the model relevant context.
- **Local LLM support:** Guide answers can be generated on your own machine with Ollama.

## 3. Known Limitations
- Affordability analysis is not available from the web form, which does not collect tuition or living costs.
- Job market data is synthetic prototype data. Do not rely on its salaries or demand figures.
- Skill mapping is incomplete, so some careers cannot be scored on skill fit and some recommendations may look unrelated.
- Some skill names are malformed (for example, `JavaScript++`).
- Education pathways are missing for some occupations.
- AI-written explanations can misstate the underlying results.
- Not deployed. Local use only.

## 4. Architecture
- **Frontend:** Next.js (React 18) and Tailwind CSS. Form and chat logic is in `frontend/public/script.js`.
- **Backend:** FastAPI REST API.
- **Engines:** Python modules for recommendation, skill gap, financial and conflict analysis.
- **RAG:** `sentence-transformers` (`all-MiniLM-L6-v2`) with CPU FAISS.
- **LLMs:** The guide endpoint uses the provider set in `LLM_PROVIDER`. Quick Doubts uses Gemini.
- **Data flow:** The browser calls `/api/...`, Next.js forwards the request to FastAPI, and the backend runs the engines, retrieves context, queries the model and returns the result.

## 5. Repository Structure
```text
DataQuest/
├── frontend/                  # Next.js application
│   ├── app/                   # App Router
│   ├── components/            # React components
│   ├── public/script.js       # Form and chat logic
│   ├── next.config.js         # API rewrite
│   ├── package.json
│   └── .env.example
├── backend/                   # FastAPI application
│   ├── app/
│   │   ├── api/               # Routers (guide, quick_doubts, health)
│   │   ├── engines/           # Scoring and analysis
│   │   ├── llm/               # LLM providers
│   │   ├── rag/               # FAISS retrieval
│   │   ├── schemas/           # Pydantic models
│   │   └── services/          # Orchestration
│   ├── data/rag/              # RAG documents and index
│   ├── scripts/               # build_rag_index.py and others
│   ├── tests/                 # Pytest suite
│   ├── requirements.txt
│   └── .env.example
├── data/processed/            # Processed datasets
└── README.md
```

## 6. Local Setup (Windows PowerShell)

**1. Clone the repository**
```powershell
git clone <your-repo-url>
cd DataQuest
```

**2. Set up the backend**
```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `.env` as described in section 7.

**3. Pull the local model** (if `LLM_PROVIDER=local`)
```powershell
ollama pull qwen3:4b-instruct
```

**4. Build the RAG index**

Check that `backend/data/rag/documents.jsonl` exists, then run:
```powershell
python -m scripts.build_rag_index
```

**5. Start the backend**
```powershell
python -m uvicorn app.main:app --port 8001 --reload
```

**6. Set up and start the frontend** (new terminal, from the folder containing `DataQuest`)
```powershell
cd DataQuest\frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```
Open `http://localhost:3000`.

## 7. Environment Variables

### Backend (`backend/.env`)
| Variable | Required | Default / Example | Purpose |
|----------|----------|-------------------|---------|
| `BACKEND_CORS_ORIGINS` | No | `http://localhost:3000` | Allowed CORS origins |
| `LLM_PROVIDER` | Yes | `local` | `local`, `groq`, `huggingface` or `openrouter` |
| `LLM_MODEL` | If local | `qwen3:4b-instruct` | Ollama model name |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` | Ollama server URL |
| `GEMINI_API_KEY` | For Quick Doubts | `<your_gemini_key>` | Gemini access |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` | Gemini model |

### Frontend (`frontend/.env.local`)
| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `BACKEND_URL` | No | `http://127.0.0.1:8001` | Where Next.js forwards `/api` requests |

`NEXT_PUBLIC_API_URL` is used only if `BACKEND_URL` is not set. For production builds, set the URL before running `npm run build`.

Never commit real API keys.

## 8. API

- **GET `/api/health`**: Health check. Returns `{"status": "ok", "service": "goguide-backend", "version": "0.1.0"}`.
- **POST `/api/guide`**: Takes a `GuideRequest` (message and profile data) and returns a `GuideResponse`. Affordability needs `tuition_per_year` and `living_per_year` in the student profile. `expected_entry_salary` is monthly INR.
- **POST `/api/quick-doubts`**: Takes `{"message": "..."}` and returns `{"status": "AVAILABLE", "answer": "..."}`.

## 9. Testing
```powershell
cd backend
.\venv\Scripts\activate
python -m pytest
```

## 10. Privacy and Data Handling
- No user accounts or user database.
- With `LLM_PROVIDER=local`, guide requests are answered by a model on your machine.
- Quick Doubts sends your message to Google's Gemini API.
- Cloud LLM providers receive the data included in the guide prompt.
- Do not enter sensitive personal information.

## 11. Troubleshooting
- **`uvicorn` not found:** Activate the virtual environment first.
- **Port 8001 in use:** Start the backend on another port, set `BACKEND_URL` to match and restart the frontend.
- **`503 Service Unavailable`:** The LLM provider may have failed. Check `LLM_PROVIDER`, and for local use check that Ollama is running.
- **RAG index not found:** Run `python -m scripts.build_rag_index` and check that `backend/data/rag/index.faiss` exists.
- **Frontend cannot reach backend:** Check that the backend is running and `BACKEND_URL` points to it.

## 12. Project Status
- **Engines:** Skill gap, financial solver and pathway engine implemented, with the limitations above.
- **Backend API:** Working FastAPI service with FAISS retrieval.
- **Frontend:** Working questionnaire and chat connected to the backend.
- **Deployment:** Not yet deployed. Intended for Vercel (frontend) and Render (backend). A hosted backend cannot use Ollama on your own computer.