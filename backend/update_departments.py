from app.database import SessionLocal
from app.models import Employee

db = SessionLocal()

departments = [
    "Finance", "Human Resources", "IT", "Marketing", 
    "Operations", "Legal", "Sales", "Admin", 
    "Operations", "Finance", "IT"
]

employees = db.query(Employee).all()

for i, emp in enumerate(employees):
    if i < len(departments):
        emp.department = departments[i]
        
db.commit()
db.close()
print("Departments updated successfully!")