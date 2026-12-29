"""
BM25 based searching
"""

from pathlib import Path
from typing import Any, Literal
import bm25s

Method = Literal["lucene", "robertson", "atire", "bm25l", "bm25+"]

class BM25Search:
    """
    BM25 based searching module
    """

    def __init__(
        self,
        destination: str | Path,
        k1: float = 1.5,
        b: float = 0.75,
        method: Method = "lucene"
    ):
        self.destination = Path(destination)
        self.k1 = k1
        self.b = b
        self.method = method
        self.corpus = None
        self.retriever = None

    @staticmethod
    def tokenize(texts: list[str]):
        """
        tokenizer
        """
        return bm25s.tokenize(
            texts,
            stopwords=None,
            token_pattern=r"(?u)\b\w+\b",
            show_progress=False
        )

    def index(
        self,
        documents: list[str | dict[str, Any]]
    ) -> None:
        """
        index corpus
        """

        if not documents:
            raise ValueError("Documents cannot be empty.")

        corpus = []

        for idx, document in enumerate(documents):

            if isinstance(document, str):
                corpus.append({
                    "id": idx,
                    "text": document
                })

            elif isinstance(document, dict):
                if not isinstance(document.get("text"), str):
                    raise ValueError(
                        "Each document must contain a text field."
                    )

                corpus.append({
                    "id": idx,
                    **document
                })

            else:
                raise TypeError("Invalid document type.")

        texts = [doc["text"] for doc in corpus]

        corpus_tokens = self.tokenize(texts)

        retriever = bm25s.BM25(
            corpus=corpus,
            k1=self.k1,
            b=self.b,
            method=self.method
        )

        retriever.index(
            corpus_tokens,
            show_progress=False
        )

        self.corpus = corpus
        self.retriever = retriever

    def save(self) -> Path:
        """
        save index
        """

        if self.retriever is None:
            raise RuntimeError("No index has been initialized.")

        self.destination.mkdir(
            parents=True,
            exist_ok=True
        )

        self.retriever.save(
            str(self.destination),
            corpus=self.corpus
        )

        return self.destination

    def load(self, mmap: bool = True) -> None:
        """
        loading index
        """

        if not self.destination.is_dir():
            raise FileNotFoundError(
                f"Index not found: {self.destination}"
            )

        self.retriever = bm25s.BM25.load(
            str(self.destination),
            load_corpus=True,
            mmap=mmap
        )

        self.corpus = self.retriever.corpus

    def index_save(
        self,
        documents: list[str | dict[str, Any]]
    ) -> Path:
        """
        index and save
        """

        self.index(documents)
        return self.save()

    def query(
        self,
        query: str,
        top_k: int = 5,
        min_score: float | None = None
    ) -> list[dict[str, Any]]:
        """
        search on the basis of query
        """

        if self.retriever is None:
            raise RuntimeError(
                "Index not initialized. Call index() or load()."
            )

        if not query.strip():
            return []

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        top_k = min(top_k, len(self.corpus))

        if top_k == 0:
            return []

        query_tokens = self.tokenize([query])

        if not query_tokens.vocab:
            return []

        results, scores = self.retriever.retrieve(
            query_tokens,
            k=top_k,
            show_progress=False
        )

        output = []

        for document, score in zip(results[0], scores[0]):

            score = float(score)

            if min_score is not None and score < min_score:
                continue

            output.append({
                **document,
                "score": score
            })

        return output

    @property
    def is_loaded(self) -> bool:
        """
        checks is loaded
        """
        return self.retriever is not None

    @property
    def document_count(self) -> int:
        """
        counts total document
        """
        return len(self.corpus) if self.corpus is not None else 0