
import App.files
import tika 
from tika import parser
import datetime
import os
import re
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import string
import requests
import json
import chromadb
import gradio as gr


def init_chromadb():
    chroma_client = chromadb.HttpClient(host="chromadb", port=8000)
    collection = chroma_client.get_or_create_collection("TCP-IP")
    return collection

def get_files(path):
    files = list()
    formats=[".pdf",".docx",".txt",".html",".htm",".md"]
    for x in os.listdir("./docs"):
        for y in formats:
            if x.endswith(y):
            # Prints only text file present in My Folder
                files.append(x)
    return files

#def clean_pdf(text):
#    tmp = parser.from_file("./docs/" + file)
#    par = tmp["content"].split("\n\n")
#    par = [p for p in par if p != '']
#    cleaned_par=[]
#    for p in par:
#        cleaned_par.append(p.replace("\n"," "))
#    cleaned_par = [x for x in cleaned_par if x.count(" ")+1 > 10]
#    return cleaned_par
#
#def clean_md(text):
#    tmp = parser.from_file("./docs/" + file)
#    par = tmp["content"].split("\n\n")
#    par = [p for p in par if p != '']
#    cleaned_par=[]
#    for p in par:
#        cleaned_par.append((p.replace("\n"," ")).replace("\t"," "))
#    return cleaned_par
#
#def clean_html(text):
#    tmp = parser.from_file("./docs/" + file)
#    par = tmp["content"].split("\n\n")
#    par = [p for p in par if p != '']
#    cleaned_par=[]
#    for p in par:
#        cleaned_par.append((p.replace("\n"," ")).replace("\t"," "))
#    return cleaned_par

def clean_text(text, rm_punct=False):
    tokens = word_tokenize(text.lower())
    if rm_punct:
        tokens=[x for x in tokens if x not in string.punctuation and x != "`" and x != "''" and x != "," and x != "-" and x != "~~" and x != "--"]
    #stop_words = set(stopwords.words("english"))
    #filtered_tokens = [x for x in clean_text if x not in stop_words]
    #res = " ".join(clean_text)
    #return res, len(res)
    return tokens, len(tokens)

def clean_files(text, parser):
    match (parser):
        case "text":
            return clean_text(text) 

def parse_file(path):
    match path.split(".")[-1]:
        case _:
            parser = "text" 

    response = requests.put("http://tika:9998/tika/json",files={'upload_file': open(path,'rb')})
    document = response.json()
    cleaned, length = clean_files(document["tk:content"],parser)
    return {"source": path.split("/")[-1],
            "format": document["Content-Type"],
            "processing_date": str(datetime.date.today()),
            "length": length,
            "tokens": cleaned} 

def chunk_tokens(tokens,length, ssize=100, overlap=20):
    chunks = []
    i=0
    while(i+ssize < length):
        chunks.append(" ".join(tokens[i:i+ssize]))
        i = i+ssize-overlap
    chunks.append(" ".join(tokens[i:]))
    return chunks 

def embed_chunks(chunks):
    r = requests.post(url="http://ollama:11434/api/embed",headers={"Content-Type": "application/json"},json={"model": "all-minilm","input":chunks})
    return r.json()["embeddings"] 

def query_embedding(question):
    tokens, length = clean_text(question)
    chunks = chunk_tokens(tokens,length)
    r = requests.post(url="http://ollama:11434/api/embed",headers={"Content-Type": "application/json"},json={"model": "all-minilm","input":chunks})
    return r.json()["embeddings"]

def query_similarities(question, n_res=15):
    qres = collection.query(
    query_embeddings=query_embedding(question),
    n_results=n_res
    )
    return qres

def query_context(query_results):
    context=""
    for i in range(len(query_results)):
        context+=query_results[i]
    return context

def query_rag(question,history,use_rag,temp,n_res):
    prompt=question
    print(history)
    if use_rag:
        context=query_context(query_similarities(question,n_res=n_res)["documents"][0])
        prompt = f"""Use ONLY the information in the CONTEXT below to answer the QUESTION.
            If the answer is not in the context, say you don't know.
             
            CONTEXT:
            {context}
             
            QUESTION: {question}
            """
    print(prompt)
    r = requests.post(url="http://ollama:11434/api/generate",headers={"Content-Type": "application/json"},json={"model":'ministral-3:3b',"prompt":prompt,"stream":False,"options":{"temperature":temp}})
    return r.json()["response"]

def generate_rag_context(folder):
    print("getting files in folder "+folder+" ...")
    files = get_files(folder)
    print("got "+str(len(files)) + " files in folder "+folder+" ...")
    for i in range(len(files)):
        print("parsing "+folder+"/"+files[i])
        document=parse_file(folder+"/"+files[i])
        print("chunking "+folder+"/"+files[i])
        document["chunks"] = chunk_tokens(document["tokens"],document["length"],ssize=30,overlap=10)
        print("embedding chunks of "+folder+"/"+files[i])
        document["embeddings"]=embed_chunks(document["chunks"])
        print("storing embeddings of "+folder+"/"+files[i])
        collection.add(
            ids=[document["source"]+"-"+str(x) for x in range(len(document["chunks"]))],
            documents=document["chunks"],    # FTS index
            embeddings=document["embeddings"],    # Vector index
            metadatas=[{
                "source": document["source"],  # String inverted index
                "processing_data": document["processing_date"]
            } for x in document["chunks"]]
        )


if __name__ == '__main__':
    nltk.download("punkt")
    nltk.download("punkt_tab")
    global collection 
    collection = init_chromadb()
    #generate_rag_context("./docs") 
    demo = gr.ChatInterface(
        fn=query_rag,
        additional_inputs=[gr.Checkbox(label="use_rag",show_label=True),
                           gr.Slider(minimum=0.0,maximum=1.0,step=0.1,value=0.3,label="temperature",show_label=True),
                           gr.Number(label="number of query similarities results",show_label=True,value=10,precision=0,minimum=1,maximum=100,step=1)],
        #outputs=["markdown"],
        show_progress="full",
        api_name="predict"
    )
    
    demo.launch(server_port=7869,server_name="0.0.0.0")

