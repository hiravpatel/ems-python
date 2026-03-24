"""
PDF generation for salary slips using ReportLab
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import io
import datetime

PRIMARY    = colors.HexColor('#3B37D4')
LIGHT_BLUE = colors.HexColor('#EEF2FF')
DARK       = colors.HexColor('#111827')
GRAY       = colors.HexColor('#6B7280')
GREEN      = colors.HexColor('#15803D')
LIGHT_GREEN= colors.HexColor('#DCFCE7')
RED        = colors.HexColor('#B91C1C')
LIGHT_RED  = colors.HexColor('#FEE2E2')
WHITE      = colors.white
LIGHT_GRAY = colors.HexColor('#F9FAFB')


def generate_salary_slip_pdf(emp, payroll, company_name="EMS Corp"):
    """
    Generate salary slip PDF and return bytes.
    emp: dict with employee info
    payroll: dict with payroll info
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    story  = []

    # ── HEADER ──────────────────────────────────────────────────────────────
    header_data = [[
        Paragraph(f'<font size="22" color="#3B37D4"><b>EMS</b></font>', styles['Normal']),
        Paragraph(
            f'<font size="10" color="#6B7280">{company_name}<br/>'
            f'contact@ems.com | www.ems.com</font>',
            styles['Normal']
        ),
    ]]
    header_table = Table(header_data, colWidths=[8*cm, 9*cm])
    header_table.setStyle(TableStyle([
        ('VALIGN',        (0,0), (-1,-1), 'MIDDLE'),
        ('ALIGN',         (1,0), (1,0),   'RIGHT'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(header_table)
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY))
    story.append(Spacer(1, 0.3*cm))

    # ── SLIP TITLE ───────────────────────────────────────────────────────────
    month_name  = datetime.date(payroll['year'], payroll['month'], 1).strftime('%B %Y')
    title_style = ParagraphStyle(
        'title', parent=styles['Normal'],
        fontSize=14, textColor=PRIMARY,
        fontName='Helvetica-Bold', alignment=TA_CENTER
    )
    story.append(Paragraph(f"SALARY SLIP — {month_name.upper()}", title_style))
    story.append(Spacer(1, 0.4*cm))

    # ── EMPLOYEE INFO ────────────────────────────────────────────────────────
    info_data = [
        ['Employee Name', f"{emp['first_name']} {emp['last_name']}",
         'Employee ID',   emp['employee_id']],
        ['Department',    emp.get('dept_name', '—'),
         'Position',      emp['position']],
        ['Email',         emp['email'],
         'Join Date',     str(emp['join_date'])],
        ['Phone',         emp.get('phone', '—'),
         'Status',        emp['status'].title()],
    ]
    info_table = Table(info_data, colWidths=[3.5*cm, 6*cm, 3.5*cm, 4*cm])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,-1), LIGHT_BLUE),
        ('BACKGROUND', (2,0), (2,-1), LIGHT_BLUE),
        ('TEXTCOLOR',  (0,0), (0,-1), PRIMARY),
        ('TEXTCOLOR',  (2,0), (2,-1), PRIMARY),
        ('FONTNAME',   (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME',   (2,0), (2,-1), 'Helvetica-Bold'),
        ('FONTSIZE',   (0,0), (-1,-1), 9),
        ('GRID',       (0,0), (-1,-1), 0.5, colors.HexColor('#E5E7EB')),
        ('PADDING',    (0,0), (-1,-1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.5*cm))

    # ── EARNINGS & DEDUCTIONS ────────────────────────────────────────────────
    # Force float — MySQL returns DECIMAL columns as decimal.Decimal
    basic      = float(payroll['basic_salary'])
    allowances = float(payroll['allowances'])
    deductions = float(payroll['deductions'])
    net        = float(payroll['net_salary'])

    hra       = round(allowances * 0.6, 2)
    transport = round(allowances * 0.4, 2)
    tax       = round(deductions * 0.6, 2)
    pf        = round(deductions * 0.3, 2)
    insurance = round(deductions * 0.1, 2)

    earnings_header = [['EARNINGS', 'AMOUNT', 'DEDUCTIONS', 'AMOUNT']]
    earnings_data   = earnings_header + [
        ['Basic Salary',       f"${basic:,.2f}",     'Income Tax (TDS)', f"${tax:,.2f}"],
        ['HRA Allowance',      f"${hra:,.2f}",       'Provident Fund',   f"${pf:,.2f}"],
        ['Transport Allowance',f"${transport:,.2f}", 'Health Insurance', f"${insurance:,.2f}"],
        ['', '', '', ''],
        [
            Paragraph('<b>Total Earnings</b>',          styles['Normal']),
            Paragraph(f'<b>${basic+allowances:,.2f}</b>',styles['Normal']),
            Paragraph('<b>Total Deductions</b>',         styles['Normal']),
            Paragraph(f'<b>${deductions:,.2f}</b>',      styles['Normal']),
        ],
    ]

    earn_table = Table(earnings_data, colWidths=[5.5*cm, 3.5*cm, 5.5*cm, 3*cm])
    earn_table.setStyle(TableStyle([
        ('BACKGROUND',  (0,0),  (-1,0),  PRIMARY),
        ('TEXTCOLOR',   (0,0),  (-1,0),  WHITE),
        ('FONTNAME',    (0,0),  (-1,0),  'Helvetica-Bold'),
        ('FONTSIZE',    (0,0),  (-1,-1), 9),
        ('GRID',        (0,0),  (-1,-1), 0.5, colors.HexColor('#E5E7EB')),
        ('ROWBACKGROUNDS',(0,1),(-1,-2), [LIGHT_GRAY, WHITE, LIGHT_GRAY, WHITE]),
        ('BACKGROUND',  (0,-1), (-1,-1), LIGHT_BLUE),
        ('FONTNAME',    (0,-1), (-1,-1), 'Helvetica-Bold'),
        ('PADDING',     (0,0),  (-1,-1), 7),
        ('ALIGN',       (1,0),  (1,-1),  'RIGHT'),
        ('ALIGN',       (3,0),  (3,-1),  'RIGHT'),
        ('LINEABOVE',   (0,-1), (-1,-1), 1.5, PRIMARY),
    ]))
    story.append(earn_table)
    story.append(Spacer(1, 0.4*cm))

    # ── NET SALARY ───────────────────────────────────────────────────────────
    net_data = [[
        Paragraph('<font size="12" color="white"><b>NET SALARY (Take Home)</b></font>', styles['Normal']),
        Paragraph(f'<font size="16" color="white"><b>${net:,.2f}</b></font>',           styles['Normal']),
    ]]
    net_table = Table(net_data, colWidths=[12*cm, 5*cm])
    net_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), PRIMARY),
        ('PADDING',    (0,0), (-1,-1), 12),
        ('ALIGN',      (1,0), (1,0),   'RIGHT'),
        ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(net_table)
    story.append(Spacer(1, 0.5*cm))

    # ── PAYMENT STATUS ───────────────────────────────────────────────────────
    status_color = GREEN if payroll['status'] == 'paid' else colors.HexColor('#B45309')
    status_style = ParagraphStyle(
        'status', parent=styles['Normal'],
        fontSize=10, textColor=status_color,
        fontName='Helvetica-Bold', alignment=TA_CENTER
    )
    status_text = f"Payment Status: {'PAID ✓' if payroll['status'] == 'paid' else 'PENDING'}"
    story.append(Paragraph(status_text, status_style))
    story.append(Spacer(1, 0.5*cm))

    # ── FOOTER ───────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#E5E7EB')))
    story.append(Spacer(1, 0.2*cm))
    footer_style = ParagraphStyle(
        'footer', parent=styles['Normal'],
        fontSize=8, textColor=GRAY, alignment=TA_CENTER
    )
    story.append(Paragraph(
        "This is a computer-generated salary slip and does not require a signature. "
        "For queries, contact HR at hr@ems.com",
        footer_style
    ))
    story.append(Paragraph(
        f"Generated on {datetime.datetime.now().strftime('%d %B %Y at %H:%M')} "
        f"| EMS - Employee Management System",
        footer_style
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()