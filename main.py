import json
import os
from dotenv import load_dotenv
from proxmoxer import ProxmoxAPI
import time

load_dotenv()

proxmox = ProxmoxAPI(
    os.getenv("PROXMOX_HOST"), # Адресс хоста
    user=f"{os.getenv('PROXMOX_ADMIN_NAME')}@pam", # Юзернейм хоста
    password=os.getenv("PROXMOX_ADMIN_PASSWORD"), # Пароль хоста
    verify_ssl=False,
)

lxc = proxmox.nodes("Kotan-Server").lxc.get() # Поиск всех LXC-контейнеров на ноде

for c in lxc:
    print(f"[{c['vmid']}] {c['name']} | {c['status']}") # Вывод списка lxc-контейнеров

print ("----------------------------------")

print ("[1] Перезагрузить") #Перезагрузка LXC
print ("[2] Выключить") # Выключение LXC
print ("[3] Включить") #Включение LXC
print ("[4] SSH-терминал") #Открытие отдельного окна с SSH-соеденением к нужному LXC
print ("[5] Статус") #Статус LXC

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

    case 2:
        pass

    
    case _: 
        print ("Неверное действие")