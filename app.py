import json
import os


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
        self.requests = dict()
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
        statuses = dict()
        for rq_id, req in self.requests.items():
            statuses[rq_id] = req["status"]

        #Для безопасности возвращаем новый словарь-копию dict(self.remaining), а не сам self.remaining,
        #   чтобы не поменять оригинальный self.remaining
        return {"remaining": dict(self.remaining), "statuses": statuses}


config = loading_config()
service = ExpenseService(config.get("budgets", {})) #Передаём {"sales": 10000}
