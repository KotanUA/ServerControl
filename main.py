import json
import os
from dotenv import load_dotenv
from proxmoxer import ProxmoxAPI
import time
from proxmoxer.core import ResourceException
import subprocess
import sys
import shutil

load_dotenv()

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

for c in lxc:
    print(f"[{c['vmid']}] {c['name']} | {c['status']}") # Вывод списка lxc-контейнеров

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
    
    print("\n[+] Сессия завершена. Возвращаемся в ServerControl...")

print ("----------------------------------")

print ("[1] Перезагрузить") #Перезагрузка LXC
print ("[2] Выключить") # Выключение LXC
print ("[3] Включить") # Включение LXC
print ("[4] SSH-терминал") # Открытие отдельного окна с SSH-соеденением к нужному LXC
print ("[5] Список всех LXC") # Список LXC

lxc_input_action = input("Выберите действие: ")   

match lxc_input_action:
    case "1":
        vmid_input = input ("Введите ID контейнера: ") #Запрос vmid контейнера 

        proxmox.nodes("Kotan-Server").lxc(vmid_input).status.reboot.post() #перезапуск LXC по vmid
        print(f"Контейнер {vmid_input} отправлен на перезагрузку. Ожидаем результат...")

        print ("----------------------------------") # Разделение вывода
        time.sleep(5)

        target_lxc = next((item for item in lxc if str(item['vmid']) == str(vmid_input)), None) #Поиск строчки с нужным LXC

        if target_lxc:
            print(f"[{target_lxc['vmid']}] {target_lxc['name']} | {target_lxc['status']}")
        else:
            print(f"Контейнер {vmid_input} не найден") #Если контейнера нету

    case "2":
        vmid_input = input ("Введите ID контейнера: ") #Запрос vmid контейнера 

        try:
        
            proxmox.nodes("Kotan-Server").lxc(vmid_input).status.stop.post() #выключение LXC по vmid
            print(f"Контейнер {vmid_input} выключен.")

        except ResourceException as e:

            print(f"Ошибка Proxmox API: {e}")    

    case "3":
        vmid_input = input ("Введите ID контейнера: ") #Запрос vmid контейнера 

        try:
            proxmox.nodes("Kotan-Server").lxc(vmid_input).status.start.post() #запуск LXC по vmid
            print(f"Контейнер {vmid_input} включаеться. Ожидаем результат...")

            print ("----------------------------------") # Разделение вывода
            time.sleep(10)

            target_lxc = next((item for item in lxc if str(item['vmid']) == str(vmid_input)), None) #Поиск строчки с нужным LXC

            if target_lxc:
                print(f"[{target_lxc['vmid']}] {target_lxc['name']} | {target_lxc['status']}")
            else:
                print(f"Контейнер {vmid_input} не найден") #Если контейнера нету

        except ResourceException as e:
        
            print(f"Ошибка Proxmox API: {e}")        

    case "4":
        vmid_input = input ("Введите ID контейнера: ") #Запрос vmid контейнера 

        target_lxc = next((item for item in lxc if str(item['vmid']) == str(vmid_input)), None) #Поиск строчки с нужным LXC

        if target_lxc:
            try:
                open_lxc_ssh(PROXMOX_HOST, PROXMOX_USER, 1488, vmid_input)

            except ResourceException as e:
                print(f"Ошибка Proxmox API: {e}")
        else:
            print(f"Контейнер {vmid_input} не найден") #Если контейнера нету

    case "5":
        pass
    
    case _: 
        print ("Неверное действие")    