# Frontend Debug Integration Guide

## Overview

The AgentBuilder now supports **two testing modes**:

1. **Normal Testing** - Traditional chat interface showing only final responses
2. **Debug Mode** - Advanced visualization showing detailed node execution traces

## ✅ What's Been Implemented

### Backend Debug System
- **Debug API endpoints** (`/debug/execute-workflow`, `/debug/execution/{id}/node/{nodeId}`)
- **Execution tracing** - Captures input/output data for each node
- **Performance metrics** - Tracks execution time and success/failure status
- **Data sanitization** - Safely handles complex data structures for frontend consumption

### Frontend Components

#### 1. **EnhancedAgentTester** (`EnhancedAgentTester.tsx`)
Enhanced version of the original AgentTester with debug capabilities:
- **Debug mode toggle** - Switch between normal and debug testing
- **Workflow visualization button** - Opens debug canvas when debug data is available
- **Debug-specific messaging** - Shows execution summaries and trace information
- **Dual-mode operation** - Maintains all original functionality

#### 2. **DebugPanel** (`DebugPanel.tsx`) 
Slide-out panel that shows detailed node information when users click on nodes:
- **Execution summary** - Status, timing, error information
- **Input data viewer** - Shows all data that entered the node
- **Output data viewer** - Shows all data the node produced
- **JSON formatting** - Pretty-printed, collapsible data structures
- **Error details** - Clear error messages when nodes fail

#### 3. **DebugWorkflowCanvas** (`DebugWorkflowCanvas.tsx`)
Wrapper component that adds debug functionality to the workflow visualization:
- **Execution overlay** - Shows overall workflow execution status
- **Node status mapping** - Colors nodes based on success/failure
- **Click handling** - Manages node clicks for debug info retrieval
- **API integration** - Fetches debug data from backend

#### 4. **WorkflowCanvasInner** (`WorkflowCanvasInner.tsx`)
Enhanced workflow canvas with debug-specific features:
- **Debug mode detection** - Disables editing in debug mode
- **Status indicators** - Visual cues for node execution status
- **Click events** - Handles node clicks for debug info
- **Responsive layout** - Adapts to debug/normal modes

#### 5. **DebugCustomNode** (`DebugCustomNode.tsx`)
Node component with debug visualization features:
- **Status badges** - Success/error/pending indicators
- **Visual feedback** - Color-coded nodes based on execution status
- **Click hints** - Shows "Click for debug info" on hover
- **Status bar** - Additional debug information display

## 🎯 User Experience

### Normal Testing Mode
- **Traditional chat interface** - Same as before
- **Quick responses** - Just shows final agent output
- **Simple workflow** - Send message → Get response

### Debug Testing Mode
- **Detailed execution traces** - See what happened at each node
- **Visual workflow debugging** - Click nodes to see input/output data
- **Performance insights** - See execution timing and bottlenecks
- **Error diagnosis** - Detailed error information when things go wrong

## 📋 How to Use (Frontend Integration)

### 1. Replace AgentTester Component
```tsx
// Old way
import { AgentTester } from './components/AgentTester';

// New way  
import { EnhancedAgentTester } from './components/EnhancedAgentTester';

<EnhancedAgentTester workflowId={workflowId} onClose={onClose} />
```

### 2. Add Debug Dependencies
```tsx
// Import additional components if using separately
import { DebugPanel } from './components/DebugPanel';
import { DebugWorkflowCanvas } from './components/DebugWorkflowCanvas';
```

### 3. Backend API Integration
The frontend expects these endpoints to be available:
- `POST /debug/execute-workflow` - Execute workflow with debug tracing
- `GET /debug/execution/{execution_id}` - Get execution summary
- `GET /debug/execution/{execution_id}/node/{node_id}` - Get node debug info

## 🔧 Component Architecture

```
EnhancedAgentTester
├── Settings Panel (Debug Mode Toggle)
├── Chat Interface (Normal/Debug Messages)
├── Debug Workflow View
│   └── DebugWorkflowCanvas
│       ├── Execution Status Overlay
│       ├── WorkflowCanvasInner
│       │   └── DebugCustomNode (for each node)
│       └── DebugPanel (slide-out)
└── Original AgentTester Features
```

## 🎨 Visual Design

### Debug Mode Indicators
- **Purple theme** - Debug mode uses purple colors to distinguish from normal mode
- **Status badges** - Green checkmarks for success, red X for errors
- **Hover effects** - "Click for debug info" hints on nodes
- **Execution overlay** - Shows workflow-level statistics

### Node Status Colors
- **Green border/background** - Node executed successfully  
- **Red border/background** - Node failed with error
- **Gray border/background** - Node hasn't executed yet

## 🔄 Data Flow

### Debug Mode Execution
1. User enables debug mode toggle
2. User sends test message
3. Frontend calls `POST /debug/execute-workflow` with workflow definition
4. Backend executes workflow with tracing enabled
5. Frontend receives execution summary with trace data
6. User can click "View Workflow Debug" to see visual representation
7. User clicks on individual nodes to see detailed input/output data

### Normal Mode Execution  
1. User sends test message (debug mode off)
2. Frontend calls existing `/api/testing/sessions/{id}/message` endpoint
3. Backend executes workflow normally
4. Frontend shows simple response message

## 🚀 Benefits

### For Users
- **Better debugging** - See exactly what data flows through each node
- **Performance insights** - Identify slow nodes and bottlenecks
- **Error diagnosis** - Detailed error information with context
- **Learning tool** - Understand how workflows actually execute

### For Developers
- **Powerful debugging** - Visual inspection of workflow execution
- **Data validation** - Verify data transformations work correctly
- **Performance optimization** - Identify optimization opportunities
- **Error tracking** - Better error reporting and diagnosis

## 📝 Next Steps

To fully integrate this into your application:

1. **Update imports** - Replace `AgentTester` with `EnhancedAgentTester`
2. **Style integration** - Ensure debug colors match your theme
3. **Test both modes** - Verify normal and debug modes work correctly
4. **User training** - Document the debug features for your users
5. **Performance testing** - Verify debug mode doesn't impact performance significantly

The debug system is designed to be **completely optional** - users can continue using normal testing mode exactly as before, with debug mode available when they need deeper insights.