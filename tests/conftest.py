import os

# engineer.loop reads these at import, as the evaluator sets them in the serve container
os.environ.setdefault("MODEL_NAME", "claude-opus-5-5")
os.environ.setdefault("OPENAI_API_KEY", "test")
