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
        text book_code PK
        text name
        timestamptz created_at
    }

    EXAM {
        text exam_code PK
        text book_code FK
        text name
        int duration_seconds
        jsonb questions
        jsonb paragraphs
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
| book_code  | text        | PK — e.g. `ets_2026`      |
| name       | text        | NOT NULL                  |
| created_at | timestamptz | NOT NULL, DEFAULT now()   |

### exam

| Column           | Type        | Constraints                                    |
|------------------|-------------|--------------------------------------------------|
| exam_code        | text        | PK — e.g. `ets_2026_01`                           |
| book_code        | text        | NOT NULL, FK -> book.book_code                    |
| name             | text        | NOT NULL                                          |
| duration_seconds | int         | NOT NULL — time to do exam, in seconds            |
| questions        | jsonb       | NOT NULL — array of question objects, see below   |
| paragraphs       | jsonb       | NOT NULL, DEFAULT `[]` — array of paragraph objects, see below |
| total_questions  | int         | NOT NULL                                          |
| total_score      | float       | NOT NULL                                          |
| created_at       | timestamptz | NOT NULL, DEFAULT now()                           |
| updated_at       | timestamptz | NOT NULL, DEFAULT now()                           |

`questions` (jsonb) — array of:

| Field          | Type            | Notes                                    |
|----------------|-----------------|--------------------------------------------|
| id             | int             | question id                                |
| part           | int             | TOEIC part number, e.g. 5, 6, 7            |
| question       | text            | the question prompt                        |
| options        | dict[str, str]  | choice key -> choice text, e.g. `{"A": "..."}` |
| correct_answer | str             | key into `options`                         |
| page           | int             | source page number                         |
| explaination   | text            | explanation for the correct answer         |
| paragraph_id   | int \| null     | links to a `paragraphs[]` entry with the same `part` — null for standalone questions (e.g. Part 5) |

`paragraphs` (jsonb) — array of, one entry per shared reading passage (Part 6/7), stored once
instead of duplicating the passage text on every question that shares it:

| Field                | Type            | Notes                                    |
|----------------------|-----------------|--------------------------------------------|
| paragraph_id         | int             | unique within `part`, not globally unique across the exam — always pair with `part` when joining to a question |
| part                 | int             | TOEIC part number                          |
| paragraph            | text (markdown) | the shared passage text                    |
| related_question_ids | list[int]       | question ids this passage answers          |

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
