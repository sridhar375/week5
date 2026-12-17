"""Hash-based incremental ingestion. Unchanged files are skipped; changed files are re-indexed."""
import datetime as dt
import hashlib
import json

from config import DATA_DIR, INDEX_DIR, CHUNK_SIZE, CHUNK_OVERLAP
from ingest.loaders import load_document
from retrieval.embedder import embed

SUPPORTED = {".pdf", ".docx", ".xlsx", ".html", ".htm", ".md", ".txt"}
CHUNKS_FILE = INDEX_DIR / "chunks.json"
MANIFEST_FILE = INDEX_DIR / "manifest.json"
ACL_FILE = DATA_DIR.parent / "access.json"
DEFAULT_ROLES = ["employee", "hr"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def chunk_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    words = text.split()
    step = max(1, size - overlap)
    return [" ".join(words[i:i + size]) for i in range(0, len(words), step) if words[i:i + size]]


def _load_json(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def ingest_all(force=False):
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _load_json(MANIFEST_FILE, {})
    chunks = _load_json(CHUNKS_FILE, [])
    acl = _load_json(ACL_FILE, {})
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    stats = {"indexed": [], "skipped": []}

    current = [p for p in sorted(DATA_DIR.iterdir()) if p.suffix.lower() in SUPPORTED]
    names = {p.name for p in current}
    # drop chunks for files that were deleted from disk
    chunks = [c for c in chunks if c["source"] in names]
    manifest = {k: v for k, v in manifest.items() if k in names}

    for path in current:
        digest = sha256(path)
        if not force and manifest.get(path.name) == digest:
            stats["skipped"].append(path.name)
            continue

        chunks = [c for c in chunks if c["source"] != path.name]  # remove old version
        roles = acl.get(path.name, DEFAULT_ROLES)
        created = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc).isoformat()
        new = []
        for item in load_document(path):
            for piece in chunk_text(item["text"]):
                new.append({
                    "id": f"{path.name}:{item['page_or_section']}:{len(new)}",
                    "text": piece,
                    "source": path.name,
                    "page_or_section": item["page_or_section"],
                    "created_date": created,
                    "last_synced_at": now,
                    "allowed_roles": roles,
                })
        for chunk, vec in zip(new, embed([c["text"] for c in new])):
            chunk["embedding"] = vec.tolist()
        chunks.extend(new)
        manifest[path.name] = digest
        stats["indexed"].append((path.name, len(new)))

    CHUNKS_FILE.write_text(json.dumps(chunks))
    MANIFEST_FILE.write_text(json.dumps(manifest, indent=2))
    stats["total_chunks"] = len(chunks)
    return stats
