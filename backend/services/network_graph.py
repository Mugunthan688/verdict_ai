"""
services/network_graph.py
──────────────────────────
Network Graph Engine — Entity Relationship & Risk Connectivity Mapper

Builds a forensic graph of company → directors → related parties → addresses
and flags structural risk patterns (shell indicators, circular links, hub concentration).

Called by:  api/analysis_api.py  →  generate_network(...)
"""

from __future__ import annotations
import hashlib
import logging
from typing import Optional

logger = logging.getLogger(__name__)


# ── Node Types ────────────────────────────────────────────────────────────────
NODE_TYPE_COMPANY       = "COMPANY"
NODE_TYPE_DIRECTOR      = "DIRECTOR"
NODE_TYPE_RELATED_PARTY = "RELATED_PARTY"
NODE_TYPE_ADDRESS       = "ADDRESS"
NODE_TYPE_TRANSACTION   = "TRANSACTION"

# ── Edge Types ────────────────────────────────────────────────────────────────
EDGE_DIRECTS            = "DIRECTS"
EDGE_RELATED_TO         = "RELATED_TO"
EDGE_REGISTERED_AT      = "REGISTERED_AT"
EDGE_TRANSACTS_WITH     = "TRANSACTS_WITH"
EDGE_SHARES_ADDRESS     = "SHARES_ADDRESS"

# ── Risk Flags ────────────────────────────────────────────────────────────────
FLAG_HIGH_DIRECTOR_COUNT    = "HIGH_DIRECTOR_COUNT"
FLAG_SHARED_ADDRESS         = "SHARED_ADDRESS"
FLAG_CIRCULAR_RELATED_PARTY = "CIRCULAR_RELATED_PARTY"
FLAG_HIGH_RELATED_PARTIES   = "HIGH_RELATED_PARTIES"
FLAG_LARGE_TRANSACTION_HUB  = "LARGE_TRANSACTION_HUB"
FLAG_SINGLE_DIRECTOR        = "SINGLE_DIRECTOR"
FLAG_NO_DIRECTORS           = "NO_DIRECTORS"

# ── Thresholds ────────────────────────────────────────────────────────────────
MAX_NORMAL_DIRECTORS        = 7
MIN_EXPECTED_DIRECTORS      = 2
MAX_NORMAL_RELATED_PARTIES  = 5
LARGE_TXN_THRESHOLD_INR     = 50_00_000      # ₹50 L — flag individual transactions above this
HUB_TXN_COUNT_THRESHOLD     = 10             # flag if a single party has this many transactions


# ── ID generator ──────────────────────────────────────────────────────────────

def _node_id(node_type: str, label: str) -> str:
    """Deterministic short ID: type prefix + first 8 chars of SHA-256(label)."""
    digest = hashlib.sha256(label.strip().lower().encode()).hexdigest()[:8]
    prefix = node_type[:3].upper()
    return f"{prefix}_{digest}"


# ── Node factory ──────────────────────────────────────────────────────────────

def _make_node(
    node_id: str,
    label: str,
    node_type: str,
    risk_flags: Optional[list[str]] = None,
    metadata: Optional[dict] = None,
) -> dict:
    return {
        "id":         node_id,
        "label":      label,
        "type":       node_type,
        "risk_flags": risk_flags or [],
        "metadata":   metadata or {},
    }


# ── Edge factory ──────────────────────────────────────────────────────────────

def _make_edge(
    source: str,
    target: str,
    edge_type: str,
    weight: float = 1.0,
    metadata: Optional[dict] = None,
) -> dict:
    return {
        "source":    source,
        "target":    target,
        "type":      edge_type,
        "weight":    weight,
        "metadata":  metadata or {},
    }


# ── Risk detectors ────────────────────────────────────────────────────────────

def _detect_director_flags(directors: list[str]) -> list[str]:
    flags = []
    count = len(directors)
    if count == 0:
        flags.append(FLAG_NO_DIRECTORS)
    elif count == 1:
        flags.append(FLAG_SINGLE_DIRECTOR)
    elif count > MAX_NORMAL_DIRECTORS:
        flags.append(FLAG_HIGH_DIRECTOR_COUNT)
    return flags


def _detect_related_party_flags(
    company_name: str,
    related_parties: list[str],
) -> list[str]:
    flags = []
    if len(related_parties) > MAX_NORMAL_RELATED_PARTIES:
        flags.append(FLAG_HIGH_RELATED_PARTIES)

    # Circular check: related party name similar to company name
    company_lower = company_name.strip().lower()
    for party in related_parties:
        party_lower = party.strip().lower()
        # Check substring overlap (simplified heuristic)
        company_words = set(company_lower.split())
        party_words   = set(party_lower.split())
        common        = company_words & party_words - {"pvt", "ltd", "private", "limited", "and", "&"}
        if len(common) >= 2:
            flags.append(FLAG_CIRCULAR_RELATED_PARTY)
            break

    return flags


def _detect_address_flags(
    registered_address: Optional[str],
    related_parties: list[str],
) -> list[str]:
    """
    Flags if the registered address string appears to be shared
    (heuristic: very short address often indicates a CA/registered office shell).
    """
    flags = []
    if registered_address:
        # Short address heuristic — real factory/office addresses tend to be longer
        if len(registered_address.strip()) < 25:
            flags.append(FLAG_SHARED_ADDRESS)
    return flags


def _detect_transaction_flags(bank_transactions: list[dict]) -> list[str]:
    flags = []
    if not bank_transactions:
        return flags

    # Count transactions per counterparty
    party_counts: dict[str, int] = {}
    for txn in bank_transactions:
        party = txn.get("counterparty") or txn.get("description") or "UNKNOWN"
        party_counts[party] = party_counts.get(party, 0) + 1

    for party, count in party_counts.items():
        if count >= HUB_TXN_COUNT_THRESHOLD:
            flags.append(FLAG_LARGE_TRANSACTION_HUB)
            break

    return flags


# ── Graph builders ────────────────────────────────────────────────────────────

def _build_company_node(company_name: str, company_flags: list[str]) -> dict:
    nid = _node_id(NODE_TYPE_COMPANY, company_name)
    return _make_node(
        node_id=nid,
        label=company_name,
        node_type=NODE_TYPE_COMPANY,
        risk_flags=company_flags,
        metadata={"is_root": True},
    )


def _build_director_nodes_and_edges(
    company_node_id: str,
    directors: list[str],
) -> tuple[list[dict], list[dict]]:
    nodes, edges = [], []
    for director in directors:
        if not director.strip():
            continue
        nid = _node_id(NODE_TYPE_DIRECTOR, director)
        nodes.append(_make_node(nid, director, NODE_TYPE_DIRECTOR))
        edges.append(_make_edge(nid, company_node_id, EDGE_DIRECTS, weight=1.0))
    return nodes, edges


def _build_related_party_nodes_and_edges(
    company_node_id: str,
    related_parties: list[str],
) -> tuple[list[dict], list[dict]]:
    nodes, edges = [], []
    for party in related_parties:
        if not party.strip():
            continue
        nid = _node_id(NODE_TYPE_RELATED_PARTY, party)
        nodes.append(_make_node(nid, party, NODE_TYPE_RELATED_PARTY))
        edges.append(_make_edge(company_node_id, nid, EDGE_RELATED_TO, weight=0.8))
    return nodes, edges


def _build_address_node_and_edge(
    company_node_id: str,
    registered_address: Optional[str],
    address_flags: list[str],
) -> tuple[list[dict], list[dict]]:
    if not registered_address or not registered_address.strip():
        return [], []
    nid = _node_id(NODE_TYPE_ADDRESS, registered_address)
    node = _make_node(
        node_id=nid,
        label=registered_address.strip(),
        node_type=NODE_TYPE_ADDRESS,
        risk_flags=address_flags,
    )
    edge = _make_edge(company_node_id, nid, EDGE_REGISTERED_AT, weight=0.5)
    return [node], [edge]


def _build_transaction_nodes_and_edges(
    company_node_id: str,
    bank_transactions: list[dict],
) -> tuple[list[dict], list[dict]]:
    nodes, edges = [], []
    seen_parties: dict[str, str] = {}   # label → node_id (deduplicate counterparties)

    for txn in bank_transactions:
        party   = (txn.get("counterparty") or txn.get("description") or "").strip()
        amount  = txn.get("amount", 0) or 0
        txn_type = txn.get("type", "UNKNOWN").upper()   # CREDIT / DEBIT

        if not party:
            continue

        # Reuse existing node for same counterparty
        if party not in seen_parties:
            nid = _node_id(NODE_TYPE_TRANSACTION, party)
            flags = ["LARGE_TRANSACTION"] if abs(amount) >= LARGE_TXN_THRESHOLD_INR else []
            nodes.append(_make_node(
                node_id=nid,
                label=party,
                node_type=NODE_TYPE_TRANSACTION,
                risk_flags=flags,
                metadata={"total_amount": abs(amount), "txn_count": 1, "type": txn_type},
            ))
            seen_parties[party] = nid
        else:
            # Update aggregate metadata on existing node
            nid = seen_parties[party]
            for n in nodes:
                if n["id"] == nid:
                    n["metadata"]["total_amount"] = (
                        n["metadata"].get("total_amount", 0) + abs(amount)
                    )
                    n["metadata"]["txn_count"] = n["metadata"].get("txn_count", 0) + 1

        weight = min(5.0, round(abs(amount) / 10_00_000, 2))   # scale edge weight by ₹10L units
        source, target = (
            (nid, company_node_id) if txn_type == "CREDIT"
            else (company_node_id, nid)
        )
        edges.append(_make_edge(
            source=source,
            target=target,
            edge_type=EDGE_TRANSACTS_WITH,
            weight=max(0.1, weight),
            metadata={"amount": abs(amount), "type": txn_type},
        ))

    return nodes, edges


# ── Summary builder ───────────────────────────────────────────────────────────

def _build_summary(
    nodes: list[dict],
    edges: list[dict],
    all_flags: list[str],
) -> dict:
    node_type_counts: dict[str, int] = {}
    for n in nodes:
        t = n["type"]
        node_type_counts[t] = node_type_counts.get(t, 0) + 1

    edge_type_counts: dict[str, int] = {}
    for e in edges:
        t = e["type"]
        edge_type_counts[t] = edge_type_counts.get(t, 0) + 1

    unique_flags = list(dict.fromkeys(all_flags))   # preserve order, deduplicate

    risk_level = (
        "HIGH"   if len(unique_flags) >= 3 else
        "MEDIUM" if len(unique_flags) >= 1 else
        "CLEAR"
    )

    return {
        "total_nodes":       len(nodes),
        "total_edges":       len(edges),
        "node_type_counts":  node_type_counts,
        "edge_type_counts":  edge_type_counts,
        "risk_flags":        unique_flags,
        "risk_flag_count":   len(unique_flags),
        "network_risk_level": risk_level,
    }


# ── Public API ────────────────────────────────────────────────────────────────

def generate_network(
    company_name: str,
    directors: Optional[list[str]] = None,
    registered_address: Optional[str] = None,
    related_parties: Optional[list[str]] = None,
    bank_transactions: Optional[list[dict]] = None,
) -> dict:
    """
    Entry point called by analysis_api.py.

    Parameters
    ----------
    company_name        : Legal name of the borrower entity
    directors           : List of director names (optional)
    registered_address  : Registered office address string (optional)
    related_parties     : List of related entity names (optional)
    bank_transactions   : List of transaction dicts with keys:
                            - counterparty / description (str)
                            - amount  (float, INR)
                            - type    ('CREDIT' | 'DEBIT')

    Returns
    -------
    dict with keys:
        nodes   : list[dict]  — graph nodes
        edges   : list[dict]  — graph edges
        summary : dict        — aggregate stats + risk flags
    """
    directors         = [d for d in (directors or [])         if d and d.strip()]
    related_parties   = [p for p in (related_parties or [])   if p and p.strip()]
    bank_transactions = bank_transactions or []

    logger.info(
        "Network Graph — company=%s directors=%d related=%d txns=%d",
        company_name, len(directors), len(related_parties), len(bank_transactions),
    )

    all_flags: list[str] = []

    # ── Risk detection ────────────────────────────────────────────────────────
    director_flags      = _detect_director_flags(directors)
    related_flags       = _detect_related_party_flags(company_name, related_parties)
    address_flags       = _detect_address_flags(registered_address, related_parties)
    txn_flags           = _detect_transaction_flags(bank_transactions)

    all_flags.extend(director_flags)
    all_flags.extend(related_flags)
    all_flags.extend(address_flags)
    all_flags.extend(txn_flags)

    # ── Company node carries all structural flags ──────────────────────────────
    company_node  = _build_company_node(company_name, director_flags + related_flags)
    company_nid   = company_node["id"]

    all_nodes: list[dict] = [company_node]
    all_edges: list[dict] = []

    # ── Director nodes + edges ────────────────────────────────────────────────
    d_nodes, d_edges = _build_director_nodes_and_edges(company_nid, directors)
    all_nodes.extend(d_nodes)
    all_edges.extend(d_edges)

    # ── Related party nodes + edges ───────────────────────────────────────────
    rp_nodes, rp_edges = _build_related_party_nodes_and_edges(company_nid, related_parties)
    all_nodes.extend(rp_nodes)
    all_edges.extend(rp_edges)

    # ── Address node + edge ───────────────────────────────────────────────────
    addr_nodes, addr_edges = _build_address_node_and_edge(
        company_nid, registered_address, address_flags
    )
    all_nodes.extend(addr_nodes)
    all_edges.extend(addr_edges)

    # ── Transaction nodes + edges ─────────────────────────────────────────────
    txn_nodes, txn_edges = _build_transaction_nodes_and_edges(company_nid, bank_transactions)
    all_nodes.extend(txn_nodes)
    all_edges.extend(txn_edges)

    # ── Summary ───────────────────────────────────────────────────────────────
    summary = _build_summary(all_nodes, all_edges, all_flags)

    logger.info(
        "Network Graph — nodes=%d edges=%d flags=%s risk=%s",
        summary["total_nodes"], summary["total_edges"],
        summary["risk_flags"], summary["network_risk_level"],
    )

    return {
        "nodes":   all_nodes,
        "edges":   all_edges,
        "summary": summary,
    }