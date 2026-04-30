from langchain_core.prompts import ChatPromptTemplate

# 2. Prompt Template
prompt = ChatPromptTemplate([
    ("system",
     "You are a professional summarization assistant. "
     "Summarize the given text clearly, concisely, and accurately.Do not add any information that is not present in the original text.  Present the tempalte with {type} style."
     "Keep only key points and remove unnecessary details. Do NOT repeat the question. Only give the final answer."),
    ("user","Summarize the following text:\n\n{text}")
])