from files import *#local import of files.py

import matplotlib.pyplot as plt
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

formats=[".pdf",".docx",".txt",".html",".htm",".md"] # we list specified filetypes to ensure avoiding not wanted files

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

def query_context(query_results,min_score): # create context by concatenation of retrieved chunks
    context=""
    sources=[]
    print("distances : ",query_results["distances"][0])
    print("min_score",min_score)
    for i in range(len(query_results["documents"][0])):
        if query_results["distances"][0][i] < min_score: 
            print(query_results["distances"][0][i])
            context+="[SOURCE: "
            context+=query_results["metadatas"][0][i]["source"]
            context+="]"
            context+="\n"
            context+=query_results["documents"][0][i]
            context+="\n"
            sources.append(query_results["metadatas"][0][i]["source"])

    return context,sources

def display_data(data):
    print(data)
    fig_ft, ax = plt.subplots()
    #ax.pie(data["filetypes"].values(),labels=data["filetypes"].keys(), radius=3, center=(4, 4),frame=True)
    fig_ft.suptitle("filetypes repartition")
    

    fig_sr, bx = plt.subplots()
    bx.pie(data["sources"].values(),labels=data["sources"].keys(), autopct='%.2f', radius=3, center=(4, 4),frame=True)
    fig_sr.suptitle("sources presence")
    
    fig_dm, cx = plt.subplots()
    cx.bar([x+1 for x in range(len(data["distances_mean"]))],data["distances_mean"])
    fig_dm.suptitle("mean of distances for each call")

    return fig_ft,fig_sr,fig_dm

def display_metrics(data):
    fig_td,ax= plt.subplots()
    ax.plot([x+1 for x in range(len(data["total_duration"]))],[float(x)*1e-9 for x in data["total_duration"]],"o-") # used conversion from int to float in order to convert nanoseconds to s : 1s = 1e9 ns
    ax.set_xlabel("/generate call number")
    ax.set_xlim(left=1)
    ax.set_ylabel("total duration in s")
    fig_td.suptitle("Total duration for each call")

    fig_pec,bx= plt.subplots()
    bx.plot([x+1 for x in range(len(data["prompt_eval_count"]))],data["prompt_eval_count"],"o-")
    bx.set_xlabel("/generate call number")
    bx.set_xlim(left=1)
    bx.set_ylabel("nb of tokens in prompt")
    fig_pec.suptitle("nb of tokens for each call")

    fig_ed,cx= plt.subplots()
    cx.plot([x+1 for x in range(len(data["eval_duration"]))],[float(x)*1e-9 for x in data["eval_duration"]],"o-")
    cx.set_xlabel("/generate call number")
    cx.set_xlim(left=1)
    cx.set_ylabel("evaluation duration in s")
    fig_ed.suptitle("Evaluation duration for each call")

    fig_ec,dx= plt.subplots()
    dx.plot([x+1 for x in range(len(data["eval_count"]))],data["eval_count"],"o-")
    dx.set_xlabel("/generate call number")
    dx.set_xlim(left=1)
    dx.set_ylabel("Evaluation count in s")
    fig_ec.suptitle("Numbers of tokens generated for each call")

    return fig_td,fig_pec,fig_ed,fig_ec

def query_rag(question,history,use_rag,temp,n_res,min_score,metrics,data): # args come from gradio.ChatInterface, with question,history 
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
        documents=query_similarities(question,n_res=n_res)
        data["distances_mean"].append(sum(documents["distances"][0])/len(documents["distances"][0]))
        context,sources=query_context(documents,min_score) # prompt template coming from https://dataskillblog.com/rag-with-ollama-tutorial
        for i in sources:
            if i not in data["sources"].keys():
                data["sources"][i]=1
            data["sources"][i]+=1
            #for y in formats:
            #    if i.endswith(y) and i not in data["filetypes"].values():
            #        data["filetypes"][y].append(i)

        prompt = f"""Use ONLY the information in the CONTEXT below to answer the QUESTION. Start by CITING the SOURCE and THEN CITE the CONTEXT. 
            If the answer is not in the context, say you don't know.
             
            CONTEXT:
            {context}
             
            QUESTION: {question}
            """
    print(prompt)
    r = requests.post(url="http://ollama:11434/api/generate",headers={"Content-Type": "application/json"},json={"model":'ministral-3:3b',"prompt":prompt,"stream":False,"options":{"temperature":temp}}) # using generate find it easier to manipulate history
    d=r.json()
    print(d)
    metrics["total_duration"].append(d["total_duration"])
    metrics["prompt_eval_count"].append(d["prompt_eval_count"])
    metrics["eval_duration"].append(d["eval_duration"])
    metrics["eval_count"].append(d["eval_count"])
    print(metrics)
    d["response"]+="\n\nSources retrieved:"+ "\n".join(set(sources))
    print(d["response"])
    return d["response"],metrics,data


def generate_rag_context(folder,collection):
    print("getting files in folder "+folder+" ...")
    files = get_files(folder,formats)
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
def init_chromadb(folder,col_name):
    chroma_client = chromadb.HttpClient(host="chromadb", port=8000)
    try:
        collection = chroma_client.get_collection(name=col_name)
    except:
        collection = chroma_client.create_collection(name=col_name)
        generate_rag_context(folder,collection)  
    return collection

if __name__ == '__main__':
    nltk.download("punkt") # download in case of fresh install
    nltk.download("punkt_tab")
    global collection
    collection = init_chromadb("./docs/kernel","microkernel")

    data_state=gr.State({"filetypes":dict.fromkeys(formats,0),"sources":{},"distances_mean":[]})
    
    metrics_state = gr.State({"total_duration":[],"prompt_eval_count":[],"eval_duration":[],"eval_count":[]})
    with gr.Blocks() as demo:
        with gr.Tab("Chat"): #usign gradio tabs to use gradioState -> clean way to share data in user sessions
            gr.ChatInterface(
                fn=query_rag,
                additional_inputs_accordion=gr.Accordion(label="Additional Inputs"),
                additional_inputs=[
                    gr.Checkbox(label="use_rag",show_label=True),
                    gr.Slider(minimum=0.0,maximum=1.0,step=0.1,value=0.3,label="temperature",show_label=True),
                    gr.Number(label="number of query similarities results",show_label=True,value=10,precision=0,minimum=1,maximum=100,step=1), # use precision to round to next int
                    gr.Number(label="minimum score of similarities results",show_label=True,value=1,minimum=0.01,maximum=10,step=0.01),
                    metrics_state,
                    data_state
                    ],
                api_name="chat",
                additional_outputs=[metrics_state,data_state])

        with gr.Tab("Analytics") as a:
            with gr.Row():
                a.select(fn=display_data,
                         inputs=[data_state],
                         outputs=[gr.Plot(),gr.Plot(),gr.Plot()])

        with gr.Tab("Metrics") as metrics:
            with gr.Row():
                metrics.select(fn=display_metrics,
                         inputs=[metrics_state],
                         outputs=[gr.Plot(),gr.Plot(),gr.Plot(),gr.Plot()])
        

    demo.launch(server_port=7869,server_name="0.0.0.0")

