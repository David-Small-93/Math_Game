import tkinter as tk
from tkinter import ttk, messagebox
from difficulty import generate_rounds

class PuzzleWin:
    def __init__(self, root, puzzle, ctx, refresh_cb, submit_cb):
        self.pz, self.ctx       = puzzle, ctx
        self.refresh_all        = refresh_cb
        self.submit_round       = submit_cb

        self.win = tk.Toplevel(root)
        self.win.title(f"Puzzle {puzzle['id']}")
        self.win.geometry("400x200")
        self.win.resizable(False, False)

        self.lbl_var = tk.StringVar()
        tk.Label(self.win, textvariable=self.lbl_var,
                 font=("Georgia",14), wraplength=340).pack(pady=10)

        self.entry = tk.Entry(self.win, font=("Georgia",12))
        self.entry.pack(pady=5)
        self.entry.bind("<KeyRelease>", self._live_update)

        self.feedback = tk.Label(self.win, font=("Georgia",10), fg="red")
        self.feedback.pack()

        if puzzle['has_submit']:
            tk.Button(self.win, text="Submit 💬",
                      command=self.submit_round).pack(pady=8)

        self._update_label()
        self.win.focus_force()

    def _update_label(self):
        expr = self.pz['expression']
        for d in self.pz['dependencies']:
            if d in self.ctx:
                expr = expr.replace("__", str(self.ctx[d]), 1)
        self.lbl_var.set(expr)

    def _live_update(self, event):
        txt = self.entry.get().strip()
        try:
            self.ctx[self.pz['id']] = float(txt)
        except ValueError:
            self.ctx.pop(self.pz['id'], None)
        self.refresh_all()

class GameController:
    def __init__(self, root, rounds):
        self.root        = root
        self.rounds      = rounds
        self.ctx         = {}
        self.round_index = 0

        self._print_rounds()   # ← show all rounds in console
        self._launch_round()

    def _print_rounds(self):
        for i, rnd in enumerate(self.rounds, start=1):
            print(f"\n=== Round {i} (difficulty={i}) ===")
            for p in rnd:
                print(f"  [{p['difficulty']}] Puzzle {p['id']}: {p['expression']}   deps={p['dependencies']}")
        print("\nGood luck!\n")

    def _launch_round(self):
        self.windows = []
        for pz in self.rounds[self.round_index]:
            w = PuzzleWin(self.root, pz, self.ctx,
                          refresh_cb   = self._refresh_all,
                          submit_cb    = self._validate_round)
            self.windows.append(w)

    def _refresh_all(self):
        for w in self.windows:
            w._update_label()

    def _validate_round(self):
        wrong = []
        for pz in self.rounds[self.round_index]:
            if pz['id'] not in self.ctx or abs(self.ctx[pz['id']] - pz['answer']) > 1e-6:
                wrong.append(pz['id'])

        if wrong:
            messagebox.showerror("Incorrect",
                f"One or more answers are wrong.\nCheck puzzles: {wrong}")
            return

        for w in self.windows:
            if w.win.winfo_exists():
                w.win.destroy()

        self.round_index += 1
        if self.round_index >= len(self.rounds):
            messagebox.showinfo("Finished", "All rounds solved – great job!")
            self.root.quit()
        else:
            self._launch_round()

def ask_rounds(root):
    dlg = tk.Toplevel(root)
    dlg.title("Rounds")
    dlg.grab_set()
    tk.Label(dlg, text="How many rounds?", font=('Georgia',12)).pack(pady=10)
    var = tk.IntVar(value=15)
    for opt in [15,30,50,100,200,500]:
        ttk.Radiobutton(dlg, text=str(opt), variable=var, value=opt)\
           .pack(anchor='w', padx=30)
    ttk.Button(dlg, text="OK", command=dlg.destroy).pack(pady=12)
    root.wait_window(dlg)
    return var.get()

def main():
    root = tk.Tk()
    root.title("Many Math Messages")
    root.geometry("220x90")
    root.resizable(False, False)

    def confirm_quit():
        if messagebox.askyesno("Quit", "End the game?"):
            root.quit()

    tk.Label(root, text="Game running…", font=('Georgia',11))\
      .pack(pady=(12,4))
    tk.Button(root, text="Quit Game", command=confirm_quit).pack()
    root.protocol("WM_DELETE_WINDOW", confirm_quit)

    rounds = ask_rounds(root)
    GameController(root, generate_rounds(rounds))
    root.mainloop()

if __name__ == '__main__':
    main()
