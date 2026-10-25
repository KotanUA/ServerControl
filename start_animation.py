import random
import time
from rich.console import Console
from rich.live import Live
from rich.text import Text

# Инициализируем консоль Rich
console = Console()

# Настройки анимации
WIDTH, HEIGHT = console.size
WIDTH = WIDTH - 1  # Защита от переноса строк
SPEED = 0.05       # Пауза между кадрами
DURATION = 3      # Время работы заставки в секундах

# Символы в стиле Матрицы
CHARS = [chr(i) for i in range(0xff66, 0xff9d)] + [str(i) for i in range(10)]

class MatrixColumn:
    """Класс, управляющий одной падающей струей символов"""
    def __init__(self, x):
        self.x = x
        self.reset_column(initial=True)

    def reset_column(self, initial=False):
        """Полный сброс параметров капли и пересоздание списка символов"""
        self.y = random.randint(-HEIGHT, 0) if initial else random.randint(-20, 0)
        self.speed = random.randint(1, 3)
        self.length = random.randint(10, max(11, HEIGHT))
        self.chars = [random.choice(CHARS) for _ in range(self.length)]

    def update(self):
        # Двигаем каплю вниз
        self.y += 1
        if self.y - self.length > HEIGHT:
            self.reset_column()

        # Исправлено: теперь idx гарантированно не выйдет за границы self.chars
        if random.random() < 0.3 and self.chars:
            idx = random.randint(0, len(self.chars) - 1)
            self.chars[idx] = random.choice(CHARS)

def generate_matrix_frame(columns):
    """Генерирует один текстовый кадр Матрицы"""
    grid = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]

    for col in columns:
        col.update()
        for i in range(col.length):
            current_y = col.y - i
            if 0 <= current_y < HEIGHT:
                # Защита от разъезда индексов в цикле отрисовки
                if i >= len(col.chars):
                    break
                char = col.chars[i]
                
                if i == 0:
                    grid[current_y][col.x] = f"[bold white]{char}[/]"
                elif i < 3:
                    grid[current_y][col.x] = f"[bold green]{char}[/]"
                elif i < col.length * 0.6:
                    grid[current_y][col.x] = f"[green]{char}[/]"
                else:
                    grid[current_y][col.x] = f"[dark_green]{char}[/]"

    output_lines = [Text.from_markup("".join(row)) for row in grid]
    return Text("\n").join(output_lines)

def main():
    columns = [MatrixColumn(x) for x in range(0, WIDTH, 2)]

    with console.screen():
        console.show_cursor(False)
        
        # Фиксируем время старта анимации
        start_time = time.time()
        
        with Live(generate_matrix_frame(columns), refresh_per_second=20, auto_refresh=False) as live:
            try:
                # Цикл работает пока не пройдут 10 секунд
                while time.time() - start_time < DURATION:
                    live.update(generate_matrix_frame(columns))
                    live.refresh()
                    time.sleep(SPEED)
            except KeyboardInterrupt:
                pass
            finally:
                console.show_cursor(True)

