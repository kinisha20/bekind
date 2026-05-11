Replace your current **Running Locally** section with the version below. I have structured it to include the backend setup, environment variables, and Docker instructions to ensure the project runs fully on any machine.

---

## Installation and Setup

### Prerequisites

* Python 3.11+
* Node.js 18+
* PostgreSQL (if running without Docker)

### 1. Backend Setup (FastAPI)

Navigate to the backend directory and set up the Python environment:

```bash
# Navigate to backend
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows: venv\Scripts\activate
# On macOS/Linux: source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the FastAPI server
uvicorn main:app --reload
# → http://localhost:8000

```

### 2. Frontend Setup (Next.js)

Open a new terminal and set up the React interface:

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Start the development server
npm run dev
# → http://localhost:3000

```

### 3. Environment Variables

To ensure the frontend communicates with the backend and database, create a `.env` file in both the `frontend` and `backend` directories.

**Frontend (.env.local):**

```text
NEXT_PUBLIC_API_URL=http://localhost:8000

```

**Backend (.env):**

```text
DATABASE_URL=postgresql://user:password@localhost:5432/bekind_db
SECRET_KEY=your_secret_key_here

```

---

## Quick Start with Docker

If you have Docker installed, you can launch the entire stack (Frontend, Backend, and PostgreSQL) with a single command from the root directory:

```bash
docker-compose up --build

```

This will automatically configure the networking between services and initialize the database.

---

## Deployment Configuration

The repository includes a `render.yaml` blueprint for automated deployment on Render.

* **Backend:** Deploys as a Web Service using Python 3.11.
* **Database:** Managed PostgreSQL instance.
* **Frontend:** Optimized for Vercel or Render Static Sites.

Ensure that `ALLOWED_ORIGINS` in your FastAPI `CORSMiddleware` is updated with your production domain to prevent CORS errors.

---

