def format_cents(cents: int) -> str:
    """Format integer cents as a string with a minus sign for negatives,
    comma thousands separators in the whole part, a dot, and exactly two
    decimal digits."""
    cents = int(cents)
    sign = "-" if cents < 0 else ""
    magnitude = -cents if cents < 0 else cents
    whole, frac = divmod(magnitude, 100)
    return f"{sign}{whole:,}.{frac:02d}"
