import math


def clamp_page_size(page_size: int, *, default: int, max_size: int) -> int:
    if page_size <= 0:
        return default
    return min(page_size, max_size)


def total_pages(total_items: int, page_size: int) -> int:
    if page_size <= 0 or total_items <= 0:
        return 0
    return math.ceil(total_items / page_size)


def offset(page: int, page_size: int) -> int:
    return max(page - 1, 0) * page_size
