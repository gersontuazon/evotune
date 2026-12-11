"""ManaSim adapter only — not connected to ManaSim production; synthetic data only."""

from ._flow import FlowAdapter


class ManaSimAdapter(FlowAdapter):
    """Map digital-twin roles and rounds to a fixed EvoFlow dependency graph.

    Agents have a unique role, instructions, and an optional model. Each
    required_interactions pair [sender, recipient] forwards the sender's
    output from the preceding round. Each agent also receives its own prior
    output. A decision_prompt combines the final round's outputs. Synthetic
    dataset records specify the expected decision label.
    """

    def submit(self, baseline, dataset):
        """Submit the digital-twin workflow with mandatory role and decision nodes."""
        agents = baseline["agents"]
        roles = [agent["role"] for agent in agents]
        if not roles or any(not isinstance(role, str) or not role.strip() for role in roles):
            raise ValueError("agents must have nonempty roles")
        if len(set(roles)) != len(roles):
            raise ValueError("agent roles must be unique")
        rounds = baseline["rounds"]
        if type(rounds) is not int or rounds < 1:
            raise ValueError("rounds must be a positive integer")
        interactions = baseline.get("required_interactions", [])
        if interactions and rounds < 2:
            raise ValueError("required interactions need at least two rounds")
        incoming = {role: [role] for role in roles}
        for pair in interactions:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2 or any(
                not isinstance(role, str) or role not in incoming for role in pair
            ):
                raise ValueError("Each required interaction must name an existing sender and recipient")
            sender, recipient = pair
            if sender not in incoming[recipient]:
                incoming[recipient].append(sender)

        def node_id(round_number, role):
            return f"round-{round_number}:{role}"

        nodes = []
        for round_number in range(1, rounds + 1):
            for agent in agents:
                role = agent["role"]
                dependencies = []
                if round_number > 1:
                    dependencies = [node_id(round_number - 1, source) for source in incoming[role]]
                nodes.append({
                    "id": node_id(round_number, role),
                    "type": "llm",
                    "prompt": agent["instructions"],
                    "model": agent.get("model", self._model),
                    "depends_on": dependencies,
                })
        nodes.append({
            "id": "decision",
            "type": "llm",
            "prompt": baseline["decision_prompt"],
            "depends_on": [node_id(rounds, role) for role in roles],
        })
        return self._submit("ManaSim synthetic digital twin", nodes, "decision", dataset,
                            {"scorer": "classification"})
