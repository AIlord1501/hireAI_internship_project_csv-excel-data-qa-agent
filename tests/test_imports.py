# Basic import tests to prove architecture layout parses and imports successfully.
def test_config_imports():
    import src.config
    assert src.config.MAX_ROWS == 100000

def test_models_imports():
    from src.models import DatasetProfile, AnalysisPlan, ExecutionResult
    assert DatasetProfile is not None
    assert AnalysisPlan is not None
    assert ExecutionResult is not None

def test_data_modules_import():
    from src.data.loader import load_file
    from src.data.profiler import profile_dataframe
    from src.data.validators import validate_dataframe
    assert load_file is not None
    assert profile_dataframe is not None
    assert validate_dataframe is not None

def test_agent_modules_import():
    from src.agent.orchestrator import Orchestrator
    from src.agent.planner import Planner
    assert Orchestrator is not None
    assert Planner is not None

def test_execution_modules_import():
    from src.execution.validator import validate_generated_code
    from src.execution.executor import execute_code
    from src.execution.normalizer import normalize_result
    assert validate_generated_code is not None
    assert execute_code is not None
    assert normalize_result is not None
