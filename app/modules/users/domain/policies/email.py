def normalize_email(email: str) -> str:
    """Forma única con la que se guarda y se busca el correo de un usuario."""
    return email.strip().lower()
