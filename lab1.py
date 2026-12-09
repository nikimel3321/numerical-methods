import time
import math
import json
import matplotlib.pyplot as plt


def count_naive(a: int, b: int, c: int) -> int:
    count = 0
    for y in range(b):
        remainder = 1
        for i in range(y):
            remainder = (remainder * a) % b
        if remainder == c:
            count += 1
    return count


def count_fastpow(a: int, b: int, c: int) -> int:
    count = 0
    for y in range(b):
        if pow(a, y, b) == c:
            count += 1
    return count


def count_iter(a: int, b: int, c: int) -> int:
    count = 0
    remainder = 1
    for y in range(b):
        if remainder == c:
            count += 1
        remainder = (remainder * a) % b
    return count


def measure_time(func, a, b, c):
    start = time.perf_counter()
    func(a, b, c)
    return time.perf_counter() - start


def sensitivity(a, b, c, a2, b2, c2, counter=count_iter):
    n1 = counter(a, b, c)
    n2 = counter(a2, b2, c2)
    delta_n = abs(n2 - n1) / max(n1, 1)
    delta_a = abs(a2 - a) / max(abs(a), 1)
    delta_b = abs(b2 - b) / max(abs(b), 1)
    delta_c = abs(c2 - c) / max(abs(c), 1)
    delta_p = max(delta_a, delta_b, delta_c)
    if delta_p == 0:
        return None
    return delta_n / delta_p


def kappa_lab(a, b, c, counter=count_iter):
    neighbors = [((a + 1) % b, b, c), ((a - 1) % b, b, c),
                 (a, b, (c + 1) % b), (a, b, (c - 1) % b),
                 (a, b + 1, c)]
    if b > 2:
        neighbors.append((a % (b - 1), b - 1, c % (b - 1)))

    maximum = 0
    for a2, b2, c2 in neighbors:
        result = sensitivity(a, b, c, a2, b2, c2, counter)
        if result is not None and result > maximum:
            maximum = result
    return maximum


def get_sparse_y(b):
    k = 500
    y_values = set()
    for i in range(k):
        y = (i * (b - 1)) // (k - 1)
        y_values.add(y)
    return sorted(y_values)


def count_sp_naive(a: int, b: int, c: int) -> int:
    count = 0
    for y in get_sparse_y(b):
        remainder = 1
        for i in range(y):
            remainder = (remainder * a) % b
        if remainder == c:
            count += 1
    return count


def count_sp_fastpow(a: int, b: int, c: int) -> int:
    count = 0
    for y in get_sparse_y(b):
        if pow(a, y, b) == c:
            count += 1
    return count


def count_sp_iter(a: int, b: int, c: int) -> int:
    count = 0
    remainder = 1
    Y = set(get_sparse_y(b))
    for y in range(b):
        if y in Y and remainder == c:
            count += 1
        remainder = (remainder * a) % b
    return count


def save_table(tables, name, headings, rows):
    tables[name] = [dict(zip(headings, row)) for row in rows]


def main():
    tables = {}

    print('Проверка трёх обычных алгоритмов')
    tests = [(2, 7, 4), (2, 7, 3), (3, 11, 1), (0, 7, 0), (0, 7, 1)]
    check_rows = []
    for a, b, c in tests:
        n1 = count_naive(a, b, c)
        n2 = count_fastpow(a, b, c)
        n3 = count_iter(a, b, c)
        print((a, b, c), n1, n2, n3)
        assert n1 == n2 == n3
        check_rows.append([a,b,c,n1,n2,n3])
    save_table(tables, 'check_full', ['a','b','c','naive','fastpow','iter'], check_rows)

    print('Время обычной модели')
    b_values = [100, 300, 1000, 3000, 10000]
    naive_times = []
    fastpow_times = []
    iter_times = []
    time_rows = []
    for b in b_values:
        t1 = measure_time(count_naive, 2, b, 1)
        t2 = measure_time(count_fastpow, 2, b, 1)
        t3 = measure_time(count_iter, 2, b, 1)
        naive_times.append(t1)
        fastpow_times.append(t2)
        iter_times.append(t3)
        time_rows.append([b, t1, t2, t3])
        print(b, 'naive:', round(t1, 6), 'fastpow:', round(t2, 6), 'iter:', round(t3, 6))

    save_table(tables, 'full_times', ['b', 'naive', 'fastpow', 'iter'], time_rows)
    plt.figure()
    plt.loglog(b_values, naive_times, 'o-', label='Naive')
    plt.loglog(b_values, fastpow_times, 'o-', label='Fastpow')
    plt.loglog(b_values, iter_times, 'o-', label='Iter')
    plt.xlabel('b')
    plt.ylabel('Время, с')
    plt.title('Время выполнения алгоритмов')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    for name, times in [('Naive', naive_times), ('Fastpow', fastpow_times), ('Iter', iter_times)]:
        slope = math.log(times[-1] / times[0]) / math.log(b_values[-1] / b_values[0])
        print('Наклон', name, ':', round(slope, 3))
    print('Naive / Iter при b=10000:', naive_times[-1] / iter_times[-1])
    print('Оценка Naive при b=100000:', naive_times[-1] * 100, 'с')

    print('Таблица влияния изменения c на 1 (b=7,11,13,17)')
    change_c_rows = []
    for b in [7, 11, 13, 17]:
        for a in [2, 3, 5]:
            for c in range(b):
                n = count_iter(a, b, c)
                n_plus = count_iter(a, b, (c + 1) % b)
                change_c_rows.append([a, b, c, n, n_plus, n_plus - n])
    save_table(tables, 'change_c', ['a', 'b', 'c', 'N', 'N_c_plus_1', 'delta_N'], change_c_rows)
    big_changes = [row for row in change_c_rows if abs(row[-1]) >= 3]
    print('Скачков |delta N| >= 3:', len(big_changes))
    print('Примеры:', big_changes[:8])

    print('Изменения a и b на 1')
    change_ab_rows = []
    for b in [7, 11, 13, 17]:
        for a in [2, 3, 5]:
            for c in range(b):
                n = count_iter(a, b, c)
                for name, a2, b2, c2 in [
                    ('a+1', (a + 1) % b, b, c),
                    ('a-1', (a - 1) % b, b, c),
                    ('b+1', a, b + 1, c),
                    ('b-1', a % (b - 1), b - 1, c % (b - 1)),
                ]:
                    n2 = count_iter(a2, b2, c2)
                    change_ab_rows.append([a, b, c, name, n, n2, n2 - n])
    save_table(tables, 'change_a_b', ['a', 'b', 'c', 'change', 'N', 'N_after', 'delta_N'], change_ab_rows)

    print('Число обусловленности для 10 точек')
    points = [(2, 7, 4), (2, 7, 3), (3, 11, 1), (3, 11, 2),
              (0, 7, 0), (0, 7, 1), (3, 13, 1), (3, 13, 2),
              (5, 13, 4), (5, 13, 5)]
    kappa_rows = []
    for a, b, c in points:
        n = count_iter(a, b, c)
        kappa = kappa_lab(a, b, c)
        kappa_rows.append([a, b, c, n, kappa])
        print((a, b, c), 'N =', n, 'kappa =', kappa)
    save_table(tables, 'kappa_points', ['a', 'b', 'c', 'N', 'kappa'], kappa_rows)

    print('Переходы от N=0 к N>0')
    zero_rows = []
    for a, b, c, a2, b2, c2 in [
        (5, 13, 4, 5, 13, 5),
        (2, 7, 3, 2, 7, 4),
        (3, 11, 2, 3, 11, 3),
    ]:
        print((a, b, c), '->', (a2, b2, c2),
              'N:', count_iter(a, b, c), '->', count_iter(a2, b2, c2),
              'S:', sensitivity(a, b, c, a2, b2, c2))
        zero_rows.append([a,b,c,a2,b2,c2,count_iter(a,b,c),count_iter(a2,b2,c2),sensitivity(a,b,c,a2,b2,c2)])
    save_table(tables, 'zero_transitions', ['a','b','c','a2','b2','c2','N','N_after','S'], zero_rows)

    print('Полный перебор по b <= 50')
    zero_count = 0
    multiple_count = 0
    max_kappa = -1
    max_point = None
    stable_point = None
    histogram_values = []
    change_share = []
    for b in range(2, 51):
        changed = 0
        total = b * b
        for a in range(b):
            for c in range(b):
                n = count_iter(a, b, c)
                histogram_values.append(n)
                if n == 0:
                    zero_count += 1
                if n >= 2:
                    multiple_count += 1
                kappa = kappa_lab(a, b, c)
                if kappa > max_kappa:
                    max_kappa = kappa
                    max_point = (a, b, c)
                if kappa == 0 and stable_point is None and b >= 3:
                    stable_point = (a, b, c)
                if kappa > 0:
                    changed += 1
        change_share.append([b, changed / total])
    print('N=0:', zero_count, 'N>=2:', multiple_count)
    print('Максимальная kappa:', max_kappa, 'в точке', max_point)
    print('Пример устойчивой точки:', stable_point)
    save_table(tables, 'change_share', ['b', 'share_changed'], change_share)

    plt.figure()
    plt.hist(histogram_values, bins=range(max(histogram_values) + 2))
    plt.xlabel('Количество решений N')
    plt.ylabel('Число троек (a,b,c)')
    plt.title('Распределение количества решений при b <= 50')
    plt.tight_layout()

    plt.figure()
    plt.plot([row[0] for row in change_share], [row[1] for row in change_share])
    plt.xlabel('b')
    plt.ylabel('Доля точек с изменением N')
    plt.title('Доля чувствительных точек')
    plt.grid(True)
    plt.tight_layout()

    print('Проверка трёх алгоритмов разреженной модели')
    sparse_tests = [(2, 7, 4), (3, 11, 1), (2, 1000, 1),
                    (3, 10000, 2), (2, 100000, 1)]
    sparse_check_rows = []
    for a, b, c in sparse_tests:
        n1 = count_sp_naive(a, b, c)
        n2 = count_sp_fastpow(a, b, c)
        n3 = count_sp_iter(a, b, c)
        assert n1 == n2 == n3
        print((a, b, c), ':', n1, n2, n3)
        sparse_check_rows.append([a,b,c,n1,n2,n3])
    save_table(tables, 'check_sparse', ['a','b','c','naive','fastpow','iter'], sparse_check_rows)

    print('Время разреженной модели, k = 500')
    sparse_rows = []
    for b in [10**3, 10**5, 10**7, 10**9, 10**12, 10**15]:

        if b <= 10**5:
            t_naive = measure_time(count_sp_naive, 2, b, 1)
        else:
            t_naive = 'не выполнять (экстраполяция)'
        t_fastpow = measure_time(count_sp_fastpow, 2, b, 1)
        if b <= 10**7:
            t_iter = measure_time(count_sp_iter, 2, b, 1)
        else:
            t_iter = 'не выполнять (экстраполяция)'
        sparse_rows.append([b, t_naive, t_fastpow, t_iter])
        print('b:', b, 'Naive:', t_naive, 'Fastpow:', t_fastpow, 'Iter:', t_iter)


    naive_at_100000 = sparse_rows[1][1]
    iter_at_10000000 = sparse_rows[2][3]
    for row in sparse_rows:
        b = row[0]
        if isinstance(row[1], str):
            row[1] = 'не выполнять; оценка %.2f с' % (naive_at_100000 * b / 100000)
        if isinstance(row[3], str):
            row[3] = 'не выполнять; оценка %.2f с' % (iter_at_10000000 * b / 10000000)
    save_table(tables, 'sparse_times', ['b', 'naive', 'fastpow', 'iter'], sparse_rows)

    print('Чувствительность разреженной модели (a=2, c=1)')
    sparse_kappa_rows = []
    for b in [10**6, 10**9, 10**12]:
        n = count_sp_fastpow(2, b, 1)
        kappa = kappa_lab(2, b, 1, count_sp_fastpow)
        sparse_kappa_rows.append([2, b, 1, n, kappa])
        print('b =', b, 'N =', n, 'kappa =', kappa)
    save_table(tables, 'sparse_kappa', ['a', 'b', 'c', 'N', 'kappa'], sparse_kappa_rows)

    print('Проверка утверждения из п. 8.3.4 (b=10^12, c=1)')
    counter_rows = []
    for a in range(10):
        n = count_sp_fastpow(a, 10**12, 1)
        print('a =', a, 'N =', n)
        counter_rows.append([a,10**12,1,n])
    save_table(tables, 'counterexample', ['a','b','c','N'], counter_rows)
    print('При a=1 получаем N=500, поэтому утверждение «для любого a N=1» неверно.')
    with open('lab1_data.json', 'w', encoding='utf-8') as file:
        json.dump(tables, file, ensure_ascii=False, indent=2)
    print('Таблицы: lab1_data.json. Графики открываются на экране.')
    plt.show()


main()
