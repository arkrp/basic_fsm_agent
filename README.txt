basic_fsm_agent
Hannah Nelson
April 11, 2026

This is my first attempt at making a LLM agent which has a finite state matchine execution loop. The objective is to make an agent which can reliably made small line level edits to documents using tools.

The user provides the

editable_document
editing_requirements

The states are like this:

EVALUATE: #section-start
    Evaluate whether the current document meets the specified requirements if yes FINISH if no IDENTIFY_PROBLEM
    Info Needed:
        editable_document
        editing_requirements
#section-end
IDENTIFY_PROBLEM #section-start
    Identify an issue with the current document that needs to be solved in order for it to meet the specifications. then got ot LOCALIZE_PROBLEM
    Info Needed:
        editable_document
        editing_requirements
    Writes to:
        identified_problem
#section-end
LOCALIZE_PROBLEM: #section-start
    Identify a single linenumber range where an occurence of this issue happens. Then go to REWRITE
    Info Needed:
        editable_document (line numbers displayed)
        identified_problem
    Writes to:
        editing_selection
#section-end
REWRITE: #section-start
    Rewrite the specified lines. Then go to EVALUATE
    Info Needed:
        editable_document (eding_selection only)
        identified_problem
    Writes to:
    editable_document (eding_selection only)
#section-end
FINISH: #section-start
    The end state. Ends the agent and returns the final answer.
#section-end



Cut state for simplicity:
VERIFY: #section-start
    Verify that the completed rewrite makes sense. If not, revert the changes. Then got to EVALUATE
#section-end

