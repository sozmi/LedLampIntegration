#!/usr/bin/env python3
"""
Тестер BLE-протокола приложения com.ledlamp (com.home.net.NetConnectBle).

Транспорт:
    Service        : 0000ffe0-0000-1000-8000-00805f9b34fb
    Characteristic : 0000ffe1-0000-1000-8000-00805f9b34fb
    Запись         : WRITE_TYPE_NO_RESPONSE

Требуется: pip install bleak
"""

import argparse
import asyncio
import sys
from typing import List, Optional, Tuple

try:
    from bleak import BleakClient, BleakScanner, BleakError
except ImportError:
    print("Установите зависимость:  pip install bleak", file=sys.stderr)
    sys.exit(1)

SERVICE_UUID = "0000ffe0-0000-1000-8000-00805f9b34fb"
CHAR_UUID    = "0000ffe1-0000-1000-8000-00805f9b34fb"


# ---------- Утилиты ----------
def to_bytes(vals) -> bytes:
    """int[] -> bytes, гарантируя 0..255."""
    return bytes([v & 0xFF for v in vals])


def hex_str(b: bytes) -> str:
    return " ".join(f"{x:02X}" for x in b)


# ---------- Определение протокола ----------
class Proto:
    LEDBLE   = "LEDBLE"
    LEDCAR00 = "LEDCAR-00"
    LEDCAR01 = "LEDCAR-01"
    LEDCAR02 = "LEDCAR-02"
    LEDDMX   = "LEDDMX"
    LEDDMX02 = "LEDDMX-02/04/05/06"
    LEDSMART = "LEDSMART"
    LEDSTAGE = "LEDSTAGE"
    LEDLIGHT = "LEDLIGHT"
    LEDSUN   = "LEDSUN"
    LEDLIKE  = "LEDLIKE"


def detect_protocol(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    n = name.upper()
    # Сначала проверяем более специфичные префиксы
    if "LEDDMX-02" in n or "LEDDMX-04" in n or "LEDDMX-05" in n or "LEDDMX-06" in n:
        return Proto.LEDDMX02
    if "LEDDMX" in n:
        return Proto.LEDDMX
    if "LEDCAR-00" in n:
        return Proto.LEDCAR00
    if "LEDCAR-01" in n:
        return Proto.LEDCAR01
    if "LEDCAR-02" in n:
        return Proto.LEDCAR02
    if "LEDBLE" in n:
        return Proto.LEDBLE
    if "LEDSMART" in n:
        return Proto.LEDSMART
    if "LEDSTAGE" in n:
        return Proto.LEDSTAGE
    if "LEDLIGHT" in n:
        return Proto.LEDLIGHT
    if "LEDSUN" in n:
        return Proto.LEDSUN
    if "LEDLIKE" in n:
        return Proto.LEDLIKE
    return None


# ---------- Генераторы пакетов ----------
def pkt_power(proto: str, on: bool) -> bytes:
    v = 1 if on else 0
    if proto in (Proto.LEDBLE, Proto.LEDCAR00):
        return to_bytes([126, 255, 4, v, 0, 255, 255, 0, 239])
    if proto == Proto.LEDCAR01:
        return to_bytes([123, 255, 4, v, 255, 255, 255, 255, 191])
    if proto == Proto.LEDCAR02:
        return to_bytes([123, 4, v, 255, 255, 255, 255, 255, 191])
    if proto == Proto.LEDDMX:
        return to_bytes([123, 4, 4, v, 255, 255, 255, 255, 191])
    if proto == Proto.LEDDMX02:
        return to_bytes([123, 4, v, 255, 255, 255, 255, 255, 191])
    if proto == Proto.LEDSMART:
        return to_bytes([125, 1, 1, v, 255, 255, 255, 255, 223])
    if proto in (Proto.LEDSTAGE, Proto.LEDLIGHT):
        return to_bytes([126, 255, 4, v, 255, 255, 255, 255, 239])
    if proto == Proto.LEDSUN:
        return to_bytes([122, 1, v, 255, 255, 255, 255, 255, 175])
    if proto == Proto.LEDLIKE:
        return to_bytes([112, 1, v, 255, 255, 255, 255, 255, 15])
    raise ValueError(f"power: unsupported proto={proto}")


def pkt_rgb(proto: str, r: int, g: int, b: int) -> bytes:
    r, g, b = r & 0xFF, g & 0xFF, b & 0xFF
    if proto in (Proto.LEDBLE, Proto.LEDCAR00):
        return to_bytes([126, 255, 5, 3, r, g, b, 255, 239])
    if proto == Proto.LEDCAR01:
        return to_bytes([123, 0, 7, r, g, b, 1, 255, 191])
    if proto == Proto.LEDDMX:
        return to_bytes([123, 255, 7, r, g, b, 0, 255, 191])
    if proto == Proto.LEDDMX02:
        # 6-й байт — белый/флаг, ставим 0
        return to_bytes([123, 7, r, g, b, 0, 255, 255, 191])
    if proto == Proto.LEDSMART:
        return to_bytes([125, 2, 1, 255, r, g, b, 255, 223])
    if proto in (Proto.LEDSTAGE, Proto.LEDLIGHT):
        return to_bytes([126, 255, 5, 3, r, g, b, 255, 239])
    raise ValueError(f"rgb: unsupported proto={proto}")


def pkt_brightness(proto: str, v: int) -> bytes:
    v = max(0, min(100, v))
    if proto in (Proto.LEDBLE, Proto.LEDCAR00):
        return to_bytes([126, 255, 1, v, 0, 255, 255, 255, 239])
    if proto in (Proto.LEDCAR01, Proto.LEDDMX):
        return to_bytes([123, 255, 1, (v * 32) // 100, v, 0, 255, 255, 191])
    if proto == Proto.LEDDMX02:
        return to_bytes([123, 1, v, 0, 255, 255, 255, 255, 191])
    if proto == Proto.LEDSMART:
        return to_bytes([125, 2, 2, v, 255, 255, 255, 255, 223])
    if proto in (Proto.LEDSTAGE, Proto.LEDLIGHT):
        return to_bytes([126, 255, 1, v, 255, 255, 255, 255, 239])
    if proto == Proto.LEDSUN:
        return to_bytes([122, 2, v, 255, 255, 255, 255, 255, 175])
    if proto == Proto.LEDLIKE:
        return to_bytes([112, 2, v, 255, 255, 255, 255, 255, 15])
    raise ValueError(f"brightness: unsupported proto={proto}")


def pkt_mode(proto: str, m: int) -> bytes:
    m &= 0xFF
    if proto in (Proto.LEDBLE, Proto.LEDCAR00):
        return to_bytes([126, 255, 3, m, 3, 255, 255, 255, 239])
    if proto in (Proto.LEDCAR01, Proto.LEDDMX):
        return to_bytes([123, 255, 3, m, 255, 255, 255, 255, 191])
    if proto == Proto.LEDDMX02:
        return to_bytes([123, 255, 19, m, 255, 255, 255, 255, 191])
    if proto == Proto.LEDSMART:
        return to_bytes([125, 2, 5, m, 255, 255, 255, 255, 223])
    if proto in (Proto.LEDSTAGE, Proto.LEDLIGHT):
        return to_bytes([126, 255, 3, m, 3, 255, 255, 255, 239])
    if proto == Proto.LEDSUN:
        return to_bytes([122, 6, m, 255, 255, 255, 255, 255, 175])
    if proto == Proto.LEDLIKE:
        return to_bytes([112, 255, m, 255, 255, 255, 255, 255, 15])
    raise ValueError(f"mode: unsupported proto={proto}")


def pkt_speed(proto: str, v: int) -> bytes:
    v = max(0, min(100, v))
    if proto in (Proto.LEDBLE, Proto.LEDCAR00):
        return to_bytes([126, 255, 2, v, 0, 255, 255, 255, 239])
    if proto in (Proto.LEDCAR01, Proto.LEDDMX):
        return to_bytes([123, 255, 2, v, 255, 0, 255, 255, 191])
    if proto == Proto.LEDDMX02:
        return to_bytes([123, 2, v, 0, 255, 255, 255, 255, 191])
    if proto == Proto.LEDSMART:
        return to_bytes([125, 2, 4, v, 255, 255, 255, 255, 223])
    if proto in (Proto.LEDSTAGE, Proto.LEDLIGHT):
        return to_bytes([126, 255, 2, v, 255, 255, 255, 255, 239])
    if proto == Proto.LEDSUN:
        return to_bytes([122, 3, v, 255, 255, 255, 255, 255, 175])
    if proto == Proto.LEDLIKE:
        return to_bytes([112, 3, v, 255, 255, 255, 255, 255, 15])
    raise ValueError(f"speed: unsupported proto={proto}")


# ---------- BLE-клиент ----------
class LedBleClient:
    def __init__(self, address: str, name: Optional[str], proto: Optional[str]):
        self.address = address
        self.name = name or ""
        self.proto = proto or detect_protocol(self.name)
        self.client: Optional[BleakClient] = None
        self._notif_started = False

    async def connect(self) -> None:
        self.client = BleakClient(self.address)
        await self.client.connect()

        if not self.client.is_connected:
            raise BleakError(f"Не удалось подключиться к {self.address}")

        # Если имя не передали — попытаемся выудить из сервисов/адреса.
        if not self.name:
            # bleak иногда кладёт имя в _device_info или address
            # В общем случае приложение вы уже отсканировали — передайте --name
            self.proto = self.proto or detect_protocol(self.name)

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


# ---------- Сканирование ----------
async def scan(name_filter: Optional[str] = None, timeout: float = 8.0) -> List[Tuple[str, str]]:
    print(f"[*] Сканирую {timeout:.0f} сек...")
    devices = await BleakScanner.discover(timeout=timeout)
    result = []
    for d in devices:
        n = d.name or ""
        if name_filter and name_filter.upper() not in n.upper():
            continue
        proto = detect_protocol(n)
        tag = f"  [{proto}]" if proto else ""
        print(f"  {d.address}  {n}{tag}")
        result.append((d.address, n))
    if not result:
        print("  (ничего не найдено)")
    return result


# ---------- Основная логика ----------
async def run(args) -> None:
    if args.scan:
        await scan(args.filter, args.timeout)
        return

    if not args.address:
        print("Укажите --address (или используйте --scan).", file=sys.stderr)
        return

    proto = args.proto or detect_protocol(args.name)

    # Определение протокола по сканированию, если имя не задано
    if proto is None:
        print("[*] Имя не задано — сканирую, чтобы найти устройство...")
        found = await BleakScanner.discover(timeout=5.0)
        for d in found:
            if d.address.lower() == args.address.lower():
                args.name = d.name or ""
                proto = detect_protocol(args.name)
                print(f"[+] Найдено: {args.name}  ->  {proto}")
                break

    if proto is None:
        print("[!] Протокол не определён. Укажите --name или --proto.", file=sys.stderr)
        return

    # ---------- Dry-run ----------
    if args.dry_run:
        print(f"[dry-run] proto={proto}")
        if args.on:
            print("  ON  :", hex_str(pkt_power(proto, True)))
        if args.off:
            print("  OFF :", hex_str(pkt_power(proto, False)))
        if args.rgb:
            r, g, b = [int(x) for x in args.rgb.split(",")]
            print("  RGB :", hex_str(pkt_rgb(proto, r, g, b)))
        if args.bright is not None:
            print("  BRI :", hex_str(pkt_brightness(proto, args.bright)))
        if args.mode is not None:
            print("  MODE:", hex_str(pkt_mode(proto, args.mode)))
        if args.speed is not None:
            print("  SPD :", hex_str(pkt_speed(proto, args.speed)))
        return

    # ---------- Реальное подключение ----------
    print(f"[*] Подключаюсь к {args.address}  name={args.name or '?'}  proto={proto}")
    cli = LedBleClient(args.address, args.name, proto)
    await cli.connect()

    try:
        if args.on:
            await cli.send(pkt_power(proto, True))
            await asyncio.sleep(0.15)
        if args.off:
            await cli.send(pkt_power(proto, False))
            await asyncio.sleep(0.15)
        if args.rgb:
            try:
                r, g, b = [int(x) for x in args.rgb.split(",")]
            except ValueError:
                raise SystemExit("--rgb требует формат R,G,B (например 255,0,0)")
            await cli.send(pkt_rgb(proto, r, g, b))
            await asyncio.sleep(0.15)
        if args.bright is not None:
            await cli.send(pkt_brightness(proto, args.bright))
            await asyncio.sleep(0.15)
        if args.speed is not None:
            await cli.send(pkt_speed(proto, args.speed))
            await asyncio.sleep(0.15)
        if args.mode is not None:
            await cli.send(pkt_mode(proto, args.mode))
            await asyncio.sleep(0.15)
        if args.raw:
            raw = bytes.fromhex(args.raw.replace(" ", ""))
            await cli.send(raw)

        if args.listen > 0:
            print(f"[*] Слушаю уведомления {args.listen} сек... (Ctrl+C для выхода)")
            await asyncio.sleep(args.listen)
    finally:
        await cli.disconnect()
        print("[*] Отключено")


def main() -> None:
    p = argparse.ArgumentParser(description="Тестер BLE-протокола com.ledlamp")
    p.add_argument("--scan", action="store_true", help="Сканировать BLE-устройства")
    p.add_argument("--filter", default=None, help="Фильтр по подстроке имени при --scan")
    p.add_argument("--timeout", type=float, default=8.0, help="Таймаут сканирования, сек")

    p.add_argument("--address", "-a", default=None, help="Адрес BLE-устройства (MAC или UUID)")
    p.add_argument("--name", "-n", default=None, help="Имя устройства для определения протокола")
    p.add_argument("--proto", default=None,
                   help="Принудительно задать протокол: LEDBLE, LEDCAR-00, LEDCAR-01, "
                        "LEDCAR-02, LEDDMX, LEDDMX-02/04/05/06, LEDSMART, LEDSTAGE, "
                        "LEDLIGHT, LEDSUN, LEDLIKE")

    p.add_argument("--on", action="store_true", help="Включить")
    p.add_argument("--off", action="store_true", help="Выключить")
    p.add_argument("--rgb", default=None, help="Цвет R,G,B, напр. 255,0,0")
    p.add_argument("--bright", type=int, default=None, help="Яркость 0..100")
    p.add_argument("--speed", type=int, default=None, help="Скорость 0..100")
    p.add_argument("--mode", type=int, default=None, help="Индекс режима")
    p.add_argument("--raw", default=None, help="Произвольный пакет в hex: '7E FF 04 01 ...'")
    p.add_argument("--listen", type=float, default=0,
                   help="Слушать уведомления N секунд после отправки команд")
    p.add_argument("--dry-run", action="store_true",
                   help="Не подключаться, только вывести байты пакетов")

    args = p.parse_args()
    if not args.scan and not args.address and not args.dry_run:
        p.print_help()
        return

    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        print("\n[!] Прервано пользователем")
    except BleakError as e:
        print(f"[!] BLE ошибка: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()