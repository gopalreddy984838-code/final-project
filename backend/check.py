
from langfuse import Langfuse


# Langfuse credentials
LANGFUSE_PUBLIC_KEY = "pk-lf-cb4fb0a2-fb39-483a-9e96-7703d897f560"
LANGFUSE_SECRET_KEY = "sk-lf-4febe691-2b61-42cb-8ef4-1a5bf94f61da"
LANGFUSE_HOST = "https://us.cloud.langfuse.com"

# Initialize Langfuse
langfuse = Langfuse(
    public_key=LANGFUSE_PUBLIC_KEY,
    secret_key=LANGFUSE_SECRET_KEY,
    host=LANGFUSE_HOST
)

# Verify authentication
if not langfuse.auth_check():
    raise RuntimeError("Langfuse authentication failed!")

print("Langfuse connected successfully!")

# Create trace
with langfuse.start_as_current_observation(
    as_type="span",
    name="test-agent-trace",
    input={"question": "What is Agentic AI?"}
) as span:

    # Simulated LLM response
    response = "Agentic AI uses autonomous agents to perform tasks."

    # Create generation
    with langfuse.start_as_current_observation(
        as_type="generation",
        name="test-llm-generation",
        model="test-model",
        input="What is Agentic AI?"
    ) as generation:

        generation.update(
            output=response,
            usage_details={
                "input": 10,
                "output": 15,
                "total": 25
            }
        )

    span.update(
        output={"answer": response},
        metadata={"project": "Travel Planning AI"}
    )

# Send traces
langfuse.flush()

print("Trace successfully sent!")
print("Check https://cloud.langfuse.com/")
