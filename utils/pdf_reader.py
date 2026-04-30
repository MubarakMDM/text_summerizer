from langchain_community.document_loaders import PyPDFLoader


def read_pdf(file_path: str) -> str:
    loader = PyPDFLoader(file_path)
    docs = loader.load()
    return "\n".join(doc.page_content for doc in docs)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python pdf_reader.py <path_to_pdf>")
        sys.exit(1)

    text = read_pdf(sys.argv[1])
    print(text)
