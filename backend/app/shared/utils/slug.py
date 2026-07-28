def slugify(name: str) -> str:
    return name.strip().lower().replace(" ", "_")
