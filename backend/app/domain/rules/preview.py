def question_page_path(book_code: str, page_id: int) -> str:
    return f"resources/{book_code}/images/page_{page_id:04d}.jpg"
