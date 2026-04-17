#section-start setup
#section-start print hello world
print("hello world")
#section-end
#section-start import stuff
from openai import OpenAI
from os import environ as ENVIRONMENT
from qwen_interface.qwen_interface import SystemMessage, UserMessage, AssistantMessage, ToolMessage, ToolParameter, EnumToolParameter, continue_conversation, NoThinkOption, Tool, get_function_from_tool_list, ForceToolOption
from enum import Enum
from dataclasses import dataclass, field
#section-end
#section-start set configuration constants
OPENAI_API_BASE = ENVIRONMENT["OPENAI_API_BASE"]
OPENAI_API_KEY = ENVIRONMENT["OPENAI_API_KEY"]
PREFFERED_MODEL = "model.gguf"
#section-end
#section-start print preload complete
print("preload complete")
#section-end
#section-start get the completions up and running
#section-start make the connection
engine = OpenAI(
    base_url=OPENAI_API_BASE,
    api_key=OPENAI_API_KEY
)
#section-end
#section-start wrap the connection
def raw_completion_function(prompt_string): #section-start
    return(engine.completions.create(
        model=PREFFERED_MODEL,
        prompt=prompt_string,
        max_tokens=4096,
        temperature=0.7
        ).choices[0].text)
#section-end
#section-end
#section-end
#section-end
#section-start State enum
State=Enum("State",[
    ("INVALID",0),
    ("START",1),
    ("FINAL",2),
    ("EVALUATE_DOCUMENT",3),
    ("IDENTIFY_PROBLEM",4),
    ("LOCALIZE_PROBLEM",5),
    ("VERIFY_EDIT",6),
])
#section-end
@dataclass(slots=True) #section-start class data_container: state: State
class data_container:
    next_state: State
    document: str
    objectives: str
    selection_start: int
    selection_end: int
    iterations: int
    messages: list
#section-end
state_procedure = {State.EVALUATE_DOCUMENT: evaluate_document_procedure}
#section-start EVALUATE_DOCUMENT
def evaluate_document_procedure(data):
    #section-start formulate the question
    prompt_messages = [
        SystemMessage("You answer questions using tools."),
        UserMessage(
            "Check if a document meets objectives. Pass or fail documents accordingly" +
            "<objectives>\n" +
            data.objectives + "\n" +
            "</objectives>\n" +
            "<document>\n" +
            data.document + "\n" +
            "</document>\n"
        )
    ]
    #section-end
    #section-start ask the question
    completion_messages = continue_conversation(
        messages=prompt_messages,
        tools=evaluate_document_tools,
        option=ForceToolOption,
        raw_completion_function=raw_completion_function)
    #section-end
    #section-start record the interaction
    data.messages = data.messages + completion_messages
    #section-end
    #section-start choose next state by response
    completion_tool_call = completion_messages[-1]["tool_calls"][0]["function"]["name"]
    if completion_tool_call == "pass":
        data.next_state=State.FINISH
        return()
    elif completion_tool_call == "fail":
        data.next_state=State.IDENTIFY_PROBLEM
        return()
    #section-end
evaluate_document_tools = [ #section-start
    Tool(
        name="pass",
        description="report document pass",
        function=evaluate_docuement_pass,
    ),
    Tool(
        name="fail",
        description="report document fail",
        function=evaluate_docuement_fail,
    )
]
#section-end
#section-end
#section-start IDENTIFY_PROBLEM
identify_problem_tools = [ #section-start
    Tool(
        name="this_is_issue",
        description="reports the issue found",
        function=None,#TODO
        required_parameters=[
            ToolParameter("issue", "reason document not meet specification")
        ],
    ),
]
#section-end
#section-end
#section-start LOCALIZE_PROBLEM
localize_problem_tools = [ #section-start
    Tool(
        name="select_problem_text",
        description="selects a region of text to flag as problematic",
        function=None,#TODO
        required_parameters=[
            ToolParameter("start", "character sequence that starts selection")
            ToolParameter("end", "character sequence that ends selection")
        ],
    ),
]
#section-end
#section-end
#section-start VERIFY_EDIT
verify_edit_tools = [ #section-start
    Tool(
        name="pass",
        description="report change is good",
        function=None,#TODO
    ),
    Tool(
        name="fail",
        description="report change is bad",
        function=None,#TODO
    )
]
#section-end
#section-end
def agentic_document_edit(*, document, objectives, max_iterations=100):
    """ #section-start
    Edits a multi line document (txt) with objectives (a string of natural language requirements.)
    """
    #section-end
    #section-start initialize data storage
    data = data_container(**{
        "state": State.EVALUATE_DOCUMENT,
        "next_state":State.Invalid,
        "document": document,
        "objectives": objectives,
        "selection_start": None,
        "selection_end": None,
        "messages": [
            SystemMessage("You Gryph Four. You helpful. You concise.")
        ],
    })
    #section-end
    iterations=0
    while(iterations<max_iterations):
        try:
            procedure = state_procedure[data.state]
        except KeyError as e:
            raise ValueError("The state " + data.state + "has no associated procedure!!!") from e
        print("Executing state!: " + data.state)
        procedure(data)
        data.state=data.next_state
        data.next_state=State.INVALID
        if data.state=State.Final:
            break
        iterations = iterations + 1
    return()

#TODO build out the states and their transitions and tools!
def main():
    test_document = """
In the course of our analysis, we observed a statistically significant connection between word count,
classifier used, and proportion of positive results observed. This connection appears to have uniform
residuals and follow the quantiles of the fitted model in a way which suggests our model is reasonably
structurally similar to the data. We observed that there was not a statistically significant relationship
between article type, classifier used, and proporiton of positive results. Based on these findings. We
conclude the following:
"""
    test_objectives = """
The document only uses first person.
The document only uses present tense.
"""
    agentic_document_edit(
        document=test_document,
        objectives=test_objectives)

if __name__=="__main__":
    main()
print("\'till void and starfire")
