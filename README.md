# NEUROLEX RAG PROJECT

## CONTEXT

The main goal for this project is to implement a RAG system about a topic and test it.

I choosed to talk about microkernel and what its graviting around such as distros ( ex: Minix, SEL4 etc.. ), people like Andrew Tanenbaum, political aspect ( Intel ME case ) etc...

## PROJECT STRUCTURE

You can find at the root files : 
- QUESTIONS.md which will be used for testing our rag
- test.py for testing our rag
- README.md ( this file ) 
- compose.yml to run the project using docker/podman compose ( i personnaly used podman )
- microkernel-<RAG_SSIZE>-<RAG_OVERLAP>-<temp>.md those files are for manual analysis in my report, they are output from test.py with different RAG_SSIZE/RAG_OVERLAP and temperature.

There is also some directories containing key components for this project :
- app/ containing rag.py and files.py for the custom RAG code
- docs/ which contains all documents used to fill our vector databases 
- chromadb/ which is our database
- ollama/ for serving models ( i chosed Ministral3:3b and allmini )
- tika/ for tika's config
- jupyter/ containing testing notebooks

## SETUP

Be careful, to run this project with the compose you need to have set up GPU acceleration on your container setup.

This application accept 2 environment variables which are :
- RAG_SSIZE for the size of chunks/embeddings stored in the database
- RAG_OVERLAP for the overlap window size used for chunking

If the database contains already a collection with those parameter it won't rebuild again.

Also the application needs access to two ports on your machine which are 11434 for Ollama and 7869 ofr the application. Be sure to let them available or change them in the compose.yml file.


## RUN

simply run :
```shell
podman-compose up ollama tika chromadb -d
```
to start necessary components in the background

```shell
podman-compose up rag
```

to run our rag application with all the logs.


By default the application use a vector database with chunks of 50 with an overlap window of 10. if you want to change it:
Be sure to teardown the rag application using 
```shell
podman-compose down rag
```

Once launced the application can be reachhed on your browser using "localhost:7869", if you only want to reach the API you can use the subpath "/chat"



Run the application with your environment variables :
```shell
RAG_SSIZE=100 podman-compose up rag
```


To run the tests simply run :
```shell
python test.py
```

## ADDITIONAL INFORMATIONS

The model is hardcoded in the code if you want to change it be sure, to load it via ollama :
```shell
podman-compose up ollama
```
```shell
podman exec -it ollama ollama pull <model>
```
