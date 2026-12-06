from pathlib import Path
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from app.config import GOOGLE_API_KEY

BACKEND_DIR = Path(__file__).resolve().parents[2]
CHROMA_DIR = str(BACKEND_DIR / "chroma_policy_db")
DEFAULT_POLICY_DIR = str(BACKEND_DIR / "data" / "policies")
COLLECTION_NAME = "p2p_policies"


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001",google_api_key=GOOGLE_API_KEY,)


def ingest_policies(policy_dir: str = DEFAULT_POLICY_DIR) -> Chroma:
    splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)
    docs: list[Document] = []

    for path in Path(policy_dir).glob("*.md"):
        text = path.read_text(encoding="utf-8")
        chunks = splitter.split_text(text)
        for idx, chunk in enumerate(chunks):
            docs.append(
                Document(
                    page_content=chunk,
                    metadata={
                        "source": path.name,
                        "chunk_id": f"{path.stem}_chunk_{idx}",
                    },
                )
            )

    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=get_embeddings(),
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_DIR,
    )
    print(f"Ingested {len(docs)} policy chunks into ChromaDB at {CHROMA_DIR}.")
    return vectorstore


def get_policy_vectorstore() -> Chroma:
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=CHROMA_DIR,
    )


def ensure_policies_ingested() -> None:
    store = get_policy_vectorstore()
    if store._collection.count() == 0:
        ingest_policies()
