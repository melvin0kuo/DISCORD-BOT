import os
import tempfile
import faiss
import numpy as np
import pickle
from typing import List, Tuple, Dict, Optional

class VectorDB:
    def __init__(self, db_path="vector_db"):
        self.db_path = db_path
        self.index_path = os.path.join(db_path, "faiss.index")
        self.meta_path = os.path.join(db_path, "meta.pkl")
        self.dim = 768  # 預設 embedding 維度，可依模型調整
        self.index = faiss.IndexFlatL2(self.dim)
        self.meta: List[Dict] = []  # [{user_id, channel_id, text, embedding}]
        if not os.path.exists(db_path):
            os.makedirs(db_path)
        self._load()

    def add(self, user_id: str, channel_id: str, text: str, embedding: np.ndarray):
        embedding = self._validate_embedding(embedding)
        self.index.add(np.expand_dims(embedding, 0))
        self.meta.append({
            "user_id": user_id,
            "channel_id": channel_id,
            "text": text
        })
        self._save()

    def search(self, user_id: Optional[str], channel_id: Optional[str], embedding: np.ndarray, top_k=5, min_similarity=None) -> List[Dict]:
        embedding = self._validate_embedding(embedding)
        if self.index.ntotal == 0 or top_k <= 0:
            return []
        # 在全體候選中依距離篩選，避免其他用戶的向量擠掉符合權限的結果。
        D, I = self.index.search(np.expand_dims(np.asarray(embedding, dtype=np.float32), 0), self.index.ntotal)
        results = []
        for idx in I[0]:
            if 0 <= idx < len(self.meta):
                m = self.meta[idx]
                if (user_id is None or m["user_id"] == user_id) and (channel_id is None or m["channel_id"] == channel_id):
                    if min_similarity is not None:
                        candidate = self.index.reconstruct(int(idx))
                        denom = np.linalg.norm(candidate) * np.linalg.norm(embedding)
                        if not denom or np.dot(candidate, embedding) / denom < min_similarity:
                            continue
                    results.append(m)
                    if len(results) >= top_k:
                        break
        return results

    def delete_scope(self, user_id: str, channel_id: str) -> int:
        keep = [i for i,m in enumerate(self.meta)
                if (str(m['user_id']),str(m['channel_id'])) != (str(user_id),str(channel_id))]
        removed = len(self.meta) - len(keep)
        if not removed:
            return 0
        previous = self.index, self.meta
        self.index = faiss.IndexFlatL2(self.dim)
        self.meta = [previous[1][i] for i in keep]
        try:
            for i in keep:
                self.index.add(np.expand_dims(previous[0].reconstruct(i),0))
            self._save()
        except Exception:
            self.index, self.meta = previous
            raise
        return removed

    def _validate_embedding(self, embedding):
        vector = np.asarray(embedding, dtype=np.float32)
        if vector.shape != (self.dim,) or not np.isfinite(vector).all():
            raise ValueError(f"Expected {self.dim} finite embedding dimensions")
        return vector

    def _save(self):
        with tempfile.TemporaryDirectory(dir=self.db_path) as stage:
            index_stage = os.path.join(stage, "index")
            meta_stage = os.path.join(stage, "meta")
            faiss.write_index(self.index, index_stage)
            with open(meta_stage, "wb") as f:
                pickle.dump(self.meta, f)
            os.replace(index_stage, self.index_path)
            os.replace(meta_stage, self.meta_path)

    def _load(self):
        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
            if self.index.d != self.dim:
                raise ValueError(f"Stored vector dimension {self.index.d} does not match {self.dim}")
        if os.path.exists(self.meta_path):
            with open(self.meta_path, "rb") as f:
                self.meta = pickle.load(f)
        if len(self.meta) != self.index.ntotal:
            raise ValueError("Vector index and metadata counts do not match")
