import hashlib

def compute_sha256(text: str) -> str:
    """Computes the SHA256 content hash of the given text."""
    if not text:
        text = ""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def generate_diff_summary(old_text: str, new_text: str) -> str:
    """Generates a small diff summary between two body texts."""
    if old_text == new_text:
        return "No changes"
    
    # Check simple differences
    old_len = len(old_text.split())
    new_len = len(new_text.split())
    
    if old_len != new_len:
        diff_count = abs(old_len - new_len)
        direction = "added" if new_len > old_len else "removed"
        return f"Body text changed: {diff_count} words {direction}"
    
    return "Body text changed"
