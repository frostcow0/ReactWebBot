https://ollama.com/library/qwen2.5-coder
4.7 GB

https://ollama.com/library/qwen3-coder
19GB (not used)


Environment
1. `pip install uv`
2. CD to folder for project
3. `uv init`
4. `uv add fastapi uvicorn dspy-ai`
5. `uv add "langchain>=0.2" "langchain-community" "langchain-ollama"`
6. `uv add pydantic`
7. `uv add python-dotenv`

8. Fill main.py with minimal FastAPI app code
9. `uv run uvicorn main:app --reload --port 8000`

10. Test with `[http://](http://127.0.0.1:8000/health)`

11. `url.exe -X POST "http://localhost:8000/chat" -H "Content-Type: application/json" -d '{\"message\": \"Hello from curl!\"}'`

12. Now we're adding DSPy - `uv add dspy-ai`

