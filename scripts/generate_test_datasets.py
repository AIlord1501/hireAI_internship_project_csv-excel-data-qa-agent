# Script to generate deterministic agnostic test datasets for verification
import os
import pandas as pd
import numpy as np

def generate_employees():
    np.random.seed(42)
    departments = ["Engineering", "Sales", "Marketing", "Finance", "HR"]
    records = []
    for i in range(1, 31):
        dept = departments[(i - 1) % len(departments)]
        # Sal range deterministic based on index and dept
        salary = 50000 + (i * 1000) + (len(dept) * 500)
        years_exp = (i % 8) + 1
        perf_score = (i % 5) + 1
        records.append({
            "employee_id": f"E10{i:02d}",
            "department": dept,
            "salary": salary,
            "years_experience": years_exp,
            "performance_score": perf_score
        })
    df = pd.DataFrame(records)
    os.makedirs("data/test_datasets", exist_ok=True)
    df.to_csv("data/test_datasets/employees.csv", index=False)
    print("Generated data/test_datasets/employees.csv")

def generate_students():
    subjects = ["Mathematics", "Physics", "Chemistry", "Biology", "Computer Science"]
    records = []
    for i in range(1, 31):
        subj = subjects[(i - 1) % len(subjects)]
        marks = 50 + (i * 1.5)
        # attendance is deterministic %
        attendance = 70 + (i % 26)
        records.append({
            "student_id": f"S20{i:02d}",
            "subject": subj,
            "marks": min(100.0, marks),
            "attendance": attendance
        })
    df = pd.DataFrame(records)
    df.to_csv("data/test_datasets/students.csv", index=False)
    print("Generated data/test_datasets/students.csv")

def generate_inventory():
    categories = ["Components", "Devices", "Accessories"]
    warehouses = ["WH-Alpha", "WH-Beta", "WH-Gamma"]
    products = [
        "Screws", "Resistors", "Capacitors", "Sensors", "LEDs",
        "Microcontrollers", "Transistors", "Diodes", "Cables", "Keyboards",
        "Mice", "Monitors", "Cases", "Fans", "Batteries",
        "Chargers", "Heatsinks", "Terminals", "Jumper Wires", "Relays",
        "Solder", "Flux", "Multimeters", "Probes", "Oscilloscopes",
        "Soldering Irons", "Glue Guns", "Tape", "Breadboards", "Pliers"
    ]
    records = []
    for i, prod in enumerate(products, 1):
        cat = categories[(i - 1) % len(categories)]
        wh = warehouses[(i - 1) % len(warehouses)]
        units = 10 + (i * 5)
        price = 1.5 + (i * 3.5)
        records.append({
            "product": prod,
            "category": cat,
            "units_in_stock": units,
            "unit_price": price,
            "warehouse": wh
        })
    df = pd.DataFrame(records)
    df.to_csv("data/test_datasets/inventory.csv", index=False)
    print("Generated data/test_datasets/inventory.csv")

def generate_unknown():
    # Transaction dataset with completely different name schemes
    records = []
    cities = ["New York", "London", "Tokyo", "Paris", "Berlin"]
    for i in range(1, 31):
        city = cities[(i - 1) % len(cities)]
        qty = 2 + (i % 10)
        cost = 12.0 + (i * 2.5)
        disc = 0.05 + (i % 4) * 0.02
        records.append({
            "transaction_id": f"TX90{i:02d}",
            "city": city,
            "quantity": qty,
            "unit_cost": cost,
            "discount": disc
        })
    df = pd.DataFrame(records)
    df.to_csv("data/test_datasets/unknown.csv", index=False)
    print("Generated data/test_datasets/unknown.csv")

if __name__ == "__main__":
    generate_employees()
    generate_students()
    generate_inventory()
    generate_unknown()
