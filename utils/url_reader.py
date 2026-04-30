from langchain_community.document_loaders import UnstructuredURLLoader


def read_url(url: str) -> str:
    loader = UnstructuredURLLoader(urls=[url], mode="single", show_progress=False)
    docs = loader.load()
    return "\n".join(doc.page_content for doc in docs)
