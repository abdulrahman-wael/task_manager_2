FROM python:3.11-slim
WORKDIR /app
COPY frontend_requirements.txt .
RUN pip --no-cache-dir install -r frontend_requirements.txt
EXPOSE 8501

COPY frontend.py .
CMD streamlit run frontend.py