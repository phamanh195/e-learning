# Database Definitions

## ERD

```mermaid
erDiagram
    BOOK ||--o{ EXAM : contains
    BOOK ||--o{ EXAM_ATTEMPT : "attempted from"
    EXAM ||--o{ EXAM_ATTEMPT : "attempted as"
    USER ||--o{ EXAM_ATTEMPT : attempts

    USER {
        bigserial id PK
        text username
        text hashed_password
        timestamptz created_at
    }

    BOOK {
        bigserial id PK
        text book_code
        text name
        timestamptz created_at
    }

    EXAM {
        bigserial id PK
        text exam_code
        text code FK
        text name
        int duration_seconds
        jsonb questions
        int total_questions
        float total_score
        timestamptz created_at
        timestamptz updated_at
    }

    EXAM_ATTEMPT {
        bigserial id PK
        text book_code FK
        text exam_code FK
        timestamptz attempted_at
        timestamptz completed_at
        jsonb answers
        int total_corrections
        float score
    }
```

## Tables

### user

| Column           | Type        | Constraints              |
|------------------|-------------|---------------------------|
| id               | bigserial   | PK                        |
| username         | text        | NOT NULL, UNIQUE          |
| hashed_password  | text        | NOT NULL                  |
| created_at       | timestamptz | NOT NULL, DEFAULT now()   |

### book

| Column     | Type        | Constraints              |
|------------|-------------|---------------------------|
| id         | bigserial   | PK                        |
| book_code  | text        | NOT NULL, UNIQUE — e.g. `ets_2026` |
| name       | text        | NOT NULL                  |
| created_at | timestamptz | NOT NULL, DEFAULT now()   |

### exam

| Column           | Type        | Constraints                                    |
|------------------|-------------|--------------------------------------------------|
| id               | bigserial   | PK                                                |
| exam_code        | text        | NOT NULL, UNIQUE — e.g. `ets_2026_01`             |
| code             | text        | NOT NULL, FK -> book.book_code                    |
| name             | text        | NOT NULL                                          |
| duration_seconds | int         | NOT NULL — time to do exam, in seconds            |
| questions        | jsonb       | NOT NULL — array of question objects, see below   |
| total_questions  | int         | NOT NULL                                          |
| total_score      | float       | NOT NULL                                          |
| created_at       | timestamptz | NOT NULL, DEFAULT now()                           |
| updated_at       | timestamptz | NOT NULL, DEFAULT now()                           |

`questions` (jsonb) — array of:

| Field          | Type            | Notes                                    |
|----------------|-----------------|--------------------------------------------|
| id             | int             | question id                                |
| part           | int             | TOEIC part number, e.g. 5, 6, 7            |
| passage        | text            | passage/reading content (may be empty)     |
| question       | text            | the question prompt                        |
| options        | dict[str, str]  | choice key -> choice text, e.g. `{"A": "..."}` |
| correct_answer | str             | key into `options`                         |
| page           | int             | source page number                         |
| explaination   | text            | explanation for the correct answer         |

### exam_attempt

| Column             | Type        | Constraints                                   |
|--------------------|-------------|--------------------------------------------------|
| id                 | bigserial   | PK                                                |
| book_code          | text        | NOT NULL, FK -> book.book_code                    |
| exam_code          | text        | NOT NULL, FK -> exam.exam_code                    |
| attempted_at       | timestamptz | NOT NULL — when the attempt started               |
| completed_at       | timestamptz | NULL — when the attempt was submitted             |
| answers            | jsonb       | NOT NULL — dict of question id -> answer, see below |
| total_corrections  | int         | NOT NULL — number of correct answers              |
| score              | float       | NOT NULL                                          |

`answers` (jsonb) — dict[str, str], question id -> selected answer key:

```jsonc
{
  "1": "A",
  "2": "C",
  "3": "B"
}
```
