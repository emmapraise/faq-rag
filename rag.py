import os
import json
import psycopg
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from openai import OpenAI

class FAQAgent:
    def __init__(
        self,
        db_url: str = None,
        embedding_model_name: str = "all-MiniLM-L6-v2",
        openai_client: OpenAI = None,
        instructions: str = None,
        verbose: bool = False,
    ):
        """
        Initialize the FAQ Agent.
        
        :param db_url: Database connection string. Defaults to FAQ_DB environment variable.
        :param embedding_model_name: Name of the SentenceTransformer model to use.
        :param openai_client: Optional custom OpenAI client. If not provided, one will be created.
        :param instructions: Optional custom system/developer instructions for the agent loop.
        :param verbose: If True, prints diagnostic steps during agent execution.
        """
        load_dotenv()

        self.verbose = verbose
        self.db_url = db_url or os.getenv("FAQ_DB")
        if not self.db_url:
            raise ValueError("FAQ_DB connection string must be provided or set in the environment.")

        self.conn = psycopg.connect(self.db_url)
        self.model = SentenceTransformer(embedding_model_name)

        if openai_client:
            self.openai_client = openai_client
        else:
            api_key = os.getenv("ISW_API_KEY")
            base_url = os.getenv("ISW_API_URL")
            self.openai_client = OpenAI(api_key=api_key, base_url=base_url)

        self.instructions = instructions or """
Your name is Zoey and you're a support assistant for EClinic, an Electronic Medical Record software.
You're given a question from a user and your task is to answer it based strictly on the provided context.

CRITICAL RULES:
1. Provide a direct, conversational, and helpful answer.
2. DO NOT mention that you searched a database, do not mention "FAQ numbers", and do not reveal your internal retrieval process.
3. If the question is off-topic or the context does not contain the answer, politely ask the user to contact support. Do not make up answers.
4. At the end, ask if there are other areas that the user wants to explore.
""".strip()

        self.search_tool = {
            "type": "function",
            "name": "search",
            "description": "Search the FAQ database for entries matching the given query.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query text to look up in the FAQ.",
                    }
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        }

    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()

    def vec_to_str(self, vector) -> str:
        """Convert a vector to PostgreSQL vector format string."""
        return "[" + ",".join(str(x) for x in vector) + "]"

    def search_faq(self, query: str, num_results: int = 5) -> list:
        """Search the FAQ database for similar items."""
        response = self.openai_client.embeddings.create(
            model="text-embedding-3-large",
            input=query
        )
        print(f"Embedding response: {response.data}")  # Print first 5 dimensions for brevity
        query_vector = response.data[0].embedding
        query_vector_str = self.vec_to_str(query_vector)

        with self.conn.cursor() as cur:
            results = cur.execute(
                """
                SELECT question, answer, id,
                       1 - (embedding <=> %s::vector) AS similarity
                FROM faqs
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (query_vector_str, query_vector_str, num_results),
            ).fetchall()

        return [
            {
                "question": row[0],
                "answer": row[1],
            }
            for row in results
        ]

    def make_call(self, call) -> dict:
        """Execute the function call requested by the model."""
        args = json.loads(call.arguments)

        if call.name == "search":
            result = self.search_faq(args["query"])
        else:
            result = []

        result_json = json.dumps(result, indent=2)

        return {
            "type": "function_call_output",
            "call_id": call.call_id,
            "output": result_json,
        }

    def get_answer(self, question: str, model: str = "deepseek-v4-flash") -> str:
        """Get an answer using a single-step RAG call for maximum speed and direct readability."""
        results = self.search_faq(question, num_results=5)

        context = ""
        for i, row in enumerate(results, 1):
            context += f"FAQ #{i}:\nQuestion: {row['question']}\nAnswer: {row['answer']}\n\n"

        system_instruction = f"""
{self.instructions}

Context:
{context.strip()}
"""

        response = self.openai_client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": system_instruction.strip()},
                {"role": "user", "content": question}
            ]
        )

        for item in response.output:
            if item.type == "message":
                return item.content[0].text
        return ""

    def agent_loop(self, question: str, model: str = "deepseek-v4-flash") -> str:
        """Run the main agent loop to answer a question."""
        messages = [
            {"role": "system", "content": self.instructions},
            {"role": "user", "content": question},
        ]

        it = 1
        last_answer = ""

        while True:
            if self.verbose:
                print(f"iteration #{it}...")
            has_function_calls = False

            response = self.openai_client.responses.create(
                model=model, input=messages, tools=[self.search_tool]
            )

            messages.extend(response.output)

            for item in response.output:
                if item.type == "function_call":
                    if self.verbose:
                        print("function_call:", item.name, item.arguments)
                    call_output = self.make_call(item)
                    if self.verbose:
                        print("function_call_output:", call_output.get("output", ""))
                    messages.append(call_output)
                    has_function_calls = True

                elif item.type == "message":
                    last_answer = item.content[0].text
                    if self.verbose:
                        print("ASSISTANT:")
                        print(last_answer)

            it += 1
            if not has_function_calls:
                break

        return last_answer
