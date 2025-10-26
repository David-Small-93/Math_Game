import tkinter as tk
from tkinter import simpledialog, messagebox
import random

from puzzles import (
    puzzle_d1_1,
    puzzle_d1_2,
    puzzle_d1_3,
    puzzle_d2_1,
    puzzle_d2_2,
    puzzle_d2_3,
    puzzle_d3_1,
    puzzle_d3_2,
    puzzle_d3_3,
)

class MessageWindow:
    def __init__(self, root, on_quit_callback):
        self.root = root
        self.win = tk.Toplevel(root)
        self.win.title("Quit Game?")
        self.win.geometry("400x250")
        self.win.configure(bg="#fff0f5")
        self.win.resizable(False, False)

        self.on_quit_callback = on_quit_callback

        self.text = tk.Text(self.win, width=50, height=10, state="disabled", bg="#fff0f5")
        self.text.pack(padx=10, pady=10)

        self.quit_button = tk.Button(self.win, text="Quit Game", command=self.confirm_quit)
        self.quit_button.pack(pady=(0, 10))

        self.append_message("Game has begun... hang tight, sugar.")

        # Ensure it's visible and doesn't get blocked
        self.win.lift()
        self.win.focus_force()
        self.win.attributes("-topmost", True)
        self.win.after(100, lambda: self.win.attributes("-topmost", False))

        self.win.protocol("WM_DELETE_WINDOW", self.confirm_quit)

    def append_message(self, msg):
        self.text.config(state="normal")
        self.text.insert(tk.END, f"{msg}\n")
        self.text.see(tk.END)
        self.text.config(state="disabled")

    def confirm_quit(self):
        if messagebox.askyesno("Hold up now...", "Are you *sure* you wanna quit, darlin'?"):
            self.on_quit_callback()


class GameController:
    def __init__(self, root, player_name):
        self.root = root
        self.player_name = player_name
        self.current_index = 0

        easy = random.sample([puzzle_d1_1, puzzle_d1_2, puzzle_d1_3], 2)
        medium = random.sample([puzzle_d2_1, puzzle_d2_2, puzzle_d2_3], 2)
        hard = random.sample([puzzle_d3_1, puzzle_d3_2, puzzle_d3_3], 2)

        self.puzzle_sequence = easy + medium + hard
        self.message_window = MessageWindow(root, self.quit_game)

        print("[GameController] Puzzle sequence loaded:")
        for i, p in enumerate(self.puzzle_sequence, 1):
            print(f"  {i}. {p.__name__}")

    def start(self):
        print("[GameController] Starting game")
        self.run_next()

    def run_next(self):
        if self.current_index < len(self.puzzle_sequence):
            puzzle = self.puzzle_sequence[self.current_index]
            msg = f"Puzzle {self.current_index + 1} started: {puzzle.__name__}"
            print(f"[GameController] {msg}")
            self.message_window.append_message(msg)

            self.current_index += 1
            instance = puzzle.run(self.root, self.player_name, self)
            self.root.after(500, lambda: self.verify_window(instance))
        else:
            msg = f"All done, {self.player_name}! 💐"
            print(f"[GameController] {msg}")
            self.message_window.append_message(msg)
            messagebox.showinfo("All Done!", msg)
            self.root.quit()

    def verify_window(self, instance):
        if hasattr(instance, "win") and isinstance(instance.win, tk.Toplevel):
            if instance.win.winfo_exists():
                title = instance.win.title()
                self.message_window.append_message(f"Puzzle window is open: {title}")
            else:
                self.message_window.append_message("⚠️ Puzzle window was closed too soon!")
        else:
            self.message_window.append_message("⚠️ Puzzle did not return a proper window.")

    def quit_game(self):
        print("[GameController] Quitting game from message window")
        self.root.quit()


# --- Main Entry Point ---

print("[Main] Starting up the game...")
root = tk.Tk()

# 🔥 Replace withdraw with safe hide
root.geometry("0x0+0+0")
root.overrideredirect(True)
root.lift()

player_name = simpledialog.askstring("Welcome, sugar 😘", "What’s your name, darlin'?")

if not player_name:
    player_name = "Sweetheart"

print(f"[Main] Player name: {player_name}")

game = GameController(root, player_name)
game.start()

root.mainloop()
