# Metabolic AI

Portfolio-ready agentic calorie tracking app built with Next.js, FastAPI, MongoDB Atlas, Firebase Auth, LangGraph, Pinecone, and Hugging Face.

## What It Does

- Firebase Google and email/password authentication
- AI onboarding with deterministic calorie, macro, fiber, burn, fasting, and timeline calculations
- Food logging with Qwen extraction, Pinecone alias retrieval, and AI calorie/macronutrient estimation
- Exercise logging with Qwen extraction, Pinecone retrieval, and AI-assisted burn estimates
- MongoDB persistence for profiles, entries, summaries, rewards, AI traces, and AI nutrition cache
- Recharts dashboard for intake, burn, deficit, weight, and rewards
- Config-ready deployment for Vercel and Railway

## Project Structure

```text
backend/
  app/
    ai/              LangGraph workflows
    api/             FastAPI routers
    core/            settings and Firebase Admin
    db/              MongoDB connection and indexes
    schemas/         Pydantic request/response schemas
    services/        Pinecone, Hugging Face, calculations
  tests/
frontend/
  app/               Next.js App Router pages
  components/        UI and dashboard components
  lib/               Firebase, auth context, API client, utilities
```

## Local Setup

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Then open `http://localhost:3000`.

## Required External Services

- MongoDB Atlas cluster
- Firebase Authentication project with Google and Email/Password enabled
- Firebase Admin service account credentials
- Pinecone serverless index named `nutrition-index`, dimension `768`, cosine metric
- Hugging Face token with access to `Qwen/Qwen2.5-3B-Instruct`, `Qwen/Qwen2.5-1.5B-Instruct`, and `BAAI/bge-base-en-v1.5`

## Security Notes

- The backend verifies Firebase ID tokens on every protected endpoint.
- User IDs are derived from verified Firebase tokens, never accepted from the client.
- Secrets are server-side only, except Firebase public web config.
- AI traces and nutrition cache are scoped in MongoDB by verified user ID where applicable.
- CORS must be restricted to localhost and the deployed Vercel domain.

## Deployment

### Railway Backend

1. Create a Railway project from the GitHub repo.
2. Set the backend service root directory to `backend`.
3. Railway will use `backend/Dockerfile` and `backend/railway.toml`.
4. Add all variables from `backend/.env.example`.
5. Set `ENVIRONMENT=production` and `DEBUG=false`.
6. Deploy and confirm `https://your-railway-domain/health` returns a healthy response.

Important backend variables:

```env
MONGODB_URI=
MONGODB_DB_NAME=calorie_tracker
FIREBASE_PROJECT_ID=
FIREBASE_CLIENT_EMAIL=
FIREBASE_PRIVATE_KEY=
PINECONE_API_KEY=
PINECONE_INDEX_NAME=nutrition-index
PINECONE_INDEX_DIMENSION=768
HUGGINGFACE_API_KEY=
HF_LLM_MODEL=Qwen/Qwen2.5-3B-Instruct
HF_LLM_FALLBACK_MODELS=Qwen/Qwen2.5-1.5B-Instruct,Qwen/Qwen2.5-7B-Instruct
HF_EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
HF_PROVIDER=auto
HF_TIMEOUT_SECONDS=25
CORS_ORIGINS=https://your-vercel-domain.vercel.app,http://localhost:3000
```

### Vercel Frontend

1. Import the same GitHub repo into Vercel.
2. Set the project root directory to `frontend`.
3. Use the default Next.js build command: `npm run build`.
4. Add all variables from `frontend/.env.local.example`.
5. Set `NEXT_PUBLIC_API_BASE_URL` to the Railway API URL ending in `/api`.
6. Add the Vercel domain to Firebase Authentication authorized domains.
7. Add the Vercel domain to Railway `CORS_ORIGINS` and redeploy the backend.

Frontend variables:

```env
NEXT_PUBLIC_API_BASE_URL=https://your-railway-domain.up.railway.app/api
NEXT_PUBLIC_FIREBASE_API_KEY=
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=
NEXT_PUBLIC_FIREBASE_PROJECT_ID=
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=
NEXT_PUBLIC_FIREBASE_APP_ID=
```

## Architecture

The frontend owns Firebase client authentication, protected routes, forms, dashboard tabs, charts, and user interactions. It sends the Firebase ID token to the backend with every protected API request.

The backend verifies Firebase tokens with Firebase Admin SDK and derives the user ID server-side. MongoDB Atlas stores profiles, entries, summaries, rewards, nutrition cache records, and AI traces. Pinecone stores semantic aliases for food and exercise names. Hugging Face hosts Qwen for parsing, nutrition estimation, exercise burn estimation, and explanations; BGE base provides 768-dimensional embeddings for Pinecone retrieval.

Food and exercise parsing follows this flow:

1. Qwen extracts structured fields from natural language.
2. BGE embeds the normalized query.
3. Pinecone retrieves semantic aliases.
4. Qwen estimates nutrition or exercise burn for the consumed/performed amount.
5. MongoDB caches nutrition results and stores AI traces.
6. Recalculate bypasses cache and calls the model again.

## API Summary

Public:

- `GET /health`

Protected endpoints require `Authorization: Bearer <Firebase ID token>`.

- `POST /api/auth/session`
- `GET /api/profile`
- `PUT /api/profile`
- `DELETE /api/profile`
- `POST /api/onboarding/plan`
- `POST /api/food/parse`
- `GET /api/food/entries`
- `POST /api/food/entries`
- `PUT /api/food/entries/{entry_id}`
- `DELETE /api/food/entries/{entry_id}`
- `POST /api/food/recalculate`
- `POST /api/exercise/parse`
- `GET /api/exercise/entries`
- `POST /api/exercise/entries`
- `PUT /api/exercise/entries/{entry_id}`
- `DELETE /api/exercise/entries/{entry_id}`
- `POST /api/exercise/recalculate`
- `GET /api/stats/summary`
- `GET /api/stats/history`
- `POST /api/stats/weight`
- `GET /api/rewards`

## Tests

```bash
npm run backend:test
npm run frontend:build
```
