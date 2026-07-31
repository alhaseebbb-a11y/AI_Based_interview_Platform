# Module 1: Project Initialization & Infrastructure

## Completed Scope

### 1.1 Backend Engine
- FastAPI application with Clean Architecture layers
- Async SQLAlchemy 2.0 session factory and Alembic bootstrap
- Pydantic Settings v2 configuration via `.env`
- Health endpoints:
  - `GET /`
  - `GET /api/health`
  - `GET /api/health/db`
- CORS middleware configured for frontend origin

### 1.2 Frontend Client
- Next.js App Router scaffold with Tailwind CSS
- Spatial UI dependencies installed:
  - `framer-motion`
  - `@react-three/fiber`
  - `@react-three/drei`
  - `three`
  - `zustand`
- Dark spatial theme aligned with UI/UX brief
- Dynamic 3D scene loader to avoid blocking SSR
- Placeholder routes:
  - `/`
  - `/recruiter`
  - `/interview/[jobId]`

### 1.3 Cloud Storage Configuration
- Domain port: `ObjectStorage`
- Implementations:
  - `S3ObjectStorage` with multipart streaming upload
  - `AzureBlobStorage` with block-blob streaming upload
- Factory selected by `STORAGE_PROVIDER`

## Clean Architecture Mapping

| Layer | Responsibility |
|-------|----------------|
| `domain` | Storage port, enums |
| `application` | Reserved for use cases in Module 2+ |
| `infrastructure` | Settings, DB session, storage adapters |
| `presentation` | FastAPI app, routers, dependencies |

## Tests Added

- Root endpoint smoke test
- Health endpoint smoke test
- CORS origin parsing test
- Storage factory tests for S3 and Azure providers

## Next Module

Module 2 will implement:
- SQLAlchemy ORM models from schema document
- Alembic migrations
- Pydantic request/response schemas
- Recruiter job CRUD endpoints

## Open Decisions Before Module 2

Confirm these before implementation proceeds:

1. Primary cloud provider for production (`s3` vs `azure`)
2. Primary LLM provider (`openai` vs `anthropic`)
3. Recruiter authentication scope in v1
4. Resume format support (`pdf` only vs `pdf + docx`)
5. Media upload transport (`websocket` vs repeated `POST`)
