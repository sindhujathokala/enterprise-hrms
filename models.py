from pydantic import BaseModel, Field
from typing import Optional


# 1. Employee Model
class Employee(BaseModel):
    name: str = Field(..., min_length=2)
    email: str
    phone: str
    gender: str
    department: str
    designation: str
    salary: float = Field(..., gt=0)
    joining_date: str
    status: str = "Active"


# 2. Department Model
class Department(BaseModel):
    department_name: str = Field(..., min_length=2)
    description: Optional[str] = None


# 3. Attendance Model
class Attendance(BaseModel):
    employee_id: int
    attendance_date: str
    check_in: Optional[str] = None
    check_out: Optional[str] = None
    status: str = "Present"


# 4. Leave Model
class Leave(BaseModel):
    employee_id: int
    leave_type: str
    start_date: str
    end_date: str
    reason: str
    status: str = "Pending"


# 5. Payroll Model
class Payroll(BaseModel):
    employee_id: int
    basic_salary: float = Field(..., ge=0)
    allowances: float = Field(default=0, ge=0)
    deductions: float = Field(default=0, ge=0)
    net_salary: float = Field(..., ge=0)
    payment_date: str


# 6. Admin Model
class Admin(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=4)