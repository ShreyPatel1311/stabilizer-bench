"""Prompt templates. Outputs are JSON (planner) or raw Stim text (generators/rewriters)."""

SYSTEM = (
    "You are the reasoning component of IRIS-QEC, an agent that designs stabilizer circuits in Stim format. "
    "Follow the output format exactly. Never include Markdown fences."
)

PLANNER = """Task {category} on code '{code}' (n={n}, d={d}, {k} generators).
Current evidence:
{summary}

Relevant claims from earlier tasks:
{claims}

Choose ONE next action from: {actions}.
- interventional actions change the retained circuit; epistemic actions only gather evidence.
- peephole: cancel and drop trivial gates. resynthesize: rebuild the circuit with Stim's synthesis.
  delete_segments: drop segments the evidence marks removable. targeted_rewrite: rewrite one segment as the same unitary.
  llm_propose: you write a whole new circuit (B1/B2), checked by the verifier, with its verdict fed back next time.
  add_flags: add flag qubits (B3). stop: end the search for this task.
Respond with JSON only: {{"action": <name>, "segment": <int or null>, "rationale": <short string>,
"claims": [{{"statement": <string>, "scope": {{"task": "{category}", "family": <string>}}}}]}}"""

PROPOSE_B1 = """Write a Stim circuit on qubits 0..{n_minus_1} that starts from |0...0> and prepares a +1 eigenstate
of every generator below. Ancillas (index >= {n}) are allowed.
Generators: {generators}
Evidence from previous candidates:
{summary}
Output ONLY the raw Stim circuit."""

PROPOSE_B2 = """The Stim circuit below acts on qubits 0..{n_minus_1}, starts from |0...0>, and prepares a +1 eigenstate of every
generator listed. Write a different circuit on the same qubits that still prepares a +1 eigenstate of every generator,
with fewer two-qubit gates (currently {n2q}; depth {depth}). Ties on two-qubit gates must reduce depth.
Use only H, S, S_DAG, X, Y, Z, CX, CZ, SWAP. Do not add qubits.
Generators: {generators}
Current circuit:
{circuit}
Verifier result for your previous proposal on this code: {feedback}
Output ONLY the raw Stim circuit."""

PROPOSE_B3 = """The Stim circuit below prepares, from |0...0>, a +1 eigenstate of every generator listed, on data qubits
0..{n_minus_1}. Make it more fault tolerant for distance d={d}: add flag qubits (indices >= {n}) and gates so that every
single fault whose propagated data error has weight > {t} also flips at least one flag. Requirements:
- the output must still prepare a +1 eigenstate of every generator on the data qubits;
- every flag starts in |0>; with no fault, every flag must end in a Z eigenstate (never in X or Y);
- use only H, S, S_DAG, X, Y, Z, CX, CZ, SWAP, and optionally M on flag qubits.
Score = fraction of such dangerous faults that are flagged (current {ft:.3f}).
Generators: {generators}
Dangerous faults the current circuit does not flag (gate index, gate, qubit, Pauli, data weight), first {k} of {total}:
{faults}
Current circuit:
{circuit}
Verifier result for your previous proposal on this code: {feedback}
Output ONLY the raw Stim circuit."""

EDIT_B2 = """The Stim circuit below acts on qubits 0..{n_minus_1}, starts from |0...0>, and prepares a +1 eigenstate of every
generator listed. It is shown one gate per numbered line. Propose a SMALL set of edits that keeps every generator a +1
eigenstate and lowers the two-qubit gate count (currently {n2q}; depth {depth}); ties on two-qubit gates must lower depth.
Typical edits: delete gates that cancel or act trivially, replace a few gates by a cheaper equivalent.
Use only H, S, S_DAG, X, Y, Z, CX, CZ, SWAP. Do not add qubits.
Generators: {generators}
Numbered circuit:
{listing}
Verifier result for your previous attempt on this code: {feedback}
Respond with JSON only: {{"edits": [{{"op": "delete", "lines": [<int>, ...]}},
 {{"op": "replace", "line": <int>, "with": ["<gate>", ...]}}, {{"op": "insert_after", "line": <int>, "gates": ["<gate>", ...]}}]}}"""

EDIT_B3 = """The Stim circuit below prepares, from |0...0>, a +1 eigenstate of every generator listed, on data qubits
0..{n_minus_1}. It is shown one gate per numbered line. Make it more fault tolerant for distance d={d} with a SMALL set of
edits: insert flag qubits (indices >= {n}) and the gates that couple them, so that every single fault whose propagated data
error has weight > {t} also flips at least one flag. Requirements:
- every generator must stay a +1 eigenstate on the data qubits;
- every flag starts in |0>; with no fault, every flag must end in a Z eigenstate (never in X or Y);
- use only H, S, S_DAG, X, Y, Z, CX, CZ, SWAP, and optionally M on flag qubits.
Score = fraction of such dangerous faults that are flagged (current {ft:.3f}).
Generators: {generators}
Dangerous faults the current circuit does not flag (line, gate, qubit, Pauli, data weight), first {k} of {total}:
{faults}
Numbered circuit:
{listing}
Verifier result for your previous attempt on this code: {feedback}
Respond with JSON only: {{"edits": [{{"op": "insert_after", "line": <int, -1 = before line 0>, "gates": ["<gate>", ...]}},
 {{"op": "replace", "line": <int>, "with": ["<gate>", ...]}}, {{"op": "delete", "lines": [<int>, ...]}}]}}"""

EDIT_B1 = """The Stim circuit below starts from |0...0> on qubits 0..{n_minus_1} (ancillas with index >= {n} are allowed) and is
meant to prepare a +1 eigenstate of every generator listed. It is shown one gate per numbered line. It currently fails these
generators: {failing}
Propose a SMALL set of edits so that EVERY generator becomes a +1 eigenstate, keeping the generators that already hold.
Use only H, S, S_DAG, X, Y, Z, CX, CZ, SWAP.
Generators: {generators}
Numbered circuit:
{listing}
Verifier result for your previous attempt on this code: {feedback}
Respond with JSON only: {{"edits": [{{"op": "insert_after", "line": <int, -1 = before line 0>, "gates": ["<gate>", ...]}},
 {{"op": "replace", "line": <int>, "with": ["<gate>", ...]}}, {{"op": "delete", "lines": [<int>, ...]}}]}}"""

REWRITE_SEGMENT = """The following Stim segment acts on local qubits 0..{m_minus_1} and implements a Clifford unitary U.
Rewrite it as a circuit implementing EXACTLY the same U (including signs) with fewer two-qubit gates
(currently {n2q}). Use only H, S, S_DAG, X, Y, Z, CX, CZ, SWAP on qubits 0..{m_minus_1}.
Segment:
{segment}
Output ONLY the raw Stim circuit."""
