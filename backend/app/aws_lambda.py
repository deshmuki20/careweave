"""Optional AWS Lambda ASGI handler (deferred extension requiring `mangum` when deploying to AWS Lambda)."""

from app.main import app

try:
    from mangum import Mangum
    handler = Mangum(app, lifespan="auto")
except ImportError:
    handler = None
