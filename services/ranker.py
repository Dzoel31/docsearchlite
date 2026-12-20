import re

from rank_bm25 import BM25Okapi

from models.document import ChunkDocRecord

_TOKEN_SEPARATOR_RE = re.compile(r"[\W_]+", flags=re.UNICODE)


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in _TOKEN_SEPARATOR_RE.sub(" ", text.casefold()).split()
        if token
    ]


class SearchWithBM25:
    def __init__(self, documents: list[ChunkDocRecord]):
        self.documents = documents
        self.corpus = [tokenize(doc.content) for doc in documents]
        self.bm25 = BM25Okapi(self.corpus) if self.corpus else None

    def search(self, query: str, k: int = 5) -> list[tuple[ChunkDocRecord, float]]:
        query_tokens = tokenize(query)
        if not query_tokens or self.bm25 is None:
            return []

        scores = self.bm25.get_scores(query_tokens)
        query_set = set(query_tokens)

        results = [
            (doc, float(score))
            for doc, doc_tokens, score in zip(self.documents, self.corpus, scores)
            if query_set.intersection(doc_tokens)
        ]
        results.sort(key=lambda item: -item[1])
        return results[:k]
