import numpy as np
from config import EMBED_MODEL

_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def embed(texts):
    if not texts:
        return np.zeros((0, 384), dtype=np.float32)
    return get_model().encode(texts, normalize_embeddings=True, convert_to_numpy=True)
