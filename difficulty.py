# difficulty.py
import random

# ── Operation‑only scoring ───────────────────────────────────────────────────
WEIGHTS = {'+':1, '-':1, '*':2, '/':2, '**':4}

# ── Build a stand‑alone expression of exact cost `s` ─────────────────────────
def _build_standalone(s: int):
    """Return (expr:str, answer:float) with exactly cost s."""
    if s == 1:
        a,b = random.randint(1,20), random.randint(1,20)
        op  = random.choice(['+','-'])
        expr = f"{a}{op}{b}"
        return expr, float(eval(expr))
    if s == 2:
        a,b = random.randint(2,12), random.randint(2,12)
        op  = random.choice(['*','/'])
        if op == '/' and b == 0 or (op=='/' and a % b != 0):
            b = random.choice([d for d in range(1,13) if a % d == 0])
        expr = f"{a}{op}{b}"
        return expr, float(eval(expr))
    # for s >= 3: split into 1 + (s-1)
    expr1, ans1 = _build_standalone(1)
    expr2, ans2 = _build_standalone(s-1)
    expr = f"({expr1})+({expr2})"
    return expr, ans1 + ans2

# ── Build a single‑blank puzzle of cost `s` ───────────────────────────────────
def _build_dependent(s: int, prev_ids, answers):
    """
    Return (expr, answer) so that expr contains exactly one '__'
    referencing one random id from prev_ids, and total cost = s.
    """
    dep = random.choice(prev_ids)
    val = answers[dep]

    # pick any operator whose weight <= s
    ops = [op for op,w in WEIGHTS.items() if w <= s]
    op = random.choice(ops)
    w  = WEIGHTS[op]
    rem = s - w

    # handle rem==0 as a degenerate constant
    if rem == 0:
        if op in ('+','-'):
            expr = f"__{op}0"
            ans  = val
        else:  # '*' or '/'
            expr = f"__{op}1"
            ans  = val
        return expr, ans

    # build a standalone sub‐expr costing rem
    sub, sub_ans = _build_standalone(rem)
    # assemble
    expr = f"__{op}({sub})"
    # compute answer
    if op == '/':
        ans = val / sub_ans
    else:
        ans = float(eval(f"{val}{op}{sub_ans}"))
    return expr, ans

# ── Build the final multi‑blank puzzle of cost `s` ──────────────────────────
def _build_final(s: int, prev_ids, answers):
    """
    Return (expr, answer) so that expr contains blanks for EVERY id in prev_ids,
    and the total operation cost = s, compactly.
    """
    k = len(prev_ids)
    # base blank chain: "__+__+__...+__" has cost = (k-1)*WEIGHTS['+']
    base = " + ".join(["__"] * k)
    base_cost = (k - 1) * WEIGHTS['+']
    rem = s - base_cost

    if rem > 0:
        # tack on a single sub‐expr of cost rem
        sub, sub_ans = _build_standalone(rem)
        expr = f"({base})+({sub})"
        ans  = sum(answers[i] for i in prev_ids) + sub_ans
    elif rem == 0:
        expr = base
        ans  = sum(answers[i] for i in prev_ids)
    else:
        # need to subtract a sub‐expr costing -rem
        sub, sub_ans = _build_standalone(-rem)
        expr = f"({base})-({sub})"
        ans  = sum(answers[i] for i in prev_ids) - sub_ans

    return expr, ans

# ── Main generator ───────────────────────────────────────────────────────────
def generate_rounds(n_rounds: int):
    """
    Returns List[List[puzzle_dict]].
    Each puzzle_dict has:
      id, expression, answer, dependencies, has_submit, difficulty
    """
    rounds = []
    next_id = 1

    for D in range(1, n_rounds + 1):
        # 1) decide box count B = between D/6 and D/4 (at least 1)
        low  = max(1, D // 6)
        high = max(1, D // 4)
        B    = random.randint(low, high)

        # if only one box, just standalone of cost D
        if B == 1:
            expr, ans = _build_standalone(D)
            rounds.append([{
                'id':           next_id,
                'expression':   expr,
                'answer':       ans,
                'dependencies': [],
                'has_submit':   True,
                'difficulty':   D
            }])
            next_id += 1
            continue

        # 2) partition D into B scores, with scores[0]=1
        scores = [1] * B
        rem    = D - B
        while rem > 0:
            i = random.randrange(1, B)
            scores[i] += 1
            rem -= 1

        puzzles = []
        answers = {}

        # 3) slots 1..B-1 (index 0..B-2): dependent for slots>=1
        for idx in range(B - 1):
            s = scores[idx]
            if idx == 0:
                # opener must be standalone
                expr, ans = _build_standalone(s)
                deps = []
                submit = False
            else:
                deps = [puzzles[random.randrange(idx)]['id'] for _ in (0,)]  # pick one prior
                expr, ans = _build_dependent(s, deps, answers)
                submit = False

            puzzles.append({
                'id':           next_id,
                'expression':   expr,
                'answer':       ans,
                'dependencies': deps,
                'has_submit':   submit,
                'difficulty':   s
            })
            answers[next_id] = ans
            next_id += 1

        # 4) final slot (idx B-1): multi‐blank composite
        s_final = scores[B - 1]
        prev_ids = [pz['id'] for pz in puzzles]
        expr, ans = _build_final(s_final, prev_ids, answers)
        puzzles.append({
            'id':           next_id,
            'expression':   expr,
            'answer':       ans,
            'dependencies': prev_ids,
            'has_submit':   True,
            'difficulty':   s_final
        })
        answers[next_id] = ans
        next_id += 1

        rounds.append(puzzles)

    return rounds
