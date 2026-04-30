from langchain_community.document_loaders import Docx2txtLoader


def read_docx(file_path: str) -> str:
    loader = Docx2txtLoader(file_path)
    docs = loader.load()
    return "\n".join(doc.page_content for doc in docs)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python docx_reader.py <path_to_docx>")
        sys.exit(1)

    text = read_docx(sys.argv[1])
    print(text)
