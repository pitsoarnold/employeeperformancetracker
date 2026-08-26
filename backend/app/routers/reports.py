from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from fastapi.responses import StreamingResponse
from app.database import get_db
from app import crud
from app.auth import get_current_user
from app.models import AdminUser

router = APIRouter(prefix="/api/reports", tags=["reports"])

@router.get("/{evaluation_id}")
def generate_pdf_report(evaluation_id: int, db: Session = Depends(get_db),
                        current_user: AdminUser = Depends(get_current_user)):
    evaluation = crud.get_evaluation(db, evaluation_id)
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    employee = crud.get_employee(db, evaluation.employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    # Title
    story.append(Paragraph("Employee Performance Evaluation Report", styles['Title']))
    story.append(Spacer(1, 12))

    # Employee info
    story.append(Paragraph(f"<b>Employee:</b> {employee.name}", styles['Normal']))
    story.append(Paragraph(f"<b>Department:</b> {employee.department}", styles['Normal']))
    story.append(Paragraph(f"<b>Job Title:</b> {employee.job_title}", styles['Normal']))
    story.append(Paragraph(f"<b>Evaluation Date:</b> {evaluation.evaluation_date}", styles['Normal']))
    story.append(Spacer(1, 12))

    # Overall scores
    story.append(Paragraph(f"<b>Overall Score:</b> {evaluation.overall_score:.2f}", styles['Normal']))
    story.append(Paragraph(f"<b>Overall Percentage:</b> {evaluation.overall_percentage:.2f}%", styles['Normal']))
    if evaluation.overall_comment:
        story.append(Paragraph(f"<b>Overall Comment:</b> {evaluation.overall_comment}", styles['Normal']))
    story.append(Spacer(1, 12))

    # Dimensions table
    data = [["Dimension", "Score", "Weight", "Comment"]]
    for dim in evaluation.dimensions:
        data.append([dim.dimension_name, str(dim.score), f"{dim.weight:.1f}", dim.comment or ""])
    table = Table(data, colWidths=[180, 60, 60, 200])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (1,1), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))
    story.append(table)

    doc.build(story)
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf",
                             headers={"Content-Disposition": f"attachment; filename=evaluation_{evaluation_id}.pdf"})