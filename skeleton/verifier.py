def verify(code: str) -> str:
    """Stub Coq verifier: simulates formal verification."""
    if "error" in code.lower():
        return "Verification failed: error found in code"
    else:
        return "Verification successful"