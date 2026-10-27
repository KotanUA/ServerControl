import os
import select
import sys
import termios
import time
import tty
from collections import deque
from datetime import datetime

import requests
from colorama import Fore, init
from dotenv import load_dotenv
from InquirerPy import inquirer
from InquirerPy.base.control import Choice
from proxmoxer import ProxmoxAPI
from rich.console import Console, Group
from rich.live import Live
from rich.table import Table
from rich.text import Text

import actions
import start_animation

init(autoreset=True)
load_dotenv()

console = Console()

NODE = "Kotan-Server"
ECOFLOW_URL = "http://192.168.1.131:8787/status"
ECOFLOW_IDLE_LOSS_W = 20   # собственное потребление инвертора, вычитается из разряда
HISTORY_LEN = 30           # точек истории для мини-графиков (при шаге 2 с это минута)
LIVE_INTERVAL = 2          # период обновления live-режима, секунды

proxmox = ProxmoxAPI(
    os.getenv("PROXMOX_HOST"),
    user=f"{os.getenv('PROXMOX_ADMIN_NAME')}@pam",
    password=os.getenv("PROXMOX_ADMIN_PASSWORD"),
    verify_ssl=False,
)

history = {
    "cpu": deque(maxlen=HISTORY_LEN),
    "mem": deque(maxlen=HISTORY_LEN),
    "eco_w": deque(maxlen=HISTORY_LEN),
}

SPARK = "▁▂▃▄▅▆▇█"


# ======================= МЕТРИКИ =======================

def spark(values, lo=None, hi=None):
    """Мини-график из блоков. Пусто, пока меньше двух точек."""
    if len(values) < 2:
        return ""
    lo = min(values) if lo is None else lo
    hi = max(values) if hi is None else hi
    span = (hi - lo) or 1
    return "".join(SPARK[max(0, min(7, int((v - lo) / span * 8)))] for v in values)


def get_ecoflow():
    """Данные станции из локального API монитора или None, если недоступно."""
    try:
        r = requests.get(
            ECOFLOW_URL,
            headers={"Authorization": f"Bearer {os.getenv('API_TOKEN')}"},
            timeout=2,
        )
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError):
        return None


def build_metrics_table(record=False):
    """Собирает таблицу. record=True копит историю для графиков (live-режим)."""
    node_status = proxmox.nodes(NODE).status.get()

    cpu_usage = node_status.get("cpu", 0) * 100
    cpus_count = node_status.get("cpuinfo", {}).get("cpus", 0)
    uptime = node_status.get("uptime", 0)

    memory = node_status.get("memory", {})
    mem_used = memory.get("used", 0) / 1024**3
    mem_total = memory.get("total", 1) / 1024**3
    mem_pct = memory.get("used", 0) / memory.get("total", 1) * 100

    rootfs = node_status.get("rootfs", {})
    disk_used = rootfs.get("used", 0) / 1024**3
    disk_total = rootfs.get("total", 1) / 1024**3
    disk_pct = rootfs.get("used", 0) / rootfs.get("total", 1) * 100

    eco = get_ecoflow()

    if record:
        history["cpu"].append(cpu_usage)
        history["mem"].append(mem_pct)
        if eco:
            history["eco_w"].append(eco["battery_power_w"])

    cpu_spark = f"  [cyan]{spark(history['cpu'], 0, 100)}[/cyan]"
    mem_spark = f"  [cyan]{spark(history['mem'], 0, 100)}[/cyan]"
    eco_spark = f"  [cyan]{spark(history['eco_w'])}[/cyan]"

    table = Table(
        title=f"\ueb50 Мониторинг ноды: [bold cyan]{NODE}[/bold cyan]",
        caption=f"обновлено {datetime.now():%H:%M:%S}",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Метрика", justify="left", style="bold green", min_width=25)
    table.add_column("Текущее значение", justify="left", style="white")

    table.add_row("Время работы (Uptime)", f"{uptime // 3600} ч. {uptime % 3600 // 60} мин.")
    table.add_row("Загрузка CPU", f"{cpu_usage:.2f}% из {cpus_count} ядер{cpu_spark}")
    table.add_row("Оперативная память", f"{mem_used:.2f} ГБ / {mem_total:.2f} ГБ ({mem_pct:.2f}%){mem_spark}")
    table.add_row("Дисковое пространство", f"{disk_used:.2f} ГБ / {disk_total:.2f} ГБ ({disk_pct:.2f}%)")

    table.add_section()

    if eco is None:
        table.add_row("EcoFlow", "[red]нет связи с монитором[/red]")
    else:
        soc = eco["soc"]
        color = "green" if soc >= 50 else "yellow" if soc >= 20 else "red"

        if not eco["online"]:
            table.add_row("EcoFlow", f"[yellow]данные устарели ({eco['data_age_sec']:.0f} с назад)[/yellow]")
        table.add_row("Заряд EcoFlow", f"[{color}]{soc}\uf295[/{color}]")

        if eco["grid"]:
            table.add_row("Электросеть", "[green]свет есть[/green]")
            if eco["mode"] == "charging":
                table.add_row("Скорость зарядки", f"{eco['charge_w']:.0f} Вт{eco_spark}")
            else:
                table.add_row("Скорость зарядки", "[green]заряжена[/green]" if eco["full"] else "не заряжается (0 Вт)")
        else:
            outage = eco["outage_sec"] or 0
            load = max(0, eco["discharge_w"] - ECOFLOW_IDLE_LOSS_W)
            table.add_row("Электросеть", "[bold red]Света нет[/bold red]")
            table.add_row("Нагрузка (разряд)", f"{load:.0f} Вт{eco_spark}")
            table.add_row("Без света", f"{outage // 3600} ч {outage % 3600 // 60} мин")

    return table


def metrics_get():
    console.print(build_metrics_table())


def live_dashboard(interval=LIVE_INTERVAL):
    """Живая таблица на отдельном экране. Выход: q или Enter."""
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    for series in history.values():
        series.clear()

    try:
        tty.setcbreak(fd)  # читаем клавиши без Enter и без эха
        with Live(console=console, screen=True, auto_refresh=False) as live:
            while True:
                try:
                    body = build_metrics_table(record=True)
                except Exception as e:
                    body = Text(f"Ошибка получения данных: {e}", style="red")
                live.update(Group(body, Text("  q / Enter: назад в меню", style="dim")), refresh=True)

                # ждём interval секунд, но просыпаемся сразу, если нажали клавишу
                ready, _, _ = select.select([sys.stdin], [], [], interval)
                if ready and os.read(fd, 1) in (b"q", b"Q", b"\n", b"\r"):
                    break
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        termios.tcflush(fd, termios.TCIFLUSH)  # сбросить лишние нажатия, чтобы меню их не увидело


# ======================= МЕНЮ =======================

def select_lxc_menu():
    try:
        lxc = proxmox.nodes(NODE).lxc.get()
    except Exception as e:
        print(Fore.RED + f"Ошибка получения списка LXC: {e}")
        return None

    metrics_get()

    choices = []
    for c in lxc:
        status_icon = "[\ueab2]" if c["status"] == "running" else "[\uea76]"  # значок статуса LXC
        label = f"{status_icon} [{c['vmid']}] {c['name']}"
        choices.append(Choice(value=c["vmid"], name=label))

    choices.append(Choice(value="live", name="[\uf080] Live-мониторинг"))
    choices.append(Choice(value="exit", name="[\uea76] Выход"))

    return inquirer.select(
        message="Выберите активный LXC:",
        choices=choices,
    ).execute()


def lxc_action_menu(vmid):
    action = inquirer.select(
        message=f"Управление LXC {vmid}:",
        choices=[
            Choice(value="ssh", name="[\uf120] Зайти по SSH"),
            Choice(value="restart", name="[\uf01e] Перезагрузить"),
            Choice(value="start", name="[\uf04b] Включить"),
            Choice(value="stop", name="[\uf011] Выключить"),
            Choice(value="back", name="[\uf0c9] Назад в меню"),
        ],
    ).execute()

    match action:
        case "restart":
            actions.lxc_restart(vmid)
            time.sleep(1)
        case "start":
            actions.lxc_start(vmid)
            time.sleep(1)
        case "stop":
            actions.lxc_stop(vmid)
            time.sleep(1)
        case "ssh":
            actions.lxc_ssh(vmid)
            time.sleep(0.5)
        case "back":
            return


def main():
    start_animation.main()

    while True:
        os.system("clear")
        vmid = select_lxc_menu()

        if vmid == "live":
            live_dashboard()
            continue

        # Выход или упал API
        if not vmid or vmid == "exit":
            print("Завершение работы.")
            os.system("pkill -u $USER -x cool-retro-term")
            return

        lxc_action_menu(vmid)


if __name__ == "__main__":
    main()