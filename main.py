from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from starlette.middleware.sessions import SessionMiddleware
from database import get_connection
from io import BytesIO
from openpyxl import Workbook
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from models import Employee, Department, Attendance, Leave, Payroll, Admin
app = FastAPI(title="Enterprise HR Management System")

templates = Jinja2Templates(directory="templates")


# ==================================
# ADMIN LOGIN PROTECTION
# ==================================

@app.middleware("http")
async def check_admin_login(request: Request, call_next):

    public_paths = ["/login"]

    if request.url.path not in public_paths:
        if not request.session.get("admin"):
            return RedirectResponse(
                url="/login",
                status_code=303
            )

    response = await call_next(request)
    return response


# SESSION MIDDLEWARE

app.add_middleware(
    SessionMiddleware,
    secret_key="REPLACE_WITH_YOUR_OWN_LONG_RANDOM_SECRET"
)


# ==================================
# DASHBOARD
# ==================================

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM employees")
    total_employees = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM departments")
    total_departments = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM attendance")
    total_attendance = cursor.fetchone()["total"]

    cursor.execute(
        "SELECT COUNT(*) AS total FROM leaves WHERE status = 'Pending'"
    )
    pending_leaves = cursor.fetchone()["total"]

    cursor.close()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "total_employees": total_employees,
            "total_departments": total_departments,
            "total_attendance": total_attendance,
            "pending_leaves": pending_leaves
        }
    )


# ==================================
# EMPLOYEE MANAGEMENT
# ==================================

# VIEW AND SEARCH EMPLOYEES

@app.get("/employees", response_class=HTMLResponse)
def employees(request: Request, q: str = ""):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    search = f"%{q}%"

    cursor.execute("""
        SELECT * FROM employees
        WHERE name LIKE %s
        OR email LIKE %s
        OR department LIKE %s
        OR designation LIKE %s
        ORDER BY id DESC
    """, (search, search, search, search))

    employee_list = cursor.fetchall()

    cursor.close()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="employees.html",
        context={
            "employees": employee_list,
            "search": q
        }
    )


# ADD EMPLOYEE PAGE

@app.get("/employees/add", response_class=HTMLResponse)
def add_employee_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="add_employee.html",
        context={}
    )


# SAVE EMPLOYEE

@app.post("/employees/add")
def save_employee(
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(""),
    gender: str = Form(...),
    department: str = Form(...),
    designation: str = Form(...),
    salary: float = Form(...),
    joining_date: str = Form(...),
    status: str = Form("Active")
):

    db = get_connection()
    cursor = db.cursor()

    query = """
        INSERT INTO employees
        (name, email, phone, gender, department,
         designation, salary, joining_date, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    values = (
        name, email, phone, gender, department,
        designation, salary, joining_date, status
    )

    cursor.execute(query, values)
    db.commit()

    cursor.close()
    db.close()

    return RedirectResponse(
        url="/employees",
        status_code=303
    )


# EDIT EMPLOYEE PAGE

@app.get("/employees/edit/{emp_id}", response_class=HTMLResponse)
def edit_employee_page(request: Request, emp_id: int):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM employees WHERE id = %s",
        (emp_id,)
    )

    employee = cursor.fetchone()

    cursor.close()
    db.close()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return templates.TemplateResponse(
        request=request,
        name="edit_employee.html",
        context={"employee": employee}
    )


# UPDATE EMPLOYEE

@app.post("/employees/update/{emp_id}")
def update_employee(
    emp_id: int,
    name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(""),
    gender: str = Form(...),
    department: str = Form(...),
    designation: str = Form(...),
    salary: float = Form(...),
    joining_date: str = Form(...),
    status: str = Form("Active")
):

    db = get_connection()
    cursor = db.cursor()

    query = """
        UPDATE employees
        SET name = %s,
            email = %s,
            phone = %s,
            gender = %s,
            department = %s,
            designation = %s,
            salary = %s,
            joining_date = %s,
            status = %s
        WHERE id = %s
    """

    values = (
        name, email, phone, gender, department,
        designation, salary, joining_date, status,
        emp_id
    )

    cursor.execute(query, values)
    db.commit()

    cursor.close()
    db.close()

    return RedirectResponse(
        url="/employees",
        status_code=303
    )


# DELETE EMPLOYEE

@app.post("/employees/delete/{emp_id}")
def delete_employee(emp_id: int):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM employees WHERE id = %s",
        (emp_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return RedirectResponse(
        url="/employees",
        status_code=303
    )


# ==================================
# DEPARTMENT MANAGEMENT
# ==================================

# VIEW ALL DEPARTMENTS

@app.get("/departments", response_class=HTMLResponse)
def departments(request: Request):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM departments ORDER BY id DESC"
    )

    department_list = cursor.fetchall()

    cursor.close()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="departments.html",
        context={
            "departments": department_list
        }
    )


# ADD DEPARTMENT PAGE

@app.get("/departments/add", response_class=HTMLResponse)
def add_department_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="add_department.html",
        context={
            "error": ""
        }
    )


# SAVE DEPARTMENT

@app.post("/departments/add")
def add_department(
    request: Request,
    department_name: str = Form(...),
    description: str = Form("")
):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT id FROM departments WHERE department_name = %s",
        (department_name,)
    )

    existing = cursor.fetchone()

    if existing:

        cursor.close()
        db.close()

        return templates.TemplateResponse(
            request=request,
            name="add_department.html",
            context={
                "error": "Department already exists!"
            }
        )

    cursor.execute("""
        INSERT INTO departments (department_name, description)
        VALUES (%s, %s)
    """, (department_name, description))

    db.commit()

    cursor.close()
    db.close()

    return RedirectResponse(
        url="/departments",
        status_code=303
    )


# ==================================
# TEST API
# ==================================

@app.get("/test")
def test():

    return {
        "message": "HRMS Application is running successfully!"
    }


# ==================================
# APPLICATION STATUS
# ==================================

@app.get("/status")
def status():

    return {
        "application": "Enterprise HRMS",
        "status": "Running",
        "database": "MySQL"
    }


# ==================================
# EDIT DEPARTMENT
# ==================================

@app.get("/departments/edit/{dept_id}")
def edit_department_page(request: Request, dept_id: int):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM departments WHERE id = %s",
        (dept_id,)
    )

    department = cursor.fetchone()

    cursor.close()
    db.close()

    if department is None:
        raise HTTPException(
            status_code=404,
            detail="Department not found"
        )

    return templates.TemplateResponse(
        request=request,
        name="edit_department.html",
        context={
            "department": department,
            "error": ""
        }
    )


# ==================================
# UPDATE DEPARTMENT
# ==================================

@app.post("/departments/update/{dept_id}")
def update_department(
    request: Request,
    dept_id: int,
    department_name: str = Form(...),
    description: str = Form("")
):

    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT id FROM departments
        WHERE department_name = %s AND id != %s
        """,
        (department_name, dept_id)
    )

    existing = cursor.fetchone()

    if existing:

        cursor.execute(
            "SELECT * FROM departments WHERE id = %s",
            (dept_id,)
        )

        department = cursor.fetchone()

        cursor.close()
        db.close()

        return templates.TemplateResponse(
            request=request,
            name="edit_department.html",
            context={
                "department": department,
                "error": "Department name already exists!"
            }
        )

    cursor.execute(
        """
        UPDATE departments
        SET department_name = %s,
            description = %s
        WHERE id = %s
        """,
        (department_name, description, dept_id)
    )

    db.commit()

    cursor.close()
    db.close()

    return RedirectResponse(
        url="/departments",
        status_code=303
    )


# ==================================
# DELETE DEPARTMENT
# ==================================

@app.post("/departments/delete/{dept_id}")
def delete_department(dept_id: int):

    db = get_connection()
    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM departments WHERE id = %s",
        (dept_id,)
    )

    db.commit()

    cursor.close()
    db.close()

    return RedirectResponse(
        url="/departments",
        status_code=303
    )


# ==================================
# ATTENDANCE MANAGEMENT
# ==================================

@app.get("/attendance")
def attendance(request: Request):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            attendance.id,
            employees.name,
            attendance.attendance_date,
            attendance.check_in,
            attendance.check_out,
            attendance.status
        FROM attendance
        JOIN employees
        ON attendance.employee_id = employees.id
        ORDER BY attendance.attendance_date DESC
    """)

    records = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="attendance.html",
        context={"records": records}
    )


# ADD ATTENDANCE PAGE

@app.get("/attendance/add")
def add_attendance_page(request: Request):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, name FROM employees ORDER BY name")

    employees = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="add_attendance.html",
        context={"employees": employees}
    )


# SAVE ATTENDANCE

@app.post("/attendance/add")
def save_attendance(
    employee_id: int = Form(...),
    attendance_date: str = Form(...),
    check_in: str = Form(None),
    check_out: str = Form(None),
    status: str = Form(...)
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO attendance
        (employee_id, attendance_date, check_in, check_out, status)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        employee_id,
        attendance_date,
        check_in or None,
        check_out or None,
        status
    ))

    conn.commit()

    cursor.close()
    conn.close()

    return RedirectResponse(
        url="/attendance",
        status_code=303
    )


# ==================================
# LEAVE MANAGEMENT
# ==================================

@app.get("/leaves")
def leaves_page(request: Request):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            leaves.id,
            employees.name,
            leaves.leave_type,
            leaves.start_date,
            leaves.end_date,
            leaves.reason,
            leaves.status
        FROM leaves
        JOIN employees
        ON leaves.employee_id = employees.id
        ORDER BY leaves.id DESC
    """)

    leaves = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="leaves.html",
        context={"leaves": leaves}
    )


# APPLY LEAVE PAGE

@app.get("/leaves/apply")
def apply_leave_page(request: Request):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, name FROM employees ORDER BY name")

    employees = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="add_leave.html",
        context={"employees": employees}
    )


# SAVE LEAVE REQUEST

@app.post("/leaves/apply")
def save_leave(
    employee_id: int = Form(...),
    leave_type: str = Form(...),
    start_date: str = Form(...),
    end_date: str = Form(...),
    reason: str = Form(...)
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO leaves
        (employee_id, leave_type, start_date, end_date, reason)
        VALUES (%s, %s, %s, %s, %s)
    """, (
        employee_id,
        leave_type,
        start_date,
        end_date,
        reason
    ))

    conn.commit()

    cursor.close()
    conn.close()

    return RedirectResponse(
        url="/leaves",
        status_code=303
    )


# APPROVE LEAVE

@app.post("/leaves/approve/{leave_id}")
def approve_leave(leave_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE leaves
        SET status = 'Approved'
        WHERE id = %s
    """, (leave_id,))

    conn.commit()

    cursor.close()
    conn.close()

    return RedirectResponse(
        url="/leaves",
        status_code=303
    )


# REJECT LEAVE

@app.post("/leaves/reject/{leave_id}")
def reject_leave(leave_id: int):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE leaves
        SET status = 'Rejected'
        WHERE id = %s
    """, (leave_id,))

    conn.commit()

    cursor.close()
    conn.close()

    return RedirectResponse(
        url="/leaves",
        status_code=303
    )


# ==================================
# PAYROLL MANAGEMENT
# ==================================

@app.get("/payroll")
def payroll_page(request: Request):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            payroll.id,
            employees.name,
            payroll.basic_salary,
            payroll.allowances,
            payroll.deductions,
            payroll.net_salary,
            payroll.payment_date
        FROM payroll
        JOIN employees
        ON payroll.employee_id = employees.id
        ORDER BY payroll.id DESC
    """)

    payrolls = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="payroll.html",
        context={"payrolls": payrolls}
    )


# ADD PAYROLL PAGE

@app.get("/payroll/add")
def add_payroll_page(request: Request):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT id, name, salary FROM employees ORDER BY name"
    )

    employees = cursor.fetchall()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="add_payroll.html",
        context={"employees": employees}
    )


# SAVE PAYROLL

@app.post("/payroll/add")
def save_payroll(
    employee_id: int = Form(...),
    basic_salary: float = Form(...),
    allowances: float = Form(0),
    deductions: float = Form(0),
    payment_date: str = Form(...)
):

    net_salary = basic_salary + allowances - deductions

    if net_salary < 0:
        raise HTTPException(
            status_code=400,
            detail="Net salary cannot be negative"
        )

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO payroll
        (employee_id, basic_salary, allowances,
         deductions, net_salary, payment_date)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        employee_id,
        basic_salary,
        allowances,
        deductions,
        net_salary,
        payment_date
    ))

    conn.commit()

    cursor.close()
    conn.close()

    return RedirectResponse(
        url="/payroll",
        status_code=303
    )


# ==================================
# ADMIN LOGIN
# ==================================

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):

    if request.session.get("admin"):
        return RedirectResponse(
            url="/",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": ""}
    )


# ==================================
# ADMIN LOGIN VALIDATION
# ==================================

@app.post("/login", response_class=HTMLResponse)
def admin_login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT id, username
        FROM admins
        WHERE username = %s AND password = %s
        """,
        (username, password)
    )

    admin = cursor.fetchone()

    cursor.close()
    conn.close()

    if admin:

        request.session["admin"] = admin["username"]

        return RedirectResponse(
            url="/",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "error": "Invalid username or password"
        }
    )


# ==================================
# ADMIN LOGOUT
# ==================================

@app.get("/logout")
def logout(request: Request):

    request.session.clear()

    return RedirectResponse(
        url="/login",
        status_code=303
    )


# ==================================
# REPORTS & ANALYTICS
# ==================================

@app.get("/reports", response_class=HTMLResponse)
def reports_page(request: Request):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Total employees
    cursor.execute("SELECT COUNT(*) AS total FROM employees")
    total_employees = cursor.fetchone()["total"]

    # Department-wise employees
    cursor.execute("""
        SELECT department, COUNT(*) AS total
        FROM employees
        GROUP BY department
        ORDER BY department
    """)
    department_reports = cursor.fetchall()

    # Attendance summary
    cursor.execute("""
        SELECT status, COUNT(*) AS total
        FROM attendance
        GROUP BY status
    """)
    attendance_reports = cursor.fetchall()

    # Leave summary
    cursor.execute("""
        SELECT status, COUNT(*) AS total
        FROM leaves
        GROUP BY status
    """)
    leave_reports = cursor.fetchall()

    # Payroll summary
    cursor.execute("""
        SELECT
            COUNT(*) AS total_payments,
            COALESCE(SUM(net_salary), 0) AS total_salary
        FROM payroll
    """)
    payroll_report = cursor.fetchone()

    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="reports.html",
        context={
            "total_employees": total_employees,
            "department_reports": department_reports,
            "attendance_reports": attendance_reports,
            "leave_reports": leave_reports,
            "payroll_report": payroll_report
        }
    )

# ==================================
# DOWNLOAD REPORT AS EXCEL
# ==================================

@app.get("/reports/excel")
def download_excel():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    workbook = Workbook()

    # EMPLOYEE SHEET
    sheet1 = workbook.active
    sheet1.title = "Employees"

    cursor.execute("""
        SELECT id, name, email, department, designation, salary, status
        FROM employees
    """)

    employees = cursor.fetchall()

    sheet1.append([
        "ID", "Name", "Email", "Department",
        "Designation", "Salary", "Status"
    ])

    for emp in employees:
        sheet1.append([
            emp["id"],
            emp["name"],
            emp["email"],
            emp["department"],
            emp["designation"],
            float(emp["salary"]),
            emp["status"]
        ])

    # ATTENDANCE SHEET
    sheet2 = workbook.create_sheet("Attendance")

    cursor.execute("""
        SELECT employees.name, attendance.attendance_date,
               attendance.check_in, attendance.check_out,
               attendance.status
        FROM attendance
        JOIN employees ON attendance.employee_id = employees.id
    """)

    sheet2.append([
        "Employee", "Date", "Check In", "Check Out", "Status"
    ])

    for row in cursor.fetchall():
        sheet2.append([
            row["name"],
            str(row["attendance_date"]),
            str(row["check_in"] or ""),
            str(row["check_out"] or ""),
            row["status"]
        ])

    # LEAVE SHEET
    sheet3 = workbook.create_sheet("Leaves")

    cursor.execute("""
        SELECT employees.name, leaves.leave_type,
               leaves.start_date, leaves.end_date,
               leaves.reason, leaves.status
        FROM leaves
        JOIN employees ON leaves.employee_id = employees.id
    """)

    sheet3.append([
        "Employee", "Leave Type", "Start Date",
        "End Date", "Reason", "Status"
    ])

    for row in cursor.fetchall():
        sheet3.append([
            row["name"],
            row["leave_type"],
            str(row["start_date"]),
            str(row["end_date"]),
            row["reason"],
            row["status"]
        ])

    # PAYROLL SHEET
    sheet4 = workbook.create_sheet("Payroll")

    cursor.execute("""
        SELECT employees.name, payroll.basic_salary,
               payroll.allowances, payroll.deductions,
               payroll.net_salary, payroll.payment_date
        FROM payroll
        JOIN employees ON payroll.employee_id = employees.id
    """)

    sheet4.append([
        "Employee", "Basic Salary", "Allowances",
        "Deductions", "Net Salary", "Payment Date"
    ])

    for row in cursor.fetchall():
        sheet4.append([
            row["name"],
            float(row["basic_salary"]),
            float(row["allowances"]),
            float(row["deductions"]),
            float(row["net_salary"]),
            str(row["payment_date"])
        ])

    cursor.close()
    conn.close()

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition":
            "attachment; filename=HRMS_Reports.xlsx"
        }
    )


# ==================================
# DOWNLOAD REPORT AS PDF
# ==================================

@app.get("/reports/pdf")
def download_pdf():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4)

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("Enterprise HRMS Reports", styles["Title"])
    )

    elements.append(Spacer(1, 20))

    # EMPLOYEE SUMMARY
    cursor.execute("SELECT COUNT(*) AS total FROM employees")
    total_employees = cursor.fetchone()["total"]

    elements.append(
        Paragraph(
            f"Total Employees: {total_employees}",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 15))

    # DEPARTMENT REPORT
    elements.append(
        Paragraph(
            "Department-wise Employee Report",
            styles["Heading2"]
        )
    )

    cursor.execute("""
        SELECT department, COUNT(*) AS total
        FROM employees
        GROUP BY department
        ORDER BY department
    """)

    department_data = [["Department", "Total Employees"]]

    for row in cursor.fetchall():
        department_data.append([
            str(row["department"] or ""),
            row["total"]
        ])

    if len(department_data) == 1:
        department_data.append(["No records", 0])

    department_table = Table(department_data, repeatRows=1)

    department_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    elements.append(department_table)
    elements.append(Spacer(1, 18))

    # ATTENDANCE REPORT
    elements.append(
        Paragraph("Attendance Report", styles["Heading2"])
    )

    cursor.execute("""
        SELECT status, COUNT(*) AS total
        FROM attendance
        GROUP BY status
    """)

    attendance_data = [["Attendance Status", "Total Records"]]

    for row in cursor.fetchall():
        attendance_data.append([
            str(row["status"] or ""),
            row["total"]
        ])

    if len(attendance_data) == 1:
        attendance_data.append(["No records", 0])

    attendance_table = Table(attendance_data, repeatRows=1)

    attendance_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    elements.append(attendance_table)
    elements.append(Spacer(1, 18))

    # LEAVE REPORT
    elements.append(
        Paragraph("Leave Report", styles["Heading2"])
    )

    cursor.execute("""
        SELECT status, COUNT(*) AS total
        FROM leaves
        GROUP BY status
    """)

    leave_data = [["Leave Status", "Total Leaves"]]

    for row in cursor.fetchall():
        leave_data.append([
            str(row["status"] or ""),
            row["total"]
        ])

    if len(leave_data) == 1:
        leave_data.append(["No records", 0])

    leave_table = Table(leave_data, repeatRows=1)

    leave_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    elements.append(leave_table)
    elements.append(Spacer(1, 18))

    # PAYROLL REPORT
    elements.append(
        Paragraph("Payroll Report", styles["Heading2"])
    )

    cursor.execute("""
        SELECT
            COUNT(*) AS total_payments,
            COALESCE(SUM(net_salary), 0) AS total_salary
        FROM payroll
    """)

    payroll = cursor.fetchone()

    elements.append(
        Paragraph(
            f"Total Payroll Payments: {payroll['total_payments']}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"Total Payroll Amount: Rs. {float(payroll['total_salary']):.2f}",
            styles["Normal"]
        )
    )

    cursor.close()
    conn.close()

    document.build(elements)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/pdf",
        headers={
            "Content-Disposition":
            "attachment; filename=HRMS_Reports.pdf"
        }
    )