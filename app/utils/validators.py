def normalize_name(value: str, *, min_length: int, field_name: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} is required")
    if len(normalized) < min_length:
        raise ValueError(f"{field_name} must be at least {min_length} characters long")
    return normalized

