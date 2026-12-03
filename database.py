import mysql.connector


# Database Connection
def get_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="sindhuja9949",
        database="enterprise_hrms"
    )

    return connection


# Create All Tables
def create_tables():

    db = get_connection()
    cursor = db.cursor()

    # 1. Employees Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(100) UNIQUE,
            phone VARCHAR(15),
            gender VARCHAR(20),
            department VARCHAR(50),
            designation VARCHAR(50),
            salary DECIMAL(10,2),
            joining_date DATE,
            status VARCHAR(20) DEFAULT 'Active'
        )
    """)

    # 2. Departments Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS departments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            department_name VARCHAR(100) NOT NULL UNIQUE,
            description TEXT
        )
    """)

    # 3. Attendance Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INT AUTO_INCREMENT PRIMARY KEY,
            employee_id INT,
            attendance_date DATE,
            check_in TIME,
            check_out TIME,
            status VARCHAR(20),
            FOREIGN KEY (employee_id) REFERENCES employees(id)
            ON DELETE CASCADE
        )
    """)

    # 4. Leaves Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaves (
            id INT AUTO_INCREMENT PRIMARY KEY,
            employee_id INT,
            leave_type VARCHAR(50),
            start_date DATE,
            end_date DATE,
            reason TEXT,
            status VARCHAR(20) DEFAULT 'Pending',
            FOREIGN KEY (employee_id) REFERENCES employees(id)
            ON DELETE CASCADE
        )
    """)

    # 5. Payroll Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS payroll (
            id INT AUTO_INCREMENT PRIMARY KEY,
            employee_id INT,
            basic_salary DECIMAL(10,2),
            allowances DECIMAL(10,2) DEFAULT 0,
            deductions DECIMAL(10,2) DEFAULT 0,
            net_salary DECIMAL(10,2),
            payment_date DATE,
            FOREIGN KEY (employee_id) REFERENCES employees(id)
            ON DELETE CASCADE
        )
    """)

    # 6. Admin Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL
        )
    """)

    db.commit()

    print("All HRMS tables created successfully!")

    cursor.close()
    db.close()


# Run Program
if __name__ == "__main__":
    create_tables()