import psycopg2
import redis
import json

# -----------------------------
# Connexion PostgreSQL
# -----------------------------
conn = psycopg2.connect(
    host="localhost",
    port=5432,          # Port réel exposé par ton container
    database="pricing_db",
    user="dev",
    password="devpass"
)

# -----------------------------
# Connexion Redis
# -----------------------------
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

# -----------------------------
# Fonctions CRUD + Cache
# -----------------------------
def create_product(name, price):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO products (name, price) VALUES (%s, %s) RETURNING id;",
        (name, price)
    )
    product_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    print(f"Produit créé avec ID {product_id}")
    return product_id

def get_product(product_id):
    # Vérifier si le produit est dans Redis (cache)
    cached = r.get(f"product:{product_id}")
    if cached:
        print("⚡ Donnée trouvée dans Redis")
        return json.loads(cached)

    # Sinon récupérer depuis PostgreSQL
    print("🐘 Donnée récupérée depuis PostgreSQL")
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, price FROM products WHERE id = %s;",
        (product_id,)
    )
    row = cur.fetchone()
    cur.close()

    if row:
        product = {
            "id": row[0],
            "name": row[1],
            "price": float(row[2])
        }
        # Mettre dans Redis pour le cache
        r.set(f"product:{product_id}", json.dumps(product))
        return product
    return None

# -----------------------------
# Test rapide
# -----------------------------
if __name__ == "__main__":
    pid = create_product("Laptop", 1500)
    print(get_product(pid))  # 1ère requête : PostgreSQL
    print(get_product(pid))  # 2ème requête : Redis (cache)
