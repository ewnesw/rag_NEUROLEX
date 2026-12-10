# NEUROLEX RAG PROJECT

## CONTEXT

The main goal for this project is to implement a RAG system about a topic and test it.

I choosed to talk about microkernel and what its graviting around such as distros ( ex: Minix, SEL4 etc.. ), people like Andrew Tanenbaum, political aspect ( Intel ME case ) etc...

## PROJECT STRUCTURE

You can find at the root two important files : 
- QUESTIONS.md which will be used for testing our rag
- test.py for testing our rag
- README.md ( this file ) 
- compose.yml to run the project using docker/podman compose ( i personnaly used podman )

There is also some directories containing key components for this project :
- app/ containing rag.py and files.py for the custom RAG code
- docs/ which contains all documents used to fill our vector databases 
- chromadb/ which is our database
- ollama/ for serving models ( i chosed Ministral3:3b and allmini )
- tika/ for tika's config
- jupyter/ containing testing notebooks

## SETUP

Be careful, to run this project with the compose you need to have set up GPU acceleration on your container setup.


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

## ADDITIONAL INFORMATIONS
