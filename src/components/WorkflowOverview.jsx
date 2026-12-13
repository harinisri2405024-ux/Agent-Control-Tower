import { useMemo, useState } from "react";
import ReactFlow, {
  Background,
  BackgroundVariant,
  MarkerType,
  ReactFlowProvider,
} from "reactflow";
import "reactflow/dist/style.css";
import { workflowChain, failureEvent } from "../data/demoData.js";

const nodeStyleBase = {
  borderRadius: 12,
  padding: "10px 14px",
  fontSize: 12,
  fontWeight: 600,
  width: 160,
};

function buildNodes(chain, selectedId) {
  const affectedNames = failureEvent.affectedAgents.map((a) => a.name);
  return chain.map((node, i) => {
    const isAffected = affectedNames.includes(node.name);
    const isDownstream =
      selectedId && chain.findIndex((n) => n.id === selectedId) < i;
    const isSelected = selectedId === node.id;

    let background = "#ffffff";
    let border = "#E2E8F0";
    let color = "#1E293B";

    if (node.status === "completed") {
      background = "#ECFDF5";
      border = "#6EE7B7";
      color = "#047857";
    } else if (node.status === "failed") {
      background = "#FEF2F2";
      border = "#FCA5A5";
      color = "#B91C1C";
    } else if (node.status === "blocked") {
      background = "#F8FAFC";
      border = "#CBD5E1";
      color = "#64748B";
    }

    if (isDownstream) {
      border = "#6366F1";
    }

    return {
      id: node.id,
      data: {
        label: (
          <div className="text-center leading-tight">
            <div>{node.name}</div>
            <div className="mt-0.5 text-[10px] font-normal opacity-75">
              {node.status === "failed"
                ? "API Integration Failed"
                : node.status === "completed"
                  ? "Completed"
                  : "Blocked"}
            </div>
          </div>
        ),
      },
      position: { x: i * 195, y: 0 },
      style: {
        ...nodeStyleBase,
        background,
        border: `2px solid ${border}`,
        color,
        boxShadow:
          node.status === "failed"
            ? "0 0 18px rgba(239,68,68,0.35)"
            : node.status === "completed"
              ? "0 0 12px rgba(16,185,129,0.2)"
              : isSelected
                ? "0 0 16px rgba(99,102,241,0.45)"
                : "none",
      },
    };
  });
}

function buildEdges(chain, selectedId) {
  const edges = [];
  for (let i = 0; i < chain.length - 1; i++) {
    const source = chain[i];
    const target = chain[i + 1];
    const isActive = source.status === "completed" && target.status === "completed";
    const isSelected = selectedId === source.id || selectedId === target.id;
    const sourceIdx = chain.findIndex((n) => n.id === source.id);
    const isFailurePath =
      (source.status === "failed" || target.status === "blocked") &&
      sourceIdx <= 5;

    edges.push({
      id: `e-${source.id}-${target.id}`,
      source: source.id,
      target: target.id,
      animated: isActive || isFailurePath,
      style: {
        stroke: isFailurePath ? "#EF4444" : isActive ? "#10B981" : "#CBD5E1",
        strokeWidth: isSelected ? 3 : 2,
        strokeDasharray: isFailurePath ? "6 4" : undefined,
      },
      markerEnd: { type: MarkerType.ArrowClosed, color: isFailurePath ? "#EF4444" : isActive ? "#10B981" : "#94A3B8" },
    });
  }
  return edges;
}

function FlowInner({ onSelect, selectedId }) {
  const nodes = useMemo(() => buildNodes(workflowChain, selectedId), [selectedId]);
  const edges = useMemo(() => buildEdges(workflowChain, selectedId), [selectedId]);

  return (
    <div className="h-72 w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodeClick={(_, node) => onSelect(node.id === selectedId ? null : node.id)}
        fitView
        fitViewOptions={{ padding: 0.15 }}
        proOptions={{ hideAttribution: true }}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable
        panOnScroll
        zoomOnScroll={false}
      >
        <Background variant={BackgroundVariant.Dots} gap={16} size={1} color="#CBD5E1" />
      </ReactFlow>
    </div>
  );
}

export default function WorkflowOverview() {
  const [selectedId, setSelectedId] = useState(null);

  const selectedNode = workflowChain.find((n) => n.id === selectedId);

  return (
    <div className="relative">
      <div className="overflow-hidden rounded-lg border border-slate-100 bg-slate-50/60 dark:border-slate-700/60 dark:bg-slate-800/40">
        <ReactFlowProvider>
          <FlowInner onSelect={setSelectedId} selectedId={selectedId} />
        </ReactFlowProvider>
      </div>

      {selectedNode && (
        <div className="card absolute bottom-3 left-3 z-10 max-w-xs animate-slide-up p-3 text-xs shadow-card">
          <p className="text-sm font-semibold text-slate-900 dark:text-white">
            {selectedNode.name}
          </p>
          <p className="mt-0.5 text-slate-500 dark:text-slate-400">
            Status: {selectedNode.status}
          </p>
          <p className="mt-1 text-slate-500 dark:text-slate-400">
            Downstream agents depend on this stage's output. Click again to clear.
          </p>
        </div>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Completed
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> Failed
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-slate-400" /> Blocked
        </span>
        <span className="ml-auto text-[11px] text-slate-400">
          Demo workflow — click a node to trace its downstream path
        </span>
      </div>
    </div>
  );
}
