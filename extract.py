import os
import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
import google.generativeai as genai

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

def extract_resume_details(text: str) -> dict:
    
    model = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.2)

    prompt = PromptTemplate(
        input_variables=["resume_text"],
        template="""
        You are an expert resume screener.

        Analyze the following text. If it looks like a resume or contains professional information,
        extract these fields STRICTLY AS JSON (no markdown, no extra text):

        - First Name
        - Last Name
        - Email Address
        - Phone Number
        - Education History
        - Work Experience Summary
        - Skills
        - Current Position
        - Total Years of Experience

        If the text does NOT look like a resume (e.g. just a short chat or greeting),
        respond with:
        {{"message": "Message received, no resume details found."}}

        Resume Text:
        {resume_text}
        """
    )

    chain = prompt | model
    response = chain.invoke({"resume_text": text})

    if not response.content:
        return {"message": "No response from LLM."}

    try:
        parsed_data = json.loads(response.content)
        return parsed_data
    except json.JSONDecodeError:
        return {"message": response.content.strip()}
