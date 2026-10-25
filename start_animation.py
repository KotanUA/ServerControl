import random
import time
from rich.console import Console
from rich.live import Live
from rich.text import Text

# ASCII-арт для ServerControl
TITLE_ART = [
    r"╔════╗╔═══╗╔═══╗╔═╗ ╔═╗╔═══╗╔═══╗   ╔═══╗╔═══╗╔╗  ╔╗╔════╗╔═══╗╔═══╗╔╗   ",
    r"║╔══╗║║╔═╗║║╔═╗║║║╚═╝║║║╔══╝║╔═╗║   ║╔═╗║║╔═╗║║╚╗ ║║║╔══╗║║╔═╗║║╔═╗║║║   ",
    r"║╚══╗║║╚═╝║║╚═╝║║╔╗ ╔╗║║╚══╗║╚═╝║   ║║ ╚╝║║ ║║║╔╗╚╝║║╚══╗║║╚═╝║║║ ║║║║   ",
    r"╚══╗║║║╔══╝║╔╗╔╝║║║ ║║║║╔══╝║╔╗╔╝   ║║ ╔╗║║ ║║║║╚╗║║╚══╗║║╔╗╔╝║║ ║║║║  ╔╗",
    r"███╗║║║║   ║║║║ ║║███╗║║███╗║║║║    ║╚═╝║║╚═╝║║║ ║║║███╗║║║║║ ║╚═╝║║███╗║",
    r"╚══╝╚╝╚╝   ╚╝╚╝ ╚╝╚══╝╚╝╚══╝╚╝╚╝    ╚═══╝╚═══╝╚╝ ╚═╝╚══╝╚╝╚╝╚╝╚═══╝╚═══╝╝"
]

SUBTITLE = "v1.0"

try:
    from pyfiglet import Figlet

    f = Figlet(font="slant")
    art = f.renderText("ServerControl").splitlines()
    if art:
        TITLE_ART = art
except ImportError:
    pass

console = Console()

WIDTH, HEIGHT = console.size
WIDTH = WIDTH - 1
SPEED = 0.05
DURATION = 3

CHARS = [chr(i) for i in range(0xFF66, 0xFF9D)] + [str(i) for i in range(10)]


class MatrixColumn:

    def __init__(self, x):
        self.x = x
        self.reset_column(initial=True)

    def reset_column(self, initial=False):
        self.y = (
            random.randint(-HEIGHT, 0) if initial else random.randint(-20, 0)
        )
        self.speed = random.randint(1, 3)
        self.length = random.randint(10, max(11, HEIGHT))
        self.chars = [random.choice(CHARS) for _ in range(self.length)]

    def update(self):
        self.y += 1
        if self.y - self.length > HEIGHT:
            self.reset_column()

        if random.random() < 0.3 and self.chars:
            idx = random.randint(0, len(self.chars) - 1)
            self.chars[idx] = random.choice(CHARS)


def generate_matrix_frame(columns):
    grid_chars = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]
    grid_styles = [["" for _ in range(WIDTH)] for _ in range(HEIGHT)]

    # 1. Рендерим дождь
    for col in columns:
        col.update()
        for i in range(col.length):
            current_y = col.y - i
            if 0 <= current_y < HEIGHT:
                if i >= len(col.chars):
                    break
                grid_chars[current_y][col.x] = col.chars[i]

                if i == 0:
                    grid_styles[current_y][col.x] = "bold white"
                elif i < 3:
                    grid_styles[current_y][col.x] = "bold green"
                elif i < col.length * 0.6:
                    grid_styles[current_y][col.x] = "green"
                else:
                    grid_styles[current_y][col.x] = "dark_green"

    # 2. Накладываем баннер ServerControl
    art_height = len(TITLE_ART)
    art_width = max(len(line) for line in TITLE_ART) if art_height > 0 else 0

    start_y = (HEIGHT - art_height - 2) // 2
    start_x = (WIDTH - art_width) // 2

    if start_y >= 0 and start_x >= 0:
        for dy, line in enumerate(TITLE_ART):
            target_y = start_y + dy
            if 0 <= target_y < HEIGHT:
                for dx, char in enumerate(line):
                    target_x = start_x + dx
                    if 0 <= target_x < WIDTH and char != " ":
                        grid_chars[target_y][target_x] = char
                        grid_styles[target_y][target_x] = "bold white"

        # 3. Накладываем подпись v1.0 под баннером
        sub_y = start_y + art_height + 1
        sub_x = (WIDTH - len(SUBTITLE)) // 2
        if 0 <= sub_y < HEIGHT and sub_x >= 0:
            for dx, char in enumerate(SUBTITLE):
                target_x = sub_x + dx
                if 0 <= target_x < WIDTH:
                    grid_chars[sub_y][target_x] = char
                    grid_styles[sub_y][target_x] = "bold cyan"

    # 4. Сборка итогового кадра
    frame_text = Text()
    for y in range(HEIGHT):
        for x in range(WIDTH):
            char = grid_chars[y][x]
            style = grid_styles[y][x]
            frame_text.append(char, style=style)
        if y < HEIGHT - 1:
            frame_text.append("\n")

    return frame_text


def main():
    # Шаг в 3 колонки, чтобы дождь не перекрывал буквы слишком плотно
    columns = [MatrixColumn(x) for x in range(0, WIDTH, 3)]

    with console.screen():
        console.show_cursor(False)
        start_time = time.time()

        with Live(
            generate_matrix_frame(columns),
            refresh_per_second=20,
            auto_refresh=False,
        ) as live:
            try:
                while time.time() - start_time < DURATION:
                    live.update(generate_matrix_frame(columns))
                    live.refresh()
                    time.sleep(SPEED)
            except KeyboardInterrupt:
                pass
            finally:
                console.show_cursor(True)


if __name__ == "__main__":
    main()