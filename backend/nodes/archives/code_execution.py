"""
Code Execution Nodes
====================
Nodes for executing custom code in workflows.
"""

from typing import Dict, Any, List
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class CodeExecutionNode(BaseNode):
    """Executes custom code"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="code_execution",
            name="Code Execution",
            category=NodeCategory.ACTION,
            description="Executes custom Python or JavaScript code",
            icon="▶️",
            inputs=[
                NodePort(
                    id="input",
                    name="Input",
                    type="any",
                    required=True,
                    description="Input data for the code"
                )
            ],
            outputs=[
                NodePort(
                    id="output",
                    name="Output",
                    type="any",
                    description="Code execution output"
                ),
                NodePort(
                    id="error",
                    name="Error",
                    type="object",
                    description="Error output if code fails"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "language": {
                            "type": "string",
                            "title": "Language",
                            "enum": ["python", "javascript"],
                            "default": "python"
                        },
                        "code": {
                            "type": "string",
                            "title": "Code",
                            "description": "Code to execute",
                            "format": "code"
                        },
                        "imports": {
                            "type": "array",
                            "title": "Imports/Requirements",
                            "items": {"type": "string"}
                        }
                    },
                    "required": ["language", "code"]
                },
                examples=[
                    {
                        "language": "python",
                        "code": "# Access input data\ndata = input_data\n\n# Process data\nresult = {'processed': True, 'count': len(data)}\n\n# Return output\nreturn result"
                    }
                ]
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute the configured code with input data"""
        # Get inputs from context
        inputs = context.get('inputs', {})
        input_data = inputs.get('input', {})
        
        print(f"[CodeExecutionNode] Inputs: {inputs}")
        print(f"[CodeExecutionNode] Input data: {input_data}")
        
        # Get the configured code
        code = self.config.get('code', '')
        language = self.config.get('language', 'python')
        
        if not code:
            return {
                "success": False,
                "error": "No code configured",
                "output": None
            }
        
        if language != 'python':
            return {
                "success": False,
                "error": f"Language '{language}' not supported in workflow mode",
                "output": None
            }
        
        # Create execution namespace
        namespace = {
            'input_data': input_data,
            'context': context,
            'return': None
        }
        
        try:
            # Wrap the code to capture return values
            wrapped_code = f"""
def _execute_user_code():
{chr(10).join('    ' + line for line in code.split(chr(10)))}

_result = _execute_user_code()
"""
            
            # Execute the wrapped code
            exec(wrapped_code, namespace)
            
            # Get the return value
            output = namespace.get('_result')
            
            # If no return value, check for common variable names
            if output is None:
                for var_name in ['result', 'output', 'response', 'data']:
                    if var_name in namespace and var_name not in ['input_data', 'context', '_execute_user_code', '_result']:
                        output = namespace[var_name]
                        break
            
            return output if output is not None else {
                "success": True,
                "message": "Code executed successfully",
                "output": None
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "output": None
            }
    
    def generate_code(self, language: str = "python") -> str:
        code = self.config.get('code', '# No code provided')
        imports = self.config.get('imports', [])
        
        import_statements = '\n'.join(f'import {imp}' for imp in imports)
        
        return f'''
{import_statements}

async def {self.node_id.replace('-', '_')}(input_data, context):
    """Custom code execution"""
    try:
        # User code starts here
{chr(10).join('        ' + line for line in code.split(chr(10)))}
        # User code ends here
    except Exception as e:
        return {{'success': False, 'error': str(e)}}
'''

    def get_dependencies(self) -> List[str]:
        """Return the list of imports as dependencies"""
        return self.config.get('imports', [])