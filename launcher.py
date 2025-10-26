from difficulty import generate_puzzles_for_rounds

puzzles = generate_puzzles_for_rounds(30)
for p in puzzles:
    print(f"Puzzle {p['id']} | Difficulty: {p['difficulty']} | Expr: {p['expression']}")
