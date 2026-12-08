from crypto_trading.security import redact_secrets, validate_input, add_dp_noise, encrypt_stub, decrypt_stub
import pandas as pd
import numpy as np

def test_redact():
    text = "api_key=sk-abc123def456ghi789jkl012 and 0x1234567890abcdef1234567890abcdef12345678"
    redacted = redact_secrets(text)
    assert "sk-" not in redacted
    assert "0x" not in redacted or "REDACTED" in redacted

def test_validate():
    df = pd.DataFrame({"close": [1,2,3]*10, "high": [1.1]*30, "low": [0.9]*30, "volume": [100]*30})
    assert validate_input(df)
    assert not validate_input(pd.DataFrame({"close": [1]}))

def test_dp_and_encrypt():
    noisy = add_dp_noise(10.0, epsilon=0.5)
    assert abs(noisy - 10) < 20  # reasonable noise
    enc = encrypt_stub("secret")
    dec = decrypt_stub(enc)
    assert dec == "secret"
