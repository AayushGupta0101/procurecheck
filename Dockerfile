FROM python:3.11-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD streamlit run app/streamlit_app.py --server.port=${PORT:-8501} --server.address=0.0.0.0
