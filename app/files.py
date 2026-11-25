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
