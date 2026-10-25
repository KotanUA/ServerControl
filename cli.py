import os
import time
from dotenv import load_dotenv
from proxmoxer import ProxmoxAPI
from InquirerPy import inquirer
from InquirerPy.base.control import Choice
from colorama import Fore, Style, init
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import sys
import signal

import actions
import start_animation

init(autoreset=True)

load_dotenv()

console = Console()

proxmox = ProxmoxAPI(
    os.getenv("PROXMOX_HOST"),
    user=f"{os.getenv('PROXMOX_ADMIN_NAME')}@pam",
    password=os.getenv("PROXMOX_ADMIN_PASSWORD"),
    verify_ssl=False,
)

def metrics_get():
    node_status = proxmox.nodes("Kotan-Server").status.get()
    # 3. Расчет метрик
    cpu_usage = node_status.get('cpu', 0) * 100
    cpus_count = node_status.get('cpuinfo', {}).get('cpus', 0)

    memory = node_status.get('memory', {})
    mem_used = memory.get('used', 0) / (1024**3)
    mem_total = memory.get('total', 1) / (1024**3)
    mem_pct = (memory.get('used', 0) / memory.get('total', 1)) * 100

    rootfs = node_status.get('rootfs', {})
    disk_used = rootfs.get('used', 0) / (1024**3)
    disk_total = rootfs.get('total', 1) / (1024**3)
    disk_pct = (rootfs.get('used', 0) / rootfs.get('total', 1)) * 100

    # 4. Создание вертикальной таблицы (Метрика слева, Значение справа)
    table = Table(title=f"\ueb50 Мониторинг ноды: [bold cyan]{"Kotan-Server"}[/bold cyan]", show_header=True, header_style="bold magenta")

    # Настраиваем колонки: названия метрик будут слева, значения — справа
    table.add_column("Метрика", justify="left", style="bold green", min_width=25)
    table.add_column("Текущее значение", justify="left", style="white")

    # Заполняем строки данными
    table.add_row("Время работы (Uptime)", f"{node_status.get('uptime', 0) // 3600} ч. {node_status.get('uptime', 0) % 3600 // 60} мин.")
    table.add_row("Загрузка CPU", f"{cpu_usage:.2f}% из {cpus_count} ядер")
    table.add_row("Оперативная память", f"{mem_used:.2f} ГБ / {mem_total:.2f} ГБ ({mem_pct:.2f}%)")
    table.add_row("Дисковое пространство", f"{disk_used:.2f} ГБ / {disk_total:.2f} ГБ ({disk_pct:.2f}%)")

    console.print(table)


def select_lxc_menu():
    try:
        lxc = proxmox.nodes("Kotan-Server").lxc.get()
    except Exception as e:
        print(Fore.RED + f"Ошибка получения списка LXC: {e}")
        return None

    metrics_get()

    choices = []
    for c in lxc:
        status_icon = "[\ueab2]" if c["status"] == "running" else "[\uea76]" # Значок статуса LXC-контейнера
        label = f"{status_icon} [{c['vmid']}] {c['name']}"
        choices.append(Choice(value=c["vmid"], name=label))

    choices.append(Choice(value="exit", name="[\uea76] Выход"))

    return inquirer.select(
        message="Выберите активный LXC:",
        choices=choices
    ).execute()

def lxc_action_menu(vmid):
    action = inquirer.select(
        message=f"Управление LXC {vmid}:",
        choices=[
            Choice(value="ssh", name="[\uf120] Зайти по SSH"),
            Choice(value="restart", name="[\uf01e] Перезагрузить"),
            Choice(value="start", name="[\uf04b] Включить"),
            Choice(value="stop", name="[\uf011] Выключить"),
            Choice(value="back", name="[\uf0c9] Назад в меню")
        ]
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

        lxc = proxmox.nodes("Kotan-Server").lxc.get()

        os.system("clear")
        
        vmid = select_lxc_menu()
        
        # Если выбрали Выход или упал API
        if not vmid or vmid == "exit":
            print("Завершение работы.")
            os.system("pkill -u $USER -x cool-retro-term")

        lxc_action_menu(vmid)

if __name__ == "__main__":
    main()