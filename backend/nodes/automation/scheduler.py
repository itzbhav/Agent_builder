"""
Schedule and Timer Nodes
========================
Nodes for scheduling workflows and triggering actions based on time.
"""

from typing import Dict, Any
from datetime import datetime, timedelta
from ..base import BaseNode, NodeDefinition, NodeCategory, NodePort, NodeConfig


class ScheduleNode(BaseNode):
    """Triggers workflow on a schedule"""
    
    def get_definition(self) -> NodeDefinition:
        return NodeDefinition(
            id="schedule",
            name="Schedule Trigger",
            category=NodeCategory.ACTION,
            description="Triggers workflow on a cron schedule",
            icon="▶️",
            inputs=[],
            outputs=[
                NodePort(
                    id="trigger",
                    name="Trigger",
                    type="object",
                    description="Schedule trigger data"
                )
            ],
            config=NodeConfig(
                schema={
                    "type": "object",
                    "properties": {
                        "cron": {
                            "type": "string",
                            "title": "Cron Expression",
                            "description": "Cron expression for schedule",
                            "default": "0 * * * *"
                        },
                        "timezone": {
                            "type": "string",
                            "title": "Timezone",
                            "default": "UTC"
                        }
                    },
                    "required": ["cron"]
                }
            )
        )
    
    async def execute(self, context: Dict[str, Any]) -> Any:
        """Execute schedule trigger with timing logic"""
        from datetime import datetime, timedelta
        import re
        
        try:
            # Get configuration
            cron_expression = self.config.get('cron', '* * * * *')  # Default: every minute
            interval = self.config.get('interval', 60)  # Default: 60 seconds
            mode = self.config.get('mode', 'interval')  # 'cron' or 'interval'
            
            current_time = datetime.now()
            
            if mode == 'cron':
                # Basic cron evaluation (simplified)
                should_trigger = self._evaluate_cron(cron_expression, current_time)
            else:
                # Interval-based trigger
                last_trigger = context.get('last_trigger_time')
                if last_trigger:
                    time_since_last = (current_time - last_trigger).total_seconds()
                    should_trigger = time_since_last >= interval
                else:
                    should_trigger = True  # First trigger
            
            if should_trigger:
                # Update last trigger time in context
                context['last_trigger_time'] = current_time
                
                return {
                    'triggered_at': current_time.isoformat(),
                    'next_trigger': self._calculate_next_trigger(mode, cron_expression, interval, current_time),
                    'trigger_mode': mode,
                    'trigger_config': cron_expression if mode == 'cron' else f"{interval}s",
                    'should_execute': True
                }
            else:
                return {
                    'triggered_at': None,
                    'next_trigger': self._calculate_next_trigger(mode, cron_expression, interval, current_time),
                    'trigger_mode': mode,
                    'should_execute': False
                }
                
        except Exception as e:
            return {
                'triggered_at': None,
                'error': f'Schedule trigger failed: {str(e)}',
                'should_execute': False
            }
    
    def _evaluate_cron(self, cron_expr: str, current_time: datetime) -> bool:
        """Simple cron evaluation (basic implementation)"""
        try:
            # Parse cron expression: minute hour day month weekday
            parts = cron_expr.split()
            if len(parts) != 5:
                return False
            
            minute, hour, day, month, weekday = parts
            
            # Check each part
            if not self._matches_cron_part(minute, current_time.minute, 0, 59):
                return False
            if not self._matches_cron_part(hour, current_time.hour, 0, 23):
                return False
            if not self._matches_cron_part(day, current_time.day, 1, 31):
                return False
            if not self._matches_cron_part(month, current_time.month, 1, 12):
                return False
            if not self._matches_cron_part(weekday, current_time.weekday(), 0, 6):
                return False
            
            return True
            
        except Exception:
            return False
    
    def _matches_cron_part(self, pattern: str, value: int, min_val: int, max_val: int) -> bool:
        """Check if a value matches a cron pattern part"""
        if pattern == '*':
            return True
        
        # Handle comma-separated values
        if ',' in pattern:
            return any(self._matches_cron_part(p.strip(), value, min_val, max_val) for p in pattern.split(','))
        
        # Handle ranges
        if '-' in pattern:
            try:
                start, end = map(int, pattern.split('-'))
                return start <= value <= end
            except ValueError:
                return False
        
        # Handle step values
        if '/' in pattern:
            try:
                base, step = pattern.split('/')
                if base == '*':
                    return value % int(step) == 0
                else:
                    base_val = int(base)
                    return value >= base_val and (value - base_val) % int(step) == 0
            except ValueError:
                return False
        
        # Direct value match
        try:
            return int(pattern) == value
        except ValueError:
            return False
    
    def _calculate_next_trigger(self, mode: str, cron_expr: str, interval: int, current_time: datetime) -> str:
        """Calculate when the next trigger should occur"""
        try:
            if mode == 'interval':
                next_time = current_time + timedelta(seconds=interval)
            else:
                # For cron, add 1 minute and check (simplified)
                next_time = current_time + timedelta(minutes=1)
            
            return next_time.isoformat()
        except Exception:
            return "unknown"
    
    def generate_code(self, language: str = "python") -> str:
        return f'''
# Schedule trigger would be handled by a scheduler like APScheduler
# Cron: {self.config.get('cron')}
'''