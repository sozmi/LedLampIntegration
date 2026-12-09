from abc import ABC, abstractmethod

def to_bytes(vals) -> bytes:
    """int[] -> bytes, гарантируя 0..255."""
    return bytes([v & 0xFF for v in vals])

class Protocol(ABC):
    @abstractmethod
    def on(self) -> bytes: ...

    @abstractmethod
    def off(self) -> bytes: ...

    @abstractmethod
    def set_brightness(self, value: int) -> bytes: ...

    @abstractmethod
    def set_rgb(self, r: int, g: int,  b: int ) -> bytes: ...

    @abstractmethod
    def set_speed(self, value: int) -> bytes: ...

    @abstractmethod
    def set_mode(self, mode: int) -> bytes: ...

    @abstractmethod
    def modes(self) -> dict[str, int]: ...

    @abstractmethod
    def pause_mode(self) -> bytes: ...

    @abstractmethod
    def play_mode(self) -> bytes: ...

    @abstractmethod
    def forward(self) -> bytes: ...

    @abstractmethod
    def reverse(self) -> bytes: ...
