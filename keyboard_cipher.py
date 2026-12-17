import string


class KeyboardCipher:
    """Full US ANSI printable keyboard lookup mapping characters to 2-digit codes (01..97)
    and back without external metadata.
    """

    CHARSET = (
        string.ascii_lowercase
        + string.ascii_uppercase
        + string.digits
        + string.punctuation
        + " \t\n"
    )

    def __init__(self) -> None:
        self.char_to_code = {ch: f"{idx + 1:02d}" for idx, ch in enumerate(self.CHARSET)}
        self.code_to_char = {code: ch for ch, code in self.char_to_code.items()}

    def text_to_digits(self, text: str) -> str:
        unknown = [ch for ch in text if ch not in self.char_to_code]
        if unknown:
            raise ValueError(f"Characters outside keyboard charset: {unknown!r}")
        return "".join(self.char_to_code[ch] for ch in text)

    def digits_to_text(self, digit_str: str) -> str:
        if len(digit_str) % 2 != 0:
            raise ValueError("Digit stream length must be even for 2-digit keyboard decoding.")
        chars = []
        for i in range(0, len(digit_str), 2):
            code = digit_str[i : i + 2]
            if code not in self.code_to_char:
                raise ValueError(f"Unknown keyboard code: {code}")
            chars.append(self.code_to_char[code])
        return "".join(chars)
