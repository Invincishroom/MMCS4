from enum import Enum

class Colors(Enum):
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    RESET = "\033[0m"
    ORANGE = "\033[38;5;208m"
    PINK= "\033[38;5;200m"
    PURPLE = "\033[38;5;129m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    ITALIC = "\033[3m"

    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"
    BG_ORANGE = "\033[48;5;208m"
    BG_PINK = "\033[48;5;200m"
    BG_PURPLE = "\033[48;5;129m"
    BG_RESET = "\033[49m"
class ColorMsg:
    @staticmethod
    def color_text(text, color):
        return f"{color.value}{text}{Colors.RESET.value}"

    @staticmethod
    def print_colored(text, color=Colors.RESET):
        print(ColorMsg.color_text(text, color))
    
    @staticmethod
    def print_multiple_colored(texts, colors):
        for text, color in zip(texts, colors):
            print(ColorMsg.color_text(text, color), end=' ')
        print()
    
    @staticmethod
    def return_colored_texts(texts, colors):
        return " ".join([ColorMsg.color_text(text, color) for text, color in zip(texts, colors)])

if __name__ == "__main__":
    ColorMsg.print_colored("This is red text", Colors.RED)
    ColorMsg.print_colored("This is green text", Colors.GREEN)
    ColorMsg.print_colored("This is bold text", Colors.BOLD)
    ColorMsg.print_colored("This is underlined text", Colors.UNDERLINE)
    ColorMsg.print_colored("This is italic text", Colors.ITALIC)
    ColorMsg.print_colored("This is orange text", Colors.ORANGE)
    ColorMsg.print_colored("This is pink text", Colors.PINK)
    ColorMsg.print_colored("This is purple text", Colors.PURPLE)
    
    ColorMsg.print_colored("    ", Colors.BG_RED)
    ColorMsg.print_colored("    ", Colors.BG_GREEN)
    ColorMsg.print_colored("    ", Colors.BG_YELLOW)
    ColorMsg.print_colored("    ", Colors.BG_BLUE)

    ColorMsg.print_multiple_colored(
        ["This is red text", "This is green text", "This is blue text"],
        [Colors.RED, Colors.GREEN, Colors.BLUE]
    )

    colored_texts = ColorMsg.return_colored_texts(
        ["This is red text", "This is green text", "This is blue text"],
        [Colors.RED, Colors.GREEN, Colors.BLUE]
    )
    print(colored_texts)