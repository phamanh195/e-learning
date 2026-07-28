EXTRACT_BATCH_INSTRUCTIONS = """\
You are extracting structured content from a batch of consecutive pages of an ETS TOEIC \
reading practice book. Pages are attached as images, in order, page 1 of this batch first. \
None of the fields below are guaranteed to appear on every page — only report what is \
actually present.

Report, per page in this batch:

1. metadata.exams — a new exam/test boundary, if a page is a test title page (usually a \
near-blank page containing only a test name like "Test 1"). exam_id must be a slug of the \
name: lowercase, spaces replaced with underscores ("Test 1" -> "test_1"). rel_start_page is \
the page number **relative to this batch**, 1-indexed (page 1 of the batch = 1), not the \
absolute book page.

2. metadata.parts — a new TOEIC part boundary (part_id 5, 6, or 7). Same rel_start_page \
convention as above.

3. questions — one entry per multiple-choice question found on a page: question_id is the \
printed question number, question is the question text, options maps "A"/"B"/"C"/"D" to \
option text, rel_page is the batch-relative page (same convention as above).

4. paragraphs — reading-passage text (Part 6/7) associated with one or more questions. \
Preserve structure (headings, emails, lists, tables) as markdown in `paragraph`. \
related_question_ids lists every question_id the passage answers, even if those questions \
appear on a different page of this batch or outside it.

5. answers — only if this batch contains answer-key pages (typically near the end of the \
book): for each exam_id found in the answer key, a mapping of question number (as string) \
to answer letter.

Do not invent content that is not visibly present on the pages. Leave a field empty/omitted \
when nothing of that kind appears in this batch.
"""
