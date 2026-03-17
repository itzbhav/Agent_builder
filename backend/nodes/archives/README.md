# Archived Nodes

This directory contains nodes that have been archived from the active AgentBuilder system. These nodes were determined to be unnecessary or problematic for the drag-and-drop agent building interface.

## Archived Nodes

### 1. **self_reflection.py** (SelfReflectionNode)
- **Reason**: Overly complex meta-cognitive feature that most agents don't need
- **Category**: AGENT_CORE
- **Alternative**: Agents can use simpler feedback mechanisms through the memory and context nodes

### 2. **workflow_config.py** (WorkflowConfigNode & RouteMetadataNode)
- **Reason**: Too low-level and technical for visual building
- **Category**: UTILITY
- **Note**: Contains two nodes:
  - WorkflowConfigNode: Configuration should be handled through the UI
  - RouteMetadataNode: Internal routing metadata should be automatic

### 3. **code_execution.py** (CodeExecutionNode)
- **Reason**: Major security risk allowing arbitrary code execution
- **Category**: ACTION
- **Alternative**: Agents should use predefined, safe actions through other nodes

## Restoration

If you need to restore any of these nodes:
1. Copy the file back to its original location
2. Uncomment the corresponding entry in `/backend/nodes/base.py` NODE_REGISTRY
3. Update the node catalog documentation

## Archive Date
- **Date**: 2025-08-06
- **Reason**: Simplifying the agent builder interface to focus on essential nodes