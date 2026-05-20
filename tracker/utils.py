import io
import matplotlib
matplotlib.use('Agg')  # Server configuration backend mode
import matplotlib.pyplot as plt

# ReportLab imports
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from django.db.models import Sum

def generate_financial_chart(user, start_date, end_date):
    """
    Matplotlib se categories expense allocation dynamic Pie Chart
    draw kar ke in-memory binary PNG image buffers return karta hai.
    """
    expense_data = (
        user.transactions.filter(type='EXPENSE', date__range=[start_date, end_date])
        .values('category__name')
        .annotate(total=Sum('amount'))
    )

    if not expense_data:
        return None 

    labels = [item['category__name'] or 'Uncategorized' for item in expense_data]
    sizes = [float(item['total']) for item in expense_data]

    fig, ax = plt.subplots(figsize=(6, 3))
    ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140,
            colors=['#1E3A8A', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'])
    ax.axis('equal')

    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf

def generate_pdf_report(user, transactions, start_date, end_date):
    """
    High-level Platypus Document Builder: PDF generate karta hai.
    """
    pdf_buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        pdf_buffer,
        pagesize=letter,
        rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
    )

    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        textColor=colors.HexColor("#1E3A8A"),
        fontSize=22,
        spaceAfter=15
    )

    story.append(Paragraph(f"Financial Portfolio Statement", title_style))
    story.append(Paragraph(f"<b>User:</b> {user.username.title()}", styles['BodyText']))
    story.append(Paragraph(f"<b>Report Range:</b> {start_date} to {end_date}", styles['BodyText']))
    story.append(Spacer(1, 15))

    table_data = [["Date", "Description", "Category", "Type", "Amount"]]

    for tx in transactions:
        table_data.append([
            str(tx.date),
            Paragraph(tx.description or "-", styles['Normal']),
            tx.category.name if tx.category else "Uncategorized",
            tx.type,
            f"{tx.amount} {tx.currency}"
        ])

    tx_table = Table(table_data, colWidths=[80, 160, 100, 70, 110])
    tx_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor("#F3F4F6"), colors.white]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))

    story.append(tx_table)
    story.append(Spacer(1, 20))

    # UPDATED STEP: ImageReader hata kar direct BytesIO (chart_stream) use kiya gaya hai
    chart_stream = generate_financial_chart(user, start_date, end_date)
    if chart_stream:
        chart_image = Image(chart_stream, width=450, height=225)
        story.append(Paragraph("<b>Category Expense Breakdown Chart</b>", styles['Heading2']))
        story.append(Spacer(1, 10))
        story.append(chart_image)

    doc.build(story)

    pdf_buffer.seek(0)
    return pdf_buffer