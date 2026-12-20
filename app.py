import json
import os


def loading_config():
    config_path = os.getenv("APP_CONFIG", "examples/config.json")
    with open(config_path, "r", encoding="utf-8") as file:
        return json.load(file)  #Возвращает {"budgets": {"sales": 10000}}


class ExpenseService:
    def __init__(self, initial_budgets):
        self.remaining = dict(initial_budgets) #{"sales": 10000}
        self.requests = dict()
        self.ids = set()

    def create_request(self, rq_id: str, department: str, amount: int):
        self.ids.add(rq_id)
        self.requests[rq_id] = {
            "id": rq_id,
            "department": department,
            "amount": amount,
            "status": "pending"
        }
        return {"id": rq_id, "status": "pending"}

    def update_status(self, rq_id: str, status: str):
        print(self.requests)
        req = self.requests[rq_id] #сделали ссылку на self.requests[rq_id]

        if status == "approved":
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
