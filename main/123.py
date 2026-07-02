def maximize_a(A: str, B: str) -> str:
    # Создаём множество доступных цифр из B
    available = set(B)

    # Преобразуем A в список для изменения
    a_list = list(A)

    # Проходим по A слева направо (от старших разрядов)
    for i in range(len(a_list)):
        current_digit = a_list[i]
        # Ищем наибольшую цифру из B, которая строго больше текущей
        for d in "9876543210":
            if d > current_digit and d in available:
                a_list[i] = d
                return "".join(a_list)

    # Если улучшение невозможно, возвращаем A без изменений
    return A


# --- Примеры работы ---
if __name__ == "__main__":
    examples = [
        ("132", "459"),
        ("123", "954"),
        ("789", "123"),
        ("555", "666"),
        ("987", "9"),
        ("999", "888")
    ]

    print("Задача: заменить ОДНУ цифру в A на цифру из B, чтобы максимизировать A.\n")

    for A, B in examples:
        result = maximize_a(A, B)
        print(f"A = '{A}', B = '{B}' → результат: '{result}'")