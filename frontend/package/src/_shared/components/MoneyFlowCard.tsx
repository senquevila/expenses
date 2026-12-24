"use client";

import {
  Layer,
  Rectangle,
  ResponsiveContainer,
  Sankey,
  type SankeyNodeProps,
  Tooltip,
} from "recharts";
import type { PeriodDashboard } from "@/_models/period.model";

const COLORS = {
  income: "#10b981",
  hub: "#6366f1",
  expense: "#f43f5e",
  savings: "#0ea5e9",
  deficit: "#f59e0b",
};

type FlowNode = { name: string; kind: keyof typeof COLORS };

const fmt = (v: number) =>
  v.toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

// Income accounts (+ deficit) → Budget → expense accounts (+ savings)
function buildFlow(m: PeriodDashboard) {
  const nodes: FlowNode[] = [{ name: "Budget", kind: "hub" }];
  const links: { source: number; target: number; value: number }[] = [];
  const add = (
    name: string,
    kind: FlowNode["kind"],
    value: number,
    isSource: boolean,
  ) => {
    if (value < 0.005) return;
    const i = nodes.push({ name, kind }) - 1;
    links.push({ source: isSource ? i : 0, target: isSource ? 0 : i, value });
  };

  for (const s of m.income_sources) add(s.name, "income", s.amount, true);
  add("Deficit", "deficit", -m.net_balance, true);
  for (const c of m.distribution) add(c.name, "expense", c.amount, false);
  const shown = m.distribution.reduce((sum, c) => sum + c.amount, 0);
  add("Other", "expense", m.total_expenses - shown, false);
  add("Savings", "savings", m.net_balance, false);

  return { nodes, links };
}

function FlowNodeShape({ x, y, width, height, payload }: SankeyNodeProps) {
  const { name, kind, value } = payload as unknown as FlowNode & {
    value: number;
  };
  const left = kind === "income" || kind === "deficit";
  const hub = kind === "hub";
  return (
    <Layer>
      <Rectangle
        x={x}
        y={y}
        width={width}
        height={height}
        fill={COLORS[kind]}
      />
      <text
        x={hub ? x + width / 2 : left ? x - 6 : x + width + 6}
        y={hub ? y - 6 : y + height / 2}
        textAnchor={hub ? "middle" : left ? "end" : "start"}
        dominantBaseline={hub ? "auto" : "middle"}
        className="text-xs fill-zinc-700"
      >
        {name}
        <tspan className="fill-zinc-400"> {fmt(value)}</tspan>
      </text>
    </Layer>
  );
}

export default function MoneyFlowCard({
  metrics,
}: {
  metrics: PeriodDashboard;
}) {
  const data = buildFlow(metrics);
  if (data.links.length === 0) return null;

  return (
    <div className="bg-white p-5 rounded-lg shadow-sm">
      <p className="text-xs text-zinc-500 uppercase tracking-wide mb-4">
        Money Flow ({metrics.currency})
      </p>
      <div className="overflow-x-auto">
        <div className="min-w-[700px]">
          <ResponsiveContainer width="100%" height={420}>
            <Sankey
              data={data}
              node={FlowNodeShape}
              link={{ stroke: "#a1a1aa", strokeOpacity: 0.3 }}
              nodePadding={24}
              margin={{ top: 24, bottom: 12, left: 180, right: 180 }}
            >
              <Tooltip
                formatter={(v) => `${metrics.currency} ${fmt(Number(v))}`}
              />
            </Sankey>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
