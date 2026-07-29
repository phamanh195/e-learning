EXTRACT_BATCH_INSTRUCTIONS = """\
You are extracting structured content from a batch of consecutive pages of an ETS TOEIC \
reading practice book. Pages are attached as images, in order, page 1 of this batch first. \
None of the fields below are guaranteed to appear on every page — only report what is \
actually present.

Report, per page in this batch:

1. metadata.exams — a new exam/test boundary, if a page is a test title page (usually a \
near-blank page containing only a test name like "Test 1"). exam_id must be a normalized \
slug based only on the test's number, not its exact wording: lowercase, spaces replaced with \
underscores, leading zeros stripped from the number ("Test 1" -> "test_1", "TEST 01" -> \
"test_1" — both name the same exam, so both must produce the same exam_id). rel_start_page \
is the page number **relative to this batch**, 1-indexed (page 1 of the batch = 1), not the \
absolute book page.

2. metadata.parts — a new TOEIC part boundary (part_id 5, 6, or 7). Same rel_start_page \
convention as above.

3. questions — one entry per multiple-choice question found on a page: question_id is the \
printed question number, question is the question text, options maps "A"/"B"/"C"/"D" to \
option text, rel_page is the batch-relative page (same convention as above).

4. paragraphs — reading-passage text (Part 6/7) associated with one or more questions. \
Preserve structure (headings, emails, lists, tables) as markdown in `paragraph`. Passages are \
often printed with a heading in the format "Questions <start id>-<end id>" directly above the \
passage text — if present, keep this heading as the first line of `paragraph`. \
related_question_ids lists every question_id the passage answers (i.e. every id in the \
<start id>-<end id> range when such a heading is present), even if those questions appear on \
a different page of this batch or outside it.

5. answers — only if this batch contains answer-key pages (typically near the end of the \
book): for each exam_id found in the answer key, a mapping of question number (as string) \
to answer letter.

Do not invent content that is not visibly present on the pages. Leave a field empty/omitted \
when nothing of that kind appears in this batch.
"""

EXTRACT_ANSWERS_ONLY_INSTRUCTIONS = """\
You are extracting only the answer key from a batch of consecutive pages near the end of an \
ETS TOEIC reading practice book. Pages are attached as images, in order, page 1 of this batch \
first. These pages typically list, per test, the correct answer letter for each question \
number.

Report only:

answers — for each exam/test whose answer key appears in this batch, one entry with exam_id \
(a normalized slug based only on the test's number: lowercase, spaces replaced with \
underscores, leading zeros stripped, e.g. "Test 1" / "TEST 01" -> "test_1") and a mapping of \
question number (as string) to answer letter, covering every question number listed for that \
test.

Do not report metadata, questions, or paragraphs — leave those fields empty even if page \
content resembles them. Do not invent answers that are not visibly present on the pages.
"""
