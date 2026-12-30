"""RAG Agent for answering customer FAQ & pricing questions.

Uses FAISS over backend/data/faq_price_list.md with Google Generative AI embeddings
(and a lightweight keyword/TF-IDF fallback if embeddings are unavailable).
If the answer is not present in the knowledge base, explicitly says so and hands off to a human.
"""

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from src.state import AgentState

FAQ_PATH = Path(__file__).resolve().parents[2] / "data" / "faq_price_list.md"

_VECTORSTORE: Optional[FAISS] = None


def _load_faq_documents() -> List[Document]:
    text = FAQ_PATH.read_text(encoding="utf-8")
    sections = [s.strip() for s in re.split(r"\n(?=## )", text) if s.strip()]
    return [Document(page_content=sec, metadata={"source": "faq_price_list.md"}) for sec in sections]


def _get_vectorstore() -> Optional[FAISS]:
    global _VECTORSTORE
    if _VECTORSTORE is not None:
        return _VECTORSTORE

    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or api_key.startswith("your_"):
        return None

    try:
        docs = _load_faq_documents()
        embeddings = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=api_key,
        )
        _VECTORSTORE = FAISS.from_documents(docs, embeddings)
        return _VECTORSTORE
    except Exception:
        return None


def _retrieve_context(question: str, k: int = 3) -> str:
    vs = _get_vectorstore()
    if vs is not None:
        try:
            results = vs.similarity_search(question, k=k)
            return "\n\n".join(doc.page_content for doc in results)
        except Exception:
            pass

    # Fallback keyword overlap retrieval
    docs = _load_faq_documents()
    q_words = set(re.findall(r"\w+", question.lower()))
    scored: List[Tuple[int, str]] = []
    for doc in docs:
        d_words = set(re.findall(r"\w+", doc.page_content.lower()))
        scored.append((len(q_words & d_words), doc.page_content))
    scored.sort(key=lambda x: x[0], reverse=True)
    return "\n\n".join(content for _, content in scored[:k])


def rag_agent_node(state: AgentState) -> Dict[str, Any]:
    """Answer a customer question using the FAQ/price list, or escalate to a human."""
    transcript = list(state.get("transcript") or [])
    details = state.get("extracted_details") or {}
    question = details.get("question_asked") or state.get("customer_reply", "")

    context = _retrieve_context(question)
    api_key = os.getenv("GEMINI_API_KEY", "")

    answer_text = ""
    found = False

    if api_key and not api_key.startswith("your_"):
        llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            google_api_key=api_key,
            temperature=0,
        )
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a home appliance repair support assistant. Answer the customer's question "
                    "ONLY using the FAQ & Price List context below. "
                    "IMPORTANT: If the customer asks for a specific repair cost or spare-part quote that is NOT "
                    "explicitly listed in the context (e.g., TV motherboard, compressor, PCB, motor, or any unlisted repair), "
                    "you MUST start your reply with 'NOT_FOUND:' followed by a polite sentence saying you don't know "
                    "the exact repair cost and are passing them to a human specialist. "
                    "Do NOT substitute the ₹299 inspection fee as the repair cost.\n\nContext:\n{context}",
                ),
                ("human", "{question}"),
            ]
        )
        response = (prompt | llm).invoke({"context": context, "question": question})
        content = response.content
        if isinstance(content, list):
            raw = " ".join(
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in content
            ).strip()
        else:
            raw = str(content).strip()
        if raw.upper().startswith("NOT_FOUND:"):
            found = False
            answer_text = raw.split(":", 1)[1].strip()
        else:
            found = True
            answer_text = raw
    else:
        # Offline deterministic fallback when GEMINI_API_KEY is not set
        lower_q = question.lower()
        if "inspection" in lower_q or "visit fee" in lower_q:
            found = True
            answer_text = "Our standard inspection/visit fee is ₹299 (waived if repair is approved on the spot)."
        else:
            found = False
            answer_text = (
                "I do not have the exact repair cost in our price list, so I am passing your "
                "question to a human specialist who can give you an accurate estimate."
            )

    transcript.append({"speaker": "rag_agent", "text": answer_text})

    if not found:
        return {
            "rag_answer": answer_text,
            "rag_found": False,
            "needs_human": True,
            "decision": "human_handoff",
            "human_handoff_reason": f"FAQ/Price List does not cover customer question: '{question}'",
            "decision_reason": "RAG could not answer pricing/policy question; handed off to human.",
            "transcript": transcript,
        }

    return {
        "rag_answer": answer_text,
        "rag_found": True,
        "transcript": transcript,
    }
