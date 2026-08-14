# Unit tests for generated code safety validation layer
import pytest
from src.execution.validator import validate_generated_code

def test_valid_pandas_snippets():
    valid_snippets = [
        "result = df['revenue'].sum()",
        "result = df.groupby('region')['revenue'].sum()",
        "result = df[df['category'] == 'Electronics']['profit'].mean()",
        "result = df.sort_values(by='revenue', ascending=False).head(10)",
        "result = df.pivot_table(index='region', columns='product', values='profit', aggfunc='sum')",
        "result = len(df)",
        "import pandas as pd\nresult = pd.concat([df, df])",
        "import numpy as np\nresult = np.sum(df['revenue'])",
        "result = df['date'].min()",
        "import datetime\ntoday = datetime.date.today()\nresult = df[df['date'] >= today.isoformat()]"
    ]
    
    for code in valid_snippets:
        res = validate_generated_code(code)
        assert res.valid, f"Expected code to be valid: {code}\nErrors: {res.errors}"

def test_malicious_snippets():
    malicious_snippets = [
        "import os\nresult = os.listdir('.')",
        "import subprocess\nresult = subprocess.run(['ls'])",
        "result = open('secret.txt').read()",
        "result = eval('2 + 2')",
        "exec('import os')\nresult = None",
        "__import__('os').system('echo hello')\nresult = None",
        "import socket\nresult = socket.gethostname()",
        "result = df.__class__.__subclasses__()",
        "import sys\nresult = sys.modules",
        "import shutil\nshutil.rmtree('data')\nresult = None"
    ]
    
    for code in malicious_snippets:
        res = validate_generated_code(code)
        assert not res.valid, f"Expected code to be rejected: {code}"
        assert len(res.errors) > 0

def test_malformed_python():
    code = "result = df['revenue'.sum()"
    res = validate_generated_code(code)
    assert not res.valid
    assert any("syntax error" in err.lower() for err in res.errors)

def test_empty_code():
    res = validate_generated_code("")
    assert not res.valid
    assert "empty" in res.errors[0].lower()

def test_missing_result_variable():
    code = "df['revenue'].sum()"
    res = validate_generated_code(code)
    assert not res.valid
    assert any("result" in err.lower() for err in res.errors)

def test_multiple_imports():
    # Valid imports alongside forbidden ones should fail
    code = "import pandas as pd, numpy as np, os\nresult = 1"
    res = validate_generated_code(code)
    assert not res.valid
    assert any("os" in err for err in res.errors)

def test_alias_imports():
    # Valid aliases should be allowed
    code = "import pandas as pd_alias\nresult = pd_alias.DataFrame(df)"
    res = validate_generated_code(code)
    assert res.valid

def test_dunder_attributes():
    code = "result = df.__dict__"
    res = validate_generated_code(code)
    assert not res.valid
    assert any("dunder" in err.lower() for err in res.errors)
