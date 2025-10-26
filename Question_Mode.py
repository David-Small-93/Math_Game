"""
questions_mode.py — COMPLETE GAME BUILD

This single file includes:
  • Question banks grouped by point value (edit/extend as you like)
  • Knapsack-style selector to compose rounds that hit exact point totals
  • Round generator returning your familiar puzzle_dict format
  • A minimal-yet-complete tkinter GameController and windowing
  • Simple startup dialog for player name, allowed point tiers, and targets

You can run this file directly: `python questions_mode.py`
Or import `generate_question_rounds()` elsewhere.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple, Optional, Set

# ─────────────────────────────────────────────────────────────────────────────
# 1) QUESTION BANK (edit these or load from JSON/CSV)
# ─────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class QA:
    id: str
    text: str
    answer: str  # store canonical answer as string for simplicity

# Example 1‑point questions
BANK_1PT: List[QA] = [
    QA("1a", "2 + 3 = ?", "5"),
    QA("1b", "7 − 4 = ?", "3"),
    QA("1c", "5 + 0 = ?", "5"),
    QA("1d", "9 − 9 = ?", "0"),
    QA("1e", "3 + 6 = ?", "9"),
]

# Example 2‑point questions
BANK_2PT: List[QA] = [
    QA("2a", "6 × 3 = ?", "18"),
    QA("2b", "20 ÷ 5 = ?", "4"),
    QA("2c", "(4 + 5) − 2 = ?", "7"),
]

# Example 3‑point questions
BANK_3PT: List[QA] = [
    QA("3a", "(3 × 4) + 7 = ?", "19"),
    QA("3b", "(18 ÷ 3) × 2 = ?", "12"),
]

QUESTION_BANK: Dict[int, List[QA]] = {1: BANK_1PT, 2: BANK_2PT, 3: BANK_3PT}

# ─────────────────────────────────────────────────────────────────────────────
# 2) SELECTOR: choose questions whose total points equals a target (0/1 knapsack)
# ─────────────────────────────────────────────────────────────────────────────

def pick_questions_for_total(
    target_points: int,
    bank: Dict[int, List[QA]],
    allowed_points: Optional[Set[int]] = None,
    rng: Optional[random.Random] = None,
) -> List[Tuple[int, QA]]:
    """Return a list of (points, QA) whose point sum == target_points.

    - allowed_points limits which point values may be used (e.g., {1,2}).
    - Uses each QA at most once. If insufficient stock exists to hit the sum,
      raises ValueError.
    - Randomizes within availability so repeated calls vary the composition.
    """
    rng = rng or random.Random()

    # Filter bank by allowed points
    choices: Dict[int, List[QA]] = {}
    for pts, items in bank.items():
        if allowed_points is None or pts in allowed_points:
            items_copy = items[:]
            rng.shuffle(items_copy)
            choices[pts] = items_copy

    if not choices:
        raise ValueError("No allowed point values available.")

    # Quick reachability check by coin values alone (optimistic)
    if not _is_sum_possible(target_points, sorted(choices.keys())):
        raise ValueError(
            f"No point-value composition found for total={target_points} with allowed={sorted(choices.keys())}"
        )

    # Flatten items for 0/1 exact-sum DP
    flat: List[Tuple[int, QA]] = []
    for pts, items in choices.items():
        flat.extend((pts, q) for q in items)

    dp: List[Optional[int]] = [None] * (target_points + 1)
    dp[0] = -1

    for idx, (pts, _q) in enumerate(flat):
        for s in range(target_points, pts - 1, -1):
            if dp[s - pts] is not None and dp[s] is None:
                dp[s] = idx

    if dp[target_points] is None:
        raise ValueError("Insufficient questions in the bank to hit the requested total.")

    # Reconstruct selection
    picked: List[Tuple[int, QA]] = []
    s = target_points
    used = set()
    while s > 0:
        idx = dp[s]
        if idx is None:
            raise RuntimeError("Reconstruction failed.")
        pts, qa = flat[idx]
        if idx in used:
            raise RuntimeError("Item reused during reconstruction; logic bug.")
        used.add(idx)
        picked.append((pts, qa))
        s -= pts

    rng.shuffle(picked)
    return picked


def _is_sum_possible(total: int, coin_values: Sequence[int]) -> bool:
    reachable = [False] * (total + 1)
    reachable[0] = True
    for v in coin_values:
        for s in range(v, total + 1):
            if reachable[s - v]:
                reachable[s] = True
    return reachable[total]

# ─────────────────────────────────────────────────────────────────────────────
# 3) Round generator producing your usual puzzle_dict format.
# ─────────────────────────────────────────────────────────────────────────────

def generate_question_rounds(
    targets: Sequence[int],
    *,
    bank: Dict[int, List[QA]] = QUESTION_BANK,
    allowed_points: Optional[Set[int]] = None,
    start_id: int = 1,
    rng: Optional[random.Random] = None,
) -> List[List[dict]]:
    """Return List[List[puzzle_dict]] where each inner list forms a round whose
    question points sum to the corresponding target in `targets`.

    Each puzzle_dict has fields compatible with your existing UI layer:
      id, expression (question text), answer (string), dependencies=[]
      has_submit (True on last question of the round), difficulty=points
    """
    rng = rng or random.Random()
    rounds: List[List[dict]] = []
    next_id = start_id

    for total in targets:
        picks = pick_questions_for_total(total, bank, allowed_points, rng)
        puzzles: List[dict] = []
        for i, (pts, qa) in enumerate(picks):
            puzzles.append({
                'id':           next_id,
                'expression':   qa.text,
                'answer':       qa.answer,
                'dependencies': [],
                'has_submit':   (i == len(picks) - 1),
                'difficulty':   pts,
            })
            next_id += 1
        rounds.append(puzzles)

    return rounds

# ─────────────────────────────────────────────────────────────────────────────
# 4) Minimal window + validation helpers for text answers
# ─────────────────────────────────────────────────────────────────────────────
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, simpledialog
except Exception:  # pragma: no cover (allows importing without Tk on headless CI)
    tk = None
    ttk = None
    messagebox = None
    simpledialog = None

class QuestionWin:
    """Minimal window: shows a text question and accepts a string answer.
    Compatible with the puzzle_dict produced above.
    """
    def __init__(self, root, puzzle: dict, ctx: dict, refresh_cb, submit_cb):
        if tk is None:
            raise RuntimeError("tkinter not available in this environment.")
        self.pz = puzzle
        self.win = tk.Toplevel(root)
        self.win.title(f"Q{puzzle['id']} ({puzzle['difficulty']} pt)")
        self.win.geometry("420x220")
        self.win.resizable(False, False)

        tk.Label(self.win, text=puzzle['expression'], font=("Georgia", 14), wraplength=360).pack(pady=10)
        self.entry = tk.Entry(self.win, font=("Georgia", 12))
        self.entry.pack(pady=6)

        self.feedback = tk.Label(self.win, text="", font=("Georgia", 10), fg="red")
        self.feedback.pack(pady=4)

        if puzzle['has_submit']:
            tk.Button(self.win, text="Submit 💬", command=submit_cb).pack(pady=8)

    def get_text(self) -> str:
        return self.entry.get().strip()


def validate_round_text_answers(puzzles: Sequence[dict], answers_by_id: Dict[int, str]) -> Tuple[bool, List[int]]:
    """Check each puzzle's text answer (case‑insensitive, trimmed).
    Returns (all_correct, wrong_ids).
    """
    wrong: List[int] = []
    for p in puzzles:
        pid = p['id']
        if pid not in answers_by_id:
            wrong.append(pid)
            continue
        expected = str(p['answer']).strip().lower()
        got = str(answers_by_id[pid]).strip().lower()
        if expected != got:
            wrong.append(pid)
    return (len(wrong) == 0, wrong)

# ─────────────────────────────────────────────────────────────────────────────
# 5) COMPLETE GAME CONTROLLER
# ─────────────────────────────────────────────────────────────────────────────
class GameController:
    def __init__(self, root, rounds: List[List[dict]], player_name: str = "Player"):
        self.root = root
        self.rounds = rounds
        self.player_name = player_name
        self.answers: Dict[int, str] = {}
        self.round_idx = 0
        self.windows: List[QuestionWin] = []
        self._launch_round()

    def _launch_round(self):
        self._close_all()
        self.windows = []
        for pz in self.rounds[self.round_idx]:
            w = QuestionWin(self.root, pz, {}, None, submit_cb=self._validate_and_continue)
            self.windows.append(w)

    def _close_all(self):
        for w in getattr(self, 'windows', []):
            if hasattr(w, 'win') and w.win.winfo_exists():
                w.win.destroy()

    def _validate_and_continue(self):
        for w in self.windows:
            self.answers[w.pz['id']] = w.get_text()
        ok, wrong = validate_round_text_answers(self.rounds[self.round_idx], self.answers)
        if not ok:
            messagebox.showerror("Incorrect", f"One or more answers are wrong. Check puzzles: {wrong}")
            return
        self._close_all()
        self.round_idx += 1
        if self.round_idx >= len(self.rounds):
            messagebox.showinfo("Finished", f"All rounds solved – great job, {self.player_name}!")
            self.root.quit()
        else:
            self._launch_round()

# ─────────────────────────────────────────────────────────────────────────────
# 6) MAIN ENTRY POINT (standalone runnable)
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if tk is None:
        raise SystemExit("tkinter is required to run this game.")

    root = tk.Tk()
    root.title("Questions Mode — Point-Based Rounds")
    root.geometry("300x140")
    root.resizable(False, False)

    # Ask for player name
    player_name = simpledialog.askstring("Welcome", "What’s your name?") or "Player"

    # Ask allowed points tier
    tier = tk.StringVar(value="1,2,3")
    targets_str = tk.StringVar(value="5,7,6")

    dlg = tk.Toplevel(root)
    dlg.title("Game Setup")
    dlg.resizable(False, False)
    tk.Label(dlg, text="Allowed point values (comma‑sep):", font=("Georgia", 10)).pack(pady=(10,2))
    e1 = tk.Entry(dlg, textvariable=tier)
    e1.pack(padx=16)
    tk.Label(dlg, text="Round totals (comma‑sep):", font=("Georgia", 10)).pack(pady=(10,2))
    e2 = tk.Entry(dlg, textvariable=targets_str)
    e2.pack(padx=16)

    proceed = tk.BooleanVar(value=False)

    def ok():
        proceed.set(True)
        dlg.destroy()

    def cancel():
        dlg.destroy()
        root.quit()

    row = tk.Frame(dlg)
    row.pack(pady=10)
    ttk.Button(row, text="Start", command=ok).pack(side=tk.LEFT, padx=6)
    ttk.Button(row, text="Cancel", command=cancel).pack(side=tk.LEFT, padx=6)

    dlg.grab_set()
    root.wait_variable(proceed)
    if not proceed.get():
        raise SystemExit

    try:
        allowed_points = {int(x.strip()) for x in tier.get().split(',') if x.strip()}
        targets = [int(x.strip()) for x in targets_str.get().split(',') if x.strip()]
    except ValueError:
        messagebox.showerror("Input Error", "Please enter only integers (comma‑separated).")
        root.quit()
        raise SystemExit

    try:
        rounds = generate_question_rounds(targets, allowed_points=allowed_points)
    except ValueError as e:
        messagebox.showerror("Setup Error", str(e))
        root.quit()
        raise SystemExit

    # Small header window
    tk.Label(root, text=f"Hello, {player_name}!", font=("Georgia", 12)).pack(pady=(14,6))
    ttk.Button(root, text="Begin Rounds", command=lambda: GameController(root, rounds, player_name)).pack()

    def on_close():
        if messagebox.askyesno("Quit", "End the game?"):
            root.quit()
    root.protocol("WM_DELETE_WINDOW", on_close)

    root.mainloop()
