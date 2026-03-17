"""
Logging Configuration for AgentBuilder Nodes
=============================================
Provides centralized logging configuration for all nodes with detailed tracking.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

# Create logs directory
LOGS_DIR = Path(__file__).parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)


def setup_logger(
    name: str,
    level: int = logging.DEBUG,
    log_file: Optional[str] = None,
    console_output: bool = True
) -> logging.Logger:
    """
    Setup a logger with file and console handlers.
    
    Args:
        name: Logger name (usually module name)
        level: Logging level
        log_file: Optional specific log file name
        console_output: Whether to output to console
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # File handler - detailed logging
    if log_file is None:
        log_file = f"agentbuilder_{datetime.now().strftime('%Y%m%d')}.log"
    
    file_handler = logging.FileHandler(LOGS_DIR / log_file)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Console handler - simpler format
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        logger.addHandler(console_handler)
    
    return logger


def get_node_logger(node_id: str, node_type: str) -> logging.Logger:
    """
    Get a logger specifically for a node instance.
    
    Args:
        node_id: Unique node identifier
        node_type: Type of the node
    
    Returns:
        Logger configured for the node
    """
    logger_name = f"node.{node_type}.{node_id}"
    return setup_logger(logger_name)


# Create main logger
main_logger = setup_logger("agentbuilder.main")


class NodeExecutionLogger:
    """Context manager for logging node execution"""
    
    def __init__(self, logger: logging.Logger, node_id: str, operation: str):
        self.logger = logger
        self.node_id = node_id
        self.operation = operation
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.info(f"Starting {self.operation} for node {self.node_id}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.now() - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.info(
                f"Completed {self.operation} for node {self.node_id} "
                f"(duration: {duration:.3f}s)"
            )
        else:
            self.logger.error(
                f"Failed {self.operation} for node {self.node_id} "
                f"(duration: {duration:.3f}s): {exc_val}"
            )
        
        return False  # Don't suppress exceptions


def log_node_input(logger: logging.Logger, node_id: str, inputs: dict):
    """Log node input data"""
    logger.debug(f"Node {node_id} inputs: {_truncate_data(inputs)}")


def log_node_output(logger: logging.Logger, node_id: str, outputs: dict):
    """Log node output data"""
    logger.debug(f"Node {node_id} outputs: {_truncate_data(outputs)}")


def log_node_config(logger: logging.Logger, node_id: str, config: dict):
    """Log node configuration"""
    logger.debug(f"Node {node_id} config: {config}")


def _truncate_data(data: dict, max_length: int = 500) -> str:
    """Truncate large data for logging"""
    str_data = str(data)
    if len(str_data) > max_length:
        return str_data[:max_length] + "... (truncated)"
    return str_data