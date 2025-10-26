class GameController:
    def __init__(self, root, player_name, puzzles):
        self.root = root
        self.player_name = player_name
        self.puzzles = puzzles
        self.context = {}  # Stores all player inputs
        self.entries = {}  # Stores Entry widgets for updating later
        self.windows = {}  # Reference to windows for later updates

        self.display_all_puzzles()

    def display_all_puzzles(self):
        for i, puzzle in enumerate(self.puzzles):
            self.show_puzzle_window(puzzle, is_last=(i == len(self.puzzles) - 1))

    def show_puzzle_window(self, puzzle, is_last=False):
        win = tk.Toplevel(self.root)
        win.title(f"Puzzle {puzzle['id']}")
        win.geometry("400x200")
        win.resizable(False, False)

        # Expression label
        expr = puzzle['expression']
        label_var = tk.StringVar(value=f"Puzzle {puzzle['id']}: {expr}")
        lbl = tk.Label(win, textvariable=label_var, font=("Georgia", 14), wraplength=350)
        lbl.pack(pady=10)

        entry = tk.Entry(win, font=("Georgia", 12))
        entry.pack(pady=5)
        self.entries[puzzle["id"]] = entry
        self.windows[puzzle["id"]] = win

        feedback = tk.Label(win, text="", font=("Georgia", 10), fg="red")
        feedback.pack(pady=5)

        def final_check():
            all_correct = True
            for p in self.puzzles:
                user_input = self.entries[p["id"]].get()
                try:
                    val = float(user_input)
                    self.context[p["id"]] = val
                    expected = p["solution_fn"](self.context)
                    if abs(val - expected) > 0.001:
                        all_correct = False
                        feedback.config(text=f"Oops! Puzzle {p['id']} is incorrect.")
                        break
                except Exception as e:
                    feedback.config(text=f"Puzzle {p['id']} caused an error.")
                    all_correct = False
                    break

            if all_correct:
                messagebox.showinfo("Woohoo, Sugar! 💃", "You got every answer just right!")
                self.root.quit()

        if is_last:
            submit_btn = tk.Button(win, text="Submit Answer 💬", command=final_check)
            submit_btn.pack(pady=10)

        win.grab_set()
        win.focus_force()
