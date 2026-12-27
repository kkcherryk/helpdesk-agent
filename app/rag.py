"""Policy search: one chunk per '##' section, stored in Chroma."""
import re

import chromadb
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from . import config

ONNXMiniLM_L6_V2.DOWNLOAD_PATH = config.MODEL_CACHE  # keep the model out of the home folder


def load_chunks(folder=config.POLICY_DIR):
    """Split each policy on '##' headings, so a source always names a real section."""
    chunks = []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = re.search(r"^# (.+)$", text, re.M).group(1).strip()
        for part in re.split(r"^## ", text, flags=re.M)[1:]:
            heading, body = part.split("\n", 1)
            chunks.append({
                "id": f"{path.name}#{heading.strip()}",
                "text": f"{title} - {heading.strip()}\n{body.strip()}",
            })
    return chunks


class PolicyIndex:
    def __init__(self):
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        # Rebuilt on start: the set is small, and edited or deleted policies never linger.
        if any(c.name == "policies" for c in client.list_collections()):
            client.delete_collection("policies")
        self.col = client.create_collection(
            "policies", embedding_function=ONNXMiniLM_L6_V2(), metadata={"hnsw:space": "cosine"}
        )
        chunks = load_chunks()
        self.col.add(ids=[c["id"] for c in chunks], documents=[c["text"] for c in chunks])

    def search(self, query, k=4):
        hit = self.col.query(query_texts=[query], n_results=k)
        return [{"source": i, "text": t} for i, t in zip(hit["ids"][0], hit["documents"][0])]
