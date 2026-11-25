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
    formats=[".pdf",".docx",".txt",".html",".htm",".md"] # we list specified filetypes to ensure avoiding not wanted files
    for x in os.listdir("./docs"):
        for y in formats:
            if x.endswith(y):
            # Prints only text file present in My Folder
                files.append(x)
    return files
# unused file parser type need to try working on it if it can bring more value to extracted text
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
    if rm_punct: # used before but was removing too much markdown character removing informations, let the option in case of future evolution
        tokens=[x for x in tokens if x not in string.punctuation and x != "`" and x != "''" and x != "," and x != "-" and x != "~~" and x != "--"]
    #stop_words = set(stopwords.words("english"))
    #filtered_tokens = [x for x in clean_text if x not in stop_words]
    #res = " ".join(clean_text)
    #return res, len(res)
    return tokens, len(tokens) # returning tokens ( words ) and length which be used for chunking step 

def clean_files(text, parser):
    match (parser): # keeped original function to specify parser based on file extension in case of future evolution
        case "text":
            return clean_text(text) 

def parse_file(path):
    match path.split(".")[-1]: # using -1 to take last splitted string which correspond to file extension
        case _:
            parser = "text" 

    response = requests.put("http://tika:9998/tika/json",files={'upload_file': open(path,'rb')})
    document = response.json()
    cleaned, length = clean_files(document["tk:content"],parser) # cf https://tika.apache.org/docs/4.1.x/using-tika/server/index.html#_content_extraction_tika
    return {"source": path.split("/")[-1],
            "format": document["Content-Type"],
            "processing_date": str(datetime.date.today()),
            "length": length,
            "tokens": cleaned} 

def chunk_tokens(tokens,length, ssize=100, overlap=20): # ssize -> size of chunk, rename to csize ? 
    chunks = []
    i=0
    while(i+ssize < length):
        chunks.append(" ".join(tokens[i:i+ssize])) # joining tokens to form sentences (chunks ) to embed
        i = i+ssize-overlap
    chunks.append(" ".join(tokens[i:])) # last tokens left with length<ssize
    return chunks 

def embed_chunks(chunks):
    r = requests.post(url="http://ollama:11434/api/embed",headers={"Content-Type": "application/json"},json={"model": "all-minilm","input":chunks})
    return r.json()["embeddings"] 
