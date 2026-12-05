import sys
from pathlib import Path
from datetime import date

# Add the project root to the path so it can find the app modules
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal, engine, Base
from app.models import Employee, Evaluation, DimensionScore, AdminUser

# The exact data from the client's Excel sheet (Performance Data tab)
# Format: "Employee Name": [Score1, Score2, Score3, Score4, Score5, Score6, Score7, Score8, Score9]
CLIENT_DATA = {
    "Mrs. Mathabiso Rapholo": [4, 4, 4, 4, 4, 4, 4, 3, 3],
    "Mrs. Manako Monare": [4, 4, 4, 4, 5, 4, 4, 3, 3],
    "Ms. Mats'eliso Mosoloane": [4, 3, 3, 3, 4, 3, 3, 3, 3],
    "Mr. Makhakhe Keizer": [4, 3, 3, 3, 4, 2, 4, 3, 3],
    "Mr.Ts'epo Mojela": [4, 4, 5, 4, 4, 3, 4, 3, 4],
    "Mrs. Manthateng 'Mako": [5, 4, 5, 4, 5, 4, 4, 5, 5],
    "Ms. Pulane Seetane": [4, 3, 4, 3, 4, 3, 3, 4, 4],
    "Ms. Moleboheng Moorosi": [3, 2, 4, 4, 2, 3, 2, 3, 3],
    "Mr. Mahlomola Matete": [4, 3, 4, 3, 3, 3, 3, 3, 4],
    "Ms. Mabafokeng": [3, 4, 3, 3, 3, 3, 3, 3, 4],
    "Mr. Tlhao Nts'oane": [3, 4, 4, 3, 3, 3, 3, 4, 3]
}

DIMENSIONS = [
    "Outcomes & Impact",
    "Communication & Responsiveness",
    "Collaboration & Team Engagement",
    "Use of Digital Tools",
    "Autonomy & Self-Management",
    "Growth, Feedback & Next Steps",
    "Problem solving skills",
    "Decision making skills",
    "Adaptability to change"
]

def seed_data():
    print("Connecting to database and creating tables...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        print("Cleaning up existing demo data...")
        # Delete existing employees to avoid duplicates
        for emp in db.query(Employee).all():
            db.delete(emp)
        db.commit()

        print("Seeding real client data...")
        for name, scores in CLIENT_DATA.items():
            # Generate a clean email (e.g., mathabiso.rapholo@wps.com)
            safe_name = name.replace("Mrs. ", "").replace("Ms. ", "").replace("Mr. ", "").replace("Mr.", "").replace("'", "").replace(" ", ".").lower()
            email = f"{safe_name}@wps.com"

            # 1. Create the Employee (matching your exact model fields)
            employee = Employee(
                name=name,
                email=email,
                department="Operations", 
                job_title="Associate"
            )
            db.add(employee)
            db.flush() # Get the employee ID

            # 2. Create the Evaluation
            average_score = sum(scores) / len(scores)
            percentage = (average_score / 5.0) * 100
            
            evaluation = Evaluation(
                employee_id=employee.id,
                evaluation_date=date.today(),
                overall_score=round(average_score, 2),
                overall_percentage=round(percentage, 2),
                overall_comment="Seeded from client Excel data.",
                created_by="admin@wps.com"
            )
            db.add(evaluation)
            db.flush() # Get the evaluation ID

            # 3. Create the 9 Dimension Scores
            for i, score in enumerate(scores):
                dimension = DimensionScore(
                    evaluation_id=evaluation.id,
                    dimension_name=DIMENSIONS[i],
                    score=score,
                    comment="Imported from WPS Master Sheet.",
                    weight=1.0
                )
                db.add(dimension)

            print(f"✅ Added {name} - Avg Score: {average_score:.2f} ({percentage:.0f}%)")

        db.commit()
        print("\n🎉 All 11 employees seeded successfully!")

    except Exception as e:
        db.rollback()
        print(f"\n❌ Error seeding data: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()