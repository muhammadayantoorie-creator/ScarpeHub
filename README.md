<p align="center">
  <img src="https://img.shields.io/badge/ScrapeHub-Web%20Scraping%20Platform-0c87f2?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PHBhdGggZD0iTTEyIDJhMTAgMTAgMCAxIDAgMTAgMTBIMTIgVjJaIi8+PHBhdGggZD0iTTEyIDJ2MTBsMTAtLjFaIi8+PC9zdmc+" alt="ScrapeHub" />
</p>

<h1 align="center">🕷️ ScrapeHub</h1>

<p align="center">
  <strong>A production-grade, full-stack web scraping &amp; data analytics platform</strong><br/>
  <em>Built with React · FastAPI · BeautifulSoup4 · SQLAlchemy · Docker</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/React-18.3-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React" />
  <img src="https://img.shields.io/badge/Vite-5.2-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/Tests-47_Passed-22c55e?style=flat-square&logo=pytest&logoColor=white" alt="Tests" />
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" alt="License" />
</p>

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Docker Quickstart](#-docker-quickstart-recommended)
  - [Manual Installation](#-manual-installation)
- [Environment Variables](#-environment-variables)
- [API Reference](#-api-reference)
- [Testing](#-testing)
- [Usage Guide](#-usage-guide)
- [Project Structure](#-project-structure)
- [Security & Ethical Scraping](#-security--ethical-scraping)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🔍 Overview

**ScrapeHub** is a full-stack web scraping platform that empowers users to define, execute, monitor, and analyze web scraping jobs — all from a sleek, modern dashboard. It pairs a powerful Python scraping engine with a responsive React frontend, delivering a seamless experience from job creation to data export.

Whether you're gathering product listings, monitoring competitor pricing, or building research datasets, ScrapeHub provides the tools to do it **safely**, **efficiently**, and **ethically**.

---

## ✨ Key Features

| Category | Features |
|---|---|
| **🎯 Job Management** | Dynamic scraping jobs with CSS selectors, container selectors, pagination support, and configurable rate limiting |
| **📊 Real-Time Monitoring** | Live job status polling, progress tracking, and execution logs |
| **🔎 Data Exploration** | Full-text search, multi-column sorting, filtering, and paginated result views |
| **📈 Analytics Dashboard** | Interactive Chart.js visualizations for scraping performance and success metrics |
| **📤 Data Export** | One-click export to CSV and JSON with CSV injection sanitization |
| **🔐 Authentication** | JWT-based auth with bcrypt password hashing and protected routes |
| **🐳 Docker Ready** | Single-command deployment with Docker Compose (Nginx reverse proxy) |
| **🛡️ SSRF Protection** | DNS pre-flight validation blocking private IPs, loopback, and cloud metadata endpoints |
| **🤖 Robots.txt Compliance** | Automatic policy evaluation before scraping |
| **🧪 Tested** | 47 unit and integration tests covering auth, jobs, results, export, analytics, and scraper engine |

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        CLIENT BROWSER                            │
└──────────────────────┬───────────────────────────────────────────┘
                       │  HTTP / REST (JSON)
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│              FRONTEND  (React 18 + Vite + Tailwind CSS)          │
│                                                                  │
│   ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌──────────┐  │
│   │  Dashboard  │  │  Job CRUD  │  │  Results   │  │  Auth    │  │
│   │  Analytics  │  │  Create/   │  │  Search /  │  │  Login / │  │
│   │  Charts     │  │  Monitor   │  │  Export    │  │  Register│  │
│   └────────────┘  └────────────┘  └────────────┘  └──────────┘  │
│        Axios HTTP Client  ·  React Router  ·  Context API        │
└──────────────────────┬───────────────────────────────────────────┘
                       │  REST API  (/api/*)
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│              BACKEND  (Python 3.11 + FastAPI)                    │
│                                                                  │
│   ┌─────────────────────────────────────────────────────────┐    │
│   │  API Layer:  Auth · Jobs · Results · Export · Analytics  │    │
│   └──────────────────────┬──────────────────────────────────┘    │
│                          │                                       │
│   ┌──────────────┐  ┌────┴───────────┐  ┌───────────────────┐   │
│   │  Auth Layer  │  │  Scraper       │  │  Data Processing  │   │
│   │  JWT + bcrypt│  │  Engine        │  │  Pandas Export    │   │
│   └──────────────┘  │  BS4 + SSRF   │  └───────────────────┘   │
│                     │  Protection    │                           │
│                     └────────────────┘                           │
│        SQLAlchemy ORM  ·  Pydantic Validation  ·  CORS          │
└──────────────────────┬───────────────────────────────────────────┘
                       │
                       ▼
              ┌─────────────────┐
              │    Database     │
              │  SQLite / PgSQL │
              └─────────────────┘
```

---

## 🛠️ Tech Stack

### Backend
| Technology | Purpose |
|---|---|
| **[FastAPI](https://fastapi.tiangolo.com/)** | High-performance async web framework |
| **[SQLAlchemy 2.0](https://www.sqlalchemy.org/)** | ORM & database abstraction |
| **[Pydantic v2](https://docs.pydantic.dev/)** | Request/response validation |
| **[BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/)** | HTML parsing & data extraction |
| **[Requests](https://requests.readthedocs.io/)** | HTTP client with retry & backoff |
| **[Pandas](https://pandas.pydata.org/)** | Data processing & CSV/JSON export |
| **[python-jose](https://github.com/mpdavis/python-jose)** | JWT token generation & verification |
| **[Passlib + bcrypt](https://passlib.readthedocs.io/)** | Secure password hashing |

### Frontend
| Technology | Purpose |
|---|---|
| **[React 18](https://react.dev/)** | Component-based UI framework |
| **[Vite 5](https://vitejs.dev/)** | Lightning-fast dev server & bundler |
| **[Tailwind CSS 3](https://tailwindcss.com/)** | Utility-first CSS framework |
| **[Chart.js](https://www.chartjs.org/)** + react-chartjs-2 | Interactive analytics charts |
| **[Lucide React](https://lucide.dev/)** | Modern icon library |
| **[Axios](https://axios-http.com/)** | HTTP client for API communication |
| **[React Router v6](https://reactrouter.com/)** | Client-side routing |

### Infrastructure
| Technology | Purpose |
|---|---|
| **Docker + Compose** | Containerized deployment |
| **Nginx** | SPA serving & reverse proxy |
| **Multi-stage Builds** | Optimized production images |

---

## 🚀 Getting Started

### Prerequisites

| Tool | Required Version |
|---|---|
| **Node.js** | ≥ 18.x |
| **npm** | ≥ 9.x |
| **Python** | ≥ 3.11 |
| **Docker & Compose** | ≥ 24.x *(optional — for containerized deployment)* |

---

### 🐳 Docker Quickstart (Recommended)

The fastest way to run ScrapeHub. One command builds and launches the entire stack:

```bash
# Clone the repository
git clone https://github.com/muhammadayantoorie-creator/ScarpeHub.git
cd ScarpeHub

# Build and start all services
docker compose up --build
```

Once running, access:

| Service | URL |
|---|---|
| 🌐 **Frontend App** | [http://localhost](http://localhost) |
| ⚡ **Backend API** | [http://localhost:8000](http://localhost:8000) |
| 📖 **Swagger Docs** | [http://localhost:8000/docs](http://localhost:8000/docs) |
| 📘 **ReDoc** | [http://localhost:8000/redoc](http://localhost:8000/redoc) |

```bash
# Run in background
docker compose up -d

# View logs
docker compose logs -f

# Stop all services
docker compose down
```

---

### 💻 Manual Installation

#### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv

# Windows PowerShell
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings (see Environment Variables below)

# Start the development server
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend Setup

```bash
cd frontend

# Install Node.js dependencies
npm install

# Configure environment
cp .env.example .env
# Ensure VITE_API_BASE_URL points to your backend

# Start the Vite dev server
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## ⚙️ Environment Variables

### Backend — `backend/.env`

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | JWT signing secret (change in production!) | `dev_secret_key_scrapehub_2026_local` |
| `ALGORITHM` | JWT hashing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token TTL in minutes | `30` |
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///./database/scrapehub.db` |
| `ALLOWED_ORIGINS` | CORS allowed origins (comma-separated) | `http://localhost:5173,http://localhost:80` |
| `MAX_PAGES` | Maximum pages per scraping job | `10` |
| `REQUEST_DELAY` | Delay between requests in seconds | `1.0` |

### Frontend — `frontend/.env`

| Variable | Description | Default |
|---|---|---|
| `VITE_API_BASE_URL` | FastAPI backend URL | `http://localhost:8000` |

---

## 📖 API Reference

ScrapeHub auto-generates interactive API documentation via FastAPI:

- **Swagger UI** → [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc** → [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Core Endpoints

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| `POST` | `/api/auth/register` | Create a new user account | ❌ |
| `POST` | `/api/auth/login` | Authenticate & receive JWT token | ❌ |
| `GET` | `/api/users/me` | Get current user profile | ✅ |
| `POST` | `/api/jobs/` | Create a new scraping job | ✅ |
| `GET` | `/api/jobs/` | List all user's scraping jobs | ✅ |
| `GET` | `/api/jobs/{id}` | Get job details & status | ✅ |
| `DELETE` | `/api/jobs/{id}` | Delete a scraping job | ✅ |
| `GET` | `/api/jobs/{id}/results` | Get paginated scraped results | ✅ |
| `GET` | `/api/export/{id}/csv` | Export results as CSV | ✅ |
| `GET` | `/api/export/{id}/json` | Export results as JSON | ✅ |
| `GET` | `/api/analytics/summary` | Get scraping analytics summary | ✅ |
| `GET` | `/api/health` | Health check | ❌ |

---

## 🧪 Testing

ScrapeHub includes **47 unit and integration tests** covering all critical paths:

```bash
# From the project root (with backend venv activated)
cd backend
python -m pytest ..\tests\backend\ -v
```

### Test Coverage

| Test Suite | Scope |
|---|---|
| `test_auth.py` | User registration, login, JWT validation |
| `test_database.py` | ORM models, CRUD operations, session management |
| `test_job_routes.py` | Job creation, listing, status, deletion |
| `test_results_routes.py` | Result retrieval, pagination, search |
| `test_export.py` | CSV/JSON export, CSV injection sanitization |
| `test_export_analytics.py` | Analytics aggregation & summary endpoints |
| `test_scraper.py` | URL validation, SSRF blocking, HTML parsing, robots.txt |

---

## 📋 Usage Guide

### 1️⃣ Create an Account
Register at `/register` with your email and password.

### 2️⃣ Log In
Authenticate at `/login` to receive your JWT session token.

### 3️⃣ Create a Scraping Job
Navigate to `/jobs/create` and configure:
- **Target URL** — The webpage to scrape (e.g., `https://example.com/products`)
- **Field Extraction Rules** — Define CSS selectors for each data field:
  - Field Name: `Product Name` → Selector: `h2.product-title`
  - Field Name: `Price` → Selector: `span.price`
  - Field Name: `Image` → Selector: `img.product-img` (attribute: `src`)
- **Container Selector** *(optional)* — CSS selector wrapping each item (e.g., `.product-card`)
- **Pagination Selector** *(optional)* — CSS selector for the "Next" link
- **Max Pages** — Limit on pages to crawl
- **Request Delay** — Seconds between requests (be respectful!)

### 4️⃣ Monitor Execution
Track real-time job progress at `/jobs/:id` with automatic status polling.

### 5️⃣ Explore Results
Browse scraped data at `/jobs/:id/results` with:
- 🔍 Full-text search across all fields
- ⬆️⬇️ Multi-column sorting
- 📄 Paginated data table

### 6️⃣ Export Data
Download your data as **CSV** or **JSON** with a single click.

### 7️⃣ View Analytics
Monitor overall scraping performance on the **Dashboard** with interactive charts.

---

## 📁 Project Structure

```
ScrapeHub/
│
├── frontend/                        # React + Vite + Tailwind CSS
│   ├── src/
│   │   ├── components/
│   │   │   ├── analytics/           # Chart.js analytics widgets
│   │   │   ├── auth/                # Login & registration forms
│   │   │   ├── common/              # Shared UI (Navbar, Button, Modal, Card)
│   │   │   ├── dashboard/           # Dashboard-specific components
│   │   │   ├── jobs/                # Job management components
│   │   │   └── results/             # Results table & export UI
│   │   ├── pages/                   # Route page views
│   │   │   ├── Dashboard.jsx        #   ├── Analytics dashboard
│   │   │   ├── CreateJob.jsx        #   ├── Job creation wizard
│   │   │   ├── JobsList.jsx         #   ├── All jobs listing
│   │   │   ├── JobDetail.jsx        #   ├── Job monitoring & status
│   │   │   ├── JobResults.jsx       #   ├── Results explorer & export
│   │   │   ├── Login.jsx            #   ├── Authentication
│   │   │   ├── Register.jsx         #   ├── User registration
│   │   │   └── Profile.jsx          #   └── User profile
│   │   ├── context/                 # React Context (Auth state)
│   │   ├── hooks/                   # Custom React hooks
│   │   ├── services/                # Axios API client layer
│   │   ├── styles/                  # Additional stylesheets
│   │   └── utils/                   # Helper utilities
│   ├── index.html
│   ├── tailwind.config.js
│   ├── vite.config.js
│   └── package.json
│
├── backend/                         # Python FastAPI Application
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── auth.py          #   ├── Registration & login
│   │   │   │   ├── jobs.py          #   ├── CRUD + execution
│   │   │   │   ├── results.py       #   ├── Paginated results
│   │   │   │   ├── export.py        #   ├── CSV & JSON export
│   │   │   │   ├── analytics.py     #   ├── Aggregated metrics
│   │   │   │   ├── users.py         #   ├── User profile
│   │   │   │   └── health.py        #   └── Health check
│   │   │   ├── deps.py              # Dependency injection
│   │   │   └── router.py            # Router aggregation
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic settings
│   │   │   ├── database.py          # SQLAlchemy engine & session
│   │   │   ├── security.py          # JWT & password hashing
│   │   │   └── exceptions.py        # Custom exception handlers
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   ├── schemas/                 # Pydantic request/response schemas
│   │   ├── crud/                    # Database query operations
│   │   ├── services/                # Background job workers
│   │   └── utils/                   # Server-side utilities
│   ├── main.py                      # Uvicorn entrypoint
│   └── requirements.txt
│
├── scraper/                         # Standalone Scraper Engine
│   ├── engine.py                    # BS4 engine + SSRF + robots.txt
│   └── models.py                    # Scraper config schemas
│
├── database/                        # Database initialization
│   └── init_db.py                   # Schema creation script
│
├── tests/                           # Test suites
│   └── backend/
│       ├── test_auth.py
│       ├── test_database.py
│       ├── test_job_routes.py
│       ├── test_results_routes.py
│       ├── test_export.py
│       ├── test_export_analytics.py
│       └── test_scraper.py
│
├── docker/                          # Docker infrastructure
│   ├── Dockerfile.backend           # Python 3.11-slim image
│   ├── Dockerfile.frontend          # Multi-stage Node → Nginx build
│   └── nginx.conf                   # SPA routing & reverse proxy
│
├── docker-compose.yml               # Full stack orchestration
├── .dockerignore
├── .gitignore
└── README.md
```

---

## 🛡️ Security & Ethical Scraping

ScrapeHub is engineered with a **security-first** approach and strict ethical standards:

### SSRF Prevention
- **DNS Pre-flight Resolution** — All target URLs undergo DNS resolution before any HTTP request
- **Blocked Networks** — Loopback (`127.0.0.0/8`), RFC 1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), link-local (`169.254.0.0/16`), and cloud metadata APIs are blocked
- **Scheme Validation** — Only `http://` and `https://` schemes are permitted; `file://`, `ftp://`, `gopher://` etc. are rejected
- **Hostname Blocklist** — `localhost`, `loopback`, and `metadata.google.internal` are explicitly denied

### Data Security
- **CSV Injection Sanitization** — Formula trigger characters (`=`, `+`, `-`, `@`) are escaped during CSV export
- **JWT Authentication** — Stateless token-based auth with configurable expiration
- **bcrypt Password Hashing** — Industry-standard password storage with salt rounds
- **CORS Configuration** — Strict origin whitelisting

### Ethical Compliance
- **Robots.txt Evaluation** — Automatic policy checks before initiating requests
- **Configurable Rate Limiting** — Adjustable delays between requests to respect server load
- **Request Timeouts** — Hard 15-second timeout prevents resource exhaustion
- **No CAPTCHA Bypass** — Operates strictly within legal and ethical boundaries
- **Retry Backoff** — Exponential backoff on transient failures (429, 5xx)

---

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

Please ensure all tests pass before submitting:

```bash
cd backend
python -m pytest ..\tests\backend\ -v
```

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  <sub>Built with ❤️ by <a href="https://github.com/muhammadayantoorie-creator">Muhammad Ayan Toorie</a></sub>
</p>
