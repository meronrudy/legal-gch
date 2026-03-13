function verify(code) {
  // Stub Coq verifier: simulates formal verification
  if (code.toLowerCase().includes('error')) {
    return 'Verification failed: error found in code';
  } else {
    return 'Verification successful';
  }
}

module.exports = { verify };