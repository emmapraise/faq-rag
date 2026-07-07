import psycopg, os
from tqdm.auto import tqdm
# from sentence_transformers import SentenceTransformer
from psycopg.rows import dict_row
from dotenv import load_dotenv
from openai import OpenAI
load_dotenv()  # Load environment variables from .env file

CentralDb = os.getenv("CENTRAL_DB")
FAQDb = os.getenv("FAQ_DB")
print(f"CentralDb: {CentralDb}")
print(f"FAQDb: {FAQDb}")


def load_faqs():
    conn_string = os.getenv("CENTRAL_DB")

    with psycopg.connect(conn_string) as conn:
        # Pass dict_row to the cursor
        with conn.cursor(row_factory=dict_row) as cur:

            cur.execute("SELECT * FROM faq")
            faqs = cur.fetchall()

            # Now every row is a dictionary with column names as keys!
            # for row in faqs:
            #     print(row)
    return faqs


def convert_to_vectors(faqs):
    client = OpenAI(api_key=os.getenv("ISW_API_KEY"), base_url=os.getenv("ISW_API_URL"))
    # model = SentenceTransformer("all-MiniLM-L6-v2")
    texts = [faq["question"] + " " + faq["answer"] for faq in faqs]
    # batch_size = 50
    # vectors = []

    response = client.embeddings.create(
    model="text-embedding-3-large",
    input=texts,
)

    return [item.embedding for item in response.data]


def store_vectors(faqs, vectors):
    # 1. Load your database connection string
    db_url = os.getenv("FAQ_DB")

    print("Connecting to database and setting up schema...")

    # 2. Open a single connection context manager for the entire setup
    with psycopg.connect(db_url) as conn:

        # 3. Create/Reset the Table Structure
        with conn.cursor() as cur:
            # Enable the pgvector extension
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector")

            # Drop the table if it already exists to start fresh
            cur.execute("DROP TABLE IF EXISTS faqs")

            # Create the table with the 384-dimensional vector column
            cur.execute("""
                CREATE TABLE faqs (
                    id SERIAL PRIMARY KEY,
                    question TEXT,
                    answer TEXT,
                    embedding vector(3072)  -- Adjust the dimension based on your embedding model
                )
            """)
        print("Table 'faqs' created successfully!")

        print("Inserting FAQs and vector embeddings...")

        # 4. Insert Document Batches using a separate cursor loop
        with conn.cursor() as cur:
            for doc, vec in tqdm(zip(faqs, vectors), total=len(faqs)):

                # Safely handle conversion from NumPy arrays to list of floats if needed
                embedding_list = vec.tolist() if hasattr(vec, "tolist") else vec

                cur.execute(
                    """
                    INSERT INTO faqs (question, answer, embedding)
                    VALUES (%s, %s, %s)
                    """,
                    (doc["question"], doc["answer"], embedding_list),
                )

        # The 'with psycopg.connect' block AUTOMATICALLY issues a final
        # COMMIT command here for all tasks combined when exiting cleanly.

    print("All schemas initialized and FAQs inserted successfully!")


def main():
    print("Starting the FAQ ingestion process...")
    faqs = load_faqs()
    print("FAQs loaded successfully. Converting to vector embeddings...")
    vectors = convert_to_vectors(faqs)
    print("Vector embeddings created. Storing in the database...")
    store_vectors(faqs, vectors)
