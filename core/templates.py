# -*- coding: utf-8 -*-
import json
import os
from typing import Dict, List, Optional, Tuple


TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
LAST_SESSION_FILE = os.path.join(TEMPLATES_DIR, "_last_session.json")


def ensure_templates_dir() -> None:
    os.makedirs(TEMPLATES_DIR, exist_ok=True)


def _template_path(name: str) -> str:
    safe = "".join(ch for ch in name if ch.isalnum() or ch in ("-", "_", " "))
    safe = safe.strip().replace(" ", "_")
    return os.path.join(TEMPLATES_DIR, f"{safe}.json")


def list_templates() -> List[str]:
    ensure_templates_dir()
    names: List[str] = []
    for fn in os.listdir(TEMPLATES_DIR):
        if not fn.lower().endswith(".json"):
            continue
        if fn == os.path.basename(LAST_SESSION_FILE):
            continue
        names.append(os.path.splitext(fn)[0])
    names.sort()
    return names


def save_template(name: str, data: Dict) -> str:
    """
    Save a template dict to templates directory. Returns the absolute file path.
    """
    ensure_templates_dir()
    path = _template_path(name)
    payload = {
        "version": 1,
        "name": name,
        **data,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return path


def load_template(name: str) -> Optional[Dict]:
    ensure_templates_dir()
    path = _template_path(name)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def delete_template(name: str) -> bool:
    ensure_templates_dir()
    path = _template_path(name)
    if os.path.isfile(path):
        try:
            os.remove(path)
            return True
        except Exception:
            return False
    return False


def rename_template(old_name: str, new_name: str) -> bool:
    ensure_templates_dir()
    old_path = _template_path(old_name)
    new_path = _template_path(new_name)
    if not os.path.isfile(old_path):
        return False
    if os.path.isfile(new_path):
        return False
    try:
        os.rename(old_path, new_path)
        return True
    except Exception:
        return False


def save_last_session(data: Dict) -> None:
    ensure_templates_dir()
    payload = {
        "version": 1,
        **data,
    }
    with open(LAST_SESSION_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def load_last_session() -> Optional[Dict]:
    ensure_templates_dir()
    if not os.path.isfile(LAST_SESSION_FILE):
        return None
    try:
        with open(LAST_SESSION_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


