import dspy
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from langchain_ollama import ChatOllama
import re


def extract_tsx_block(markdown: str) -> str:
    """
    Extracts the first ```tsx ... ``` fenced code block from a Markdown string.
    If none found, return the whole string as a fallback.
    """
    pattern = r"```tsx\s*(.*?)```"
    match = re.search(pattern, markdown, re.DOTALL)

    if match:
        return match.group(1).strip()
    
    # Fallback: maybe the model used ```jsx or forgot the language
    fallback_pattern = r"```(.*?)```"
    fallback_match = re.search(fallback_pattern, markdown, re.DOTALL)
    if fallback_match:
        return fallback_match.group(1).strip()

    return markdown.strip()  # Worst-case fallback

# ---- DSPy + Ollama LM ----
ollama_lm = dspy.LM(
    "ollama_chat/qwen2.5-coder",          # model name in Ollama
    api_base="http://localhost:11434",
    api_key="",                      # Ollama doesn't need a key
    temperature=0.4,
    max_tokens=1024,
)

dspy.configure(lm=ollama_lm)

# Create the Ollama-backed LLM
llm = ChatOllama(
    model="qwen2.5-coder",  # change this later (e.g., qwen2.5-coder)
    temperature=0.4,
)

app = FastAPI()

# CORS so the React app can talk to this API later
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],  # tighten later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ReactChatSignature(dspy.Signature):
    """A React/TypeScript coding assistant.

    You MUST always answer in Markdown with exactly these sections:

    ## Plan
    - Brief bullet list of what you will build or change.

    ## Code
    ```tsx
    // A single self-contained React component or snippet.
    // Prefer functional components, hooks, and TypeScript-style props.
    ```
    
    ## Notes
    - Short explanation of key decisions, libraries, or patterns.
    """

    user_query = dspy.InputField(
        desc="What the developer wants or asks about React/UI/code."
    )
    response = dspy.OutputField(
        desc="Markdown with Plan, Code, Notes sections as specified."
    )

react_chat_module = dspy.Predict(ReactChatSignature)

class ReactStyleTweakerSignature(dspy.Signature):
    """Tweak or restyle an existing React component.

    You MUST always answer in Markdown with exactly these sections:

    ## Plan
    - Brief bullet list of what will be changed.

    ## Code
    ```tsx
    // The updated component code, fully self-contained.
    ```
    
    ## Notes
    - Brief explanation of the major style/structure changes.
    """

    existing_code = dspy.InputField(
        desc="The current React component or snippet to modify."
    )
    change_request = dspy.InputField(
        desc="What changes the developer wants (e.g., 'more glassmorphism, rounded corners, pastel colors')."
    )
    response = dspy.OutputField(
        desc="Markdown with Plan, Code, Notes for the updated component."
    )

react_style_tweaker_module = dspy.Predict(ReactStyleTweakerSignature)



class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    reply: str

class GenerateComponentRequest(BaseModel):
    description: str

class GenerateComponentResponse(BaseModel):
    code: str
    raw_markdown: str

class TweakComponentRequest(BaseModel):
    existing_code: str
    change_request: str

class TweakComponentResponse(BaseModel):
    code: str
    raw_markdown: str

@app.post("/tweak-component", response_model=TweakComponentResponse)
def tweak_component(req: TweakComponentRequest):
    result = react_style_tweaker_module(
        existing_code=req.existing_code,
        change_request=req.change_request,
    )

    return TweakComponentResponse(
        code=extract_tsx_block(result.response),       # again, full markdown for now
        raw_markdown=result.response
    )

@app.post("/generate-component", response_model=GenerateComponentResponse)
def generate_component(req: GenerateComponentRequest):
    # Use DSPy ReactChatSignature underneath
    result = react_chat_module(user_query=req.description)

    # result.response is Markdown with Plan/Code/Notes.
    # For now we just return that raw, plus a simple "code" proxy
    # (later we can parse out just the TSX block).
    return GenerateComponentResponse(
        code=extract_tsx_block(result.response),        # temporary: full markdown; VS Code can parse later
        raw_markdown=result.response
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):

    answer = llm.invoke([{"role": "user", "content": req.message}])
    
    return ChatResponse(reply=answer.content)
