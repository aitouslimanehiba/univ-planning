import json
import os
from typing import List, Dict, Any, Optional


class DatabaseManager:
    def __init__(self, db_folder: str = "database"):
        self.db_folder = db_folder
        os.makedirs(self.db_folder, exist_ok=True)

    def _get_path(self, table_name: str) -> str:
        if not table_name.endswith(".json"):
            table_name += ".json"
        return os.path.join(self.db_folder, table_name)

    def get_all(self, table_name: str) -> List[Dict[str, Any]]:
        path = self._get_path(table_name)
        if not os.path.exists(path):
            return []
        with open(path, "r", encoding="utf-8-sig") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []

    def save_all(self, table_name: str, data: List[Dict[str, Any]]) -> None:
        path = self._get_path(table_name)
        with open(path, "w", encoding="utf-8-sig") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def get_by_id(self, table_name: str, item_id: Any) -> Optional[Dict[str, Any]]:
        for item in self.get_all(table_name):
            if str(item.get("id")) == str(item_id):
                return item
        return None

    def find(self, table_name: str, **criteres) -> List[Dict[str, Any]]:
        resultats = []
        for item in self.get_all(table_name):
            if all(str(item.get(k)) == str(v) for k, v in criteres.items()):
                resultats.append(item)
        return resultats

    def insert(self, table_name: str, record: Dict[str, Any]) -> Dict[str, Any]:
        if "id" in record and self.get_by_id(table_name, record["id"]) is not None:
            raise ValueError(f"Un enregistrement avec l'ID '{record['id']}' existe déjà dans {table_name}.")
        data = self.get_all(table_name)
        data.append(record)
        self.save_all(table_name, data)
        return record

    def update(self, table_name: str, item_id: Any, updates: Dict[str, Any]) -> bool:
        data = self.get_all(table_name)
        for item in data:
            if str(item.get("id")) == str(item_id):
                item.update(updates)
                self.save_all(table_name, data)
                return True
        return False

    def delete(self, table_name: str, item_id: Any) -> bool:
        data = self.get_all(table_name)
        nouveaux = [item for item in data if str(item.get("id")) != str(item_id)]
        if len(nouveaux) < len(data):
            self.save_all(table_name, nouveaux)
            return True
        return False
