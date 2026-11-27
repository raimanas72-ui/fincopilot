"""Cash flow agent: database query and deterministic moving average."""
from database import question_result
from utils.forecasting import forecast


def summary(month):
    return question_result("cash_flow_summary",month)


def projection(opening,late=False):
    return forecast(opening,late)
