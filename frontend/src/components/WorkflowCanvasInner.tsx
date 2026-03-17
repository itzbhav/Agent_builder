import React, { useCallback, useRef, useState } from 'react';
import ReactFlow, {
  addEdge,
  useNodesState,
  useEdgesState,
  Controls,
  Background,
  MiniMap,
  Connection,
  Edge,
  Node,
  ReactFlowInstance,
  MarkerType,
  ConnectionLineType,
  BackgroundVariant,
} from 'reactflow';
import { useWorkflowStore } from '../store/workflowStore';
import { useTheme } from '../contexts/ThemeContext';
import CustomNode from './nodes/CustomNode';
import { DebugCustomNode } from './nodes/DebugCustomNode';
import ValidationEdge from './edges/ValidationEdge';
import { WorkflowNode, WorkflowEdge } from '../types';
import toast from 'react-hot-toast';

const edgeTypes = {
  validation: ValidationEdge,
};

interface WorkflowCanvasInnerProps {
  isDebugMode?: boolean;
  nodeStatuses?: Record<string, 'success' | 'error' | 'pending'>;
  onNodeClick?: (nodeId: string) => void;
}

export function WorkflowCanvasInner({ 
  isDebugMode = false,
  nodeStatuses = {},
  onNodeClick 
}: WorkflowCanvasInnerProps) {
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const [reactFlowInstance, setReactFlowInstance] = useState<ReactFlowInstance | null>(null);
  const { isDark } = useTheme();
  
  // Dynamic node types based on mode
  const nodeTypes = {
    custom: isDebugMode ? DebugCustomNode : CustomNode,
  };
  
  const { 
    nodes: storeNodes, 
    edges: storeEdges,
    addNode,
    updateNode,
    deleteNode,
    addEdge: addStoreEdge,
    deleteEdge,
    setSelectedNode,
  } = useWorkflowStore();
  
  // Convert store nodes/edges to React Flow format with debug info
  const flowNodes: Node[] = storeNodes.map(node => ({
    id: node.id,
    type: 'custom',
    position: node.position,
    data: {
      ...node.data,
      // Add debug-specific data
      type: node.type, // Pass the node type to the data
      isDebugMode,
      debugStatus: nodeStatuses[node.id] || 'pending',
      onDebugClick: onNodeClick ? () => onNodeClick(node.id) : undefined,
    },
    deletable: !isDebugMode, // Prevent deletion in debug mode
    selectable: true,
    draggable: !isDebugMode, // Prevent dragging in debug mode
  }));
  
  const flowEdges: Edge[] = storeEdges.map(edge => ({
    id: edge.id,
    source: edge.source,
    target: edge.target,
    sourceHandle: edge.sourceHandle,
    targetHandle: edge.targetHandle,
    label: edge.label,
    deletable: !isDebugMode, // Prevent deletion in debug mode
    selectable: !isDebugMode,
    type: 'validation',
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color: isDark ? 'rgb(148 163 184)' : 'rgb(100 116 139)',
    },
    style: {
      stroke: isDark ? 'rgb(148 163 184)' : 'rgb(100 116 139)',
      strokeWidth: 2,
    },
  }));
  
  const [nodes, setNodes, onNodesChange] = useNodesState(flowNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(flowEdges);
  
  // Sync React Flow state with store
  React.useEffect(() => {
    setNodes(flowNodes);
  }, [storeNodes, nodeStatuses, isDebugMode]);
  
  React.useEffect(() => {
    setEdges(flowEdges);
  }, [storeEdges, isDebugMode]);
  
  const onConnect = useCallback(
    (params: Connection) => {
      if (isDebugMode) return; // Prevent connections in debug mode
      
      const newEdge: WorkflowEdge = {
        id: `edge-${params.source}-${params.target}-${Date.now()}`,
        source: params.source!,
        target: params.target!,
        sourceHandle: params.sourceHandle || undefined,
        targetHandle: params.targetHandle || undefined,
      };
      
      addStoreEdge(newEdge);
      toast.success('Connected nodes');
    },
    [addStoreEdge, isDebugMode]
  );

  const onDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback(
    (event: React.DragEvent) => {
      if (isDebugMode) return; // Prevent drops in debug mode
      
      event.preventDefault();

      const reactFlowBounds = reactFlowWrapper.current?.getBoundingClientRect();
      const type = event.dataTransfer.getData('application/reactflow');

      if (typeof type === 'undefined' || !type || !reactFlowBounds) {
        return;
      }

      const position = reactFlowInstance?.project({
        x: event.clientX - reactFlowBounds.left,
        y: event.clientY - reactFlowBounds.top,
      });

      if (!position) return;

      const newNode: WorkflowNode = {
        id: `node-${Date.now()}`,
        type,
        position,
        data: {
          config: {},
          label: type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
        },
      };

      addNode(newNode);
      toast.success(`Added ${newNode.data.label} node`);
    },
    [reactFlowInstance, addNode, isDebugMode]
  );

  const onNodesDelete = useCallback(
    (deleted: Node[]) => {
      if (isDebugMode) return; // Prevent deletion in debug mode
      
      deleted.forEach(node => {
        deleteNode(node.id);
      });
      toast.success(`Deleted ${deleted.length} node(s)`);
    },
    [deleteNode, isDebugMode]
  );

  const onEdgesDelete = useCallback(
    (deleted: Edge[]) => {
      if (isDebugMode) return; // Prevent deletion in debug mode
      
      deleted.forEach(edge => {
        deleteEdge(edge.id);
      });
      toast.success(`Deleted ${deleted.length} edge(s)`);
    },
    [deleteEdge, isDebugMode]
  );

  const handleNodeClick = useCallback(
    (event: React.MouseEvent, node: Node) => {
      if (isDebugMode && onNodeClick) {
        onNodeClick(node.id);
      } else if (!isDebugMode) {
        setSelectedNode(node.id);
      }
    },
    [setSelectedNode, isDebugMode, onNodeClick]
  );

  return (
    <div 
      className={`h-full w-full ${isDebugMode ? 'debug-mode' : ''}`} 
      ref={reactFlowWrapper}
    >
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onInit={setReactFlowInstance}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onNodesDelete={onNodesDelete}
        onEdgesDelete={onEdgesDelete}
        onNodeClick={handleNodeClick}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        connectionLineType={ConnectionLineType.SmoothStep}
        defaultEdgeOptions={{
          markerEnd: {
            type: MarkerType.ArrowClosed,
          },
        }}
        fitView
        fitViewOptions={{
          padding: 0.2,
          includeHiddenNodes: false,
        }}
        className={`${isDark ? 'dark' : ''} transition-all duration-200`}
        deleteKeyCode={isDebugMode ? null : 'Delete'} // Disable delete key in debug mode
        multiSelectionKeyCode={isDebugMode ? null : 'Control'} // Disable multi-selection in debug mode
      >
        <Controls
          position="top-left"
          showInteractive={!isDebugMode} // Hide interactive controls in debug mode
        />
        <MiniMap
          nodeColor={isDark ? '#374151' : '#e5e7eb'}
          maskColor={isDark ? 'rgba(0, 0, 0, 0.6)' : 'rgba(255, 255, 255, 0.6)'}
          position="bottom-right"
        />
        <Background
          color={isDark ? '#374151' : '#e5e7eb'}
          gap={20}
          size={1}
          variant={BackgroundVariant.Dots}
        />
      </ReactFlow>
    </div>
  );
}