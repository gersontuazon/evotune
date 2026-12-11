"""EvoFlow (FR-005): bounded evolution of a workflow DAG (JSON/YAML).

Config: {"nodes": [{"id", "type": llm|tool|transform, "prompt"?, "model"?, "tool"?,
          "depends_on": [...], "optional": bool, "retries": int, "parallel": bool}],
         "output": node_id, "context": "full"|"direct", "order": [node ids]?}
Validation rejects: duplicate/missing ids, unknown deps, cycles, missing output node, removal of
required (non-optional baseline or `constraints.mandatory_nodes`) nodes, unauthorised tools,
disallowed models, invalid order. Mutations: drop optional node (dependants rewired), reroute
model, toggle parallel, change retries, reorder within topological constraints, toggle context.
"""
from __future__ import annotations

import copy
import random
from typing import Any

import yaml

from evotune.core.evaluator import trace_from_responses
from evotune.core.types import DatasetRecord, ExecutionTrace
from evotune.engines.base import BaseEngine
from evotune.engines.tools import TOOLS, run_tool
from evotune.providers.base import GenerateRequest

NODE_TYPES = ("llm", "tool", "transform")


def load_flow(text: str) -> dict:
    """Parse a workflow from JSON or YAML text (yaml.safe_load only)."""
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("workflow must be a mapping")
    return data


def topo_order(nodes: list[dict], preferred: list[str] | None = None) -> list[str]:
    """Kahn's algorithm; ties broken by `preferred` order then declaration order. Raises on cycle."""
    ids = [n["id"] for n in nodes]
    rank = {nid: i for i, nid in enumerate(preferred or [])}
    pos = {nid: i for i, nid in enumerate(ids)}
    indeg = {n["id"]: len(n.get("depends_on", [])) for n in nodes}
    children: dict[str, list[str]] = {i: [] for i in ids}
    for n in nodes:
        for d in n.get("depends_on", []):
            children[d].append(n["id"])
    ready = [i for i in ids if indeg[i] == 0]
    out: list[str] = []
    while ready:
        ready.sort(key=lambda i: (rank.get(i, len(rank) + pos[i]), pos[i]))
        cur = ready.pop(0)
        out.append(cur)
        for ch in children[cur]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                ready.append(ch)
    if len(out) != len(ids):
        raise ValueError("workflow graph contains a cycle")
    return out


class FlowEngine(BaseEngine):
    name = "flow"
    description = "EvoFlow: bounded workflow DAG optimisation"

    def required_nodes(self) -> set[str]:
        req = {n["id"] for n in self.baseline.get("nodes", []) if not n.get("optional", False)}
        return req | set(self.exp.constraints.mandatory_nodes)

    def allowed_tools(self) -> set[str]:
        base = {n.get("tool") for n in self.baseline.get("nodes", []) if n.get("type") == "tool"}
        al = set(self.exp.constraints.tool_allowlist)
        return {t for t in base if t in TOOLS and (not al or t in al)}

    def allowed_models(self) -> list[str]:
        base = [n["model"] for n in self.baseline.get("nodes", []) if n.get("model")]
        return list(self.exp.constraints.allowed_models) or sorted(set(base) | {self.exp.model})

    def validate_baseline(self, baseline):
        self.baseline = copy.deepcopy(baseline)
        errs = []
        al = self.exp.constraints.tool_allowlist
        for n in baseline.get("nodes", []):
            if n.get("type") == "tool" and (n.get("tool") not in TOOLS or (al and n.get("tool") not in al)):
                errs.append(f"unauthorised tool in baseline: {n.get('tool')!r}")
        return errs + self.validate(baseline)

    def validate(self, cfg: dict[str, Any]) -> list[str]:
        v: list[str] = []
        nodes = cfg.get("nodes")
        if not isinstance(nodes, list) or not nodes:
            return ["workflow has no nodes"]
        ids = [n.get("id") for n in nodes]
        if len(ids) != len(set(ids)) or any(not isinstance(i, str) for i in ids):
            return ["duplicate or missing node ids"]
        idset = set(ids)
        for n in nodes:
            if n.get("type") not in NODE_TYPES:
                v.append(f"node {n['id']}: invalid type {n.get('type')!r}")
            for d in n.get("depends_on", []):
                if d not in idset:
                    v.append(f"node {n['id']}: unknown dependency {d!r}")
            if n.get("type") == "tool" and n.get("tool") not in self.allowed_tools():
                v.append(f"node {n['id']}: unauthorised tool {n.get('tool')!r}")
            if n.get("type") == "llm" and n.get("model") and n["model"] not in self.allowed_models():
                v.append(f"node {n['id']}: model not allowed {n['model']!r}")
            if not 0 <= int(n.get("retries", 0)) <= 5:
                v.append(f"node {n['id']}: retries out of range")
        if v:
            return v
        try:
            topo_order(nodes)
        except ValueError as e:
            v.append(str(e))
        if cfg.get("output") not in idset:
            v.append("output node missing")
        for r in sorted(self.required_nodes() - idset):
            v.append(f"required node removed: {r!r}")
        order = cfg.get("order")
        if order:
            if set(order) != idset:
                v.append("order must list every node exactly once")
            else:
                seen: set[str] = set()
                by_id = {n["id"]: n for n in nodes}
                for nid in order:
                    if any(d not in seen for d in by_id[nid].get("depends_on", [])):
                        v.append(f"order violates dependency of {nid!r}")
                        break
                    seen.add(nid)
        return v

    # ------------------------------------------------------------------ mutations
    OPS = ("drop_optional", "drop_optional", "reroute_model", "toggle_parallel", "change_retries",
           "reorder", "toggle_context")

    def mutate(self, cfg: dict[str, Any], rng: random.Random) -> tuple[dict, str]:
        c = copy.deepcopy(cfg)
        nodes = c["nodes"]
        op = rng.choice(self.OPS)
        if op == "drop_optional":
            opt = [n for n in nodes if n.get("optional") and n["id"] != c.get("output")]
            if opt:
                victim = rng.choice(opt)
                for n in nodes:
                    if victim["id"] in n.get("depends_on", []):
                        deps = [d for d in n["depends_on"] if d != victim["id"]]
                        n["depends_on"] = deps + [d for d in victim.get("depends_on", []) if d not in deps]
                c["nodes"] = [n for n in nodes if n["id"] != victim["id"]]
                if c.get("order"):
                    c["order"] = [i for i in c["order"] if i != victim["id"]]
        elif op == "reroute_model":
            llm = [n for n in nodes if n.get("type") == "llm"]
            if llm:
                rng.choice(llm)["model"] = rng.choice(self.allowed_models())
        elif op == "toggle_parallel":
            n = rng.choice(nodes)
            n["parallel"] = not n.get("parallel", False)
        elif op == "change_retries":
            n = rng.choice(nodes)
            n["retries"] = max(0, min(3, int(n.get("retries", 0)) + rng.choice((-1, 1))))
        elif op == "reorder":
            order = c.get("order") or topo_order(nodes)
            if len(order) >= 2:
                i = rng.randrange(len(order) - 1)
                cand = order[:i] + [order[i + 1], order[i]] + order[i + 2:]
                by_id = {n["id"]: n for n in nodes}
                if order[i] not in by_id[order[i + 1]].get("depends_on", []):
                    c["order"] = cand
        elif op == "toggle_context":
            c["context"] = "direct" if c.get("context", "full") == "full" else "full"
        return c, op

    def crossover(self, a: dict, b: dict, rng: random.Random) -> dict:
        """Node-wise: keep A's structure, take per-node settings (model/retries/parallel) from B."""
        child = copy.deepcopy(a)
        bn = {n["id"]: n for n in b.get("nodes", [])}
        for n in child["nodes"]:
            if n["id"] in bn and rng.random() < 0.5:
                for k in ("model", "retries", "parallel"):
                    if k in bn[n["id"]]:
                        n[k] = bn[n["id"]][k]
        return child

    # ------------------------------------------------------------------ execution
    def execute(self, cfg: dict[str, Any], record: DatasetRecord, provider, ctx) -> ExecutionTrace:
        nodes = {n["id"]: n for n in cfg["nodes"]}
        order = topo_order(cfg["nodes"], cfg.get("order"))
        outputs: dict[str, str] = {}
        resps = []
        tool_calls = 0
        depth: dict[str, int] = {}
        lat: dict[str, float] = {}
        for nid in order:
            n = nodes[nid]
            deps = n.get("depends_on", [])
            depth[nid] = 1 + max((depth[d] for d in deps), default=0)
            upstream = "\n".join(outputs[d] for d in deps if outputs.get(d))
            if n["type"] == "llm":
                prompt = record.input + (f"\n\nContext:\n{upstream}" if upstream and cfg.get("context", "full") == "full" else "")
                ctx.max_retries = int(n.get("retries", 0))
                r = ctx.generate(GenerateRequest(model=n.get("model") or ctx.model, system=n.get("prompt", ""),
                                                 prompt=prompt, max_tokens=int(n.get("max_tokens", ctx.gen_params.get("max_tokens", 256))),
                                                 temperature=ctx.gen_params.get("temperature", 0.0)))
                resps.append(r)
                outputs[nid], lat[nid] = r.text, r.latency_s
            elif n["type"] == "tool":
                outputs[nid] = run_tool(n["tool"], record.input, sorted(self.allowed_tools()))
                tool_calls += 1
                lat[nid] = 0.0
            else:  # transform: deterministic, no model call
                outputs[nid] = " ".join((upstream or record.input).split()).lower()
                lat[nid] = 0.0
        # latency: per depth level, parallel nodes overlap (max), sequential ones add up
        total = 0.0
        for lvl in sorted(set(depth.values())):
            ids = [i for i in order if depth[i] == lvl]
            par = [lat[i] for i in ids if nodes[i].get("parallel")]
            seq = [lat[i] for i in ids if not nodes[i].get("parallel")]
            total += sum(seq) + (max(par) if par else 0.0)
        out = outputs.get(cfg["output"], "")
        return trace_from_responses(resps, out, steps=len(order), tool_calls=tool_calls, latency_s=total)
