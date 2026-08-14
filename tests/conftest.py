# Pytest global fixtures and configurations
import pytest
import pandas as pd
import io

class MockUploadedFile(io.BytesIO):
    """Wrapper mimicking Streamlit's UploadedFile behavior."""
    def __init__(self, content: bytes, name: str):
        super().__init__(content)
        self.name = name
        self.size = len(content)

@pytest.fixture
def valid_csv_file() -> MockUploadedFile:
    content = b"transaction_id,date,revenue\nT1001,2026-01-01,1200.0\nT1002,2026-01-02,300.0"
    return MockUploadedFile(content, "sales.csv")

@pytest.fixture
def empty_csv_file() -> MockUploadedFile:
    return MockUploadedFile(b"", "empty.csv")

@pytest.fixture
def invalid_extension_file() -> MockUploadedFile:
    return MockUploadedFile(b"hello world", "test.txt")

@pytest.fixture
def duplicate_cols_csv_file() -> MockUploadedFile:
    content = b"revenue,date,revenue\n100,2026-01-01,200\n150,2026-01-02,300"
    return MockUploadedFile(content, "duplicate.csv")

@pytest.fixture
def valid_xlsx_file() -> MockUploadedFile:
    # Create simple excel bytes in memory
    df = pd.DataFrame({"product": ["Laptop", "Mouse"], "sales": [10, 20]})
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name="Sales", index=False)
    return MockUploadedFile(out.getvalue(), "sales.xlsx")

@pytest.fixture
def multi_sheet_xlsx_file() -> MockUploadedFile:
    # Create multi-sheet excel bytes in memory
    df_sales = pd.DataFrame({"product": ["Laptop"], "sales": [10]})
    df_inventory = pd.DataFrame({"product": ["Laptop"], "stock": [100]})
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine='openpyxl') as writer:
        df_sales.to_excel(writer, sheet_name="Sales", index=False)
        df_inventory.to_excel(writer, sheet_name="Inventory", index=False)
    return MockUploadedFile(out.getvalue(), "multi.xlsx")
