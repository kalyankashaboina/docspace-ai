# Lessons Learned While Building My RAG Application

## 1. Retrieval Distance Threshold
**Description:** Setting the retrieval distance threshold too low excluded relevant chunks, while setting it too high introduced irrelevant chunks. I adjusted the threshold to improve retrieval relevance.

## 2. LLM Answers Despite Insufficient Context
**Description:** The LLM generated answers even when the retrieved chunks did not contain sufficient information. I updated `prompt.py` to instruct the LLM to indicate when the available information is insufficient.

## 3. Application Crash When Uploading Large PDFs
**Description:** Uploading a large PDF caused the FastAPI application to crash. I implemented lazy loading to handle document processing more efficiently.

## 4. Slow API Responses During Background Processing
**Description:** FastAPI background processing affected API responsiveness because the tasks competed for application resources. I separated the processing logic into `worker.py`.

## 5. Python Package and Environment Management
**Description:** I switched from `pip` to `uv` to improve package installation speed and simplify Python dependency and version management.

## 6. [New Topic Heading]
**Description:** [Describe the problem, what you changed, and what you learned.]

