from bleak import BleakClient, BleakError
import asyncio
import sys
from typing import Optional
SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
CHAR_UUID    = "0000ffe1-0000-1000-8000-00805f9b34fb"


# ---------- Утилиты ----------
def to_bytes(vals) -> bytes:
    """int[] -> bytes, гарантируя 0..255."""
    return bytes([v & 0xFF for v in vals])


def hex_str(b: bytes) -> str:
    return " ".join(f"{x:02X}" for x in b)

class LedBleClient:
    def __init__(self, address):
        self.address = address
        self.client: Optional[BleakClient] = None
        self._notif_started = False

    async def connect(self) -> None:
        self.client = BleakClient(self.address)
        await self.client.connect()

        if not self.client.is_connected:
            raise BleakError(f"Не удалось подключиться к {self.address}")

        # Проверка наличия FFE0
        uuids = [s.uuid.lower() for s in self.client.services]
        if not any(u.endswith("ffe0-0000-1000-8000-00805f9b34fb") for u in uuids):
            print("[!] Сервис FFE0 не найден. Доступные сервисы:")
            for u in uuids:
                print(f"    {u}")

        # Подписка на нотификации (не критично)
        try:
            await self.client.start_notify(CHAR_UUID, self._on_notify)
            self._notif_started = True
        except Exception as e:
            print(f"[i] Уведомления не включены: {e}")

    def _on_notify(self, _sender, data: bytearray) -> None:
        print(f"[<] {hex_str(bytes(data))}")

    async def send(self, packet: bytes) -> None:
        print(f"[>] {hex_str(packet)}  ({len(packet)} bytes)")
        if self.client is None:
            raise RuntimeError("Нет подключения")
        await self.client.write_gatt_char(CHAR_UUID, packet, response=False)

    async def disconnect(self) -> None:
        if not self.client:
            return
        if self._notif_started:
            try:
                await self.client.stop_notify(CHAR_UUID)
            except Exception:
                pass
        try:
            await self.client.disconnect()
        except Exception:
            pass

def to_bytes(vals) -> bytes:
    return bytes([v & 0xFF for v in vals])

def on():
    return to_bytes([123, 4, 4, 1, 255, 255, 255, 255, 191])

def off():
    return to_bytes([123, 4, 4, 0, 255, 255, 255, 255, 191])

def rgb(r, g, b):
    return to_bytes([123, 255, 7, r, g, b, 0, 255, 191])

def brightness(v):
    return to_bytes([123, 255, 1, (v * 32) // 100, v, 0, 255, 255, 191])

def speed(v):
    return to_bytes([123, 255, 2, v, 255, 0, 255, 255, 191])
def mode(m):
    return to_bytes([123, 255, 3, m, 255, 255, 255, 255, 191])

def mode_pause():
    return to_bytes([123, 255, 6, 1, 255, 255, 255, 255,191])
def mode_play():
    return to_bytes([123, 255, 6, 0, 255, 255, 255, 255,191])
def modes_list():
    return [
        ("AUTO", 255),
        ("Forward Dreaming", 1),
        ("Backward Dreaming", 2),
        ("Forward 7 Colors", 3),
        ("Backward 7 Colors", 4),
        ("Forward RD/GN/BU", 5),
        ("Backward RD/GN/BU", 6),
        ("Forward YE/CN/VT", 7),
        ("Backward YE/CN/VT", 8),
        ("Forward 6 Colors RD", 9),
        ("Backward 6 Colors RD", 10),
        ("Forward 6 Colors GN", 11),
        ("Backward 6 Colors GN", 12),
        ("Forward 6 Colors BU", 13),
        ("Backward 6 Colors BU", 14),
        ("Forward 6 Colors CN", 15),
        ("Backward 6 Colors CN", 16),
        ("Forward 6 Colors YE", 17),
        ("Backward 6 Colors YE", 18),
        ("Forward 6 Colors VT", 19),
        ("Backward 6 Colors VT", 20),
        ("Forward 6 Colors WH", 21),
        ("Backward 6 Colors WH", 22),
        ("Forward Trailing 7 Colors", 23),
        ("Backward Trailing 7 Colors", 24),
        ("Forward Trailing RD", 25),
        ("Backward Trailing RD", 26),
        ("Forward Trailing GN", 27),
        ("Backward Trailing GN", 28),
        ("Forward Trailing BU", 29),
        ("Backward Trailing BU", 30),
        ("Forward Trailing YE", 31),
        ("Backward Trailing YE", 32),
        ("Forward Trailing CN", 33),
        ("Backward Trailing CN", 34),
        ("Forward Trailing VT", 35),
        ("Backward Trailing VT", 36),
        ("Forward Trailing WH", 37),
        ("Backward Trailing WH", 38),
        ("Forward Streaming 7 Colors", 39),
        ("Backward Streaming 7 Colors", 40),
        ("Forward Streaming RD/GN/BU", 41),
        ("Backward Streaming RD/GN/BU", 42),
        ("Forward Streaming YE/CN/VT", 43),
        ("Backward Streaming YE/CN/VT", 44),
        ("Forward Streaming RD/GN", 45),
        ("Backward Streaming RD/GN", 46),
        ("Forward Streaming GN/BU", 47),
        ("Backward Streaming GN/BU", 48),
        ("Forward Streaming YE/BU", 49),
        ("Backward Streaming YE/BU", 50),
        ("Forward Streaming YE/CN", 51),
        ("Backward Streaming YE/CN", 52),
        ("Forward Streaming CN/VT", 53),
        ("Backward Streaming CN/VT", 54),
        ("Forward Streaming BK/WH", 55),
        ("Backward Streaming BK/WH", 56),
        ("Open Curtain 7 Colors", 57),
        ("Close Curtain 7 Colors", 58),
        ("Open Curtain RD/GN/BU", 59),
        ("Close Curtain RD/GN/BU", 60),
        ("Open Curtain YE/CN/VT", 61),
        ("Close Curtain YE/CN/VT", 62),
        ("Forward Follow Spot 7 Colors", 63),
        ("Backward Follow Spot 7 Colors", 64),
        ("Forward Follow Spot RD/GN/BU", 65),
        ("Backward Follow Spot RD/GN/BU", 66),
        ("Forward Follow Spot YE/CN/VT", 67),
        ("Backward Follow Spot YE/CN/VT", 68),
        ("Forward Flutter 7 Colors", 69),
        ("Backward Flutter 7 Colors", 70),
        ("Forward Flutter RD/GN/BU", 71),
        ("Backward Flutter RD/GN/BU", 72),
        ("Forward Flutter YE/CN/VT", 73),
        ("Backward Flutter YE/CN/VT", 74),
        ("Hop 7 Colors", 75),
        ("Hop RD/GN/BU", 76),
        ("Hop RD/GN/BU", 77),
        ("Strobe 7 Colors", 78),
        ("Strobe RD/GN/BU", 79),
        ("Strobe YE/CN/VT", 80),
        ("Gradual 7 Colors", 81),
        ("Gradual RD/E", 82),
        ("Gradual RD/VT", 83),
        ("Gradual GN/CN", 84),
        ("Gradual GN/YE", 85),
        ("Gradual BU/VT", 86),
        ("Close Curtain RD", 87),
        ("Close Curtain GN", 88),
        ("Close Curtain BU", 89),
        ("Close Curtain YE", 90),
        ("Close Curtain CN", 91),
        ("Close Curtain VT", 92),
        ("Close Curtain WH", 93),
        ("Open Curtain RD", 94),
        ("Open Curtain GN", 95),
        ("Open Curtain BU", 96),
        ("Open Curtain YE", 97),
        ("Open Curtain CN", 98),
        ("Open Curtain VT", 99),
        ("Open Curtain WH", 100),
        ("Horse Race RD", 101),
        ("Horse Race GN", 102),
        ("Horse Race BU", 103),
        ("Horse Race YE", 104),
        ("Horse Race CN", 105),
        ("Horse Race VT", 106),
        ("Horse Race WH", 107),
        ("Forward Run RD", 108),
        ("Backward Run RD", 109),
        ("Forward Run GN", 110),
        ("Backward Run GN", 111),
        ("Forward Run BU", 112),
        ("Backward Run BU", 113),
        ("Forward Run YE", 114),
        ("Backward Run YE", 115),
        ("Forward Run CN", 116),
        ("Backward Run CN", 117),
        ("Forward Run VT", 118),
        ("Backward Run VT", 119),
        ("Forward Run WH", 120),
        ("Backward Run WH", 121),
        ("Forward Run 7 Colors", 122),
        ("Backward Run 7 Colors", 123),
        ("Forward Run RD/GN/BU", 124),
        ("Backward Run RD/GN/BU", 125),
        ("Forward Run YE/CN/VT", 126),
        ("Backward Run YE/CN/VT", 127),
        ("Forward Run BU/YE/VT", 128),
        ("Forward Run GN/BU/YE", 129),
        ("Backward Run BU/YE/VT", 130),
        ("Forward Run RD/ON/WH", 131),
        ("Backward Run RD/ON/WH", 132),
        ("Forward Run GN ON RD", 133),
        ("Backward Run GN ON RD", 134),
        ("Forward Run BU ON GN", 135),
        ("Backward Run BU ON GN", 136),
        ("Forward Run YE ON BU", 137),
        ("Backward Run YE ON BU", 138),
        ("Forward Run CN ON YE", 139),
        ("Backward Run CN ON YE", 140),
        ("Forward Run VT ON CN", 141),
        ("Backward Run VT ON CN", 142),
        ("Forward Run WH ON VT", 143),
        ("Backward Run WH ON VT", 144),
        ("Forward Run WH ON RD", 145),
        ("Backward Run WH ON RD", 146),
        ("Forward Run 7 COLOR ON RD", 147),
        ("Backward Run 7 COLOR ON RD", 148),
        ("Forward Run 7 COLOR ON GN", 149),
        ("Backward Run 7 COLOR ON GN", 150),
        ("Forward Run 7 COLOR ON BU", 151),
        ("Backward Run 7 COLOR ON BU", 152),
        ("Forward Run 7 COLOR ON YE", 153),
        ("Backward Run 7 COLOR ON YE", 154),
        ("Forward Run 7 COLOR ON CN", 155),
        ("Backward Run 7 COLOR ON CN", 156),
        ("Forward Run 7 COLOR ON VT", 157),
        ("Backward Run 7 COLOR ON VT", 158),
        ("Forward Run 7 COLOR ON WH", 159),
        ("Backward Run 7 COLOR ON WH", 160),
        ("Forward Flow WH RD WH", 161),
        ("Backward Flow WH RD WH", 162),
        ("Forward Flow WH GN WH", 163),
        ("Backward Flow WH GN WH", 164),
        ("Forward Flow WH BU WH", 165),
        ("Backward Flow WH BU WH", 166),
        ("Forward Flow WH YE WH", 167),
        ("Backward Flow WH YE WH", 168),
        ("Forward Flow WH CN WH", 169),
        ("Backward Flow WH CN WH", 170),
        ("Forward Flow WH VT WH", 171),
        ("Backward Flow WH VT WH", 172),
        ("Forward Flow RD WH RD", 173),
        ("Backward Flow RD WH RD", 174),
        ("Forward Flow GN WH GN", 175),
        ("Backward Flow GN WH GN", 176),
        ("Forward Flow BU WH BU", 177),
        ("Backward Flow BU WH BU", 178),
        ("Forward Flow YE WH YE", 179),
        ("Backward Flow YE WH YE", 180),
        ("Forward Flow CN WH CN", 181),
        ("Backward Flow CN WH CN", 182),
        ("Forward Flow VT WH VT", 183),
        ("Backward Flow VT WH VT", 184),
        ("Forward Run GN ON BU", 185),
        ("Backward Run GN ON BU", 186),
        ("Forward Run GN ON RD", 187),
        ("Backward Run GN ON RD", 188),
        ("Forward Run RD ON BU", 189),
        ("Backward Run RD ON BU", 190),
        ("Forward Run CN ON YE", 191),
        ("Backward Run CN ON YE", 192),
        ("Forward Run YE ON VT", 193),
        ("Backward Run YE ON VT", 194),
        ("Forward Run WH ON YE", 195),
        ("Backward Run WH ON YE", 196),
        ("Forward Run YE ON WH", 197),
        ("Backward Run YE ON WH", 198),
        ("Forward Swab 7 COLORS", 199),
        ("Backward Swab 7 COLORS", 200),
        ("Forward Swab RD GN BU", 201),
        ("Backward Swab RD GN BU", 202),
        ("Forward Swab YE CN VT", 203),
        ("Backward Swab YE CN VT", 204),
        ("Open Curtain Swab 7 COLORS", 205),
        ("Close Curtain Swab 7 COLORS", 206),
        ("Open Curtain Swab R G B", 207),
        ("Close Curtain Swab R G B", 208),
        ("Open Curtain Swab Y C P", 209),
        ("Close Curtain Swab Y C P", 210),
    ]
    #return to_bytes([123, 255, 19, m, 255, 255, 255, 255, 191])

def mode_cycle(mode1 = 0, mode2 = 0, mode3 = 0, mode4 = 0, mode5 = 0, mode6 = 0):
    return to_bytes([123, mode1, 18, mode2, mode3, mode4, mode5, mode6, 191])

def custom_style(i):
    return to_bytes([123, 255, 19, i, 255, 255, 255, 255, 191])


# def set_custom(r,g,b,pos):
#     return to_bytes([123, 7, r, g, b, 1, pos, 255, 191])
def set_dmx_custom_clean(pos):
    return to_bytes([123, 255, 7, 0, 0, 0, 2, pos, 191])
def set_dmx_custom(r,g,b,pos):
    #pos - [1,25]
    return to_bytes([123, 255, 7, r, g, b, 1, pos, 191])
def custom_direction_forward():
    return to_bytes([123, 255, 13, 0, 255, 255, 255, 255, 191])
def custom_direction_reverse():
    return to_bytes([123, 255, 13, 1, 255, 255, 255, 255, 191])
# def set_custom_change(r, g, b, pos, count_colors):
#     return to_bytes([123, pos + 1, 14, 254, r, g, b, count_colors, 191])
# def set_custom_cycle():
#     return to_bytes([123, 255, 15, 1, 255, 255, 255, 255, 191])

def change_color(r,g,b):
    r,g,b = 0,0,0 # заглушка
    return to_bytes([123, 255, 7, r, g, b, 0, 255, 191])