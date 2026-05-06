from .supervisor import SupervisorAgent
from .sales_rep import SalesRepAgent

AGENT_MAP = {
    "SUPERVISOR": SupervisorAgent,
    "SALES_REP": SalesRepAgent,
}
