import pytest
from fastapi.testclient import TestClient

import app as app_module
from app import BusinessError, ExpenseService


@pytest.fixture(autouse=True)
def reset_service():
    #Перед каждым HTTP-тестом cбрасываем состояние сервиса до {"sales": 10000}
    app_module.service = ExpenseService({"sales": 10000})


client = TestClient(app_module.app)


#Проверка класса сервис-логики без запуска HTTP-сервера
def test_service_logic_directly():
    service = ExpenseService({"it": 5000})
    #assert - ключ. слово для проверки условий. assert сравнивает Фактические результат (до ==) и Ожидаемый результат (после ==).
    #Если результаты совпали (True) — assert просто пропускает код дальше, и pytest засчитывает проверку как пройденную.
    #Если результаты не совпали (False, например вернулся статус "approved" вместо "pending") — assert выдает ошибку AssertionError,
    #   и pytest подсвечивает тест красным
    assert service.create_request("e1", "it", 2000) == {"id": "e1", "status": "pending"}
    assert service.update_status("e1", "approved") == {"id": "e1", "status": "approved"}
    assert service.get_state() == {
        "remaining": {"it": 3000},
        "statuses": {"e1": "approved"},
    }

    with pytest.raises(BusinessError) as error:
        service.update_status("e1", "rejected")
    assert error.value.status_code == 409
    assert error.value.detail == "not_pending"

#Проверка HTTP-операций
def test_http_operations():
    #1. Создание заявки (POST -> код-статус 201)
    #client.post имитирует отправку HTTP POST-запроса на сервиса FastAPI и
    #   возвращает в переменную create_res ответ сервера (объект ответа (Response), у которого есть свойства для проверки в тестах,
    #   а именно .status_code, .json() и .text)
    create_res = client.post(
        "/expense-requests",
        json={"id": "e1", "department": "sales", "amount": 2500},
    )
    assert create_res.status_code == 201
    assert create_res.json() == {"id": "e1", "status": "pending"}

    #2. Согласование заявки (PATCH -> код-статус 200)
    # client.patch имитирует отправку HTTP POST-запроса на сервиса FastAPI и
    #   возвращает в переменную patch_res ответ сервера (объект ответа (Response), у которого есть свойства для проверки в тестах,
    #   а именно .status_code, .json() и .text)
    patch_res = client.patch(
        "/expense-requests/e1",
        json={"status": "approved"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json() == {"id": "e1", "status": "approved"}

    #3. Проверка состояния (GET -> код-статус 200)
    # client.get имитирует отправку HTTP POST-запроса на сервиса FastAPI и
    #   возвращает в переменную state_res ответ сервера (объект ответа (Response), у которого есть свойства для проверки в тестах,
    #   а именно .status_code, .json() и .text)
    state_res = client.get("/state")
    assert state_res.status_code == 200
    assert state_res.json() == {
        "remaining": {"sales": 7500},
        "statuses": {"e1": "approved"},
    }


#Проверка контрольного сценарий 3 Варианта
def test_control_scenario():
    #1. Подаем две заявки на 7000 и 4000
    res1 = client.post(
        "/expense-requests",
        json={"id": "e1", "department": "sales", "amount": 7000},
    )
    assert res1.status_code == 201
    assert res1.json() == {"id": "e1", "status": "pending"}

    res2 = client.post(
        "/expense-requests",
        json={"id": "e2", "department": "sales", "amount": 4000},
    )
    assert res2.status_code == 201

    #2. Согласуем первую заявку
    patch1 = client.patch("/expense-requests/e1", json={"status": "approved"})
    assert patch1.status_code == 200
    assert patch1.json() == {"id": "e1", "status": "approved"}

    #3. Пробуем согласовать вторую заявку-> 409 insufficient_budget, остается в pending
    patch2_fail = client.patch("/expense-requests/e2", json={"status": "approved"})
    assert patch2_fail.status_code == 409
    assert patch2_fail.json() == {"detail": "insufficient_budget"}
    assert client.get("/state").json()["statuses"]["e2"] == "pending"

    #4. Отклоняем вторую заявку
    patch2_reject = client.patch("/expense-requests/e2", json={"status": "rejected"})
    assert patch2_reject.status_code == 200
    assert patch2_reject.json() == {"id": "e2", "status": "rejected"}

    #5. Подаем и согласуем новую заявку на 3000 -> остаток 0
    res3 = client.post(
        "/expense-requests",
        json={"id": "e3", "department": "sales", "amount": 3000},
    )
    assert res3.status_code == 201

    patch3 = client.patch("/expense-requests/e3", json={"status": "approved"})
    assert patch3.status_code == 200

    #Итоговый вывод
    assert client.get("/state").json() == {
        "remaining": {"sales": 0},
        "statuses": {"e1": "approved", "e2": "rejected", "e3": "approved"},
    }


#Проверка всех бизнес-ошибок и приоритета проверок
def test_business_errors():
    client.post(
        "/expense-requests",
        json={"id": "e1", "department": "sales", "amount": 1000},
    )

    #Приоритет: duplicate_id важнее unknown_department и invalid_amount
    res = client.post(
        "/expense-requests",
        json={"id": "e1", "department": "unknown", "amount": -10},
    )
    assert res.status_code == 409
    assert res.json() == {"detail": "duplicate_id"}

    #Приоритет: unknown_department важнее invalid_amount
    res = client.post(
        "/expense-requests",
        json={"id": "e2", "department": "unknown", "amount": 0},
    )
    assert res.status_code == 404
    assert res.json() == {"detail": "unknown_department"}

    #invalid_amount
    res = client.post(
        "/expense-requests",
        json={"id": "e2", "department": "sales", "amount": 0},
    )
    assert res.status_code == 422
    assert res.json() == {"detail": "invalid_amount"}

    #Проверяем, что после отказов ID e2 остался свободным, а состояние не изменилось
    assert client.get("/state").json() == {
        "remaining": {"sales": 10000},
        "statuses": {"e1": "pending"},
    }

    #unknown_id при PATCH
    res = client.patch("/expense-requests/missing", json={"status": "approved"})
    assert res.status_code == 404
    assert res.json() == {"detail": "unknown_id"}

    # Повторный PATCH закрытой заявки -> not_pending
    client.patch("/expense-requests/e1", json={"status": "rejected"})
    res = client.patch("/expense-requests/e1", json={"status": "approved"})
    assert res.status_code == 409
    assert res.json() == {"detail": "not_pending"}


#Проверка стандартных ошибок 422 FastAPI.
def test_validation_errors():
    #Отсутствует обязательное поле amount
    res = client.post(
        "/expense-requests",
        json={"id": "e1", "department": "sales"},
    )
    assert res.status_code == 422

    #Недопустимый статус в PATCH
    client.post(
        "/expense-requests",
        json={"id": "e1", "department": "sales", "amount": 100},
    )
    res = client.patch("/expense-requests/e1", json={"status": "wrong"})
    assert res.status_code == 422

    #Синтаксически некорректный JSON
    res = client.post(
        "/expense-requests",
        content="{broken_json",
        headers={"Content-Type": "application/json"},
    )
    assert res.status_code == 422
