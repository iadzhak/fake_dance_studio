from prometheus_client import Counter, CollectorRegistry

registry = CollectorRegistry()

google_api_calls_total = Counter(
    'google_api_calls_total',
    'Total Google API calls',
    registry=registry
)
