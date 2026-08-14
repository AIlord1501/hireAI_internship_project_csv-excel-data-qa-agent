# AST-based code validation layer for safety checks
import ast
from typing import List, Tuple
from pydantic import BaseModel

class ValidationResult(BaseModel):
    """Validation response containing safety status, errors, and warnings."""
    valid: bool
    errors: List[str]
    warnings: List[str]

class CodeSafetyVisitor(ast.NodeVisitor):
    """AST node inspector to detect forbidden imports, functions, and attributes."""
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.has_result_assignment = False
        self.allowed_modules = {"pandas", "numpy", "datetime"}

    def visit_Import(self, node):
        for alias in node.names:
            base_mod = alias.name.split('.')[0]
            if base_mod not in self.allowed_modules:
                self.errors.append(f"Import of module '{alias.name}' is forbidden.")
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            base_mod = node.module.split('.')[0]
            if base_mod not in self.allowed_modules:
                self.errors.append(f"Import from module '{node.module}' is forbidden.")
        else:
            self.errors.append("Relative imports are forbidden.")
        self.generic_visit(node)

    def visit_Call(self, node):
        # 1. Simple call checks
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            forbidden_builtins = {
                "open", "eval", "exec", "compile", "__import__",
                "globals", "locals", "getattr", "setattr", "delattr", "input"
            }
            if func_name in forbidden_builtins:
                self.errors.append(f"Call to forbidden function '{func_name}' is rejected.")
        # 2. Attribute-based calls (e.g. os.system)
        elif isinstance(node.func, ast.Attribute):
            self.check_attribute(node.func)
            
        self.generic_visit(node)

    def visit_Attribute(self, node):
        self.check_attribute(node)
        self.generic_visit(node)

    def check_attribute(self, node):
        attr_name = node.attr
        # Reject dunders
        if attr_name.startswith("__") or attr_name.endswith("__"):
            self.errors.append(f"Access to dunder attribute '{attr_name}' is forbidden.")
            
        # Reject dangerous calls / system interactions
        dangerous_attrs = {
            "system", "popen", "spawn", "fork", "listdir", "remove", "rmdir",
            "mkdir", "makedirs", "rename", "chmod", "kill", "environ",
            "connect", "bind", "listen", "accept", "send", "recv"
        }
        if attr_name in dangerous_attrs:
            self.errors.append(f"Access to dangerous attribute/method '{attr_name}' is forbidden.")

    def visit_Assign(self, node):
        for target in node.targets:
            self.check_assign_target(target)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        self.check_assign_target(node.target)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self.check_assign_target(node.target)
        self.generic_visit(node)

    def check_assign_target(self, target):
        if isinstance(target, ast.Name) and target.id == "result":
            self.has_result_assignment = True
        elif isinstance(target, (ast.Tuple, ast.List)):
            for elt in target.elts:
                self.check_assign_target(elt)

def validate_generated_code(code: str) -> ValidationResult:
    """Validates python code syntax and safety checks against AST policies."""
    errors = []
    warnings = []
    
    if not code or not code.strip():
        return ValidationResult(valid=False, errors=["Code is empty."], warnings=[])
        
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return ValidationResult(
            valid=False, 
            errors=[f"Syntax Error: {str(e)} at line {e.lineno}, col {e.offset}"], 
            warnings=[]
        )
        
    visitor = CodeSafetyVisitor()
    visitor.visit(tree)
    
    errors.extend(visitor.errors)
    warnings.extend(visitor.warnings)
    
    # Check that 'result' is defined/assigned
    if not visitor.has_result_assignment:
        errors.append("Generated code must assign the final output to the variable 'result'.")
        
    valid = len(errors) == 0
    return ValidationResult(valid=valid, errors=errors, warnings=warnings)
