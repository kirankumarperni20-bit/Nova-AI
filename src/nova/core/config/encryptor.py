import base64
import sys

# Flag determining if native Windows DPAPI is active
_HAS_DPAPI = False
try:
    import win32crypt
    _HAS_DPAPI = True
except ImportError:
    # Fail gracefully on non-Windows dev systems
    print(
        "[Security Context Warning] Windows win32crypt (pywin32) not available. "
        "Sensitive keys will be encoded using base64 fallback (Insecure).",
        file=sys.stderr
    )

class DPAPICryptor:
    """
    Encrypts and decrypts strings using Windows Data Protection API (DPAPI).
    Uses base64 encoding as a cross-platform fallback for development and testing.
    """

    @staticmethod
    def encrypt(plaintext: str) -> str:
        """
        Encrypt a string value.

        Args:
            plaintext: Raw secret string.

        Returns:
            A base64 encoded encrypted string.
        """
        if not plaintext:
            return ""

        data_bytes = plaintext.encode("utf-8")

        if _HAS_DPAPI:
            try:
                # Windows crypt protect call
                ciphertext_bytes = win32crypt.CryptProtectData(
                    data_bytes, "NOVA Data", None, None, None, 0
                )
                return base64.b64encode(ciphertext_bytes).decode("utf-8")
            except Exception as e:
                # Fall back to base64 encoding if call fails
                print(f"[Crypto Error] Windows DPAPI protection call failed: {e}", file=sys.stderr)

        # Insecure base64 fallback for cross-platform/errors
        fallback_bytes = base64.b64encode(data_bytes)
        return f"fallback:{fallback_bytes.decode('utf-8')}"

    @staticmethod
    def decrypt(ciphertext_base64: str) -> str:
        """
        Decrypt a base64 encoded string value.

        Args:
            ciphertext_base64: Encrypted base64 representation.

        Returns:
            The decrypted raw plaintext string.
        """
        if not ciphertext_base64:
            return ""

        if ciphertext_base64.startswith("fallback:"):
            # Process fallback base64
            encoded_val = ciphertext_base64.split(":", 1)[1]
            return base64.b64decode(encoded_val.encode("utf-8")).decode("utf-8")

        try:
            ciphertext_bytes = base64.b64decode(ciphertext_base64.encode("utf-8"))
        except Exception:
            # If ciphertext is corrupt, return as-is
            return ciphertext_base64

        if _HAS_DPAPI:
            try:
                # Windows crypt unprotect call
                _, decrypted_bytes = win32crypt.CryptUnprotectData(
                    ciphertext_bytes, None, None, None, 0
                )
                return decrypted_bytes.decode("utf-8")
            except Exception as e:
                print(f"[Crypto Error] Windows DPAPI unprotect call failed: {e}", file=sys.stderr)

        # Fallback decryption if pywin32 failed but data has no fallback prefix
        try:
            return base64.b64decode(ciphertext_base64.encode("utf-8")).decode("utf-8")
        except Exception:
            return ciphertext_base64
