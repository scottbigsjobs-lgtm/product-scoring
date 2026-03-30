import sqlite3

DB_PATH = "products.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# Seed example products
cur.execute("DELETE FROM products")
cur.executemany(
    "INSERT INTO products (id, name, keyword, category) VALUES (?, ?, ?, ?)",
    [
        ("p1", "Neck massager", "neck massager", "wellness"),
        ("p2", "LED dog collar", "led dog collar", "pets"),
        ("p3", "Phone screen protector", "phone screen protector", "gadgets"),
    ],
)

conn.commit()
conn.close()
print("DB seeded with 3 example products.")
