import os
import time
import subprocess
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from InquirerPy import inquirer
from InquirerPy.base.control import Choice

load_dotenv()
console = Console()

def open_lxc_in_cool_retro_term(host: str, user: str, port: int, vmid: int):
    ssh_cmd = f"ssh -o StrictHostKeyChecking=no -p {port} -t {user}@{host} '/usr/sbin/pct enter {vmid}'"
    full_cmd = f"{ssh_cmd} ; echo '--- Сессия завершена. Нажмите Enter ---' ; read"

    cmd = [
        "cool-retro-term",
        "-T", f"LXC {vmid}",
        "-e", "bash", "-c", full_cmd
    ]
    subprocess.Popen(cmd)

def main():
    os.system("clear")
    
    # Красивая шапка
    console.print(
        Panel.fit(
            "[bold cyan]ServerControl CLI[/bold cyan]\n[dim]Proxmox Management Interface[/dim]",
            border_style="green"
        )
    )

    # Имитация получения списка LXC через спиннер
    with console.status("[bold yellow]Загрузка списка LXC с ноды...", spinner="dots"):
        time.sleep(1) # Замени на real запрос к proxmox.nodes('pve').lxc.get()

    while True:
        # Интерактивное меню выбора action
        action = inquirer.select(
            message="Управление серверной нодой:",
            choices=[
                Choice(value="open_100", name="🖥️  Консоль LXC 100 (Media)"),
                Choice(value="open_102", name="🖥️  Консоль LXC 102 (SamoKassa)"),
                Choice(value="status", name="📊 Статус загрузки CPU/RAM"),
                Choice(value="exit", name="🚪 Выход"),
            ]
        ).execute()

        if action == "open_100":
            console.print("[bold green]Запуск cool-retro-term для LXC 100...[/bold green]")
            open_lxc_in_cool_retro_term("192.168.1.107", "root", 1488, 100)
            
        elif action == "open_102":
            console.print("[bold green]Запуск cool-retro-term для LXC 102...[/bold green]")
            open_lxc_in_cool_retro_term("192.168.1.107", "root", 1488, 102)

        elif action == "status":
            with console.status("[bold cyan]Запрос метрик CPU/RAM...", spinner="line"):
                time.sleep(1.5)
            console.print("[bold yellow]CPU:[/bold yellow] 12% | [bold yellow]RAM:[/bold yellow] 4.2 / 16 GB")
            input("\nНажмите Enter чтобы продолжить...")
            os.system("clear")

        elif action == "exit":
            console.print("[bold red]Завершение работы.[/bold red]")
            break

if __name__ == "__main__":
    main()