import json
import os
from typing import Literal
import sys

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt


def loading_config():
    config_path = os.getenv("APP_CONFIG", "examples/config.json")
    with open(config_path, "r", encoding="utf-8") as file:
        return json.load(file)  #Возвращает {"budgets": {"sales": 10000}}


class BusinessError(Exception): #Наследуем Exception
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"{status_code} {detail}") #Передаём текст в базовый Exception


class ExpenseService:
    def __init__(self, initial_budgets):
        self.remaining = dict(initial_budgets) #{"sales": 10000}
        self.requests = {}
        self.ids = set()

    def create_request(self, rq_id: str, department: str, amount: int):
        if rq_id in self.ids:
            raise BusinessError(409, "duplicate_id")

        if department not in self.remaining:
            raise BusinessError(404, "unknown_department")

        if amount < 1:
            raise BusinessError(422, "invalid_amount")

        self.ids.add(rq_id)
        self.requests[rq_id] = {
            "id": rq_id,
            "department": department,
            "amount": amount,
            "status": "pending"
        }
        return {"id": rq_id, "status": "pending"}

    def update_status(self, rq_id: str, status: str):
        if rq_id not in self.requests:
            raise BusinessError(404, "unknown_id")

        req = self.requests[rq_id] #сделали ссылку на self.requests[rq_id]

        if req["status"] != "pending":
            raise BusinessError(409, "not_pending")

        if status == "approved":
            if self.remaining[req["department"]] < req["amount"]:
                raise BusinessError(409, "insufficient_budget")

            self.remaining[req["department"]] -= req["amount"]
            req["status"] = "approved"
        elif status == "rejected":
            req["status"] = "rejected"

        return {"id": rq_id, "status": req["status"]}

    def get_state(self):
        statuses = {}
        for rq_id, req in self.requests.items():
            statuses[rq_id] = req["status"]

        #Для безопасности возвращаем новый словарь-копию dict(self.remaining), а не сам self.remaining,
        #   чтобы не поменять оригинальный self.remaining
        return {"remaining": dict(self.remaining), "statuses": statuses}


#Проверка входящих данных (JSON-файлов) от клиента
class SchemeCreateRequest(BaseModel): #Наследуем класс BaseModel
    id: str = Field(min_length=1, pattern=r"^[a-zA-Z0-9_-]+$")
    department: str = Field(min_length=1)
    amount: StrictInt


#Проверка входящих данных (JSON-файлов) от клиента
class SchemeUpdateStatus(BaseModel): #Наследуем класс BaseModel
    status: Literal["approved", "rejected"]


config = loading_config()
service = ExpenseService(config.get("budgets", {})) #Передаём {"sales": 10000}
app = FastAPI() #Создаём объект от FastAPI для работы с HTTP-запросами


@app.post("/expense-requests", status_code=201) #привязывает функцию ниже к HTTP-запросу POST
def POST_create_expense(data: SchemeCreateRequest):
    try:
        return service.create_request(data.id, data.department, data.amount)
    except BusinessError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail)


@app.patch("/expense-requests/{req_id}", status_code=200) #привязывает функцию ниже к HTTP-запросу PATCH
def PATCH_update_expense(req_id: str, data: SchemeUpdateStatus):
    try:
        return service.update_status(req_id, data.status)
    except BusinessError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail)


@app.get("/state", status_code=200) #привязывает функцию ниже к HTTP-запросу GET
def get_state():
    return service.get_state()

