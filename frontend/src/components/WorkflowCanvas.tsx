import React, { useCallback, useRef, useState, useMemo, useEffect } from 'react';
import ReactFlow, {
  ReactFlowProvider,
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
  ConnectionLineType,
  MarkerType,
  useReactFlow,
} from 'reactflow';
import { useWorkflowStore } from '../store/workflowStore';
import { useTheme } from '../contexts/ThemeContext';
import { useKeyboardShortcuts, createShortcut, getModifierKey } from '../hooks/useKeyboardShortcuts';
import { useKeyboardShortcutsContext } from '../contexts/KeyboardShortcutsContext';
import { announceToScreenReader } from '../utils/focusManagement';
import CustomNode from './nodes/CustomNode';
import ValidationEdge from './edges/ValidationEdge';
import { WorkflowNode, WorkflowEdge } from '../types';
import { connectionApi } from '../services/api';
import toast from 'react-hot-toast';
import clsx from 'clsx';

const nodeTypes = {
  custom: CustomNode,
};

const edgeTypes = {
  validation: ValidationEdge,
};

let nodeId = 0;
let edgeId = 0;
const getId = () => `node-${nodeId++}`;
const getEdgeId = (source: string, target: string, sourceHandle?: string, targetHandle?: string) => 
  `edge-${source}-${target}-${sourceHandle || 'default'}-${targetHandle || 'default'}-${edgeId++}`;

const WorkflowCanvasInner: React.FC = () => {
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const [reactFlowInstance, setReactFlowInstance] = useState<ReactFlowInstance | null>(null);
  const { isDark } = useTheme();
  const { registerShortcut } = useKeyboardShortcutsContext();
  const [copiedNodes, setCopiedNodes] = useState<Node[]>([]);
  
  // Flag to prevent circular updates between store and ReactFlow
  const isUpdatingFromStore = useRef(false);
  
  const { 
    nodes: storeNodes, 
    edges: storeEdges,
    nodeDefinitions,
    addNode,
    updateNode,
    deleteNode,
    addEdge: addStoreEdge,
    deleteEdge,
    setSelectedNode,
  } = useWorkflowStore();
  
  // Convert store nodes/edges to React Flow format
  const flowNodes: Node[] = storeNodes.map(node => ({
    id: node.id,
    type: 'custom',
    position: node.position,
    data: node.data,
    deletable: true,
    selectable: true,
    draggable: true,
  }));
  
  const flowEdges: Edge[] = storeEdges.map(edge => ({
    id: edge.id,
    source: edge.source,
    target: edge.target,
    sourceHandle: edge.sourceHandle,
    targetHandle: edge.targetHandle,
    label: edge.label,
    deletable: true,
    selectable: true,
    type: 'smoothstep',
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color: isDark ? 'rgb(148 163 184)' : 'rgb(100 116 139)',
    },
    style: {
      stroke: isDark ? 'rgb(148 163 184)' : 'rgb(100 116 139)',
      strokeWidth: 2,
    },
  }));
  
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  
  // Initialize React Flow state from store once
  React.useEffect(() => {
    console.log('WorkflowCanvas: Initializing React Flow with store data');
    setNodes(flowNodes);
    setEdges(flowEdges);
  }, []); // Remove flowNodes and flowEdges dependencies to prevent loops
  
  // FIXED: Stabilized WorkflowCanvas sync with proper change detection
  React.useEffect(() => {
    console.log('🔁 [CANVAS] EFFECT: Syncing', storeNodes.length, 'store nodes to ReactFlow');
    
    setNodes(prevNodes => {
      // Create new flow nodes
      const newFlowNodes: Node[] = storeNodes.map(node => ({
        id: node.id,
        type: 'custom',
        position: node.position,
        data: node.data,
        deletable: true,
        selectable: true,
        draggable: true,
      }));
      
      // Proper deep equality check
      if (prevNodes.length === newFlowNodes.length) {
        let nodesEqual = true;
        for (let i = 0; i < prevNodes.length; i++) {
          const prev = prevNodes[i];
          const newNode = newFlowNodes[i];
          
          // Check all properties that matter
          if (prev.id !== newNode.id ||
              prev.position.x !== newNode.position.x ||
              prev.position.y !== newNode.position.y ||
              JSON.stringify(prev.data) !== JSON.stringify(newNode.data)) {
            nodesEqual = false;
            break;
          }
        }
        
        if (nodesEqual) {
          console.log('🔁 [CANVAS] Nodes unchanged, keeping previous reference');
          return prevNodes; // Keep exact same reference to prevent re-renders
        }
      }
      
      console.log('🔁 [CANVAS] Nodes actually changed, updating ReactFlow');
      return newFlowNodes;
    });
  }, [storeNodes]);

  // Sync ReactFlow edges whenever store edges change (with memoization)
  React.useEffect(() => {
    console.log('WorkflowCanvas: Syncing edges from store to ReactFlow', storeEdges.length);
    
    // Set flag to indicate we're updating from store
    isUpdatingFromStore.current = true;
    
    setEdges(prevEdges => {
      const newFlowEdges: Edge[] = storeEdges.map(edge => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        sourceHandle: edge.sourceHandle,
        targetHandle: edge.targetHandle,
        label: edge.label,
        deletable: true,
        selectable: true,
        type: 'validation',
        markerEnd: {
          type: MarkerType.ArrowClosed,
          width: 20,
          height: 20,
        },
        style: {
          strokeWidth: 2,
        },
      }));
      
      // Check if edges actually changed (including all properties)
      if (prevEdges.length === newFlowEdges.length && 
          prevEdges.every((prevEdge, index) => {
            const newEdge = newFlowEdges[index];
            return prevEdge.id === newEdge.id && 
                   prevEdge.source === newEdge.source &&
                   prevEdge.target === newEdge.target &&
                   prevEdge.sourceHandle === newEdge.sourceHandle &&
                   prevEdge.targetHandle === newEdge.targetHandle;
          })) {
        return prevEdges; // Return previous edges if no actual changes
      }
      
      return newFlowEdges;
    });
    
    // Clear flag after update
    setTimeout(() => {
      isUpdatingFromStore.current = false;
      console.log('🔁 [CANVAS] EFFECT: Set isUpdatingFromStore = false - EDGES COMPLETE');
    }, 0);
  }, [storeEdges]);
  
  const onConnect = useCallback(
    async (params: Connection | Edge) => {
      if (!params.source || !params.target) return;
      
      // Find the actual nodes
      const sourceNode = storeNodes.find(n => n.id === params.source);
      const targetNode = storeNodes.find(n => n.id === params.target);
      
      if (!sourceNode || !targetNode) return;
      
      // Get node definitions for compatibility checking
      const sourceNodeDef = nodeDefinitions[sourceNode.type];
      const targetNodeDef = nodeDefinitions[targetNode.type];
      
      try {
        // Check real-time compatibility with node configurations
        const compatibility = await connectionApi.checkCompatibility(
          sourceNode.type,
          targetNode.type,
          params.sourceHandle || 'default',
          params.targetHandle || 'default',
          sourceNodeDef?.name || sourceNode.data.label,
          targetNodeDef?.name || targetNode.data.label,
          sourceNode.data?.config || {},
          targetNode.data?.config || {}
        );
        
        // Smart feedback filtering - only show when helpful
        const shouldShowToast = compatibility.feedback_type === 'error' || 
                              compatibility.feedback_type === 'warning' ||
                              (compatibility.feedback_type === 'success' && compatibility.score === 1.0 && 
                               compatibility.message.includes('Perfect'));
        
        if (shouldShowToast) {
          if (compatibility.feedback_type === 'success') {
            // Only show for truly exceptional connections
            toast.success('🎯 Perfect connection!', { duration: 1500 });
          } else if (compatibility.feedback_type === 'good') {
            // Don't show toast for "good" connections - they're common
            console.log('✅ Good connection created:', compatibility.message);
          } else if (compatibility.feedback_type === 'warning') {
            toast(compatibility.message, { 
              icon: '⚠️',
              duration: 4000,
              style: { background: '#fef3c7', color: '#92400e' }
            });
          } else if (compatibility.feedback_type === 'error') {
            toast.error(compatibility.message, { duration: 5000 });
            
            // For handle errors, provide helpful suggestion
            if (compatibility.available_outputs || compatibility.available_inputs) {
              setTimeout(() => {
                toast(compatibility.suggestion, {
                  icon: '💡',
                  duration: 6000,
                  style: { background: '#dbeafe', color: '#1e40af' }
                });
              }, 1500);
            }
          }
        } else {
          // Log successful connections without spamming user
          console.log('✅ Connection created:', compatibility.message);
        }
        
      } catch (error) {
        console.warn('Real-time compatibility check failed:', error);
        // Continue with connection creation even if check fails
      }
      
      // Create the connection regardless of compatibility (let user decide)
      const newEdge: WorkflowEdge = {
        id: getEdgeId(params.source, params.target, params.sourceHandle || undefined, params.targetHandle || undefined),
        source: params.source,
        target: params.target,
        sourceHandle: params.sourceHandle || undefined,
        targetHandle: params.targetHandle || undefined,
      };
      
      addStoreEdge(newEdge);
      setEdges((eds) => addEdge(params, eds));
    },
    [storeNodes, addStoreEdge, setEdges, nodeDefinitions]
  );
  
  const onDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);
  
  const onDrop = useCallback(
    (event: React.DragEvent) => {
      event.preventDefault();
      
      if (!reactFlowWrapper.current || !reactFlowInstance) return;
      
      const reactFlowBounds = reactFlowWrapper.current.getBoundingClientRect();
      const type = event.dataTransfer.getData('application/reactflow');
      
      if (!type || !nodeDefinitions[type]) {
        return;
      }
      
      const position = reactFlowInstance.screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });
      
      const nodeDefinition = nodeDefinitions[type];
      const newNode: WorkflowNode = {
        id: getId(),
        type,
        position,
        data: {
          label: nodeDefinition.name,
          config: nodeDefinition.config.defaults || {},
        },
      };
      
      addNode(newNode);
      toast.success(`Added ${nodeDefinition.name} node`, {
        icon: nodeDefinition.icon,
      });
    },
    [reactFlowInstance, nodeDefinitions, addNode]
  );
  
  const onNodeClick = useCallback(
    (event: React.MouseEvent, node: Node) => {
      console.log('🖱️ [CANVAS] Node clicked:', node.id);
      setSelectedNode(node.id);
    },
    [setSelectedNode]
  );
  
  const onNodeDragStop = useCallback(
    (event: React.MouseEvent, node: Node) => {
      updateNode(node.id, { position: node.position });
    },
    [updateNode]
  );
  
  const onNodesDelete = useCallback(
    (deleted: Node[]) => {
      deleted.forEach(node => {
        deleteNode(node.id);
      });
    },
    [deleteNode]
  );
  
  const onEdgesDelete = useCallback(
    (deleted: Edge[]) => {
      deleted.forEach(edge => deleteEdge(edge.id));
    },
    [deleteEdge]
  );
  
  const onPaneClick = useCallback(() => {
    setSelectedNode(null);
  }, [setSelectedNode]);

  // Memoize nodeColor function to prevent MiniMap re-render loops
  const nodeColorFunction = useCallback((node: any) => {
    const nodeData = storeNodes.find(n => n.id === node.id);
    if (!nodeData) return isDark ? '#64748b' : '#94a3b8';
    const definition = nodeDefinitions[nodeData.type];
    if (!definition) return isDark ? '#64748b' : '#94a3b8';
    
    const colors: Record<string, string> = {
      trigger: '#10b981',
      action: '#3b82f6', 
      logic: '#8b5cf6',
      transform: '#f59e0b',
      integration: '#ef4444',
      output: '#6b7280',
      agent_core: '#9c5cff',
    };
    return colors[definition.category] || '#6b7280';
  }, [storeNodes, nodeDefinitions, isDark]);

  // Handle keyboard events
  // Canvas keyboard shortcuts
  useEffect(() => {
    if (!reactFlowInstance) return;
    
    const modKey = getModifierKey();
    
    // Canvas operations
    const shortcuts = [
      createShortcut('0', () => {
        reactFlowInstance.fitView({ duration: 200 });
        announceToScreenReader('Canvas fit to view');
      }, 'Fit to view', 'canvas', { [modKey]: true }),
      
      createShortcut('=', () => {
        reactFlowInstance.zoomIn();
        announceToScreenReader('Zoomed in');
      }, 'Zoom in', 'canvas', { [modKey]: true }),
      
      createShortcut('-', () => {
        reactFlowInstance.zoomOut();
        announceToScreenReader('Zoomed out');
      }, 'Zoom out', 'canvas', { [modKey]: true }),
      
      createShortcut('a', () => {
        const allNodes = reactFlowInstance.getNodes();
        allNodes.forEach(node => {
          node.selected = true;
        });
        reactFlowInstance.setNodes(allNodes);
        announceToScreenReader(`Selected all ${allNodes.length} nodes`);
      }, 'Select all nodes', 'canvas', { [modKey]: true }),
      
      createShortcut('Escape', () => {
        const updatedNodes = reactFlowInstance.getNodes().map(node => ({
          ...node,
          selected: false,
        }));
        const updatedEdges = reactFlowInstance.getEdges().map(edge => ({
          ...edge,
          selected: false,
        }));
        reactFlowInstance.setNodes(updatedNodes);
        reactFlowInstance.setEdges(updatedEdges);
        setSelectedNode(null);
        announceToScreenReader('Deselected all');
      }, 'Deselect all', 'canvas'),
      
      // Node operations
      createShortcut('Delete', () => {
        const selectedNodes = nodes.filter(node => node.selected);
        const selectedEdges = edges.filter(edge => edge.selected);
        
        if (selectedNodes.length > 0 || selectedEdges.length > 0) {
          selectedNodes.forEach(node => deleteNode(node.id));
          selectedEdges.forEach(edge => deleteEdge(edge.id));
          announceToScreenReader(`Deleted ${selectedNodes.length} nodes and ${selectedEdges.length} connections`);
        }
      }, 'Delete selected', 'node'),
      
      createShortcut('c', () => {
        const selectedNodes = nodes.filter(node => node.selected);
        if (selectedNodes.length > 0) {
          setCopiedNodes(selectedNodes);
          toast.success(`Copied ${selectedNodes.length} node(s)`);
          announceToScreenReader(`Copied ${selectedNodes.length} nodes`);
        }
      }, 'Copy selected nodes', 'node', { [modKey]: true }),
      
      createShortcut('v', () => {
        if (copiedNodes.length === 0) return;
        
        const pasteOffset = 50;
        copiedNodes.forEach(node => {
          const newNode: WorkflowNode = {
            id: getId(),
            type: node.type || 'custom',
            position: {
              x: node.position.x + pasteOffset,
              y: node.position.y + pasteOffset,
            },
            data: { ...node.data },
          };
          addNode(newNode);
        });
        toast.success(`Pasted ${copiedNodes.length} node(s)`);
        announceToScreenReader(`Pasted ${copiedNodes.length} nodes`);
      }, 'Paste nodes', 'node', { [modKey]: true }),
      
      createShortcut('d', () => {
        const selectedNodes = nodes.filter(node => node.selected);
        if (selectedNodes.length === 0) return;
        
        const duplicateOffset = 30;
        selectedNodes.forEach(node => {
          const newNode: WorkflowNode = {
            id: getId(),
            type: node.type || 'custom',
            position: {
              x: node.position.x + duplicateOffset,
              y: node.position.y + duplicateOffset,
            },
            data: { ...node.data },
          };
          addNode(newNode);
        });
        toast.success(`Duplicated ${selectedNodes.length} node(s)`);
        announceToScreenReader(`Duplicated ${selectedNodes.length} nodes`);
      }, 'Duplicate selected nodes', 'node', { [modKey]: true }),
    ];
    
    shortcuts.forEach(shortcut => registerShortcut(shortcut));
    
    // Cleanup
    return () => {
      // Shortcuts are automatically cleaned up by the context
    };
  }, [reactFlowInstance, nodes, edges, deleteNode, deleteEdge, addNode, copiedNodes, setSelectedNode]); // Remove registerShortcut from deps
  
  return (
    <ReactFlowProvider>
      <div className="absolute inset-0" ref={reactFlowWrapper}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={(changes) => {
            // Update ReactFlow internal state first
            onNodesChange(changes);
            
            // Only process meaningful changes that need store persistence
            const meaningfulChanges = changes.filter(change => 
              change.type === 'position' && 'dragging' in change && change.dragging === false ||
              change.type === 'remove'
            );
            
            if (meaningfulChanges.length === 0) {
              console.log('🔄 [CANVAS] No meaningful changes to sync to store');
              return;
            }
            
            console.log('🔄 [CANVAS] Processing', meaningfulChanges.length, 'meaningful changes');
            
            // Process each meaningful change
            meaningfulChanges.forEach(change => {
              if (change.type === 'position' && 'position' in change && change.position) {
                console.log('📍 [CANVAS] Updating position for:', change.id);
                updateNode(change.id, { position: change.position });
              } else if (change.type === 'remove' && 'id' in change) {
                console.log('🗑️ [CANVAS] Deleting node:', change.id);
                deleteNode(change.id);
              }
            });
          }}
          onEdgesChange={(changes) => {
            onEdgesChange(changes);
            
            // Prevent circular updates: don't update store if we're currently updating from store
            if (isUpdatingFromStore.current) {
              console.log('Skipping edge store update - currently syncing from store');
              return;
            }
            
            // Sync edge deletions back to store
            changes.forEach(change => {
              if (change.type === 'remove') {
                deleteEdge(change.id);
              }
            });
          }}
          onConnect={onConnect}
          onInit={setReactFlowInstance}
          onDrop={onDrop}
          onDragOver={onDragOver}
          onNodeClick={onNodeClick}
          onNodeDragStop={onNodeDragStop}
          onNodesDelete={onNodesDelete}
          onEdgesDelete={onEdgesDelete}
          onPaneClick={onPaneClick}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          deleteKeyCode={'Delete'}
          selectionKeyCode={'Shift'}
          selectNodesOnDrag={false}
          nodesConnectable={true}
          nodesDraggable={true}
          elementsSelectable={true}
          fitView
          connectionLineType={ConnectionLineType.SmoothStep}
          connectionLineStyle={{
            stroke: isDark ? 'rgb(156 163 175)' : 'rgb(107 114 128)',
            strokeWidth: 2,
            strokeDasharray: '5,5',
          }}
          defaultViewport={{ x: 0, y: 0, zoom: 0.8 }}
          minZoom={0.2}
          maxZoom={4}
          snapToGrid
          snapGrid={[10, 10]}
          attributionPosition="bottom-left"
          proOptions={{ hideAttribution: true }}
        >
          <Background 
            variant={"dots" as any} 
            gap={16} 
            size={1} 
            color={isDark ? 'rgb(71 85 105)' : 'rgb(203 213 225)'}
            style={{
              backgroundColor: isDark ? 'rgb(15 23 42)' : 'rgb(248 250 252)',
            }}
          />
          <Controls 
            showZoom
            showFitView
            showInteractive
            position="bottom-right"
            className="react-flow-controls-modern"
          />
          {/* Temporarily disable MiniMap to debug infinite loop issue */}
          {/* <MiniMap 
            nodeColor={nodeColorFunction}
            nodeStrokeWidth={2}
            nodeStrokeColor={isDark ? 'rgb(51 65 85)' : 'rgb(203 213 225)'}
            style={{
              backgroundColor: isDark ? 'rgb(30 41 59)' : 'rgb(241 245 249)',
              border: isDark ? '1px solid rgb(51 65 85)' : '1px solid rgb(203 213 225)',
            }}
            className="react-flow-minimap-modern"
            position="top-left"
            zoomable
            pannable
          /> */}
        </ReactFlow>
      </div>
    </ReactFlowProvider>
  );
};

// Main component with keyboard shortcuts
const WorkflowCanvas: React.FC = () => {
  // Apply keyboard shortcuts at the top level
  useKeyboardShortcuts([]);
  
  return <WorkflowCanvasInner />;
};

export default WorkflowCanvas;