import math
import json
import matplotlib.pyplot as plt
from decimal import Decimal, localcontext

C = 0.37
R = 0.4
G = (math.sqrt(5) - 1) / 2


def value(f, x, cache):
    if x not in cache:
        cache[x] = f(x)
    return cache[x]


def enough_calls(cache, points, budget):
    if budget is None:
        return True
    new_points = 0
    for x in set(points):
        if x not in cache:
            new_points += 1
    return len(cache) + new_points + 1 <= budget


def make_answer(f, name, a, b, cache, history, steps, reason, eps=None, nodes=None):
    x_hat = (a + b) / 2
    f_hat = value(f, x_hat, cache)
    if eps is not None and b - a <= 2 * eps:
        reason = 'точность достигнута'
    return {
        'method': name, 'x_hat': x_hat, 'f_hat': f_hat,
        'left': a, 'right': b, 'L': b - a,
        'iterations': steps, 'Nf': len(cache),
        'stop_reason': reason, 'history': history,
        'required_nodes': nodes
    }


def save_step(history, a, b, c=None, d=None, fc=None, fd=None, kind=''):
    history.append({'a': a, 'b': b, 'L': b-a, 'c': c, 'd': d,
                    'fc': fc, 'fd': fd, 'kind': kind})


def grid_search(f, a, b, eps=None, budget=None):
    if budget is None:
        n = math.floor((b - a) / eps) + 1
    else:
        n = budget - 2

    nodes = n + 1

    if budget is None and nodes + 1 > 100000:
        return {'method': 'Сетка', 'x_hat': None, 'f_hat': None,
                'left': a, 'right': b, 'L': None, 'iterations': 0,
                'Nf': 0, 'stop_reason': 'превышен лимит',
                'history': [], 'required_nodes': nodes}

    h = (b - a) / n
    cache = {a: f(a), b: f(b)}
    history = []
    save_step(history, a, b, kind='начало')
    best_i = 0
    best_y = cache[a]

    for i in range(n + 1):
        if i == 0:
            x = a
        elif i == n:
            x = b
        else:
            x = a + i * h
        y = value(f, x, cache)
        if y < best_y:
            best_i = i
            best_y = y
        save_step(history, a, b, x, fc=y, kind='сетка')


    if best_i == 0:
        left = a
    else:
        left = a + (best_i - 1) * h

    if best_i == n:
        right = b
    else:
        right = a + (best_i + 1) * h
    save_step(history, left, right, kind='итог')
    if budget is None:
        reason = 'сетка проверена'
    else:
        reason = 'бюджет использован'
    return make_answer(f, 'Сетка', left, right, cache, history,
                       n + 1, reason, eps, nodes)


def dichotomy_search(f, a, b, eps=None, budget=None, delta=None):
    if delta is None:
        if eps is not None:
            delta = eps / 4
        else:
            delta = (b - a) * 1e-9

    cache = {a: f(a), b: f(b)}
    history = []
    save_step(history, a, b, kind='начало')
    steps = 0
    reason = 'округление'

    while steps < 1000:
        if eps is not None and b-a <= 2*eps:
            reason = 'точность достигнута'
            break
        c = (a+b-delta)/2
        d = (a+b+delta)/2
        if not a < c < d < b:
            break
        if not enough_calls(cache, [c, d], budget):
            reason = 'бюджет исчерпан'
            break
        fc = value(f, c, cache)
        fd = value(f, d, cache)
        if fc <= fd:
            b = d
        else:
            a = c
        steps += 1
        save_step(history, a, b, c, d, fc, fd, 'дихотомия')

    return make_answer(f, 'Дихотомия', a, b, cache, history, steps, reason, eps)


def golden_search(f, a, b, eps=None, budget=None):
    cache = {a: f(a), b: f(b)}
    history = []
    save_step(history, a, b, kind='начало')
    steps = 0
    reason = 'округление'
    c = b - G*(b-a)
    d = a + G*(b-a)

    while steps < 1000:
        if eps is not None and b-a <= 2*eps:
            reason = 'точность достигнута'
            break
        if not a < c < d < b:
            break
        if not enough_calls(cache, [c, d], budget):
            reason = 'бюджет исчерпан'
            break

        fc = value(f, c, cache)
        fd = value(f, d, cache)
        if fc <= fd:
            b = d
        else:
            a = c
        steps += 1
        save_step(history, a, b, c, d, fc, fd, 'золотое')

        if fc <= fd:
            d = c
            c = b - G*(b-a)
        else:
            c = d
            d = a + G*(b-a)

    return make_answer(f, 'Золотое', a, b, cache, history, steps, reason, eps)


def fibonacci_search(f, a, b, eps=None, budget=None):
    fib = [0, 1, 1, 2]
    if budget is None:
        target = 1.1*(b-a)/(2*eps)
        while fib[-1] < target or len(fib) < 5:
            fib.append(fib[-1] + fib[-2])
        m = len(fib) - 1
    else:
        m = max(4, budget - 2)
        while len(fib) <= m:
            fib.append(fib[-1] + fib[-2])

    cache = {a: f(a), b: f(b)}
    history = []
    save_step(history, a, b, kind='начало')
    steps = 0
    reason = 'шаги Фибоначчи закончились'

    if eps is not None and b-a <= 2*eps:
        return make_answer(f, 'Фибоначчи', a, b, cache, history, steps, reason, eps)

    c = a + fib[m-2]/fib[m]*(b-a)
    d = a + fib[m-1]/fib[m]*(b-a)
    while m > 3 and steps < 1000:
        if eps is not None and b-a <= 2*eps:
            break
        if not a < c < d < b:
            reason = 'округление'
            break
        if not enough_calls(cache, [c, d], budget):
            reason = 'бюджет исчерпан'
            break

        fc = value(f, c, cache)
        fd = value(f, d, cache)
        if fc <= fd:
            b = d
        else:
            a = c
        m -= 1
        steps += 1
        save_step(history, a, b, c, d, fc, fd, 'Фибоначчи')

        if fc <= fd:
            d = c
            c = a + fib[m-2]/fib[m]*(b-a) if m > 3 else d
        else:
            c = d
            d = a + fib[m-1]/fib[m]*(b-a) if m > 3 else c

    if m == 3:
        fc = value(f, c, cache)

    if m == 3 and (eps is None or b-a > 2*eps) and reason != 'бюджет исчерпан':
        second = c + max((b-a)*1e-5, 8*math.ulp(c))
        if a < c < second < b and enough_calls(cache, [second], budget):
            fd = value(f, second, cache)
            if fc <= fd:
                b = second
            else:
                a = c
            steps += 1
            save_step(history, a, b, c, second, fc, fd, 'последний шаг')
        elif budget is not None and not enough_calls(cache, [second], budget):
            reason = 'бюджет исчерпан'
        else:
            reason = 'округление'

    return make_answer(f, 'Фибоначчи', a, b, cache, history, steps, reason, eps)


def brent_search(f, a, b, eps):
    cache = {a: f(a), b: f(b)}
    history = []
    save_step(history, a, b, kind='начало')
    x = a + (1-G)*(b-a)
    w = v = x
    fx = fw = fv = value(f, x, cache)
    previous_step = 0
    last_step = 0
    steps = 0
    reason = 'лимит итераций'

    while steps < 1000:
        if b-a <= 2*eps:
            reason = 'точность достигнута'
            break
        mid = (a+b)/2
        tiny = max(4*math.ulp(x), eps*1e-4)
        kind = 'золотое'
        shift = None


        if x != w and x != v and w != v and abs(previous_step) > tiny:
            s1 = (fw-fx)/(w-x)
            s2 = (fv-fx)/(v-x)
            A = (s1-s2)/(w-v)
            B = s1-A*(w+x)
            if A > 0 and math.isfinite(A) and math.isfinite(B):
                point = -B/(2*A)
                if a+tiny < point < b-tiny and tiny <= abs(point-x) < abs(previous_step)/2:
                    shift = point-x
                    kind = 'парабола'

        if shift is None:
            if x >= mid:
                shift = (1 - G) * (a - x)
            else:
                shift = (1 - G) * (b - x)
        u = x+shift
        if not a+tiny < u < b-tiny or u == x:
            if x >= mid:
                shift = (1 - G) * (a - x)
            else:
                shift = (1 - G) * (b - x)
            u = x+shift
            kind = 'золотое'
        if not a < u < b or u == x:
            reason = 'округление'
            break

        fu = value(f, u, cache)
        old_x, old_fx = x, fx
        if fu < fx or (fu == fx and u < x):
            if u >= x:
                a = x
            else:
                b = x
            v, w, x = w, x, u
            fv, fw, fx = fw, fx, fu
        else:
            if u < x:
                a = u
            else:
                b = u
            if fu <= fw or w == old_x:
                v, w = w, u
                fv, fw = fw, fu
            elif fu <= fv or v == old_x or v == w:
                v, fv = u, fu

        if kind == 'парабола':
            previous_step = last_step
        else:
            previous_step = shift
        last_step = shift
        steps += 1
        save_step(history, a, b, old_x, u, old_fx, fu, kind)

    return make_answer(f, 'Брент', a, b, cache, history, steps, reason, eps)


def f0(x):
    return 1


def f1(x):
    return x


def f2(x):
    return -x


def f3(x):
    return (x - C) ** 2


def f4(x):
    return abs(x - C)


def f5(x):
    return (x - C) ** 4


def f6(x):
    return max(abs(x - C) - R, 0) ** 2


def boundary(x):
    return (x - 2) ** 2


def g(x):
    return min((x - 1.2) ** 2, (x + 0.8) ** 2 + 0.15)

functions = {'f1': f1, 'f2': f2, 'f3': f3, 'f4': f4, 'f5': f5, 'f6': f6}
methods = {'Сетка': grid_search, 'Дихотомия': dichotomy_search,
           'Золотое': golden_search, 'Фибоначчи': fibonacci_search}
minima = {'f1': (-2, -2, -2), 'f2': (-2, 2, 2), 'f3': (0, C, C),
          'f4': (0, C, C), 'f5': (0, C, C), 'f6': (0, C-R, C+R),
          'f0': (1, -2, 2), 'boundary': (0, 2, 2)}


def row(fn_name, ans, x_min, eps="", budget=""):
    if ans["x_hat"] is None:
        ex = ""
        ef = ""
    else:
        fstar, x1, x2 = x_min
        x = ans["x_hat"]
        ex = max(x1-x, 0, x-x2)
        ef = ans["f_hat"]-fstar
    return {"function": fn_name, "method": ans["method"], "eps": eps,
            "budget": budget, "Nf": ans["Nf"], "iterations": ans["iterations"],
            "L": ans["L"], "x_hat": ans["x_hat"], "f_hat": ans["f_hat"], "left": ans["left"], "right": ans["right"], "Ex": ex, "Ef": ef,
            "reason": ans["stop_reason"], "required_nodes": ans["required_nodes"]}

def plot_lines(filename, datasets, xlabel, ylabel, logx=False, logy=False):
    plt.figure(filename)
    for label, x, y in datasets:
        plt.plot(x, y, marker=".", label=label)
    if logx:
        plt.xscale("log")
    if logy:
        plt.yscale("log")
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.legend()
    plt.grid()
    plt.tight_layout()

def experiments():
    tables = {}
    histories = {}

    lengths = []
    ratios = []
    for name in ["Дихотомия", "Золотое", "Фибоначчи"]:
        ans = methods[name](f3, -2, 2, eps=1e-6)
        histories["03_"+name] = ans["history"]
        ls = [h["L"] for h in ans["history"]]
        lengths.append((name, list(range(len(ls))), ls))
        ratios.append((name, list(range(1, len(ls))),
                       [ls[i]/ls[i-1] for i in range(1, len(ls))]))
    plot_lines("03_lengths", lengths, "Шаг", "Длина L", logy=True)
    plot_lines("03_ratios", ratios, "Шаг", "L следующая / L предыдущая")


    properties = []
    chars = {"f1": "возрастает", "f2": "убывает", "f3": "убывает, возрастает",
             "f4": "убывает, возрастает", "f5": "убывает, возрастает",
             "f6": "отрезок минимумов", "f0": "постоянная", "boundary": "убывает"}
    for name in minima:
        properties.append({"function": name, "f_min": minima[name][0],
                           "X_from": minima[name][1], "X_to": minima[name][2],
                           "character": chars[name]})
    tables["04_minima"] = properties


    accuracy = []
    for fname in functions:
        for eps in [0.01, 0.0001, 0.000001]:
            for mname in methods:
                ans = methods[mname](functions[fname], -2, 2, eps=eps)
                accuracy.append(row(fname, ans, minima[fname], eps=eps))
                histories[f"04_{fname}_{eps}_{mname}"] = ans["history"]
    tables["04_accuracy"] = accuracy
    special = []
    for fname, fn in [("f0", f0), ("boundary", boundary)]:
        for mname in methods:
            ans = methods[mname](fn, -2, 2, eps=1e-4)
            special.append(row(fname, ans, minima[fname], eps=1e-4))
            histories["04_special_"+fname+"_"+mname] = ans["history"]
    tables["04_special"] = special


    budgets = []
    for fname in ["f3", "f6"]:
        for budget in [10, 20, 40]:
            for mname in methods:
                ans = methods[mname](functions[fname], -2, 2, budget=budget)
                assert ans["Nf"] <= budget
                budgets.append(row(fname, ans, minima[fname], budget=budget))
                histories[f"04_budget_{fname}_{budget}_{mname}"] = ans["history"]
    tables["04_budget"] = budgets


    datasets = []
    for mname in methods:
        data = [z for z in accuracy if z["function"] == "f3" and z["method"] == mname]
        datasets.append((mname, [z["eps"] for z in data], [z["Nf"] if z["Nf"] else z["required_nodes"] for z in data]))
    plot_lines("04_calls", datasets, "Точность", "Nf", logx=True, logy=True)
    for fname in ["f3", "f6"]:
        for key in ["L", "Ex", "Ef"]:
            datasets = []
            for mname in methods:
                data = [z for z in budgets if z["function"] == fname and z["method"] == mname]
                datasets.append((mname, [z["Nf"] for z in data],
                                 [max(z[key], 1e-30) for z in data]))
            plot_lines("04_"+key+"_"+fname, datasets, "Nf", key, logy=True)


    nonuni = []
    exclusions = []
    for label, a, b in [("full", -2, 2), ("right", 0.5, 2)]:
        xs = [a+(b-a)*i/500 for i in range(501)]
        plot_lines("05_function_"+label, [("g(x)", xs, [g(x) for x in xs])], "x", "g(x)")
        for mname in methods:
            ans = methods[mname](g, a, b, eps=1e-4)
            histories["05_"+label+"_"+mname] = ans["history"]
            result_row = row("g", ans, (0, 1.2, 1.2), eps=1e-4)
            result_row["interval"] = label
            nonuni.append(result_row)
            for i, h in enumerate(ans["history"]):
                if not h["a"] <= 1.2 <= h["b"]:
                    exclusions.append({"interval": label, "method": mname, "step": i,
                                       "c": h["c"], "d": h["d"], "fc": h["fc"],
                                       "fd": h["fd"], "left": h["a"], "right": h["b"]})
                    break
        chart = []
        for mname in ["Дихотомия", "Золотое", "Фибоначчи"]:
            h = histories["05_"+label+"_"+mname]
            chart.append((mname+" a", list(range(len(h))), [z["a"] for z in h]))
            chart.append((mname+" b", list(range(len(h))), [z["b"] for z in h]))
        plot_lines("05_bounds_"+label, chart, "Шаг", "Границы")
    tables["05_nonunimodal"] = nonuni
    tables["05_first_exclusion"] = exclusions


    scaling = []
    changed = []
    for fname in ["f3", "f5"]:
        fn = functions[fname]
        if fname == "f3":
            power = 2
        else:
            power = 4
        for A in [1e-12, 1, 1e12]:
            for B in [0, 1e16]:
                def scaled(x, fn=fn, A=A, B=B):
                    return A*fn(x)+B
                ans = golden_search(scaled, -2, 2, eps=1e-6)
                histories[f"06_{fname}_{A}_{B}"] = ans["history"]
                scaling.append({"function": fname, "A": A, "B": B,
                                "x_hat": ans["x_hat"], "left": ans["left"],
                                "right": ans["right"], "Nf": ans["Nf"],
                                "Ex": abs(ans["x_hat"]-C),
                                "original_f": fn(ans["x_hat"]), "scaled_error": ans["f_hat"]-B})

                with localcontext() as ctx:
                    ctx.prec = 80
                    for i, h in enumerate(ans["history"][1:], 1):
                        if h["c"] is None or h["d"] is None:
                            continue
                        cc = Decimal(str(h["c"]))
                        dd = Decimal(str(h["d"]))
                        aa = Decimal(str(A))
                        bb = Decimal(str(B))
                        yy1 = aa*(cc-Decimal("0.37"))**power+bb
                        yy2 = aa*(dd-Decimal("0.37"))**power+bb
                        if (h["fc"] <= h["fd"]) != (yy1 <= yy2):
                            changed.append({"function": fname, "A": A, "B": B,
                                            "step": i, "c": h["c"], "d": h["d"],
                                            "float_fc": h["fc"], "float_fd": h["fd"], "exact_diff": str(yy1-yy2)})
                            break
    tables["06_scaling"] = scaling
    tables["06_rounding"] = changed


    brent_rows = []
    types = []
    for fname in ["f3", "f4", "f5"]:
        for eps in [1e-4, 1e-6]:
            for mname, method in [("Золотое", golden_search), ("Брент", brent_search)]:
                ans = method(functions[fname], -2, 2, eps=eps)
                brent_rows.append(row(fname, ans, minima[fname], eps=eps))
                histories[f"07_{fname}_{eps}_{mname}"] = ans["history"]
                if mname == "Брент":
                    for i, h in enumerate(ans["history"]):
                        types.append({"function": fname, "eps": eps, "step": i,
                                      "type": h["kind"], "a": h["a"], "b": h["b"]})
    tables["07_brent"] = brent_rows
    tables["07_brent_steps"] = types
    with open("lab2_data.json", "w", encoding="utf-8") as file:
        json.dump({"tables": tables, "histories": histories}, file, ensure_ascii=False)
    print("Таблицы и истории: lab2_data.json. Графики открываются на экране.")
    plt.show()


experiments()
