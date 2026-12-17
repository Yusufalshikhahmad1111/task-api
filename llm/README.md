# LLM Support Triage

This folder contains the A17 support-message triage integration for the Task API.

For the complete project explanation, setup instructions, API example, job card, reliability behavior, evaluation result, measured usage, and limitations, see the [A17 section in the repository README](../README.md#a17--llm-support-triage-backend-ai-engineering).

## Local setup

From the repository root, install dependencies and create the LLM-specific environment file:

```powershell
python -m pip install -r requirements.txt
Copy-Item .\llm\.env.example .\llm\.env
```

Configure your own provider values in `llm/.env`. Do not commit that file.

## Evaluation

With the FastAPI application running and `LLM_ENABLED=true`, run:

```powershell
python .\llm\evals\run_eval.py
```

The evaluation contains eight hand-labelled cases and reports category accuracy and failed cases.
