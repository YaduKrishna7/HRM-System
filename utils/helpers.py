from datetime import timedelta, date, datetime
import random
import string

def calculate_leave_days(start_date, end_date):
    """Calculate number of business days in leave period"""
    day_count = 0
    current = start_date
    while current <= end_date:
        if current.weekday() < 5:  # Monday to Friday
            day_count += 1
        current += timedelta(days=1)
    return day_count

def calculate_overtime(employee, period_start, period_end):
    """Calculate overtime hours for an employee in a period"""
    # This is a stub. Replace with real logic from attendance model if needed.
    return 8.5  # Example static value for demonstration

def generate_employee_id(employee=None):
    """
    Generate a unique employee ID like HR-20250617-AB12
    """
    prefix = "HR"
    date_str = datetime.now().strftime("%Y%m%d")
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"{prefix}-{date_str}-{random_str}"
