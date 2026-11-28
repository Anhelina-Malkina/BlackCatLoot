"""
AI-ревью кода для IntelliJ IDEA

Как пользоваться: выделить код -> нажать ПКМ -> External Tools -> AI Code Review.

Что делает:
1) берёт выделенные строки из открытого файла;
2) берёт правила проверки из файла code_review_prompt.md;
3) отправляет всё в облачную модель Gemini;
4) печатает заключение в консоль IDEA и сохраняет его в папку reviews/.

API-ключ берётся из переменной окружения GEMINI_API_KEY — в код его НЕ вписывать.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime

MODEL = "gemini-flash-lite-latest"       # облачная модель Google
PROMPT_FILE = "code_review_prompt.md"    # правила проверки


def stop(message):
    print("ERROR: " + message)
    sys.exit(1)


def read_selected_lines(file_path, start, end):
    """Возвращает выделенные строки с номерами слева, чтобы модель могла на них ссылаться."""
    with open(file_path, encoding="utf-8") as file:
        lines = file.readlines()
    if start is None or end is None:      # ничего не выделено — берём весь файл
        start, end = 1, len(lines)
    numbered = [f"{n:>4} | {lines[n - 1].rstrip()}" for n in range(start, end + 1)]
    return start, end, "\n".join(numbered)


def ask_gemini(api_key, prompt, code):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    body = {
        "system_instruction": {"parts": [{"text": prompt}]},
        "contents": [{"role": "user", "parts": [{"text": "Код для ревью:\n\n" + code}]}],
        "generationConfig": {"temperature": 0.2},
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        stop(f"модель вернула ошибку {error.code}:\n{error.read().decode('utf-8', 'replace')}")
    except urllib.error.URLError as error:
        stop(f"нет связи с моделью: {error.reason}")

    # Ответ может прийти несколькими кусками — собираем все (кроме «мыслей» модели)
    candidate = (data.get("candidates") or [{}])[0]
    parts = candidate.get("content", {}).get("parts", [])
    text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
    if len(text.strip()) < 20:
        reason = candidate.get("finishReason", "неизвестна")
        stop(f"модель прислала пустой или обрезанный ответ (причина: {reason}). Попробуй ещё раз.\n"
             + json.dumps(data, ensure_ascii=False, indent=2)[:2000])
    return text


def to_number(value):
    return int(value) if value and value.isdigit() else None


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # чтобы русский текст не превращался в «кракозябры»
    except AttributeError:
        pass

    if len(sys.argv) < 5:
        stop("скрипт нужно запускать через Tools -> External Tools -> AI Code Review.")
    file_path, start, end, project_dir = sys.argv[1], to_number(sys.argv[2]), to_number(sys.argv[3]), sys.argv[4]

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        stop("не найден ключ GEMINI_API_KEY. Выполни setx GEMINI_API_KEY \"ключ\" и перезапусти IDEA.")

    prompt_path = os.path.join(project_dir, PROMPT_FILE)
    if not os.path.exists(prompt_path):
        stop(f"не найден файл с правилами {PROMPT_FILE} в папке проекта.")
    with open(prompt_path, encoding="utf-8") as file:
        prompt = file.read()

    start, end, code = read_selected_lines(file_path, start, end)
    file_name = os.path.basename(file_path)
    print(f"Отправляю на ревью {file_name}, строки {start}–{end}... (обычно 10–30 секунд)")

    review = ask_gemini(api_key, prompt, code)

    reviews_dir = os.path.join(project_dir, "reviews")
    os.makedirs(reviews_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    result_path = os.path.join(reviews_dir, f"review_{os.path.splitext(file_name)[0]}_{stamp}.md")
    with open(result_path, "w", encoding="utf-8") as file:
        file.write(f"# Ревью: {file_name}, строки {start}–{end}\n\nМодель: {MODEL}\n\n```\n{code}\n```\n\n{review}\n")

    print("\n" + review)
    print(f"\nЗаключение сохранено: {result_path}")


if __name__ == "__main__":
    main()