"""Hybrid Scientific Vector Engine for AureliaDB (96-D Semantic SVD + 32-D Statistical Signature).

Produces deterministic, L2-normalized 128-dimensional embeddings (FLOAT[128])
with zero external API keys, stored inside DuckDB 2.0 with persisted HNSW cosine
indexing (vss) and fused with BM25 full-text search (fts) via Reciprocal Rank
Fusion (RRF). Also exposes a clean EmbedderProtocol hook if an organization
later connects a local sentence-transformers or foundation-model embedder.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np

from .oreo_ledger import OUTCOME_CLASSES
from .schema import EMBED_DIM

TEXT_DIM = 96
STRUCT_DIM = EMBED_DIM - TEXT_DIM  # 32

TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_\-]{1,35}|ll-\d+|d\d{1,4}")
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "not", "all", "have", "has", "had", "into", "over", "under", "than", "then",
    "also", "only", "each", "both", "more", "most", "some", "such", "when",
    "where", "which", "while", "after", "before", "between", "through", "using",
    "used", "model", "models", "results", "result", "data", "analysis",
}

KNOWN_MODALITIES = (
    "rna", "mutations", "cna", "sv", "methylation", "spatial",
    "single_cell", "proteomics", "clinical", "lean4", "synthetic",
)
KNOWN_METHODS = (
    "fusion", "random_panel", "conformal", "transductive", "bootstrap",
    "orgasim_topo", "orgagemma", "cellgemma", "sheaf", "ricci", "hodge",
    "ot_fgw", "prereg",
)


class EmbedderProtocol(Protocol):
    """Pluggable interface for optional external/neural embedders."""

    def embed_query(self, text: str, struct: dict[str, Any] | None = None) -> list[float]:
        ...


def tokenize(text: str) -> list[str]:
    """Tokenize biomedical and methodological prose preserving IDs (D245, LL-39, TP53, hcc_clca_2024)."""
    toks = [t.lower() for t in TOKEN_RE.findall(text or "")]
    return [t for t in toks if t not in STOPWORDS and len(t) >= 2]


def encode_structured_signature(meta: dict[str, Any] | None) -> np.ndarray:
    """Encode 32-D scientific signature (outcome, modality, method, delta, null share, OREO)."""
    vec = np.zeros(STRUCT_DIM, dtype=np.float64)
    if not meta:
        return vec

    # [0..6]: outcome_class one-hot
    oc = str(meta.get("outcome_class") or "").upper()
    if oc in OUTCOME_CLASSES:
        vec[OUTCOME_CLASSES.index(oc)] = 1.0

    # [7..17]: modalities (11 slots)
    mods = {str(m).lower() for m in (meta.get("modalities") or [])}
    for i, m in enumerate(KNOWN_MODALITIES):
        if any(m in x for x in mods):
            vec[7 + i] = 0.7

    # [18..26]: key methods (9 slots)
    meths = {str(m).lower() for m in (meta.get("methods") or [])}
    for i, m in enumerate(KNOWN_METHODS[:9]):
        if any(m in x for x in meths):
            vec[18 + i] = 0.6

    # [27..31]: continuous normalized quantitative invariants
    delta = meta.get("primary_delta_vs_baseline")
    if delta is not None and math.isfinite(float(delta)):
        vec[27] = math.tanh(float(delta) * 5.0)
    rshare = meta.get("random_panel_share_pct")
    if rshare is not None and math.isfinite(float(rshare)):
        vec[28] = max(0.0, min(1.5, float(rshare) / 100.0))
    tdelta = meta.get("transductive_delta")
    if tdelta is not None and math.isfinite(float(tdelta)):
        vec[29] = math.tanh(float(tdelta) * 15.0)
    oreo = meta.get("oreo_score")
    if oreo is not None:
        vec[30] = float(oreo) / 4.0
    ns = meta.get("n_samples")
    if ns is not None and int(ns) > 0:
        vec[31] = min(1.0, math.log10(float(ns) + 1.0) / 5.0)

    nrm = float(np.linalg.norm(vec))
    if nrm > 1e-12:
        vec /= nrm
    return vec


@dataclass
class HybridScientificEmbedder:
    """Deterministic TF-IDF + Truncated SVD (96-D) + Structured Signature (32-D) embedder."""

    vocab: dict[str, int]
    idf: list[float]
    proj: list[list[float]]  # shape (V, TEXT_DIM)
    text_weight: float = 0.80
    struct_weight: float = 0.20

    @classmethod
    def fit(cls, documents: list[str], max_vocab: int = 1800) -> "HybridScientificEmbedder":
        """Fit deterministic TF-IDF + SVD basis across ingested corpus."""
        n_docs = max(len(documents), 1)
        doc_tokens = [tokenize(d) for d in documents]
        df: Counter[str] = Counter()
        tf_total: Counter[str] = Counter()
        for toks in doc_tokens:
            tf_total.update(toks)
            df.update(set(toks))

        # Keep informative terms appearing in >= 1 doc, ranked by df & frequency
        ranked = [
            tok for tok, cnt in df.most_common()
            if cnt <= max(2, int(0.92 * n_docs))
        ][:max_vocab]
        if not ranked:
            ranked = [tok for tok, _ in tf_total.most_common(max_vocab)]
        vocab = {tok: i for i, tok in enumerate(ranked)}
        v_size = len(vocab)

        if v_size == 0:
            return cls(vocab={}, idf=[], proj=[])

        idf = np.array(
            [math.log((1.0 + n_docs) / (1.0 + df[tok])) + 1.0 for tok in ranked],
            dtype=np.float64,
        )
        X = np.zeros((n_docs, v_size), dtype=np.float64)
        for row_i, toks in enumerate(doc_tokens):
            if not toks:
                continue
            cnts = Counter(toks)
            for tok, c in cnts.items():
                j = vocab.get(tok)
                if j is not None:
                    X[row_i, j] = (1.0 + math.log(float(c))) * idf[j]
            nrm = float(np.linalg.norm(X[row_i]))
            if nrm > 1e-12:
                X[row_i] /= nrm

        # Deterministic economy SVD (V^T rows are right singular vectors)
        _, _, vt = np.linalg.svd(X, full_matrices=False)
        k = min(TEXT_DIM, vt.shape[0])
        proj = np.zeros((v_size, TEXT_DIM), dtype=np.float64)
        if k > 0:
            # Canonical sign alignment for 100% determinism across BLAS implementations
            v_k = vt[:k, :].T.copy()  # (v_size, k)
            for col in range(k):
                idx_max = int(np.argmax(np.abs(v_k[:, col])))
                if v_k[idx_max, col] < 0:
                    v_k[:, col] *= -1.0
            proj[:, :k] = v_k

        return cls(
            vocab=vocab,
            idf=[float(x) for x in idf],
            proj=proj.astype(np.float32).tolist(),
        )

    def _embed_text(self, text: str) -> np.ndarray:
        out = np.zeros(TEXT_DIM, dtype=np.float64)
        if not self.vocab or not self.proj:
            return out
        toks = tokenize(text)
        if not toks:
            return out
        cnts = Counter(toks)
        tf_vec = np.zeros(len(self.vocab), dtype=np.float64)
        for tok, c in cnts.items():
            j = self.vocab.get(tok)
            if j is not None:
                tf_vec[j] = (1.0 + math.log(float(c))) * self.idf[j]
        nrm = float(np.linalg.norm(tf_vec))
        if nrm > 1e-12:
            tf_vec /= nrm
            proj_arr = np.asarray(self.proj, dtype=np.float64)
            out = tf_vec @ proj_arr
            nrm2 = float(np.linalg.norm(out))
            if nrm2 > 1e-12:
                out /= nrm2
        return out

    def embed_record(self, text: str, struct: dict[str, Any] | None = None) -> list[float]:
        """Return 128-D L2-normalized hybrid scientific vector."""
        t_vec = self._embed_text(text)
        s_vec = encode_structured_signature(struct)
        if float(np.linalg.norm(s_vec)) > 1e-12:
            full = np.concatenate([t_vec * math.sqrt(self.text_weight), s_vec * math.sqrt(self.struct_weight)])
        else:
            full = np.concatenate([t_vec, np.zeros(STRUCT_DIM, dtype=np.float64)])
        nrm = float(np.linalg.norm(full))
        if nrm > 1e-12:
            full /= nrm
        else:
            full[0] = 1e-6
        return [float(x) for x in full.astype(np.float32)]

    def embed_query(self, text: str, struct: dict[str, Any] | None = None) -> list[float]:
        """Embed a free-text (and optional structured-filter) agent query."""
        return self.embed_record(text, struct=struct)

    def to_json(self) -> str:
        return json.dumps(
            {
                "vocab": self.vocab,
                "idf": self.idf,
                "proj": self.proj,
                "text_weight": self.text_weight,
                "struct_weight": self.struct_weight,
            }
        )

    @classmethod
    def from_json(cls, raw: str) -> "HybridScientificEmbedder":
        d = json.loads(raw)
        return cls(
            vocab={str(k): int(v) for k, v in d["vocab"].items()},
            idf=[float(x) for x in d["idf"]],
            proj=[[float(v) for v in row] for row in d["proj"]],
            text_weight=float(d.get("text_weight", 0.80)),
            struct_weight=float(d.get("struct_weight", 0.20)),
        )


def rrf_fuse(
    vector_hits: list[tuple[str, float]],
    fts_hits: list[tuple[str, float]],
    *,
    k_rrf: float = 40.0,
    top_k: int = 10,
) -> list[dict[str, Any]]:
    """Reciprocal Rank Fusion combining HNSW cosine similarity + BM25 full-text scores."""
    v_rank = {doc_id: (i + 1, score) for i, (doc_id, score) in enumerate(vector_hits)}
    f_rank = {doc_id: (i + 1, score) for i, (doc_id, score) in enumerate(fts_hits)}
    all_ids = set(v_rank) | set(f_rank)
    fused: list[dict[str, Any]] = []
    for doc_id in all_ids:
        score = 0.0
        vr, vs = v_rank.get(doc_id, (None, None))
        fr, fs = f_rank.get(doc_id, (None, None))
        if vr is not None:
            score += 1.0 / (k_rrf + vr)
        if fr is not None:
            score += 1.0 / (k_rrf + fr)
        fused.append(
            {
                "id": doc_id,
                "rrf_score": round(score, 6),
                "vector_cosine": round(float(vs), 4) if vs is not None else None,
                "bm25_score": round(float(fs), 4) if fs is not None else None,
                "vector_rank": vr,
                "fts_rank": fr,
            }
        )
    fused.sort(key=lambda r: (-r["rrf_score"], -(r["vector_cosine"] or -1.0), r["id"]))
    return fused[:top_k]
