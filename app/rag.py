from files import *#local import of files.py

import datetime
import os
import re
import nltk
from nltk.tokenize import word_tokenize
import string
import requests
import json
import chromadb
import gradio as gr
from gradio import Server



def query_embedding(question): # embed user query to use in vector similarities
    tokens, length = clean_text(question)
    chunks = chunk_tokens(tokens,length)
    r = requests.post(url="http://ollama:11434/api/embed",headers={"Content-Type": "application/json"},json={"model": "all-minilm","input":chunks})
    return r.json()["embeddings"]

def query_similarities(question, n_res=15): # n_res could be set to mandatory arg but in case of future use out of 
    qres = collection.query(                # query_rag() this might be useful 
    query_embeddings=query_embedding(question), #embeddings of user query
    n_results=n_res
    )
    print(qres["distances"][0]) # printing distances for debugging purposes, query result format :"distances":[[0.12, 0.21]]
    return qres

def query_context(query_results): # create context by concatenation of retrieved chunks
    context=""
    for i in range(len(query_results)):
        context+=query_results[i]
    return context

def query_rag(question,history,use_rag,temp,n_res): # args come from gradio.ChatInterface, with question,history 
    prompt=question # being default output, use_rag:gr.Checkbox,temp:gr.Slider,n_res:gr.Number
    print(history) # showing history in logs have to try to use with context, might loose information with small models
    if use_rag:
        # query result of chromadb class QueryResult :
        #class QueryResult(TypedDict):
        #    ids: List[IDs]
        #    embeddings: Optional[List[Embeddings]]
        #    documents: Optional[List[List[Document]]]
        #    uris: Optional[List[List[URI]]]
        #    metadatas: Optional[List[List[Metadata]]]
        #    distances: Optional[List[List[float]]]
        #    included: Include
        context=query_context(query_similarities(question,n_res=n_res)["documents"][0]) # prompt template coming from https://dataskillblog.com/rag-with-ollama-tutorial
        prompt = f"""Use ONLY the information in the CONTEXT below to answer the QUESTION. 
            If the answer is not in the context, say you don't know.
             
            CONTEXT:
            {context}
             
            QUESTION: {question}
            """
    print(prompt)
    r = requests.post(url="http://ollama:11434/api/generate",headers={"Content-Type": "application/json"},json={"model":'ministral-3:3b',"prompt":prompt,"stream":False,"options":{"temperature":temp}})
    return r.json()["response"]

def display_data(data):
    return

def rag_interface():
    chat = gr.ChatInterface(
        fn=query_rag,
        additional_inputs=[gr.Checkbox(label="use_rag",show_label=True),
                           gr.Slider(minimum=0.0,maximum=1.0,step=0.1,value=0.3,label="temperature",show_label=True),
                           gr.Number(label="number of query similarities results",show_label=True,value=10,precision=0,minimum=1,maximum=100,step=1)],
        show_progress="full",
        api_name="predict"
    )
    analytics=gr.Interface(display_data,gr.Textbox(),gr.Plot())
    interface=gr.TabbedInterface([chat,analytics])

    return interface 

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

# init connection to chromadb docker service, return collection to global variable
def init_chromadb(folder):
    chroma_client = chromadb.HttpClient(host="chromadb", port=8000)
    collection = chroma_client.get_collection(name="TCP-IP")
    if collection==None: # assert collection exists, if not generate and fill embeddings from files in firectory arg
        collection = chroma_client.create_collection(name="TCP-IP")
        generate_rag_context(folder) # need to find a way to assert collection ne  
    return collection

if __name__ == '__main__':
    nltk.download("punkt") # download in case of fresh install
    nltk.download("punkt_tab")
    global collection 
    collection = init_chromadb("./docs")
    demo = rag_interface()    
    demo.launch(server_port=7869,server_name="0.0.0.0")

