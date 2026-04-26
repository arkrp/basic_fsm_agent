#section-start setup
#section-start print hello world
print("hello world")
#section-end
#section-start import stuff
from openai import OpenAI
from os import environ as ENVIRONMENT
from qwen_interface.qwen_interface import SystemMessage, UserMessage, AssistantMessage, ToolMessage, ToolParameter, EnumToolParameter, continue_conversation, NoThinkOption, Tool, get_function_from_tool_list, ForceToolOption, _compile_prompt, _get_tool_list_description, StandardOption
from enum import Enum
import re as re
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
    ("FINISH",2),
    ("EVALUATE_DOCUMENT",3),
    ("IDENTIFY_PROBLEM",4),
    ("LOCALIZE_PROBLEM",5),
    ("MAKE_EDIT",6),
    ("VERIFY_EDIT",7),
])
#section-end
@dataclass(slots=True) #section-start class data_container: state: State
class data_container:
    state: State
    document: str
    objectives: str
    evaluation: str
    identified_problem: str
    selection_start: int
    selection_end: int
    log: list
#section-end
#section-start EVALUATE_DOCUMENT
def evaluate_document_procedure(data): #section-start
    #section-start get the answer to the question from ai
    #section-start say the question
    messages = [
        SystemMessage("You are a helpful assistant."),
        UserMessage(
            "Determine whether or not the document satisfies the given objectives. Give a short answer and only address the objectives at hand." +
            "</objectives>\n" +
            data.objectives + "\n" +
            "<objectives>\n" +
            "<document>\n" +
            data.document + "\n" +
            "</document>\n"
        )
    ]
    #section-end
    #section-start have the ai respond
    completion_message = continue_conversation(
        messages=messages,
        option=NoThinkOption(),
        raw_completion_function=raw_completion_function,
        print_compiled_prompt=False
        )[-1]
    data.evaluation = completion_message["content"]
    messages = messages + [completion_message]
    #section-end
    #section-end
    #section-start turn the answer into structured output with ai
    #section-start say to give structured output
    messages = messages + [UserMessage("Did the initial document presented pass your inspection? Use the declare_verdict tool to answer.")]
    #section-end
    #section-start have the ai repond with structured output
    completion_message = continue_conversation(
        messages=messages,
        option=ForceToolOption(),
        tools=evaluate_document_tools,
        raw_completion_function=raw_completion_function,
        print_compiled_prompt=False
        )[-1]
    messages = messages + [completion_message]
    #section-end
    #section-end
    #section-start get the verdict
    verdict = completion_message["tool_calls"][0]["function"]["arguments"]["pass_status"]
    print("Evaluation verdict: " + verdict)
    if verdict == "pass":
        data.state = State.FINISH
    elif verdict == "fail":
        data.state = State.IDENTIFY_PROBLEM
    else:
        print("invalid verdict rendered. retrying!")
    #section-end
#section-end
evaluate_document_tools = [ #section-start
    Tool(
        name="declare_verdict",
        description="",
        function=None,
        required_parameters=[EnumToolParameter(
            name="pass_status",
            valid_inputs=["pass", "fail"],
            description="the pass or fail status of the document"
        )]
    )
]
#section-end
#section-end
#section-start IDENTIFY_PROBLEM
def identify_problem_procedure(data): #section-start
    #section-start get the answer to the question from ai
    #section-start say the question
    messages = [
        SystemMessage("You are a helpful assistant."),
        UserMessage(
            "A document has been evaluated with objectives. describe exactly one objective that was violated based on the evaluation. Give a short answer." +
            "<objectives>\n" +
            data.objectives + "\n" +
            "</objectives>\n" +
            "<evaluation>\n" +
            data.evaluation + "\n" +
            "</evaluation>\n"
        )
    ]
    #section-end
    #section-start have the ai respond
    completion_message = continue_conversation(
        messages=messages,
        option=NoThinkOption(),
        raw_completion_function=raw_completion_function,
        print_compiled_prompt=False
        )[-1]
    messages = messages + [completion_message]
    data.identified_problem = completion_message["content"]
    #section-end
    #section-end
    print("<identified_problem>\n"+data.identified_problem+"\n</identified_problem>")
    data.state = State.LOCALIZE_PROBLEM
#section-end
#section-end
#section-start LOCALIZE_PROBLEM
def localize_problem_procedure(data): #section-start
    #section-start ask for a specific section where the problem occurs
    #section-start say the question
    messages = [
        SystemMessage("You are a helpful assistant."),
        UserMessage(
            "Identify a single sentence length region of text in which the document makes the described violation. Give a short answer. Do not make any other comments." +
            "<violation>\n" +
            data.identified_problem + "\n" +
            "</violation>\n" +
            "<document>\n" +
            data.document + "\n" +
            "</document>\n"
        )
    ]
    #section-end
    #section-start have the ai respond
    completion_message = continue_conversation(
        messages=messages,
        option=NoThinkOption(),
        raw_completion_function=raw_completion_function,
        print_compiled_prompt=False
        )[-1]
    messages = messages + [completion_message]
    #print(completion_message)
    #section-end
    #section-end
    messages = messages + [UserMessage("Now use the selection tool to select that text.")]
    completion_message = continue_conversation(
        messages=messages,
        option=ForceToolOption(),
        tools=localize_problem_tools,
        raw_completion_function=raw_completion_function,
        print_compiled_prompt=False
        )[-1]
    messages = messages + [completion_message]
    selection_start_string = completion_message["tool_calls"][0]["function"]["arguments"]["selection_start"].strip()
    selection_end_string = completion_message["tool_calls"][0]["function"]["arguments"]["selection_end"].strip()
    pattern=(
        "{}.*{}".format(
            selection_start_string,
            selection_end_string
        )
    )
    print(f"{pattern=}")
    print(f"{data.document=}")
    matches = re.findall(
        pattern=pattern,
        string=data.document,
        flags=re.DOTALL
    )
    print(f"{matches=}")
    print(f"{selection_start_string=}")
    print(f"{selection_end_string=}")
    exit()
#section-end
localize_problem_tools = [ #section-start
    Tool(
        name="select_text",
        description="selects a region of text.",
        function=None,
        required_parameters=[
            ToolParameter("selection_start", "six word sequence that starts selection"),
            ToolParameter("selection_end", "six word sequence that ends selection")
        ]
    ),
]
#section-end
#section-end
#section-start MAKE_EDIT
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
state_procedure = {
    State.EVALUATE_DOCUMENT: evaluate_document_procedure,
    State.IDENTIFY_PROBLEM: identify_problem_procedure,
    State.LOCALIZE_PROBLEM: localize_problem_procedure,
    }
def agentic_document_edit(*, document, objectives, max_iterations=100): #section-start
    """ #section-start
    Edits a multi line document (txt) with objectives (a string of natural language requirements.)
    """
    #section-end
    #section-start initialize data storage
    data = data_container(**{
        "state": State.EVALUATE_DOCUMENT,
        "document": document,
        "objectives": objectives,
        "selection_start": None,
        "selection_end": None,
        "evaluation":"",
        "identified_problem":"",
        "log": [
        ],
    })
    #section-end
    iterations=0
    while(iterations<max_iterations):
        try:
            procedure = state_procedure[data.state]
        except KeyError as e:
            raise ValueError("The state " + data.state.name + " has no associated procedure!!!") from e
        print("Executing state " + data.state.name)
        procedure(data)
        if data.state==State.FINISH:
            break
        iterations = iterations + 1
    return()
#TODO build out the states and their transitions and tools!
#section-end
def main():
    #section-start define the test data
    test_document = """
In the course of our analysis, we observed a statistically significant connection between word count,
classifier used, and proportion of positive results observed. This connection appears to have uniform
residuals and follow the quantiles of the fitted model in a way which suggests our model is reasonably
structurally similar to the data. We observed that there was not a statistically significant relationship
between article type, classifier used, and proporiton of positive results. Based on these findings. We
conclude the following:
"""
    test_objectives = """
The document should be in present tense.
The document should have no spelling mistakes.
"""
    #section-end
    #section-start test the agent
    agentic_document_edit(
        document=test_document,
        objectives=test_objectives)
    #section-end
if __name__=="__main__":
    main()
print("\'till void and starfire")
