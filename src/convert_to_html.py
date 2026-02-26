#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import html

def main():
    input_filename = "results.txt"
    output_filename = "results.html"

    # Чтение исходного файла
    try:
        with open(input_filename, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Ошибка: файл {input_filename} не найден.")
        return
    except Exception as e:
        print(f"Ошибка при чтении файла: {e}")
        return

    # Обработка строк
    links = []
    for line in lines:
        link = line.strip()
        if not link:                     # пропускаем пустые строки
            continue
        # Добавляем протокол, если его нет
        if not link.startswith(('http://', 'https://', 'ftp://', 'file://')):
            if '://' not in link:        # нет вообще никакого протокола
                link = 'https://' + link
        links.append(link)

    if not links:
        print("В файле не найдено ни одной ссылки.")
        return

    # Формирование HTML-контента
    html_content = """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ссылки из results.txt</title>
</head>
<body>
    <h1>Ссылки из файла results.txt</h1>
    <ul>
"""

    for link in links:
        escaped_link = html.escape(link, quote=True)   # экранирование для безопасной вставки в HTML
        html_content += f'        <li><a href="{escaped_link}" target="_blank" rel="noopener noreferrer">{escaped_link}</a></li>\n'

    html_content += """    </ul>
</body>
</html>"""

    # Запись результата
    try:
        with open(output_filename, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"HTML-файл успешно создан: {output_filename}")
    except Exception as e:
        print(f"Ошибка при записи HTML-файла: {e}")

if __name__ == "__main__":
    main()