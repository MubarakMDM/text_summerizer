from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from prompt import prompt   
load_dotenv()  # Load environment variables from .env file

#API text 

chat_model = ChatOpenAI(
    model="gpt-4o-mini"
    , max_tokens=1000
)

chain = prompt | chat_model

response = chain.invoke({
    "type":"bullet point",
    "text":"What is the capital of France?"
    })
print(response)

