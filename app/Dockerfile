FROM python:3.14-slim

WORKDIR /usr/src/app

COPY . .

RUN pip install --no-cache-dir -r requirements.txt
RUN pip install matplotlib

EXPOSE 7869

CMD ["python", "./rag.py"]
