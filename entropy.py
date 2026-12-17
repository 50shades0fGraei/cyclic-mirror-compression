"""Adaptive arithmetic coding for PIN packet fields.

Roots are coded with a context of (track, previous root); bitmaps with
a context of the previous bit. Frequencies adapt as symbols are coded,
so no frequency table is stored.
"""

from typing import Dict, List, Tuple

_TOP = 1 << 32
_HALF = _TOP >> 1
_QUARTER = _TOP >> 2
_MASK = _TOP - 1
_MAX_FREQ = 1 << 14


class _Model:
    def __init__(self, alphabet_size: int) -> None:
        self.freq = [1] * alphabet_size
        self.total = alphabet_size

    def update(self, symbol: int) -> None:
        self.freq[symbol] += 1
        self.total += 1
        if self.total >= _MAX_FREQ:
            self.freq = [(f + 1) // 2 for f in self.freq]
            self.total = sum(self.freq)


class ArithmeticEncoder:
    def __init__(self) -> None:
        self.low = 0
        self.high = _MASK
        self.pending = 0
        self.out = bytearray()
        self._bit_buffer = 0
        self._bit_count = 0

    def _emit_bit(self, bit: int) -> None:
        self._bit_buffer = (self._bit_buffer << 1) | bit
        self._bit_count += 1
        if self._bit_count == 8:
            self.out.append(self._bit_buffer)
            self._bit_buffer = 0
            self._bit_count = 0

    def _emit_with_pending(self, bit: int) -> None:
        self._emit_bit(bit)
        for _ in range(self.pending):
            self._emit_bit(bit ^ 1)
        self.pending = 0

    def encode(self, model: _Model, symbol: int) -> None:
        span = self.high - self.low + 1
        cum_low = sum(model.freq[:symbol])
        cum_high = cum_low + model.freq[symbol]
        self.high = self.low + (span * cum_high) // model.total - 1
        self.low = self.low + (span * cum_low) // model.total
        model.update(symbol)
        while True:
            if self.high < _HALF:
                self._emit_with_pending(0)
            elif self.low >= _HALF:
                self._emit_with_pending(1)
                self.low -= _HALF
                self.high -= _HALF
            elif self.low >= _QUARTER and self.high < 3 * _QUARTER:
                self.pending += 1
                self.low -= _QUARTER
                self.high -= _QUARTER
            else:
                break
            self.low = (self.low << 1) & _MASK
            self.high = ((self.high << 1) | 1) & _MASK

    def finish(self) -> bytes:
        self.pending += 1
        self._emit_with_pending(0 if self.low < _QUARTER else 1)
        if self._bit_count:
            self.out.append(self._bit_buffer << (8 - self._bit_count))
        return bytes(self.out)


class ArithmeticDecoder:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0
        self.low = 0
        self.high = _MASK
        self.value = 0
        for _ in range(32):
            self.value = ((self.value << 1) | self._next_bit()) & _MASK

    def _next_bit(self) -> int:
        byte_idx = self.pos // 8
        if byte_idx >= len(self.data):
            return 0
        bit = (self.data[byte_idx] >> (7 - self.pos % 8)) & 1
        self.pos += 1
        return bit

    def decode(self, model: _Model) -> int:
        span = self.high - self.low + 1
        scaled = ((self.value - self.low + 1) * model.total - 1) // span
        cum = 0
        symbol = 0
        for i, f in enumerate(model.freq):
            if cum + f > scaled:
                symbol = i
                break
            cum += f
        cum_low = sum(model.freq[:symbol])
        cum_high = cum_low + model.freq[symbol]
        self.high = self.low + (span * cum_high) // model.total - 1
        self.low = self.low + (span * cum_low) // model.total
        model.update(symbol)
        while True:
            if self.high < _HALF:
                pass
            elif self.low >= _HALF:
                self.low -= _HALF
                self.high -= _HALF
                self.value -= _HALF
            elif self.low >= _QUARTER and self.high < 3 * _QUARTER:
                self.low -= _QUARTER
                self.high -= _QUARTER
                self.value -= _QUARTER
            else:
                break
            self.low = (self.low << 1) & _MASK
            self.high = ((self.high << 1) | 1) & _MASK
            self.value = ((self.value << 1) | self._next_bit()) & _MASK
        return symbol


def _root_models() -> Dict[Tuple[int, int], _Model]:
    return {(track, prev): _Model(10) for track in (0, 1) for prev in range(10)}


def encode_fields(pin_a: List[int], pin_b: List[int],
                  takeout_bits: List[int], adj_bits: List[int]) -> bytes:
    enc = ArithmeticEncoder()
    root_models = _root_models()
    for track, pin in enumerate((pin_a, pin_b)):
        prev = 0
        for root in pin:
            enc.encode(root_models[(track, prev)], root)
            prev = root
    for bits in (takeout_bits, adj_bits):
        models = {0: _Model(2), 1: _Model(2)}
        prev = 0
        for bit in bits:
            enc.encode(models[prev], bit)
            prev = bit
    return enc.finish()


def decode_fields(data: bytes, count_a: int, count_b: int, n: int):
    dec = ArithmeticDecoder(data)
    root_models = _root_models()
    pins = []
    for track, count in enumerate((count_a, count_b)):
        pin = []
        prev = 0
        for _ in range(count):
            root = dec.decode(root_models[(track, prev)])
            pin.append(root)
            prev = root
        pins.append(pin)
    bitmaps = []
    for _ in range(2):
        models = {0: _Model(2), 1: _Model(2)}
        bits = []
        prev = 0
        for _ in range(n):
            bit = dec.decode(models[prev])
            bits.append(bit)
            prev = bit
        bitmaps.append(bits)
    return pins[0], pins[1], bitmaps[0], bitmaps[1]
