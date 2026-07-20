# System Architecture

The system follows a layered architecture: each layer only talks to the layer directly below it,
so responsibilities stay separated and each layer can be changed or tested independently.

## Layers

- **Presentation** — Client (React frontend). Renders screens, collects user input, calls the
  business layer's APIs. No direct database access.
- **Business Domain** — application services holding the business logic:
  - `exam_service` — exam listing, exam content, scoring rules
  - `attempt_service` — starting/submitting attempts, attempt history
  - `auth_service` — login, session/token issuance, auth checks
- **Data Access** — repositories that isolate persistence details from the business layer:
  - `exam_repository`
  - `user_repository`
  - `attempt_repository`
- **Utils** — cross-cutting helpers used by any layer above, e.g. `file_storage` for reading/writing
  files (exam assets, uploads).
- **Infrastructure** — the actual storage systems: **PostgreSQL** (relational data) and **local
  storage** (files on disk).

## Diagram

```mermaid
flowchart TB
    subgraph Presentation["Presentation Layer"]
        Client["Client (React)"]
    end

    subgraph Business["Business Domain Layer"]
        ExamSvc["exam_service"]
        AttemptSvc["attempt_service"]
        AuthSvc["auth_service"]
    end

    subgraph DataAccess["Data Access Layer"]
        ExamRepo["exam_repository"]
        UserRepo["user_repository"]
        AttemptRepo["attempt_repository"]
    end

    subgraph Utils["Utils"]
        FileStorage["file_storage"]
    end

    subgraph Infra["Infrastructure"]
        DB[("PostgreSQL")]
        Disk[("Local Storage")]
    end

    Client --> ExamSvc
    Client --> AttemptSvc
    Client --> AuthSvc

    ExamSvc --> ExamRepo
    ExamSvc --> FileStorage
    AttemptSvc --> AttemptRepo
    AttemptSvc --> ExamRepo
    AuthSvc --> UserRepo

    ExamRepo --> DB
    UserRepo --> DB
    AttemptRepo --> DB
    FileStorage --> Disk
```

## Layer rules

- Presentation depends only on the business services' APIs (never calls repositories or the
  database directly).
- Business services depend only on repositories and utils, not on each other's repositories
  directly — e.g. `attempt_service` reads exam data through `exam_repository`/`exam_service`,
  not by querying exam tables itself.
- Repositories are the only layer that issues SQL/queries against PostgreSQL.
- `file_storage` is the only path to local storage; services never touch the filesystem directly.
