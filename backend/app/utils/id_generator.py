"""UUID-based project ID generator."""
import uuid


def generate_project_id() -> str:
    """Generate a short, URL-safe unique project identifier."""
    return uuid.uuid4().hex
