import sys
from ingest.pipeline import ingest_all

if __name__ == "__main__":
    stats = ingest_all(force="--force" in sys.argv)
    for name, count in stats["indexed"]:
        print(f"indexed {name}: {count} chunks")
    for name in stats["skipped"]:
        print(f"skipped {name} (unchanged)")
    print(f"Summary: indexed {len(stats['indexed'])} files, skipped {len(stats['skipped'])}, "
          f"{stats['total_chunks']} chunks total")
