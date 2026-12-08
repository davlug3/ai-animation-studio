"""Explicit operator cancellation of a recorded operation through a trusted adapter."""
def cancel_recorded(ledger, attempt, providers):
    record=ledger.operation(attempt)
    provider=providers.get(record["provider"])
    method=getattr(provider,"cancel_operation",None)
    if not callable(method):
        raise ValueError("Provider cancellation is unavailable; reconcile manually")
    # A successful submission of a cancellation request does not establish terminal state.
    method(record["operation"])
    return {"requested":True,"terminal_confirmed":False,"billing_reconciled":False}
