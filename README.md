# Практика 1. Первый воспроизводимый Notebook

Цель занятия: открыть JupyterLab, прочитать CSV-файл, выполнить первый осмотр данных, сделать простые преобразования pandas, проверить Notebook чистым запуском и отправить результат в GitHub.

Учебные данные в `data/raw/trips.csv` являются **иллюстративными**.

## Запуск через виртуальное окружение

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
jupyter lab
```

### Windows CMD

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
jupyter lab
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter lab
```

После запуска откройте `http://localhost:8888`, выберите `notebooks/01_exploration_template.ipynb`.

## Запуск через Docker

```bash
docker compose up -d
```

Откройте `http://localhost:8888`. После занятия:

```bash
docker compose down
```

## Результат занятия

В вашем GitHub-репозитории должен появиться Notebook с:

- загруженными и просмотренными данными;
- выбором столбцов и фильтрацией строк;
- новым столбцом `duration_h`;
- тремя самыми длительными поездками;
- одним содержательным Markdown-выводом;
- результатом чистого запуска **Restart Kernel and Run All**.

За практику можно получить до **1,25 балла**.

## Что важно

- Секреты храните только в `.env`, а `.env` не коммитите.
- Сырые данные не редактируйте вручную.
- Использование ИИ и чужого кода помечайте в комментариях.
- Вы должны понимать и уметь объяснить каждую ячейку своего Notebook.
