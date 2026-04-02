import streamlit as st
import itertools
import io
import networkx as nx
# Import the pydot interface from networkx to avoid pygraphviz
import networkx.drawing.nx_pydot as nx_pydot 
from dataclasses import dataclass, field
import matplotlib.pyplot as plt

# -----------------------
# Helpers (general)
# -----------------------
def to_bits_from_text(s: str) -> str:
    return "".join(f"{ord(c):08b}" for c in s)

def from_bits_to_text(bits: str) -> str:
    # ignore trailing bits not forming a full byte
    out = []
    for i in range(0, len(bits) - (len(bits) % 8), 8):
        out.append(chr(int(bits[i:i+8], 2)))
    return "".join(out)

def chunk(s, n):
    return [s[i:i+n] for i in range(0, len(s), n)]

def download_bytes(name: str, text: str):
    st.download_button("Download log", data=text.encode(), file_name=name, mime="text/plain")

# -----------------------
# 1) FRAMING VISUALIZER
# -----------------------
def character_count_frame(payload: str) -> bytes:
    """Prepend a 1-byte length (len(payload) + 1 length byte). Simplified for demo."""
    length = len(payload) + 1
    length_byte = bytes([length & 0xFF])
    return length_byte + payload.encode("utf-8")

def parse_character_count_frame(frame: bytes) -> str:
    if not frame:
        return ""
    length = frame[0]
    data = frame[1:length]  # naive demo parsing
    return data.decode("utf-8", errors="replace")

FLAG = "F"
ESC  = "E"

def character_stuff(payload: str) -> str:
    """Add FLAG at start/end; escape any FLAG or ESC inside with preceding ESC."""
    data = payload.replace(ESC, ESC+ESC).replace(FLAG, ESC+FLAG)
    return FLAG + data + FLAG

def character_unstuff(stuffed: str) -> str:
    if not (stuffed.startswith(FLAG) and stuffed.endswith(FLAG)):
        return stuffed
    body = stuffed[1:-1]
    out = []
    i = 0
    while i < len(body):
        if body[i] == ESC:
            if i+1 < len(body):
                out.append(body[i+1])
                i += 2
            else:
                i += 1
        else:
            out.append(body[i])
            i += 1
    return "".join(out)

HDLC_FLAG = "01111110"

def bit_stuff(payload_bits: str) -> str:
    """Insert a 0 after any run of five consecutive 1s (HDLC style)."""
    out = []
    ones = 0
    for b in payload_bits:
        out.append(b)
        if b == "1":
            ones += 1
            if ones == 5:
                out.append("0")
                ones = 0
        else:
            ones = 0
    return "".join(out)

def bit_unstuff(stuffed_bits: str) -> str:
    out = []
    ones = 0
    i = 0
    while i < len(stuffed_bits):
        b = stuffed_bits[i]
        out.append(b)
        if b == "1":
            ones += 1
            if ones == 5:
                # next bit should be stuffed 0; skip it if present
                if i+1 < len(stuffed_bits) and stuffed_bits[i+1] == "0":
                    i += 1
                ones = 0
        else:
            ones = 0
        i += 1
    return "".join(out)

def hdlc_frame(payload_bits: str) -> str:
    return HDLC_FLAG + bit_stuff(payload_bits) + HDLC_FLAG

def hdlc_unframe(frame_bits: str) -> str:
    if not (frame_bits.startswith(HDLC_FLAG) and frame_bits.endswith(HDLC_FLAG)):
        return frame_bits
    body = frame_bits[len(HDLC_FLAG):-len(HDLC_FLAG)]
    return bit_unstuff(body)

def framing_tab():
    st.header("Framing Visualizer")
    st.caption("Character count, character stuffing (FLAG/ESC), and bit stuffing (HDLC).")

    text = st.text_area("Enter payload text", value="HELLO FLAG F and ESC E", height=100)

    st.subheader("Character Count Framing")
    framed = character_count_frame(text)
    st.code(f"Frame (hex): {framed.hex(' ')}\nParsed back: {parse_character_count_frame(framed)}")

    st.subheader("Character Stuffing")
    stuffed = character_stuff(text)
    unstuffed = character_unstuff(stuffed)
    st.code(f"Stuffed: {stuffed}\nUnstuffed: {unstuffed}")

    st.subheader("Bit Stuffing (HDLC)")
    bits = to_bits_from_text(text)
    frame_bits = hdlc_frame(bits)
    recovered_bits = hdlc_unframe(frame_bits)
    st.code(
        "Payload bits:\n"
        + " ".join(chunk(bits, 8)) + "\n\n"
        + f"HDLC frame:\n{frame_bits}\n\n"
        + f"Recovered bits:\n{recovered_bits}\n\n"
        + f"Recovered text: {from_bits_to_text(recovered_bits)}"
    )

    log = io.StringIO()
    log.write("=== Framing Visualizer Log ===\n")
    log.write(f"Input: {text}\n\n")
    log.write(f"[Character Count] frame hex: {framed.hex(' ')}\n")
    log.write(f"[Character Stuffing] stuffed: {stuffed}\n")
    log.write(f"[Bit Stuffing] hdlc frame: {frame_bits}\n")
    download_bytes("framing_log.txt", log.getvalue())

# -----------------------
# 2) CRC PLAYGROUND
# -----------------------
@dataclass
class CRCSpec:
    name: str
    poly: int        # e.g., 0x80F for CRC-12, 0x8005 for CRC-16(IBM), 0x1021 for CCITT
    width: int       # polynomial degree
    init: int = 0    # simple teaching version: no reflection, init=0, xorout=0
    xorout: int = 0
    refin: bool = False
    refout: bool = False

CRC_12    = CRCSpec("CRC-12 (0x80F)",  poly=0x80F,  width=12)
CRC_16    = CRCSpec("CRC-16 IBM (0x8005)", poly=0x8005, width=16)
CRC_CCITT = CRCSpec("CRC-CCITT (0x1021)",  poly=0x1021, width=16)

def crc_bits(bits: str, spec: CRCSpec) -> int:
    """Straightforward CRC over bit-string, no reflection, init to spec.init."""
    reg = spec.init
    topbit = 1 << (spec.width - 1)
    poly = spec.poly
    for b in bits:
        bit = 1 if b == "1" else 0
        reg ^= (bit << (spec.width - 1))
        if reg & topbit:
            reg = ((reg << 1) & ((1 << spec.width) - 1)) ^ poly
        else:
            reg = (reg << 1) & ((1 << spec.width) - 1)
    return reg ^ spec.xorout

def append_crc(bits: str, spec: CRCSpec) -> str:
    crc = crc_bits(bits, spec)
    return bits + f"{crc:0{spec.width}b}"

def verify_crc(bits_with_crc: str, spec: CRCSpec) -> bool:
    # feed all bits (payload + crc) through the same engine; result should be zero remainder
    return crc_bits(bits_with_crc, spec) == 0

def crc_tab():
    st.header("CRC Playground")
    st.caption("Compute/verify CRC-12, CRC-16(IBM), and CRC-CCITT (0x1021).")
    msg = st.text_area("Enter ASCII message", value="HELLO CRC", height=100)
    choice = st.selectbox("CRC Polynomial", [CRC_12, CRC_16, CRC_CCITT], format_func=lambda s: s.name)

    bits = to_bits_from_text(msg)
    crc_val = crc_bits(bits, choice)
    full = append_crc(bits, choice)
    ok = verify_crc(full, choice)

    st.code(
        f"Message bits: {' '.join(chunk(bits,8))}\n"
        f"CRC width: {choice.width}\n"
        f"Poly: 0x{choice.poly:X}\n"
        f"CRC value: {crc_val:#0{choice.width//4+2}x} (binary {crc_val:0{choice.width}b})\n\n"
        f"Appended frame bits length: {len(full)}\n"
        f"Verification over payload+CRC: {'PASS' if ok else 'FAIL'}"
    )

    corrupt = st.text_input("Optionally flip one bit (index 0-based in payload+CRC)", value="")
    if corrupt.strip().isdigit():
        idx = int(corrupt.strip())
        if 0 <= idx < len(full):
            flipped = list(full)
            flipped[idx] = "1" if full[idx] == "0" else "0"
            flipped = "".join(flipped)
            ok2 = verify_crc(flipped, choice)
            st.warning(f"After flipping bit {idx}: verification = {'PASS' if ok2 else 'FAIL'}")

    log = io.StringIO()
    log.write("=== CRC Playground Log ===\n")
    log.write(f"Input: {msg}\nCRC: {choice.name}\nPoly: 0x{choice.poly:X}\nWidth: {choice.width}\n")
    log.write(f"CRC value: {crc_val:0{choice.width}b}\nVerify(payload+CRC): {ok}\n")
    download_bytes("crc_log.txt", log.getvalue())

# -----------------------
# 3) DISTANCE VECTOR ROUTING
# -----------------------
INF = 9999

@dataclass
class Node:
    name: str
    neighbors: dict = field(default_factory=dict)       # neighbor -> cost
    dist: dict = field(default_factory=dict)            # dest -> distance
    next_hop: dict = field(default_factory=dict)        # dest -> next hop

def init_tables(nodes: dict):
    names = list(nodes.keys())
    for n in nodes.values():
        n.dist = {d: (0 if d == n.name else (n.neighbors.get(d, INF))) for d in names}
        n.next_hop = {d: (n.name if d == n.name else (d if d in n.neighbors else None)) for d in names}

def build_default_topology():
    """
      A--1--B--3--C
      |    |
      4    2
      |    |
      D--1--E
    """
    nodes = {k: Node(k) for k in ["A","B","C","D","E"]}
    def link(u,v,w):
        nodes[u].neighbors[v]=w
        nodes[v].neighbors[u]=w
    link("A","B",1); link("B","C",3); link("A","D",4); link("B","E",2); link("D","E",1)
    init_tables(nodes)
    return nodes

def poisoned_vector(sender: Node, receiver_name: str) -> dict:
    vec = dict(sender.dist)
    for dest, hop in sender.next_hop.items():
        if hop == receiver_name:
            vec[dest] = INF
    return vec

def simulate_round(nodes: dict, use_poison=False):
    send = {}
    for name, n in nodes.items():
        # prepare per-neighbor vectors if using poisoned reverse
        send[name] = {}
        for nb in n.neighbors:
            send[name][nb] = poisoned_vector(n, nb) if use_poison else dict(n.dist)

    updated = False
    new_nodes = {k: Node(k) for k in nodes}
    # deep copy essentials
    for k, n in nodes.items():
        new_nodes[k].neighbors = dict(n.neighbors)
        new_nodes[k].dist = dict(n.dist)
        new_nodes[k].next_hop = dict(n.next_hop)

    for name, n in nodes.items():
        for nb, cost_nb in n.neighbors.items():
            vec = send[nb][name]  # nb's advertisement to 'name'
            for dest, nb_cost in vec.items():
                if nb_cost >= INF: 
                    continue
                new_cost = cost_nb + nb_cost
                if new_cost < new_nodes[name].dist.get(dest, INF):
                    new_nodes[name].dist[dest] = new_cost
                    new_nodes[name].next_hop[dest] = nb
                    updated = True
    return new_nodes, updated

def break_link(nodes: dict, u: str, v: str):
    if v in nodes[u].neighbors: nodes[u].neighbors[v] = INF
    if u in nodes[v].neighbors: nodes[v].neighbors[u] = INF
    nodes[u].dist[v] = INF; nodes[u].next_hop[v] = None
    nodes[v].dist[u] = INF; nodes[v].next_hop[u] = None

def nodes_to_table(nodes: dict):
    names = sorted(nodes.keys())
    table = []
    for n in names:
        row = {"Node": n}
        for d in names:
            val = nodes[n].dist.get(d, INF)
            hop = nodes[n].next_hop.get(d)
            row[d] = "INF" if val>=INF else f"{val}({hop})"
        table.append(row)
    return table, names

def dv_tab():
    st.header("Distance Vector Routing Simulator")
    st.caption("Click to iterate rounds, auto-run to convergence, then break a link to observe count-to-infinity. Toggle poisoned reverse.")

    if "nodes" not in st.session_state:
        st.session_state.nodes = build_default_topology()
        st.session_state.round = 0
        st.session_state.log = []

    col1, col2, col3 = st.columns(3)
    use_poison = col1.toggle("Poisoned Reverse", value=False, help="Mitigate count-to-infinity")
    autorun = col2.toggle("Auto-run to converge", value=False)
    max_rounds = col3.number_input("Max rounds", 1, 200, 50)

    # network drawing (nice visual)
    G = nx.Graph()
    for u, n in st.session_state.nodes.items():
        for v, w in n.neighbors.items():
            if u < v and w < INF:
                G.add_edge(u, v, weight=w)
                
    # --- START OF FIX: Replace nx.nx_agraph.to_agraph with nx_pydot.to_pydot ---
    dot_string = "graph G {}"
    if G.edges:
        try:
            dot_graph = nx_pydot.to_pydot(G)
            # Add edge labels (weights) for clarity in the drawing
            for edge in G.edges(data=True):
                 u, v, data = edge
                 pdot_edge = dot_graph.get_edge(u, v)
                 if pdot_edge:
                     # pydot returns a list of edges, we only expect one here
                     pdot_edge[0].set_label(data['weight'])
            
            dot_string = dot_graph.to_string()
        except Exception:
            # Fallback if pydot is installed but graphviz binaries are missing
            st.warning("Could not render network visualization. Please ensure **Graphviz** is installed and accessible in your system's PATH.")
            st.code("Requires pydot/Graphviz. The core DV logic still works.")
    
    st.graphviz_chart(dot_string, use_container_width=True)
    # --- END OF FIX ---
    
    # buttons
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Run 1 Round"):
        st.session_state.nodes, changed = simulate_round(st.session_state.nodes, use_poison)
        st.session_state.round += 1
        st.session_state.log.append(f"Round {st.session_state.round}: updated={changed}")
    if c2.button("Reset Topology"):
        st.session_state.nodes = build_default_topology()
        st.session_state.round = 0
        st.session_state.log = []
    if c3.button("Break Link A-B"):
        break_link(st.session_state.nodes, "A", "B")
        st.session_state.log.append("*** Broke link A-B ***")
    if c4.button("Run to Converge"):
        changed = True
        steps = 0
        while changed and steps < max_rounds:
            st.session_state.nodes, changed = simulate_round(st.session_state.nodes, use_poison)
            steps += 1
        st.session_state.round += steps
        st.session_state.log.append(f"Auto ran {steps} rounds; last changed={changed}")

    # auto-run toggle each rerender (for playful demo, capped steps per render)
    if autorun:
        steps = 0
        changed = True
        while changed and steps < 3:  # small burst to keep UI responsive
            st.session_state.nodes, changed = simulate_round(st.session_state.nodes, use_poison)
            steps += 1
        st.session_state.round += steps
        st.session_state.log.append(f"[autorun] +{steps} rounds; changed={changed}")

    tbl, names = nodes_to_table(st.session_state.nodes)
    st.subheader(f"Routing Tables (Round {st.session_state.round})")
    st.dataframe(tbl, use_container_width=True)

    # raw distance-only CSVish
    dist_dump = io.StringIO()
    dist_dump.write(f"Round {st.session_state.round}\n")
    for n in sorted(st.session_state.nodes):
        dist_dump.write(n + ": " + str(st.session_state.nodes[n].dist) + "\n")

    st.text_area("Event Log", value="\n".join(st.session_state.log[-200:]), height=150)
    download_bytes("dvr_log.txt", dist_dump.getvalue())

# -----------------------
# APP LAYOUT
# -----------------------
st.set_page_config(page_title="CN & Ethical Hacking Mini Lab", page_icon="🌐", layout="wide")
st.title("CN & Ethical Hacking Mini Lab (Streamlit)")

with st.sidebar:
    st.markdown("### 🧭 Modules")
    tab = st.radio("", ["Framing Visualizer", "CRC Playground", "Distance Vector Routing"], index=0)
    st.caption("Tip: use the Download buttons in each module to save logs for your report.")

if tab == "Framing Visualizer":
    framing_tab()
elif tab == "CRC Playground":
    crc_tab()
else:
    dv_tab()