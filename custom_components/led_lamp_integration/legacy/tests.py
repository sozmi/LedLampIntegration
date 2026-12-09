import asyncio

from custom_components.led_lamp_integration.legacy.leddmx0 import *

async  def test_splitter(cli):
    await cli.send(on())
    await cli.send(rgb(0, 255, 0))
    await asyncio.sleep(2)

async def test_on_red_green_blue_off(cli):
    print("Тест Красный -> Зеленый -> Голубой с задержками 5с")
    await cli.send(on())
    await asyncio.sleep(0.15)
    await cli.send(rgb(255, 0, 0)) #red
    await asyncio.sleep(5)
    await cli.send(rgb(0, 255, 0))  # green
    await asyncio.sleep(5)
    await cli.send(rgb(0, 0, 255))  # blue
    await asyncio.sleep(5)
    await cli.send(off())
    await asyncio.sleep(0.15)

async def tests():
    address = '20:24:06:14:0B:F6'  # LEDDMX-0
    print(f"[*] Подключаюсь к {address}")
    cli = LedBleClient(address)
    await cli.connect()
    await asyncio.sleep(0.15)
    test_cycle_mode = False
    test_cycle_mode_speed = False
    test_single_mode = False
    test_play_pause_mode = False
    test_rgb = False

    if test_rgb:
        await test_splitter(cli)
        await test_on_red_green_blue_off(cli)

    if test_cycle_mode:
        await  test_splitter(cli)
        await  test_cycle_mods(cli)

    if test_single_mode:
        await test_splitter(cli)
        await test_mods(cli)

    if test_play_pause_mode:
        await test_splitter(cli)
        print("Проверка паузы и остановки: установили режим бегающего желтого светодиода -> пауза -> возобновили")
        await cli.send(mode(90))
        await asyncio.sleep(5)
        await cli.send(mode_pause())
        await asyncio.sleep(5)
        await cli.send(mode_play())
        await asyncio.sleep(5)

    if test_cycle_mode_speed:
        await test_splitter(cli)
        await test_cycle_mods_speed(cli)

    if True:
        await test_splitter(cli)
        # for i in range(0,26):
        #     await cli.send(set_dmx_custom(i))
        #     await asyncio.sleep(0.15)
        colors = [
            (255, 255, 0), (0, 255, 255), (0,0,0), (0,0,0), (0,0,0),
            (255, 255, 0), (0, 255, 255), (0, 0, 0), (0,0,0), (0,0,0), (0,0,0),
            (255, 255, 0), (0, 255, 255), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
            (255, 255, 0), (0, 255, 255), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
            (255, 255, 0), (0, 255, 255), (0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0),
        ]

        for pos, (r, g, b) in enumerate(colors):
            await cli.send(set_dmx_custom2(r, g, b, pos+1))
            await asyncio.sleep(0.1)
        await cli.send(speed(100))
        await asyncio.sleep(0.1)
        # Направление
        await cli.send(custom_direction_reverse())
        await asyncio.sleep(0.1)
        for i in range(0,7):
            print(f"Стиль {i}")
            # Запуск стиля, например FD
            await cli.send(custom_style(i))
            await asyncio.sleep(10)

        # colors = 2
        # await cli.send(set_custom_change(255, 0, 0, 0,colors));
        # await asyncio.sleep(0.1)
        # await cli.send(set_custom_change(0, 0, 255, 1, colors));
        # await asyncio.sleep(0.1)
        # await cli.send(custom_direction_forward())
        # await asyncio.sleep(0.1)

        # await cli.send(set_custom_2(0, 0, 255, 4, colors));
        # await cli.send(set_custom(255,0,0,0));
        # await cli.send(set_custom(0, 255, 0, 1));
        # await cli.send(set_custom(0, 0, 255, 2));
        # await cli.send(set_custom_custom());
        #await cli.send(speed(30));
        await asyncio.sleep(30)
        await cli.send(off())
        await asyncio.sleep(0.15)

    await asyncio.sleep(0.15)
    await cli.disconnect()

async def test_mods(cli):
    print("Тест режимов работы")
    await cli.send(on())
    await asyncio.sleep(0.15)
    for i in range(87, 101):
        print(f"Режим {modes_list()[i]}")
        await cli.send(mode(i))
        await asyncio.sleep(10)
        await test_splitter(cli)
        await asyncio.sleep(0.15)

    await cli.send(off())
    await asyncio.sleep(0.15)

async def test_cycle_mods(cli):
    print("Тест циклов режимов работы: Голубой и желтый светодиоды")
    await cli.send(on())
    await asyncio.sleep(0.15)
    await cli.send(mode_cycle(89,90))
    await asyncio.sleep(5)
    await cli.send(off())
    await asyncio.sleep(0.15)

async def test_cycle_mods_speed(cli):
    print("Тест циклов режимов работы: Голубой и желтый светодиоды обычно,быстро, затем медленно")
    await cli.send(on())
    await asyncio.sleep(0.15)
    await cli.send(mode_cycle(89,90))
    await asyncio.sleep(5)
    await cli.send(speed(100))
    await asyncio.sleep(5)
    await cli.send(speed(1))
    await asyncio.sleep(5)
    await cli.send(off())
    await asyncio.sleep(0.15)

if __name__ == "__main__":
    asyncio.run(tests())