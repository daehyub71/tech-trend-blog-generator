"""FAISS 벡터 검색 서비스."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

DEFAULT_VECTOR_DB_DIR = Path(__file__).parent.parent.parent.parent / "data" / "vector_db"


class VectorStore:
    """FAISS 기반 벡터 저장소."""

    def __init__(self, db_dir: Path | None = None):
        self.db_dir = db_dir or DEFAULT_VECTOR_DB_DIR
        self.index = None
        self.metadata: list[dict] = []

    def build_index(self, embeddings: list[list[float]], metadata: list[dict]):
        """임베딩과 메타데이터로 FAISS 인덱스를 빌드한다."""
        import faiss

        if not embeddings:
            logger.warning("빈 임베딩 리스트로 인덱스 빌드 시도")
            return

        vectors = np.array(embeddings, dtype=np.float32)
        dim = vectors.shape[1]

        # L2 정규화 후 Inner Product (코사인 유사도와 동일)
        faiss.normalize_L2(vectors)
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(vectors)
        self.metadata = metadata

        logger.info(f"FAISS 인덱스 빌드 완료: {self.index.ntotal}개 벡터, dim={dim}")

    def save(self):
        """인덱스와 메타데이터를 파일로 저장한다."""
        import faiss

        if self.index is None:
            logger.warning("저장할 인덱스가 없음")
            return

        self.db_dir.mkdir(parents=True, exist_ok=True)

        index_path = self.db_dir / "faiss.index"
        metadata_path = self.db_dir / "metadata.json"

        faiss.write_index(self.index, str(index_path))
        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)

        logger.info(f"벡터DB 저장 완료: {index_path} ({self.index.ntotal}개)")

    def load(self) -> bool:
        """저장된 인덱스와 메타데이터를 로드한다."""
        import faiss

        index_path = self.db_dir / "faiss.index"
        metadata_path = self.db_dir / "metadata.json"

        if not index_path.exists() or not metadata_path.exists():
            logger.warning(f"벡터DB 파일 없음: {self.db_dir}")
            return False

        self.index = faiss.read_index(str(index_path))
        with open(metadata_path, encoding="utf-8") as f:
            self.metadata = json.load(f)

        logger.info(f"벡터DB 로드 완료: {self.index.ntotal}개 벡터")
        return True

    def search(self, query_embedding: list[float], top_k: int = 10) -> list[dict]:
        """쿼리 벡터로 유사한 아이템을 검색한다.

        Returns:
            [{"score": float, "metadata": dict}, ...]
        """
        import faiss

        if self.index is None or self.index.ntotal == 0:
            return []

        query = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query)

        k = min(top_k, self.index.ntotal)
        scores, indices = self.index.search(query, k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            results.append({
                "score": float(score),
                "metadata": self.metadata[idx],
            })
        return results

    def find_duplicates(self, threshold: float = 0.85) -> list[tuple[int, int, float]]:
        """인덱스 내에서 유사도가 threshold 이상인 중복 쌍을 찾는다.

        Returns:
            [(idx_a, idx_b, similarity), ...]
        """
        import faiss

        if self.index is None or self.index.ntotal < 2:
            return []

        n = self.index.ntotal
        # 각 벡터에 대해 top-5 유사 벡터 검색 (자기 자신 포함)
        k = min(5, n)
        vectors = self.index.reconstruct_n(0, n)
        scores, indices = self.index.search(vectors, k)

        duplicates = []
        seen = set()
        for i in range(n):
            for j_pos in range(1, k):  # 0번은 자기 자신
                j = indices[i][j_pos]
                sim = scores[i][j_pos]
                if j < 0 or sim < threshold:
                    continue
                pair = (min(i, j), max(i, j))
                if pair not in seen:
                    seen.add(pair)
                    duplicates.append((pair[0], pair[1], float(sim)))

        logger.info(f"중복 탐지: {len(duplicates)}쌍 (threshold={threshold})")
        return duplicates
