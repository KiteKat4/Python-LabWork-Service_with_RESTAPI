# Лабораторная работа по Python.<br>Вариант 3 "Десять тысяч до пятницы".<br>(Ильичев Леонид 25КНТ-1)

Сервис с REST API на базе **FastAPI** для подачи заявок на расходы и контроля остатка бюджета отделов в памяти процесса.

## Описание предметной области и правил

Сервис загружает стартовые бюджеты отделов из JSON-конфигурации (по умолчанию `examples/config.json`) и обрабатывает заявки по следующим правилам:

* **Подача заявки (`POST /expense-requests`)** — создаёт заявку в статусе `pending` (деньги из бюджета при подаче не списываются) и навсегда закрепляет её `id`.
  
  Код-статусы с описанием ошибок:
  * `409 duplicate_id` — если указанный `id` уже использовался ранее.
  * `404 unknown_department` — если отдел отсутствует в конфигурации.
  * `422 invalid_amount` — если сумма меньше `1`.
* **Рассмотрение заявки (`PATCH /expense-requests/{id}`)** — переводит заявку из `pending` в `approved` или `rejected`.

  Код-статусы с описанием ошибок:
  * `404 unknown_id` — если заявка с таким `id` не найдена.
  * `409 not_pending` — если заявка уже была закрыта (`approved` или `rejected`).
  * `409 insufficient_budget` — если при попытке согласования (`approved`) остаток бюджета отдела меньше суммы заявки (остаток и статус `pending` при этом не меняются).
* **Просмотр состояния (`GET /state`)** — возвращает текущие остатки бюджетов по отделам и статусы всех созданных заявок.

## Установка и запуск

1. Клонируйте репозиторий и перейдите в папку проекта:
   ```bash
   git clone https://github.com/KiteKat4/Python-LabWork-Service_with_RESTAPI
   cd Python-LabWork-Service_with_RESTAPI
   ```

2. Создайте и активируйте виртуальное окружение (необходим Python 3.12):
   * **Windows (PowerShell):**
     ```bash
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   * **Linux / macOS:**
     ```bash
     python -m venv .venv
     source .venv/bin/activate
     ```

3. Установите зависимости с фиксированными версиями:
   ```bash
   pip install -r requirements-dev.txt
   ```

4. Чтобы заработал сервис, запустите сервер:
   ```bash
   python -m uvicorn app:app
   ```
   После запуска доступна Интерактивная документация Swagger UI по адресу: `http://127.0.0.1:8000/docs`, где можно более удобно отправлять тестовые запросы из браузера без использования терминала.

   По умолчанию сервис использует начальные данные со стартовым бюджетом `{"sales": 10000}` из `examples/config.json`.

   Для запуска с другим файлом конфигурации задайте переменную окружения `APP_CONFIG`:

   * Создайте JSON-файл формата `{"your_department": your_amount}`

   * Передайте путь вашего JSON-файла с конфигурациями через `APP_CONFIG`:
      * **Windows (PowerShell):**
        ```powershell
        $env:APP_CONFIG="path/to/your_config.json"
        ```
      * **Windows (CMD):**
        ```cmd
        set APP_CONFIG=path/to/your_config.json
        ```
      * **Linux / macOS:**
        ```bash
        export APP_CONFIG=path/to/your_config.json
        ```
    * Запустите сервер:
      ```bash
      python -m uvicorn app:app
      ```    

## Запуск тестов и линтера

```bash
python -m pytest -q
ruff check .
```

## Демонстрационный сценарий (`запросы curl`)

Ниже приведён контрольный сценарий работы сервиса (`Запросы отправляются через Bash / Git Bash / Linux / macOS`).

Для `PowerShell` использовать curl.exe (чтобы не путать со встроенным псевдонимом Invoke-WebRequest) и экранировать внутренние кавычки в JSON-запросе `-d '{\"example\":\"test\",...}'`.

1. **Проверить начальное состояние:**
   ```bash
   curl -i -X GET http://127.0.0.1:8000/state
   ```
   Ожидаемый ответ (`200 OK`):
   ```json
   {"remaining":{"sales":10000},"statuses":{}}
   ```
   
2. **Подать первую заявку `e1` на 7000:**
   ```bash
   curl -i -X POST http://127.0.0.1:8000/expense-requests \
     -H "Content-Type: application/json" \
     -d '{"id":"e1","department":"sales","amount":7000}'
   ```
   Ожидаемый ответ (`201 Created`):
   ```json
   {"id":"e1","status":"pending"}
   ```

3. **Подать вторую заявку `e2` на 4000:**
   ```bash
   curl -i -X POST http://127.0.0.1:8000/expense-requests \
     -H "Content-Type: application/json" \
     -d '{"id":"e2","department":"sales","amount":4000}'
   ```
   Ожидаемый ответ (`201 Created`):
   ```json
   {"id":"e2","status":"pending"}
   ```

4. **Согласовать заявку `e1` (остаток бюджета становится 3000):**
   ```bash
   curl -i -X PATCH http://127.0.0.1:8000/expense-requests/e1 \
     -H "Content-Type: application/json" \
     -d '{"status":"approved"}'
   ```
   Ожидаемый ответ (`200 OK`):
   ```json
   {"id":"e1","status":"approved"}
   ```

5. **Попытаться согласовать заявку `e2` на 4000 (отказ из-за нехватки бюджета, заявка остаётся в `pending`):**
   ```bash
   curl -i -X PATCH http://127.0.0.1:8000/expense-requests/e2 \
     -H "Content-Type: application/json" \
     -d '{"status":"approved"}'
   ```
   Ожидаемый ответ (`409 Conflict`):
   ```json
   {"detail":"insufficient_budget"}
   ```

6. **Отклонить заявку `e2`:**
   ```bash
   curl -i -X PATCH http://127.0.0.1:8000/expense-requests/e2 \
     -H "Content-Type: application/json" \
     -d '{"status":"rejected"}'
   ```
   Ожидаемый ответ (`200 OK`):
   ```json
   {"id":"e2","status":"rejected"}
   ```

7. **Подать и согласовать третью заявку `e3` на 3000 (остаток становится 0):**
   ```bash
   curl -i -X POST http://127.0.0.1:8000/expense-requests \
     -H "Content-Type: application/json" \
     -d '{"id":"e3","department":"sales","amount":3000}'
   ```
   Ожидаемый ответ (`201 Created`):
   ```json
   {"id":"e3","status":"pending"}
   ```

   ```bash
   curl -i -X PATCH http://127.0.0.1:8000/expense-requests/e3 \
     -H "Content-Type: application/json" \
     -d '{"status":"approved"}'
   ```
   Ожидаемый ответ (`200 OK`):
   ```json
   {"id":"e3","status":"approved"}
   ```

8. **Проверить итоговое состояние сервиса (остаток бюджета 0):**
   ```bash
   curl -i -X GET http://127.0.0.1:8000/state
   ```
   Ожидаемый ответ (`200 OK`):
   ```json
   {"remaining":{"sales":0},"statuses":{"e1":"approved","e2":"rejected","e3":"approved"}}
   ```

## Проверка CI в Pull Request (GitHub Actions)

* **Весь Pull-Request с демонстрацией ошибки и её исправления:** [All Pull-Request](https://github.com/KiteKat4/Python-LabWork-Service_with_RESTAPI/pull/1)
* **Запуск с ошибкой (ошибка линтера Ruff в PR):** [Failed Run](https://github.com/KiteKat4/Python-LabWork-Service_with_RESTAPI/actions/runs/50672817947/job/156360556980?pr=1)
* **Успешный запуск после исправления (в том же PR):** [Successful Run](https://github.com/KiteKat4/Python-LabWork-Service_with_RESTAPI/actions/runs/50674215087/job/156364944960?pr=1)
