#!/usr/bin/env python3
"""
Pre-commit hook to verify all tasks in tasks.py are added to a collection.
"""
import ast
import sys
from typing import List, Tuple, Set


class TaskVisitor(ast.NodeVisitor):
    """AST visitor to find task functions and collections."""
    
    def __init__(self):
        self.task_functions: Set[str] = set()
        self.collection_additions: Set[str] = set()
    
    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Visit function definitions to find those with @task decorator."""
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Name) and decorator.func.id == 'task':
                # This is a @task decorator
                self.task_functions.add(node.name)
            elif isinstance(decorator, ast.Name) and decorator.id == 'task':
                # This is also a @task decorator (without parameters)
                self.task_functions.add(node.name)
        
        self.generic_visit(node)
    
    def visit_Call(self, node: ast.Call) -> None:
        """Visit call nodes to find collection.add_task calls."""
        if (isinstance(node.func, ast.Attribute) and 
            node.func.attr == 'add_task' and 
            len(node.args) > 0):
            
            # Handle various forms of collection.add_task()
            arg = node.args[0]
            if isinstance(arg, ast.Name):
                # collection.add_task(func)
                self.collection_additions.add(arg.id)
            elif isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name) and arg.func.id == 'task':
                # collection.add_task(task(func))
                if len(arg.args) > 0 and isinstance(arg.args[0], ast.Name):
                    self.collection_additions.add(arg.args[0].id)
        
        self.generic_visit(node)


def check_tasks_file(filename: str) -> Tuple[bool, List[str]]:
    """
    Check if all @task decorated functions are added to a collection.
    
    Args:
        filename: Path to tasks.py file
        
    Returns:
        Tuple of (success, list of unregistered tasks)
    """
    with open(filename, 'r') as f:
        tree = ast.parse(f.read(), filename=filename)
    
    visitor = TaskVisitor()
    visitor.visit(tree)
    
    # Find tasks that aren't added to any collection
    unregistered_tasks = visitor.task_functions - visitor.collection_additions
    
    return len(unregistered_tasks) == 0, sorted(list(unregistered_tasks))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} path/to/tasks.py")
        sys.exit(1)
    
    success, unregistered_tasks = check_tasks_file(sys.argv[1])
    
    if not success:
        print("❌ The following tasks are not registered to any collection:")
        for task_name in unregistered_tasks:
            print(f"  • {task_name}")
        print("\nAdd them to a collection with: collection.add_task(task_function)")
        sys.exit(1)
    else:
        print("✅ All tasks are properly registered to a collection")
        sys.exit(0)