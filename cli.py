import os
import time
from dotenv import load_dotenv
from proxmoxer import ProxmoxAPI
from InquirerPy import inquirer
from InquirerPy.base.control import Choice
from colorama import Fore, Style, init

import actions

init(autoreset=True)

load_dotenv()

proxmox = ProxmoxAPI(
    os.getenv("PROXMOX_HOST"),
    user=f"{os.getenv('PROXMOX_ADMIN_NAME')}@pam",
    password=os.getenv("PROXMOX_ADMIN_PASSWORD"),
    verify_ssl=False,
)

def select_lxc_menu():
    try:
        lxc = proxmox.nodes("Kotan-Server").lxc.get()
    except Exception as e:
        print(Fore.RED + f"Ошибка получения списка LXC: {e}")
        return None

    choices = []
    for c in lxc:
        # Показываем статус значком: 🟢 (running) / 🔴 (stopped)
        status_icon = "[🟩]" if c["status"] == "running" else "[🟥]"
        label = f"{status_icon} [{c['vmid']}] {c['name']}"
        choices.append(Choice(value=c["vmid"], name=label))

    choices.append(Choice(value="exit", name="[🚪] Выход"))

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
    while True:

        lxc = proxmox.nodes("Kotan-Server").lxc.get()

        vmid = select_lxc_menu()
        
        # Если выбрали Выход или упал API
        if not vmid or vmid == "exit":
            print("Завершение работы.")
            break

        lxc_action_menu(vmid)

if __name__ == "__main__":
    main()