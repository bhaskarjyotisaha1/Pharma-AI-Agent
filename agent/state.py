
from typing import TypedDict, Optional, List, Dict


class PharmaAgentState(TypedDict):

    # Original user question
    user_query: str

    # Identified medical condition
    condition_name: Optional[str]

    # Retrieved condition information
    condition_information: Optional[Dict]

    # Related complications
    complications: Optional[List[Dict]]

    # Related medicine classes
    medicines: Optional[List[Dict]]

    # Medicine safety information
    safety_information: Optional[List[Dict]]

    # Emergency warning information
    emergency_information: Optional[List[Dict]]

    # Complete information retrieved from all relevant database tables
    database_context: Optional[Dict[str, List[Dict]]]

    # Detected question intent
    query_intent: Optional[str]

    # Whether an emergency warning was identified
    emergency_detected: bool

    # Whether sufficient database information was found
    information_found: bool

    # Final generated response
    final_response: Optional[str]
