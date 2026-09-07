import requests
import json
import os
from datetime import datetime

# Configuration
BASE_URL = "https://wps-performance-backend.onrender.com/api"
ADMIN_EMAIL = "admin@wps.com"
ADMIN_PASSWORD = "password"
OUTPUT_DIR = "backups"   # local folder where backups will be saved

# Create output folder if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_token():
    """Login and return access token."""
    response = requests.post(
        f"{BASE_URL}/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    response.raise_for_status()
    return response.json()["access_token"]

def fetch_all_data(token):
    """Fetch all employees and their full evaluations."""
    headers = {"Authorization": f"Bearer {token}"}
    employees = requests.get(f"{BASE_URL}/employees", headers=headers).json()
    data = {"employees": employees, "evaluations": []}

    for emp in employees:
        emp_id = emp["id"]
        # Get list of evaluations for this employee
        evals = requests.get(
            f"{BASE_URL}/employees/{emp_id}/evaluations", headers=headers
        ).json()
        for ev in evals:
            # Get full evaluation details (with dimension scores)
            full_eval = requests.get(
                f"{BASE_URL}/evaluations/{ev['id']}", headers=headers
            ).json()
            data["evaluations"].append(full_eval)

    return data

def save_backup(data):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"backup_{timestamp}.json"
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    print(f"Backup saved to {filepath}")

if __name__ == "__main__":
    token = get_token()
    print("Authenticated successfully.")
    data = fetch_all_data(token)
    save_backup(data)