import json
import os
from dotenv import load_dotenv
from proxmoxer import ProxmoxAPI
import time
from proxmoxer.core import ResourceException
import subprocess
import sys
import shutil
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

load_dotenv()

console = Console()

proxmox = ProxmoxAPI(
    os.getenv("PROXMOX_HOST"), # Адресс хоста
    user=f"{os.getenv('PROXMOX_ADMIN_NAME')}@pam", # Юзернейм хоста
    password=os.getenv("PROXMOX_ADMIN_PASSWORD"), # Пароль хоста
    verify_ssl=False,
)

PROXMOX_HOST = os.getenv("PROXMOX_HOST")
PROXMOX_USER = os.getenv('PROXMOX_ADMIN_NAME')
PROXMOX_PASSWORD = os.getenv("PROXMOX_ADMIN_PASSWORD")

lxc = proxmox.nodes("Kotan-Server").lxc.get() # Поиск всех LXC-контейнеров на ноде

def lxc_restart(vmid):
         #перезапуск LXC по vmid
        with console.status("[bold cyan]Перезагружаю LXC...", spinner="dots"):
            proxmox.nodes("Kotan-Server").lxc(vmid).status.reboot.post()
            time.sleep(1)

        print ("----------------------------------") # Разделение вывода
        time.sleep(5)

        target_lxc = next((item for item in lxc if str(item['vmid']) == str(vmid)), None) #Поиск строчки с нужным LXC

        if target_lxc:
            print(f"[{target_lxc['vmid']}] {target_lxc['name']} | {target_lxc['status']}")
        else:
            print(f"Контейнер {vmid} не найден") #Если контейнера нету

def lxc_start(vmid):
        try:
            proxmox.nodes("Kotan-Server").lxc(vmid).status.start.post() #запуск LXC по vmid
            print(f"Контейнер {vmid} включаеться. Ожидаем результат...")

            print ("----------------------------------") # Разделение вывода
            time.sleep(10)

            target_lxc = next((item for item in lxc if str(item['vmid']) == str(vmid)), None) #Поиск строчки с нужным LXC

            if target_lxc:
                print(f"[{target_lxc['vmid']}] {target_lxc['name']} | {target_lxc['status']}")
            else:
                print(f"Контейнер {vmid} не найден") #Если контейнера нету

        except ResourceException as e:
        
            print(f"Ошибка Proxmox API: {e}")

def lxc_stop(vmid):
        try:
        
            proxmox.nodes("Kotan-Server").lxc(vmid).status.stop.post() #выключение LXC по vmid
            print(f"Контейнер {vmid} выключен.")

        except ResourceException as e:

            print(f"Ошибка Proxmox API: {e}") 

def lxc_ssh(vmid):
    def open_lxc_ssh(host: str, user: str, port: int, vmid: int):
        cmd = [
            "ssh",
            "-p", str(port),
            "-t",
            f"{user}@{host}",
            f"sudo /usr/sbin/pct enter {vmid}"
        ]
        
        print(f"[+] Подключаемся к LXC {vmid} на {host}:{port}...")
        
        # Запускаем подпроцесс в текущем терминале
        subprocess.run(cmd)

    # Поиск нужного LXC (приводим оба значения к str для безопасности)
    target_lxc = next((item for item in lxc if str(item['vmid']) == str(vmid)), None)

    if target_lxc:
        try:
            open_lxc_ssh(PROXMOX_HOST, PROXMOX_USER, 1488, vmid)
        except ResourceException as e:
            print(f"Ошибка Proxmox API: {e}")
    else:
        # Теперь сообщение выводится ТОЛЬКО если target_lxc == None
        print(f"Контейнер {vmid} не найден в списке Proxmox")                                       
            