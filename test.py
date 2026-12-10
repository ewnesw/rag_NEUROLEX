from gradio_client import Client
from ragas.metrics import DiscreteMetric
from ragas.llms import llm_factory
from ollama import Client as OLLAMA_CLIENT
from openai import OpenAI
import matplotlib.pyplot as plt
import instructor

correctness = DiscreteMetric(
    
name="correctness",
    
prompt="Is the response factually correct? {response}",
    
allowed_values=["correct", "incorrect"],
)

grading_notes=["Brinch Hansen",
               "Amoeba - Fuchsia - HarmonyOS - HelenOS - L4 - LiteOS - Mach - Minix - Phantom - Redox",
               "Intel ME - Intel Management Engine",
               "microkernels were invented as a reaction to traditional monolithic kernel design",
               "Functionality and Maintenance - Performance and Scalability",
               "IPC - Inter-process communication - Process - management - CPU",
               "Intel ME - Intel Management Engine",
               "Yes",
               "I don't know - i don't have information - provided context - do not know - not in provided context - revelant information",
               "I don't know - i don't have information - provided context - do not know - not in provided context - revelant information",
               "I don't know - i don't have information - provided context - do not know - not in provided context - revelant information"]

def test_questions(client,llm,questions,temp,n_res,min_score):
    res = []
    for q in range(len(questions)):
        print("\n## ",questions[q])
        r = client.predict(questions[q],use_rag=True,temp=temp,n_res=n_res,min_score=min_score,api_name="/chat")
        score = correctness.score(
            llm=llm,
            response=r,
            grading_notes=grading_notes[q])
        print(r,"\n",score.value)
        res.append(score.value)

    print(res)
    fig, ax = plt.subplots()
    ax.bar(["q"+str(x) for x in range(len(res))], [1 if x=="correct" else 0 for x in res])
    ax.set_ylabel('correctness')
    ax.set_title('answers')
    
    plt.show()
if __name__ == '__main__':
    client = Client("http://localhost:7869")
    oclient=OpenAI(base_url='http://localhost:11434/v1',api_key="not_used")
    llm=llm_factory("ministral-3:3b",client=oclient)
    f = open("QUESTIONS.md","r")
    questions=f.readlines()
    test_questions(client,llm,questions,temp=0.3,n_res=15,min_score=2)
